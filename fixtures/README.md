# Unicode 17.0.0 conformance fixtures

| Case source | Run | Skipped |
| --- | ---: | ---: |
| NormalizationTest.txt data rows | 20,034 | 0 |
| NormalizationTest.txt implied singleton cases | 280,248 | 2,048 |
| GraphemeBreakTest.txt data rows | 766 | 0 |

Each explicit normalization row is tested with all five input columns in all
four forms, for 400,680 comparisons. The cases implied by conformance item 2
cover every assigned Unicode scalar absent from Part 1. The skipped entries
are the U+D800 through U+DFFF surrogate code points, which cannot occur in a
UTF-8 string. Comments, blank lines and section markers are metadata.

The grapheme fixture retains every break marker as a UTF-8 byte offset. The
law checks cluster ranges and calls `next_boundary` at every byte offset in
each row. The normalization law also checks the quick-check verdicts against
the output relationships specified by the test file.

`tools/harvest.py` generates static byte literals from the verified UCD
files. The explicit rows retain the original one-based source line. Each
normalization row stores five u16-length-prefixed UTF-8 strings after its
u32 line number. A grapheme row stores one such string, a u8 boundary count,
and that many u16 byte offsets. The singleton file stores inclusive pairs of
u32 scalar endpoints. All integers are little-endian.
