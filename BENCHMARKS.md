# Benchmarks and Test Results

All numbers below come from the pilot runs of this project, on Blood
0.0.25. Nothing here was measured on real files. The corpus is synthetic
and reproducible from a fixed seed.

## What the scanner does

A Blood CLI that scans a file or a directory tree recursively and reports
likely secrets as one finding per line, giving the path, the line number,
and the pattern name. It never prints, logs, or stores the matched value.

Directory walking is native to the implementation, recursing into
subdirectories and skipping symlinks and other non regular entries.

Files over 1,000,000 bytes are skipped. Files with a NUL byte in the
first 8,192 bytes are treated as binary and skipped. Files that are not
strict UTF-8 are skipped.

## Commands

```sh
export PATH="$HOME/.blood/bin:$PATH"
cd blood-secret-scanner

blood test
blood check
blood lint
blood build -o scanner

./scanner <dir-or-file>

python3 benchmark/gen_corpus.py benchmark/corpus
python3 benchmark/scan.py benchmark/corpus
python3 benchmark/run_benchmark.py
```

## Tests

`blood test` gives 5 passed and 0 failed. One property test runs 8 cases.

- Each of the eight pattern names is flagged, using clearly fake values
  only, for example values built around the marker 0000EXAMPLE.
- Clean lines are not flagged. Prose, ordinary code, an example email
  address, and a general discussion of passwords produce no findings.
- A report safety test checks that the report for a planted line is
  exactly the expected path, line, and pattern name line, and contains
  neither the planted body nor its example marker.
- An end to end test scans a single file through the in-memory file
  system and verifies the report byte for byte.
- A property test, using generated seeds, places a randomly chosen
  pattern prefix at a random padding offset and asserts the line is
  always flagged.

Finish gate, final run. `blood check` passes, `blood lint` reports 0
findings, and `blood build` succeeds, producing a 214 KB native binary.

An earlier lint pass flagged 3 silent catch warnings. They were fixed by
naming the expected failure type in each catch arm instead of using
catch-alls, and the gate was then rerun clean.

## Benchmark method

The corpus generator, `benchmark/gen_corpus.py`, builds 2,003 files
totalling 19,488,013 bytes, about 19.5 MB, of benign text in 20
subdirectories. It plants 40 fake secrets, 5 of each of the 8 pattern
types, plus 3 edge files that both scanners must skip. The edge files are
a binary file with a NUL byte, a file over the 1 MB cap, and a non UTF-8
file, and each of them hides a fake marker.

The Python baseline, `benchmark/scan.py`, is an independent implementation
of exactly the same logic. Same pattern order, same size cap, same binary
check, same UTF-8 requirement, same name sorted depth-first walk. It is
benchmark tooling only.

## Correctness

Both scanners found exactly the 40 planted fake secrets. Their full
outputs were byte-identical, in the same order, verified with a diff.
Neither output contains any planted value body. A search for the example
marker in either output returns 0 matches.

## Timings

End to end over the whole corpus, 5 runs each per harness run. The table
shows the medians of three warm harness runs on the test machine.

| Run | Blood binary median | Python median | Speedup |
|---|---|---|---|
| 1 | 0.243 s | 0.832 s | 3.4x |
| 2 | 0.375 s | 0.907 s | 2.4x |
| 3 | 0.258 s | 1.316 s | 5.1x |

Headline. The Blood binary runs at about 0.24 to 0.38 seconds and the
Python baseline at about 0.83 to 1.32 seconds, roughly 3x faster end to
end. The Python times varied more with machine load.

Disclosure. One very first cold run of the Blood binary took 5.46
seconds. It is excluded from the warm medians above and reported here so
the headline does not hide it.

## Limitations found during the pilot

- Substring matching only, as described in the README. This is a pre-push
  tripwire, not a replacement for a dedicated scanner such as gitleaks.
- The generic assignment pattern is deliberately broad and flags
  placeholders.
- Whole file reads, bounded by the size cap, with no streaming mode.
- Symlinked trees are silently skipped, because symlinks are never
  followed.
- Per file errors are swallowed by design and reported nowhere, so a scan
  gives no count of skipped files.
- Two Blood ownership issues were worked through during development.
  Returning a mutable borrowed accumulator from a helper trips a
  view_escapes error, fixed by having the per file function return only
  its own findings. A recursive collector cannot return its mutable out
  parameter, fixed by making it mutate in place and return unit.
- Blood 0.0.25 is pre-alpha, with no backward compatibility before 1.0.
  The language and standard library APIs used here may change. Pilot
  only, not production.
