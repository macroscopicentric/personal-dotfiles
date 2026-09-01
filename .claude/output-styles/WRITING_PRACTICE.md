# Writing practice

The `aligned-way-communication` plugin encodes a set of writing rules and applies them to
everything Claude drafts. This page is the reasoning behind those rules — what they come from and
why they work. Read it once; you do not need it to use the plugin.

The rules themselves live in the plugin. Where they disagree with this page, the plugin wins:
it is the thing that runs.

## Why bother

Most writing advice is taste. The rules here are not — each one traces to a finding about how
people actually read, or to a standard written for a field where being misread is expensive.
That matters because "write more clearly" is unactionable, and "put the conclusion in the first
line" is not.

## The frame — ISO 24495-1

ISO 24495-1:2023, _Plain language — Part 1: Governing principles and guidelines_, states four
governing principles:

1. Readers get what they need (**relevant**)
2. Readers can easily find what they need (**findable**)
3. Readers can easily understand what they find (**understandable**)
4. Readers can easily use the information (**usable**)

Every principle is about what the reader can do, never about what the writer produced. That is the
whole value of the frame: it gives a test you can fail, rather than a style you can claim.

The standard says what good means. It does not say how to get there — that is what the rest of this
page is for. Each section below sits under the principle it serves. Where a source serves two
principles it appears under the one it serves most, and the other is noted.

## 1. Relevant — readers get what they need

### Who is reading — the tier model

The single highest-leverage question before writing anything is _who reads this, and what do they
already know?_ Everything else follows from the answer.

| Tier     | Reader                       | What changes                                      |
| -------- | ---------------------------- | ------------------------------------------------- |
| peer     | shares your context          | no orientation, full jargon, assert without proof |
| org      | colleagues outside your team | one sentence of orientation, in their terms       |
| external | customers, vendors, public   | full framing, every claim traceable               |

The common failure is writing an org document in peer register. It is correct and unreadable:

> Yours: "`LineItemMutationService` swaps line IDs on concurrent PATCH."
>
> Theirs: "Quotes can silently reprice when two people edit at once."

Both are true. Only the second one lands with someone who does not work on that service.

### Evidence is pulled, not pushed — Toulmin and Grice

This is the rule people find least intuitive, and the one that saves the most words.

**Stephen Toulmin** (_The Uses of Argument_, 1958) split an argument into parts: the **claim**, the
**grounds** for it, the **warrant** connecting them, and the **backing** behind the warrant. His
observation was that backing is normally left implicit. You produce it _when the warrant is
challenged_, not by default. Shipping your backing unprompted is answering an objection nobody
raised.

**Paul Grice** (_Logic and Conversation_, 1975) described the maxims cooperative speakers follow.
The maxim of Quantity: be as informative as required, **and no more**. Break it and you do not
merely bore people — you mislead them. A reader who receives more proof than the claim needs
infers that the claim needed it. **Over-evidencing signals doubt.**

A worked example. A test was failing because a JSON schema required a `color` field that most
products do not have. Two descriptions of the same one-line fix:

> **Over-proved.** "The full-suite run failed this spec on both dev and stg with `must have
required property 'color'` on the first product in the unfiltered list. It's the schema being too
> strict rather than the api regressing — color is an empty string on 79% of products (104,048 of
> 130,964) and null on another 951, and the validator reports it as `missingProperty`, so for those
> rows the key isn't in the payload at all…"

> **Asserted.** "we don't always have color, don't require it so these tests can stop failing."

The second one merged in ten minutes. Every number in the first is true, and every number is
wasted: any reviewer on that team already knew colour is often absent. The counts were not proof
for the reader — they were the author reassuring himself, in public.

The test to apply: **would this reader have asked for it?** Not _can I support this?_

The exception is a reader who reads adversarially — a customer, a vendor, an auditor. There,
backing ships by default. And safety- or correctness-relevant detail is never cut to save words,
at any tier.

## 2. Findable — readers can easily find what they need

### Answer first — Minto's pyramid

Barbara Minto developed the pyramid principle at McKinsey in the 1970s. The shape: state the
answer, then the reasoning that supports it, then the detail supporting that. Each level is a
summary of the one below.

The important part is what it implies about the reader. **Detail is pulled down, not pushed up.**
A reader who accepts your conclusion stops at the first line. A reader who doubts it reads one
level deeper. You are not writing a story that builds to a conclusion — you are writing an answer
that can be interrogated.

In practice: the first line of a PR description, a ticket, or a Slack message is the conclusion.
Not the context, not the history, not what you tried.

### How people read — the F-pattern

Nielsen Norman Group's eye-tracking work found readers scan web text in a rough F: across the top
line, across a shorter line below it, then down the left edge. Text rewritten for that pattern
measured 124–159% better on usability.

The practical consequence is about _word order inside a line_, not just document structure.
Whatever appears at the start of a header, a bullet, a table cell, or a paragraph is what a
scanning reader gets. Front-load the keyword there.

This pulls against a rule from ordinary prose — that a sentence should open with what the reader
knows and close with what is new. When the two conflict, front-loading wins, because a reader who
stops mid-line gets nothing from a word placed at the end.

### Emphasis has a budget — Lorch

Lorch, Lorch and Klusewitz studied typographical signalling — bold, italics, headers. Signalling a
few sentences improves recall of those sentences. **Signalling half the sentences works no better
than signalling none.**

Emphasis is a scarce resource that you spend, not a decoration you apply. One or two bold phrases
per document. The same logic governs headers and tables: each one is a claim that this part
deserves separate attention, and if everything deserves it, nothing does.

## 3. Understandable — readers can easily understand what they find

### Anchor on the known — Gentner and Markman

Gentner and Markman's structure-mapping work separates two kinds of difference. An **alignable**
difference occupies a matching slot in a structure both things share: cars have four wheels,
motorcycles have two. A **non-alignable** difference is a feature of one thing with no counterpart
in the other.

People do far better with the first kind. Asked to compare two items, they list more alignable
differences than non-alignable ones, and remember them better — and, counterintuitively, they list
_more_ alignable differences for **similar** pairs than for dissimilar ones. Gentner and Markman's
title for the effect is the useful summary: **no difference without similarity.** A contrast is only
perceivable against shared structure.

For writing, that inverts an instinct. Establishing what a new thing has in common with something
the reader already knows looks like padding, and is in fact what makes the difference land. "Same as
the release gate on the other services, except the pin is a commit" transfers more than three
correct sentences of mechanism, because the reader loads one structure and changes one slot instead
of building a structure from nothing.

The sentence-level version of this is already well established: the given–new contract, and Gopen
and Swan's topic and stress positions — open in what the reader knows, close on what is new. What
Gentner and Markman add is the document-level move: choose the anchor first, then write the delta.
Three rules elsewhere in this document are the same principle in smaller form — one term per
concept, coordinate ideas in parallel form, a table when items share dimensions. All three keep the
slots visibly matched so the difference is the only thing left to read.

One limit worth stating: later work (Jameson et al.) finds the alignability effect more contingent
than the early papers suggested. Treat it as a strong default rather than a law, and note that a
forced anchor between things that share no real structure costs more than no anchor at all.

### Plain language — ASD-STE100

ASD-STE100 is Simplified Technical English, a controlled language written for aerospace maintenance
documentation, where a misread instruction has consequences. It constrains grammar to simple
tenses and active voice, bans figurative language outright, caps sentence length, and enforces one
term per concept — never vary your wording for elegance, because a synonym reads as a different
thing.

It also ships an approved dictionary of roughly 900 words. We do not use the dictionary; we apply
the intent. Use the ordinary word unless a precise technical term carries meaning the ordinary word
loses.

The rule that generalises furthest: **the action is the verb.** Write "decide", not "make a
decision". Nominalising a verb hides who does what.

ASD-STE100 is not an ISO standard, and ISO 24495-1 does not replace it. The two sit at different
levels, and the ISO scope statement says so directly: it applies to technical writing, legislative
drafting, and _using controlled languages_. A controlled language is one way to satisfy the
understandable principle in a domain that needs a hard ruleset. This is the only source here that
also speaks to **usable** — see below.

## 4. Usable — readers can easily use the information

This is the principle the other sources have least to say about, because most of them study
comprehension rather than action. ASD-STE100 is the exception: it was written for maintenance
procedures, documents whose entire purpose is to be carried out.

Two rules follow from that, and they apply only to instructions and runbooks, not to analysis:
**start an instruction with its verb**, and **state the condition before the action**. "If the
pointer is missing, abort" is usable. "Aborting occurs in the case of a missing pointer" describes
the same behaviour and cannot be followed.

The document-level version is that something has to happen next. A draft that explains a situation
perfectly and leaves the reader with nothing to do has failed this principle while passing the
other three. Name the next action, the open decision, or the thing you need from the reader.

**On iterating with real readers.** ISO 24495-1's guidelines include evaluating a document with
representative readers and revising from the results. We do not do this, deliberately: for a PR
description or a ticket the feedback loop already exists as review comments, and for a chat reply
it exists as the next message. It is worth the effort for one category only — long-lived living
documents that many people read and nobody owns day to day, such as a Confluence page that has
been the reference for a year. There, nobody is going to tell you it stopped making sense.

## Using it

```
/plugin install aligned-way-communication
```

| Piece                       | What it does                                                               |
| --------------------------- | -------------------------------------------------------------------------- |
| `drafting-for-humans` skill | the tier model, applied to a specific draft                                |
| `/build-voice-profile`      | interviews you and generates a `write-like-me` skill from your own writing |
| `/install-output-style`     | installs the `plain` output style into your Claude config                  |

The output style is the one piece with an ongoing cost: it modifies the system prompt, so it is
re-read on every turn of every session — roughly 2k tokens. That is why installing it is a separate
command rather than automatic. The skill and commands cost nothing until invoked.

## Sources

- ISO 24495-1:2023, _Plain language — Part 1: Governing principles and guidelines_ — the four
  governing principles this page is organised around. Paywalled; the four are published verbatim by
  the International Plain Language Federation, which developed the standard
- Barbara Minto, _The Pyramid Principle_ (1987)
- Stephen Toulmin, _The Uses of Argument_ (1958)
- H. P. Grice, "Logic and Conversation" (1975)
- Arthur B. Markman and Dedre Gentner, "Splitting the differences: a structural alignment view of
  similarity" (1993), and Gentner and Markman, "Structural alignment in comparison: no difference
  without similarity" (1994) — with the contingency caveat from Jameson, Gentner et al.,
  "Clarifying the role of alignability in similarity comparisons" (2005)
- George D. Gopen and Judith A. Swan, "The Science of Scientific Writing" (1990) — topic and stress
  positions, and the given–new contract they build on
- Nielsen Norman Group, F-shaped reading pattern research
- Lorch, Lorch & Klusewitz, on typographical signalling and recall
- ASD-STE100, Simplified Technical English
- William Strunk Jr. and E. B. White, _The Elements of Style_ — the ancestor of most of the above,
  and available as its own skill in the `elements-of-style` plugin
