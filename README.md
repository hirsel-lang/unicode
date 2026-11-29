# Hirsel Unicode

`hirsel.ai/unicode@1.0.0` implements the Unicode 17.0.0 extended grapheme
cluster rules (UAX #29) and the four normalization forms (UAX #15). It uses
Hirsel v0.4.1-pre, public core and `std@1`, with an empty authority grant.

## API

- `unicode_version()` returns `(17, 0, 0)`.
- `graphemes(text)` borrows a `String`. Repeated calls to `next(mut cursor)`
  yield half-open UTF-8 byte ranges `Some((start, end))`, then `None`. The
  cursor and iteration allocate nothing.
- `next_boundary(text, offset)` returns the first cluster boundary strictly
  after the given byte offset, including offsets inside a scalar. At or past
  the byte length it returns `None`. Use the cursor to scan the whole string.
- `is_nfc`, `is_nfd`, `is_nfkc`, and `is_nfkd` return `Yes`, `No`, or
  `Maybe` without allocating. `quick_check(form, text)` takes the form as a
  value. `Maybe` requires normalization and comparison to decide equality.
- `normalize(form, text, budget)` returns a new string. `normalize_into(form,
  text, mut out, budget)` appends to a caller-owned buffer. In either case
  the budget counts UTF-8 bytes emitted for `text`. Exceeding it returns
  `Error(Overflow())` and leaves the caller buffer untouched.

Normalization forms are `NFC`, `NFD`, `NFKC`, and `NFKD`. The bound applies to
the final normalized output, so a form that shrinks its input can fit a
budget smaller than the input. Scratch storage is also bounded by the byte
budget using the maximum canonical decomposition length in Unicode 17.0.0.
Hirsel's runtime memory limit still applies. When appending, normalize any
prefix together with `text` if the join itself must be normalized.

## Run the checks

Install Hirsel v0.4.1-pre and verify its archive against the release's
`SHA256SUMS`. Then run:

```sh
hirsel test . --locked --rerun --test-timeout 300 -j 2
hirsel laws check .
tools/check-packed
```

The last command packs the library, runs the [example consumer](examples/consumer/main.hirsel)
with direct `hirsel.ai/unicode` and `std@1` bindings, and checks its
`hirsel audit --json` authority card.

To regenerate the lookup tables and conformance cases, extract the
[Unicode 17.0.0 UCD archive](https://www.unicode.org/Public/17.0.0/ucd/UCD.zip)
to `/tmp/ref-ucd-17` and run:

```sh
python3 tools/generate.py /tmp/ref-ucd-17
python3 tools/harvest.py /tmp/ref-ucd-17
hirsel fmt .
```

See the [corpus tally](fixtures/README.md), [upstream notices](NOTICES.md),
and [toolchain release](https://github.com/hirsel-lang/hirsel/releases/tag/v0.4.1-pre).
