"""Readers for the pinned Unicode Character Database."""
from hashlib import sha256


VERSION = "18.0.0"
SHA256 = {
    "UnicodeData.txt": "0736451de439ae7baf1425136617da495e09ee5afbe6e394374db7009ea08950",
    "DerivedNormalizationProps.txt": "98ac7f67d985fe781e317f6182e885e94cabb0c314769e6dd73e48b226931ccd",
    "CompositionExclusions.txt": "c759b100e9ae8960ae6b50fc5765950a7581fd9f30d4ef95f68f25a6d97e818e",
    "auxiliary/GraphemeBreakProperty.txt": "0839dcb79e4ac639ecd538b1abf7c9d22e3f9dd265b7e182d33627aa4d75b45a",
    "emoji/emoji-data.txt": "80d00f8e616a0ef27fd6b8de3b758c06383b5d917e2977709578e68baf733bf1",
    "DerivedCoreProperties.txt": "09c928886a178fcafd93c29e4bd59073a058e5a100b716d425cb563ab50f68c9",
    "NormalizationTest.txt": "25a50d816764b04abfb4a646d3eb2b2a803284c3873d9a06757b94fe4513dde3",
    "auxiliary/GraphemeBreakTest.txt": "b0cf047ee94485bbdc846de2b902f5f8a815f6b674f9d04223cddadd91c9df31",
    "extracted/DerivedEastAsianWidth.txt": "f4c7bc4537a71e12452f6347ecbbc71c31cba21b5190c92be1ae296b0ef32b09",
    "extracted/DerivedGeneralCategory.txt": "d6b151d2d40ee9b1876d26f417980f45ffae47b6055ccf7203cb31f07a030f94",
    "PropList.txt": "f438f532e8737bb8a2702126cdf9c4af5e357c58c7acf9d9eb2fc7c1a1d955d6",
    "Scripts.txt": "0071fd81b6aeae25f6e8bce8efec3066a6476a91b49bdb2f52dc76e817862a6a",
    "CaseFolding.txt": "a004797658a457bec4dc11683e39f69249ea3b595b752dbea6721c4c9f587b0d",
    "PropertyAliases.txt": "83b8df695f9da543dba02b0be2b8bd72f0b52836ad264be113c6d285021ef025",
    "PropertyValueAliases.txt": "06c4c8eaf7b0bf34abe73b113da1215bd784ac254d4c223600b90267caa4bbbd",
}


def verify_inputs(root):
    for name, expected in SHA256.items():
        if sha256((root / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"{name} does not match the pinned Unicode {VERSION} file")


def records(path):
    with path.open(encoding="utf-8") as source:
        for line, raw in enumerate(source, 1):
            row = raw.partition("#")[0].strip()
            if row:
                yield line, [field.strip() for field in row.split(";")]


def code_range(field):
    first, sep, last = field.partition("..")
    return int(first, 16), int(last if sep else first, 16)


def unicode_data(root):
    first = None
    for _, fields in records(root / "UnicodeData.txt"):
        cp = int(fields[0], 16)
        name = fields[1]
        if name.endswith(", First>"):
            assert first is None
            first = cp
        elif name.endswith(", Last>"):
            assert first is not None
            yield first, cp, fields
            first = None
        else:
            assert first is None
            yield cp, cp, fields
    assert first is None
