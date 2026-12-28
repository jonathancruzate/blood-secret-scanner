# Evaluating Blood, a Program Manager's Adoption Notes

By Jonathan Cruzate, program manager.

I evaluate new platforms the way I would evaluate any dependency a team
proposes. Build something real and small, measure it against the tool it
would replace, write down where it failed, and make the adopt, watch, or
reject call in plain language. This document is that record for Blood,
an early programming language from the team at anomalyco, tested at
version 0.0.25 in December 2026.

## What I tested

Two pilots, both small, both local, both measured against a Python
baseline implementing the same logic.

The first pilot is the scanner in this repository. It walks a directory
tree, flags likely credentials by pattern, and reports only the file,
the line, and the pattern name, never the value. It was tested on a
synthetic corpus of 2,003 files and about 19.5 MB, with 40 planted fake
secrets across 8 pattern types.

The second pilot was a local search tool over a few thousand records,
built to test file loading, substring search, and counting. It used a
synthetic fixture for its unit tests and a local data export for its
benchmark and correctness runs. Its results are summarised here in
aggregate only, because the point of including it is what it showed
about the language, not the data.

## What Blood did well

Property based testing is the headline. Tests declare generated input,
and when a case fails, Blood shrinks it automatically to a small
example and prints a replay command. In an early proof with a buggy
page count function, the failing case shrank from 535 rows to 1 row.
In the scanner, a property test plants a pattern prefix at a random
offset and asserts it is always flagged. In the search pilot, a
property test asserts that the hit count equals an independent recount
and that every returned row contains the query. This is the strongest
argument for the language. Correctness tooling is built in, not bolted
on.

Replaceable services are the second strength. A function declares the
services it needs in its signature, and a test can provide an
in-memory file system in place of the real one. The scanner has an end
to end test that runs entirely against that in-memory file system, with
no mocking framework and no disk access.

Speed is real, with a caveat. The scanner's native binary ran the full
corpus in about 0.24 to 0.38 seconds against about 0.83 to 1.32 seconds
for Python, roughly 3x faster end to end, with byte-identical output.
The search pilot showed a larger ratio, about 5.9x across its runs,
but at its file size that result is mostly process startup, a small
native binary against a Python interpreter, and I do not count it as a
throughput result. The scanner result, over 19.5 MB and 2,003 files,
is the one I trust.

Development feedback is fast. Incremental checking means an edit and
test cycle stays quick, and the finish gate is simple. Test during the
loop, then check, lint, and build once at the end. Both pilots finished
with tests passing, check clean, and lint at 0 findings.

## Where I do not trust it yet

It is pre-alpha, and the project says so plainly. There is no backward
compatibility guarantee before 1.0, so any code written today may need
rewrites as the language changes. That alone rules out production
dependence.

Cryptography and TLS in the ecosystem are unaudited, again by the
project's own warning. Nothing in either pilot used them, and my
verdict below treats them as out of bounds until that changes.

Standard library coverage has gaps that only show up in use. In the
search pilot, case-insensitive matching had to be implemented as
ASCII-only folding, because no general lowercase helper was found in
the standard library. A Python baseline written with its usual Unicode
lowercasing would actually have diverged from the Blood version, which
is exactly the kind of subtle mismatch a pilot exists to catch.

The search pilot also needed a data export step. Blood has database
packages, but they were not used, and the pilot read a flat file
exported by Python. Anyone budgeting a Blood adoption should count
integration steps like that one, not just the language itself.

Ownership rules create real friction, even in a small codebase. Two
examples from the scanner are documented in BENCHMARKS.md. Returning a
mutable borrowed accumulator from a helper is rejected, and a recursive
collector cannot return its mutable out parameter. Both had clean
fixes, and the error names pointed at the problem, but a team should
expect a learning curve here, not a free transition.

Cold start is not uniformly good either. The very first cold run of
the scanner binary took 5.46 seconds, against warm medians under
0.4 seconds. That outlier is disclosed in the benchmark document rather
than averaged away.

## The verdict

Adopt, narrowly. Blood earns a place for small, local, single purpose
tools and for pilots like these two, where the code is easy to rewrite,
the tests carry the value, and nothing critical depends on it. The
property testing alone justifies keeping it in the toolbox for
rule-heavy logic that needs attacking with generated cases.

Watch, for anything larger. Revisit at each release. The questions to
recheck are stability of the standard library, Unicode and text
handling, database access in practice, and whether the compatibility
story changes as 1.0 approaches.

Reject, today, for two categories. Anything that needs cryptography or
TLS from this ecosystem, because that code is unaudited. And anything
production critical, where a pre-alpha language with no compatibility
guarantee is the wrong risk to take on someone else's behalf.

That is the whole method. A small build, an honest baseline, the
failures written down next to the wins, and a decision that is scoped
to what the evidence actually covers.

## Evidence

- Scanner tests, 5 passed and 0 failed, including a property test over
  8 generated cases.
- Scanner correctness, 40 of 40 planted fake secrets found, output
  byte-identical to the Python baseline.
- Scanner timing, about 0.24 to 0.38 seconds for Blood against about
  0.83 to 1.32 seconds for Python over the same corpus, roughly 3x.
- Search pilot tests, 5 passed and 0 failed, including a property test
  over 8 generated cases.
- Search pilot correctness, match counts agreed with the Python
  baseline on all 7 benchmark queries.
- Search pilot timing, about 5.9x in Blood's favour in aggregate, with
  the startup caveat stated above.
- Both pilots closed with check passing and lint at 0 findings.
