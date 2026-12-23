# Hirsel Unicode

`hirsel.ai/unicode@1` implements Unicode 18.0.0 extended grapheme clustering
(UAX #29), a terminal cell-width estimate, normalization (UAX #15), property
lookup and simple case folding.
It uses Hirsel v0.5.0-pre and `std@1` with an empty authority grant.

## API

- `unicode_version()` returns `(18, 0, 0)`.
- `graphemes(text)` borrows a `String`. Repeated calls to `next(mut cursor)`
  yield half-open UTF-8 byte ranges `Some((start, end))`, then `None`. The
  cursor and iteration allocate nothing.
- `next_boundary(text, offset)` returns the first cluster boundary strictly
  after the given byte offset, including offsets inside a scalar. At or past
  the byte length it returns `None`. Use the cursor to scan the whole string.
- `cluster_cells(text, lo, hi, ambiguous)` estimates the terminal cells, 0 to
  2, of one cluster range from `next`. `cells(text, ambiguous, tab)` estimates
  a whole line, and `span_cells(text, lo, hi, ambiguous, tab)` returns the cell
  columns `(start, end)` that a byte span covers, snapped outward to whole
  clusters. See [Terminal cell width](#terminal-cell-width).
- `is_nfc`, `is_nfd`, `is_nfkc`, and `is_nfkd` return `Yes`, `No`, or
  `Maybe` without allocating. `quick_check(form, text)` takes the form as a
  value. `Maybe` requires normalization and comparison to decide equality.
- `normalize(form, text, budget)` returns a new string. `normalize_into(form,
  text, mut out, budget)` appends to a caller-owned buffer. In either case
  the budget counts UTF-8 bytes emitted for `text`. Exceeding it returns
  `Error(Overflow())` and leaves the caller buffer untouched.
- `case_fold(text, budget)` and `case_fold_into(text, mut out, budget)` apply
  Unicode default full case folding (`CaseFolding.txt` statuses C and F, not
  T). `case_fold_key(text, budget)` computes `NFC(case_fold(NFD(text)))`,
  matching Unicode canonical caseless matching (Chapter 3.13, D145). Results
  are for comparing/indexing only (not display), can be longer in UTF-8 bytes
  than the input, and are not language-specific (Turkish `i`). `budget` counts
  the result's UTF-8 bytes and bounds intermediate scratch memory before
  reservation; exceeding it returns `Error(OutputLimit(budget))`.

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

## Terminal cell width

Width is an estimate, not a Unicode property. The package pins one policy over
the Unicode 18.0.0 tables. A terminal that shapes text (Indic conjuncts,
Arabic ligatures), follows an older Unicode version or applies its own emoji
settings may use a different number of cells. Use the estimate to align
carets and table columns, never for positions: byte offsets, scalar columns
and LSP UTF-16 units are separate.

- Per scalar: General_Category Mn, Me and Cf, Default_Ignorable_Code_Point and
  Hangul V and T jamo take 0. East_Asian_Width W and F take 2, including the
  unassigned CJK ranges that default to W. Ambiguous (A) takes 1 with
  `Narrow` and 2 with `Wide`. Everything else takes 1, unassigned scalars
  included.
- Per cluster: a regional-indicator pair takes 2 and a lone indicator 1. An
  emoji base (Extended_Pictographic, or the keycap bases `#`, `*`, `0`-`9`)
  followed by VS16 takes 2, and followed by VS15 takes 1. An
  Extended_Pictographic cluster with a ZWJ takes 2. Any other cluster takes
  the sum of its scalars, capped at 2.
- `Ambiguous` is an explicit argument: `Narrow` for most Western terminals,
  `Wide` for East Asian legacy configurations. Nothing reads the environment
  or locale.
- Controls are the caller's job. Tab, CR, LF and other controls take 0 in
  `cluster_cells`. Sanitize controls into visible text before display.
  `cells` and `span_cells` take a `tab` stop interval and advance a tab to
  the next multiple of it, counted from the start of the text, so pass the
  stops your renderer expands to. `0` counts a tab as 0 cells.
- `span_cells` covers every cluster a nonempty span touches, so an end inside
  a cluster covers the whole cluster. An empty span returns its insertion
  column, which at end of text is the line width. Keep an empty caret
  visible in the renderer.

`text/` is the dependency-free package `hirsel.ai/unicode_text`. It contains
the segmentation and width sources and their table, and this package compiles
those same files. Tools that cannot take registry packages, such as the Hirsel
toolchain, use it as a workspace `Path` member.

## Run the checks

Run:

```sh
hirsel test . --all --frozen --rerun --test-timeout 300 -j 2
```

CI also packs the library and builds the [example consumer](examples/consumer/main.hirsel)
against the archive with direct `hirsel.ai/unicode` and `std@1` bindings, using
the shared consumer check from `hirsel-lang/testing` (see
`.github/workflows/laws.yml`). It checks the consumer's `hirsel audit --json`
authority card: every unicode export must reach no authority.

To regenerate the lookup tables, property block and conformance cases, extract
the [Unicode 18.0.0 UCD archive](https://www.unicode.org/Public/18.0.0/ucd/UCD.zip)
to `/tmp/ref-ucd-18` and run the native `tools/ucd` package from the
repository root:

```sh
(cd tools/ucd && hirsel build . --frozen --grant Stdout --grant Stderr --grant LaunchReadOnlyDir=ucd --grant LaunchDir=package -o ucd-tool)
./tools/ucd/ucd-tool --hirsel-dir=ucd /tmp/ref-ucd-18 --hirsel-dir=package "$PWD" -- write
```

It first checks every input against the SHA-256 digest pinned in
`tools/ucd/inputs.hirsel`. Its output is already formatted. `check` in place
of `write` changes nothing and exits 1 if any generated file is stale. Both
modes also check the decoded property ranges and folds against the pinned
UCD across all Unicode scalars.

`laws/width.hirsel` holds the hand-derived width corpus, span edge cases and
the additive law over clusters. See the [corpus tally](fixtures/README.md), [upstream notices](NOTICES.md),
and [toolchain release](https://github.com/hirsel-lang/hirsel/releases/tag/v0.5.0-pre).
