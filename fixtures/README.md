# Unicode 18.0.0 conformance fixtures

| Case source | Run | Skipped |
| --- | ---: | ---: |
| NormalizationTest.txt data rows | 20,171 | 0 |
| NormalizationTest.txt implied singleton cases | 293,187 | 2,048 |
| GraphemeBreakTest.txt data rows | 853 | 0 |
| CaseFolding.txt C and S mappings | 1,533 | 0 |
| CaseFolding.txt C and F mappings | 1,606 | 0 |
| CaseFolding.txt T mappings | 0 | 2 |
| EastAsianWidth.txt data rows | 2,711 | 0 |

Each explicit normalization row is tested with all five input columns in all
four forms, for 403,420 comparisons. The cases implied by conformance item 2
cover every assigned Unicode scalar absent from Part 1. The skipped entries
are the U+D800 through U+DFFF surrogate code points, which cannot occur in a
UTF-8 string. Comments, blank lines and section markers are metadata.

The grapheme fixture retains every break marker as a UTF-8 byte offset. The
law checks cluster ranges and calls `next_boundary` at every byte offset in
each row. The normalization law also checks the quick-check verdicts against
the output relationships specified by the test file.

The case-folding law folds every member of every class built from the C and S
mappings, then all remaining scalars at once. F mappings expand to several
scalars and T mappings are for Turkic languages; simple folding uses neither.
The width law measures every scalar alone under both ambiguous widths. Its
zero-width scalars come from the property tables and the V and T rows of
HangulSyllableType.txt.

`tools/ucd` generates static byte literals from the verified UCD
files. The explicit rows retain the original one-based source line. Each
normalization row stores five u16-length-prefixed UTF-8 strings after its
u32 line number. A grapheme row stores one such string, a u8 boundary count,
and that many u16 byte offsets. The singleton file stores inclusive pairs of
u32 scalar endpoints. The fold file stores u32 source and target pairs, and the
width file inclusive u32 endpoints with the first letter of the value. All
integers are little-endian.
