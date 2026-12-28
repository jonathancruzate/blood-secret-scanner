# Blood Secret Scanner

A small command line scanner written in [Blood](https://github.com/anomalyco/blood),
a pre-alpha programming language that compiles to native code. It walks a
file or a directory tree and reports likely secrets, one finding per line,
in this form

```
path:line:pattern_name
```

It never prints, logs, or stores the matched value itself. Only the file
path, the line number, and the name of the pattern that matched are
reported. That makes the output safe to paste into an issue, a commit
message, or a CI log.

The intended use is a pre-push tripwire. Run it over staged files before
they leave your machine and it catches the common credential shapes before
they land in a repository. It is a tripwire, not a replacement for a
dedicated scanner such as gitleaks.

## Why Blood

This project started as an evaluation pilot, and the scanner is the
artifact. Blood 0.0.25 brought three things that matter for a tool like
this one.

- Property based testing built into the language, with automatic shrinking
  of failing cases to a minimal example.
- Services declared in function signatures, so tests can replace the real
  file system with an in-memory one, with no mocking framework.
- A fast native binary with incremental checking during development, so
  the edit and test loop stays tight.

The full evaluation, including where Blood is not trusted yet, is in
[EVALUATION.md](EVALUATION.md). Measured results are in
[BENCHMARKS.md](BENCHMARKS.md).

## How it works

Matching is substring and prefix based. Blood std has no regular
expression support, and this scanner does not add a regex package. Eight
patterns are recognised.

| Pattern name | What triggers it |
|---|---|
| `aws_access_key` | An AWS access key ID, recognised by its four letter prefix, A K I A |
| `github_token` | A GitHub token prefix, ghp, gho, ghu, ghs, or ghr followed by an underscore, or the longer fine grained personal access token prefix |
| `private_key_header` | A PEM private key header line |
| `openai_style_key` | The letters s and k followed by a hyphen, at a token boundary |
| `slack_token` | A Slack token, the letters xox followed by one of b, a, p, r, or s and a hyphen |
| `google_api_key` | A Google API key, recognised by its four character prefix, A I z a |
| `jwt` | A JSON Web Token header, the letters e y J at a token boundary, with a dot on the same line |
| `generic_assignment` | An assignment line naming a credential field, together with an equals sign or a colon |

Skip rules, applied before any matching.

- Files over 1,000,000 bytes are skipped.
- Files with a NUL byte in the first 8,192 bytes are treated as binary and
  skipped.
- Files that are not strict UTF-8 are skipped.
- Symlinks are never followed.

## Install Blood

Follow the upstream instructions for your platform. On macOS and Linux
the installer is

```sh
curl -fsSL https://blood-lang.org/install.sh | sh
export PATH="$HOME/.blood/bin:$PATH"
blood --version
```

This project was built and tested with Blood 0.0.25 on Linux x86-64.
Blood needs Clang 16 or newer. Platform notes live in the upstream
repository at https://github.com/anomalyco/blood

## Build and run

```sh
blood test
blood check
blood lint
blood build -o scanner
./scanner <dir-or-file>
```

Running with no argument prints a usage line and exits with status 1.

## Tests

```sh
blood test
```

Five tests, all passing.

- Each of the eight pattern names is flagged, using clearly fake synthetic
  values only.
- Clean lines, ordinary prose and ordinary code, are not flagged.
- A report safety test proves the output for a planted line is exactly the
  path, line, and pattern name, and contains none of the planted value.
- An end to end test scans a file through the in-memory file system.
- A property test plants a pattern prefix at a random offset and asserts
  it is always flagged.

## Benchmarks in brief

Against an independent Python implementation of exactly the same logic,
on a synthetic corpus of 2,003 files and about 19.5 MB with 40 planted
fake secrets, both scanners found the same 40 and produced byte-identical
output. Warm medians put the Blood binary at about 0.24 to 0.38 seconds
and the Python baseline at about 0.83 to 1.32 seconds, roughly 3x faster
end to end. One very first cold run of the Blood binary took 5.46 seconds
and is disclosed in [BENCHMARKS.md](BENCHMARKS.md), along with the full
method.

Regenerate the corpus and rerun the comparison with

```sh
python3 benchmark/gen_corpus.py benchmark/corpus
python3 benchmark/scan.py benchmark/corpus
python3 benchmark/run_benchmark.py
```

## Honest limitations

- Substring matching only. No regex, no entropy scoring, no context. A
  benign line containing one of the prefixes inside a longer word can be
  flagged, and a credential in an unexpected format will be missed.
- The generic assignment pattern is deliberately broad, so placeholder
  values are flagged too.
- Files are read fully into memory after the size check. The size cap
  bounds this, and there is no streaming mode.
- Per file errors, such as unreadable or non UTF-8 files, are skipped
  silently, and a scan reports no count of skipped files.
- Blood is pre-alpha. There is no backward compatibility guarantee before
  1.0, and the language and standard library APIs used here may change.
  Treat this as a pilot, not a production tool.

## License

MIT, see [LICENSE](LICENSE).
