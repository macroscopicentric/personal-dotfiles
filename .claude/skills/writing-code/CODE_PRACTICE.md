# Code practice

This doc explains where the rules in the `writing-code` skill come from. The skill is the guidance;
this is the background, for humans who are curious why a rule is there or want to read further.

## Why bother

Most code style advice is taste, and much of it is delivered as law. The rules here are chosen to
serve one goal: the next person to read the code can follow what it does and why, without help.
Each rule below traces to a book or essay that argues for it. Where we depart from a source, this
doc says so and says why.

Mechanical style, such as formatting, naming and import order, is left to linters on purpose. A
linter enforces a rule every time at no cost to attention, and an argument about formatting is the
least useful argument a team can have. The skill covers only what a linter can't judge.

## The frame — Beck's four rules of simple design

Kent Beck's rules of simple design, as Martin Fowler states them, say a design is simple when it:

1. Passes the tests
2. Reveals intention
3. Has no duplication
4. Has the fewest elements

The rules are in priority order. That order matters more than the rules themselves: removing
duplication never justifies hiding intention, and fewer elements never justifies duplicated
knowledge. Each section below sits under the rule it serves most.

## 1. Passes the tests

### Write the test first, by default — Beck

Kent Beck's _Test-Driven Development: By Example_ is the source of red, green, refactor: write a
failing test, make it pass, then clean up. The skill makes this the default and not a law, because
in practice some changes don't fit it. What the skill does insist on is that the test lands in the
same change. A test planned for later is usually never written.

### Pin behavior before changing untested code — Feathers

Michael Feathers' _Working Effectively with Legacy Code_ defines legacy code as code without
tests, and it gives the move for changing it safely: the **characterization test**. You write a
test that records what the code does today, not what it should do. Then any change in behavior
shows up as a failing test, and you decide on purpose whether that change was wanted.

### Separate refactoring from behavior changes — Fowler

Fowler's _Refactoring_ passes on Kent Beck's image of "two hats". While refactoring, you change
structure and the tests don't change. While adding function, you change behavior and add tests.
You switch hats often, but you never wear both at once. The skill applies this to commits, because
a reviewer can verify a pure refactor by checking that the tests didn't change, and that check is
lost as soon as behavior changes ride along.

### Flag, don't fix — where we depart from Hunt and Thomas

Andrew Hunt and David Thomas's _The Pragmatic Programmer_ argues "don't live with broken windows":
fix bad code when you see it, because visible neglect invites more. We agree that neglect spreads,
but we don't follow the remedy. In real codebases you can't fix everything, so fixes have to be
chosen, and an unrequested fix inside an unrelated change widens the review and the risk. The skill
reports problems instead, and the comments rule asks that a known problem left unfixed is marked
where the next reader will meet it.

## 2. Reveals intention

### Make the implicit explicit — PEP 20

The Zen of Python, PEP 20 by Tim Peters, says "Explicit is better than implicit." It also says
"Errors should never pass silently. Unless explicitly silenced." Together they cover most of what
the skill asks for: dependencies passed in rather than found, values named, and errors raised where
they happen.

Hunt and Thomas make the same point about errors in _The Pragmatic Programmer_ as "crash early":
a program that stops at the first sign of a bad state does far less damage than one that carries on
and corrupts what comes after.

### Size functions so the reader stays in one place — Fowler and Ousterhout

Fowler's essay "Function Length" gives the test the skill uses: "the separation between intention
and implementation". If you have to study a block to work out what it does, it should become a
function named for what it does. That's a test about meaning, not lines.

Fowler takes this further than we do. He is happy with functions of one or two lines, as long as
each name says something the code doesn't. We stop sooner because of a cost that John Ousterhout's
_A Philosophy of Software Design_ makes explicit. Every function has an interface, and every
interface is something the reader must learn. Ousterhout's **deep modules** hide a lot of work
behind a small interface. Shallow ones add an interface that hides almost nothing. His red flag for
the worst case is the **pass-through method**, which only forwards its arguments to another method.
A chain of tiny functions is a chain of shallow modules: each one is easy to read, but following the
whole operation means jumping between all of them.

The same tension shows up with comments. In _Refactoring_, Fowler treats the urge to write a comment
as a sign to extract the commented block into a well-named function. The skill keeps that as a
prompt to consider, because sometimes extraction is right. Sometimes the comment is better, and the
reader stays on one screen.

### Comments explain what the code can't — Ousterhout

Ousterhout argues that comments exist to capture what the code cannot say: the designer's intent,
the reasons for decisions, and how a piece relates to the rest of the system. A comment that only
restates the code adds reading and nothing else, and it goes stale the next time the code changes.

The skill's four kinds of comment follow from this. Purpose, why and integration come directly from
Ousterhout. The fourth, a known problem left unfixed, is our addition. It is the other half of "flag,
don't fix": once a team decides not to fix something, a comment at the spot is how the next person
learns about the hazard without stepping on it.

## 3. No duplication

### DRY applies to knowledge, not text — Hunt and Thomas

_The Pragmatic Programmer_ introduced DRY as: "Every piece of knowledge must have a single,
unambiguous, authoritative representation within a system." The principle is about knowledge,
meaning decisions and facts. It was never about text. The second edition makes this explicit: two
pieces of code can look the same and still represent different knowledge, and then they aren't
duplicates.

### Extract on the third copy — the rule of three

In _Refactoring_, Fowler credits Don Roberts with the rule of three. The first time, you just do it.
The second time, you wince at the duplication but do it anyway. The third time, you refactor. Two
copies seldom show which parts are truly shared. Three usually do.

### A wrong abstraction costs more than duplication — Metz

Sandi Metz's essay "The Wrong Abstraction" puts it most sharply: "duplication is far cheaper than the
wrong abstraction". She describes how this happens. An abstraction gets a new parameter and a
conditional for each caller that doesn't quite fit, until nobody can understand it. Her fix is to
go back: "Re-introduce duplication by inlining the abstracted code back into every caller", and
then find the right abstraction from there.

## 4. Fewest elements

### Don't build for needs that don't exist yet — Fowler

_Refactoring_ lists **speculative generality** as a code smell: hooks, parameters and abstract
classes added for a future that hasn't arrived. Each one is an element the reader must understand,
and most of the futures never come. The skill's test is to name a second concrete user before
abstracting. This is the same idea as Extreme Programming's "you aren't gonna need it" (YAGNI).

### Define errors out of existence — Ousterhout

Ousterhout counts exceptions as a major source of complexity, because every error a function can
raise must be handled by every caller. His remedy is to define the operation so the error can't
happen. If "delete" means "make sure this is gone", deleting something already absent simply
succeeds. This sits under "fewest elements" because each error case removed is one less path for
every caller.

### Readability over performance — Knuth

Donald Knuth's "Structured Programming with go to Statements" holds the famous line: "We should
forget about small efficiencies, say about 97% of the time: premature optimization is the root of
all evil." The same passage goes on to say we should not pass up the critical 3%. The skill draws
that line at growth. Constant-factor speed rarely matters for a website on modern hardware, but
code whose cost grows with the data, such as unbounded loops or N+1 queries, fails at scale on any
machine.

## Linters carry the rest — PEP 8

PEP 8, Python's style guide, opens its "A Foolish Consistency is the Hobgoblin of Little Minds"
section with: "One of Guido's key insights is that code is read much more often than it is written."
The same section warns against applying style rules where they make code less readable. That is why
the skill defers to each project's linters and existing conventions: consistency inside a codebase
helps its readers more than any outside rule.

## Sources

- Kent Beck, _Test-Driven Development: By Example_ (2002)
- Martin Fowler, "Beck Design Rules" (2015), martinfowler.com/bliki/BeckDesignRules.html — the four
  rules of simple design in the form used here
- Martin Fowler, "Function Length" (2016), martinfowler.com/bliki/FunctionLength.html
- Martin Fowler, _Refactoring: Improving the Design of Existing Code_, 2nd edition (2018) — two
  hats, the rule of three, speculative generality, and comments as a smell
- Michael Feathers, _Working Effectively with Legacy Code_ (2004) — characterization tests
- Andrew Hunt and David Thomas, _The Pragmatic Programmer_ (1999; 20th anniversary edition 2019) —
  DRY, crash early, broken windows
- Donald E. Knuth, "Structured Programming with go to Statements", _Computing Surveys_ 6(4) (1974)
- Sandi Metz, "The Wrong Abstraction" (2016), sandimetz.com/blog/2016/1/20/the-wrong-abstraction
- John Ousterhout, _A Philosophy of Software Design_ (2018; 2nd edition 2021) — deep modules,
  pass-through methods, comments, defining errors out of existence
- Tim Peters, PEP 20, "The Zen of Python" (2004)
- Guido van Rossum, Barry Warsaw and Alyssa Coghlan, PEP 8, "Style Guide for Python Code" (2001)
