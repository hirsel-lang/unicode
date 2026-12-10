# Hirsel Unicode

`hirsel.ai/unicode@1` implements Unicode 18.0.0 extended grapheme clustering
(UAX #29), normalization (UAX #15), property lookup and simple case folding.
It uses Hirsel v0.5.0-pre and `std@1` with an empty authority grant.

## API

- `unicode_version()` returns `(18, 0, 0)`.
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
budget using the maximum canonical decomposition length in Unicode 18.0.0.
Hirsel's runtime memory limit still applies. When appending, normalize any
prefix together with `text` if the join itself must be normalized.

Property lookup accepts lowercase ASCII aliases normalized under UAX #44.
`property` resolves bare aliases in Rust regex lookup order, and
`property_value` resolves a key and value. `append_property_ranges` and
`append_class_ranges` append sorted, inclusive scalar range pairs to a
caller-owned list. `fold_case_ranges` adds simple case-fold equivalents
to a sorted segment at the end of that list.

## Run the checks

Install Hirsel v0.5.0-pre and verify its archive against the release's
`SHA256SUMS`. Then run:

```sh
hirsel test . --locked --rerun --test-timeout 300 -j 2
tools/check-packed
```

The last command packs the library, runs the [example consumer](examples/consumer/main.hirsel)
with direct `hirsel.ai/unicode` and `std@1` bindings, and checks its
`hirsel audit --json` authority card.

To regenerate the lookup tables and conformance cases, extract the
[Unicode 18.0.0 UCD archive](https://www.unicode.org/Public/18.0.0/ucd/UCD.zip)
to `/tmp/ref-ucd-18` and run:

```sh
python3 tools/generate.py /tmp/ref-ucd-18
python3 tools/gen_properties.py /tmp/ref-ucd-18
python3 tools/harvest.py /tmp/ref-ucd-18
hirsel fmt .
```

Both table generators accept `--check` to verify the generated sources. The
property generator also checks decoded ranges and folds against the pinned
UCD across all Unicode scalars.

See the [corpus tally](fixtures/README.md), [upstream notices](NOTICES.md),
and [toolchain release](https://github.com/hirsel-lang/hirsel/releases/tag/v0.5.0-pre).
