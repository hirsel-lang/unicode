"""Readers for the pinned Unicode Character Database."""
from hashlib import sha256


SHA256 = {
    "UnicodeData.txt": "2e1efc1dcb59c575eedf5ccae60f95229f706ee6d031835247d843c11d96470c",
    "DerivedNormalizationProps.txt": "71fd6a206a2c0cdd41feb6b7f656aa31091db45e9cedc926985d718397f9e488",
    "CompositionExclusions.txt": "2f239196ef3b5b61db5cc476e9bd80f534d15aa1b74e1be1dea5d042a344c85f",
    "auxiliary/GraphemeBreakProperty.txt": "d6b51d1d2ae5c33b451b7ed994b48f1f4dc62b2272a5831e7fd418514a6bae89",
    "emoji/emoji-data.txt": "2cb2bb9455cda83e8481541ecf5b6dfda66a3bb89efa3fa7c5297eccf607b72b",
    "DerivedCoreProperties.txt": "24c7fed1195c482faaefd5c1e7eb821c5ee1fb6de07ecdbaa64b56a99da22c08",
    "NormalizationTest.txt": "5019ffd530751a741900c849c0e010332f142a3612234639bd200b82138a87db",
    "auxiliary/GraphemeBreakTest.txt": "e2d134d2c52919bace503ebb6a551c1855fe1a1faec18478c78fff254a1793ec",
}


def verify_inputs(root):
    for name, expected in SHA256.items():
        if sha256((root / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"{name} does not match the pinned Unicode 17.0.0 file")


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
