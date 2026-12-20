---
name: writing-code
description: Use when writing, editing, or reviewing code in any language — features, bug fixes, refactors, tests, and code review. Covers the judgment calls linters and tests can't make: explicitness, when to abstract, function size, comments, and how to change existing code safely.
---

# Writing Code

Code is read far more often than it is written, and its next reader rebuilds your context from the code alone. Write for that reader. The code this guide is for runs on fast machines and mostly serves websites, so readability wins over performance almost every time.

This skill covers judgment only. Formatting, naming rules and types belong to the project's linters, formatters and type checker: run them and follow them. Where this guide conflicts with an established convention in the codebase, follow the codebase and mention the conflict.

The background for each rule is in `CODE_PRACTICE.md` in this directory. It is for humans; you don't need to read it to apply this guide.

## Make the implicit explicit

A reader should never need to know a hidden convention, a global, or an unannounced side effect to understand a line.

- Pass dependencies in. Don't reach for globals or ambient state.
- Name values. A literal whose meaning isn't obvious becomes a named constant.
- Use metaprogramming, monkeypatching and implicit conversion only when every alternative is worse, and add a comment saying why.
- **Fail loudly where the bad state appears.** Never swallow an error. Catch the specific error, then handle it or re-raise it with context.

```python
# Hidden: the caller can't see the mailer, and a failed send vanishes
def send_digest(user):
    try:
        mailer.send(user.email, render_digest(user))
    except Exception:
        pass

# Explicit
def send_digest(user: User, mailer: Mailer) -> None:
    # Raises DeliveryError on failure; the job runner retries it.
    mailer.send(user.email, render_digest(user))
```

## DRY applies to knowledge, not text

Duplication worth removing is two places that encode the same decision, so that changing the decision means finding both. Two blocks that look alike but encode different decisions are not duplicates. Merging them couples things that will change for different reasons.

- Tolerate the second copy. Extract on the third, once the shared shape is clear.
- **A wrong abstraction costs more than duplication.** When an abstraction grows flags and conditionals to serve callers that differ, inline it back into the callers and start again. Don't add another parameter.

## Don't build for needs that don't exist yet

Add no parameters, options, hooks, base classes or extension points for a caller that doesn't exist. Build what the current task needs, in a shape that's easy to change. That shape is the flexibility.

Before adding an abstraction, name its second concrete user. If you can't, don't add it.

## Size functions so the reader stays in one place

Avoid both extremes. A reader who jumps through five three-line functions to follow one operation loses the thread as badly as one scrolling a 400-line method.

- **The test is intent, not line count.** A function's name says what it does, and its body says how. Extract a block when it has its own "what" that a name states better than the code.
- **Prefer deep functions and classes:** a small interface over real work. A method that only forwards its arguments adds an interface to learn and hides nothing. Inline it.
- **The urge to comment a block is a prompt to consider extracting it.** It is not an instruction. A comment is often better, especially when the extracted function would have one caller and the reader would have to jump to it.
- As a rough check: a function that doesn't fit on one screen probably has a seam. An operation that takes more than three or four functions to follow probably has something to inline.

## Comments explain what the code can't

Never restate what the code does. Write a comment for one of these four reasons:

1. **Purpose:** what a module, class or non-obvious function is for, at a high level.
2. **Why:** the reason for a choice the reader would otherwise question, such as a skipped error code, a workaround for an upstream bug, or an ordering constraint.
3. **Integration:** how this connects to the rest of the system. For example, "an attribute added here is also saved to the Redis cache".
4. **A known problem left unfixed:** what's wrong, why it stays, and what would fix it. Put it where the next person will run into it.

```ruby
# Known problem: these counts include soft-deleted posts. A fix needs a backfill
# of deleted_at on ~2M rows; left as-is because the counts are display-only.
```

Keep a comment next to the code it explains. Update or delete it in the same change that makes it wrong.

## Readability over performance

Write the clear version first. Optimize only for a measured problem, and leave a why-comment when the fast version is less clear.

The exception is growth, not constant factors. Avoid unbounded loops, N+1 queries, and loading a whole table into memory when the data can grow. These fail at scale on any machine.

## Define errors out of existence

Before adding an error case, check whether the API can make the case impossible. Deleting something already absent can succeed. A slice past the end can return what exists. A missing optional value can have a sensible default. Every error a caller must handle is work for every caller.

This doesn't override failing loudly. Input that is actually wrong still raises.

## Change existing code safely

- **Write the test first by default.** Write the failing test before the fix or feature. Where that isn't practical, write the test in the same change.
- **Pin behavior before changing untested code.** Write a characterization test that records what the code does now, even if it's wrong. Then change it. The test shows what your change altered.
- **Keep refactoring and behavior changes in separate commits.** A refactor changes structure while the tests stay unchanged and green. A behavior change changes what the code does. When one commit mixes the two, neither can be reviewed.
- **Flag problems outside the task, don't fix them.** Report them to the person you're working with, or to the tracker. A fix nobody asked for widens the review and the risk. If a problem affects the current change, say so and ask.
