"""Offline integration checks against a separately supplied reference Data tree."""
from pathlib import Path
import sys
import tempfile

import forge


def rejected(error, operation, *args):
    try:
        operation(*args)
    except error:
        return
    raise AssertionError(f"Expected {error.__name__}")


def test_marker(expected):
    large = [data for path, data in expected.items()
             if path.suffix == ".OZJ" and data.startswith(forge.MUX_2K)]
    for data in large:
        for prefix in (bytes(4), b"MUX2", b"MUX\x01"):
            try:
                forge.texture_size("modified.OZJ", prefix + data[4:])
            except ValueError as error:
                if "Expected MUX" not in str(error):
                    raise
            else:
                raise AssertionError("Accepted invalid 2K marker")
    print(f"Rejected missing, ASCII and incorrect markers on {len(large)} textures")


def test(stock, reference, manifest, work):
    baseline = forge.maps(stock)
    expected = baseline | forge.artwork(reference, manifest)
    test_marker(expected)
    forge.verify(reference, expected)
    first = work / "first"
    args = stock, reference, manifest, first
    forge.run(*args)
    forge.run(*args, check=True)
    rejected(FileExistsError, forge.run, *args)
    second = work / "second"
    forge.run(stock, reference, manifest, second)
    forge.verify(second / "Data", expected)

    invalid = work / "invalid.json"
    invalid.write_text('{"formatVersion":1,"files":{}}', encoding="utf-8")
    unused = work / "unused"
    rejected(ValueError, forge.run, stock, reference, invalid, unused)
    for path in baseline:
        (first / "Data" / path).write_bytes(b"damaged")
        rejected(ValueError, forge.run, *args, True)
        (first / "Data" / path).write_bytes(expected[path])

    bad = work / "bad"
    (bad / "World1").mkdir(parents=True)
    for path in baseline:
        (bad / path).write_bytes((stock / path).read_bytes())
    for path in baseline:
        (bad / path).write_bytes(b"wrong version")
        rejected(ValueError, forge.run, bad, reference, manifest, unused)
        (bad / path).write_bytes((stock / path).read_bytes())
    forge.require(not unused.exists(), "Invalid input produced output")
    forge.require(forge.maps(stock) == baseline, "Stock input changed")


if __name__ == "__main__":
    stock, reference, manifest, parent = map(Path, sys.argv[1:])
    with tempfile.TemporaryDirectory(dir=parent) as temp:
        test(stock, reference, manifest, Path(temp))
    print("PASS reference, repeat generation, check, overwrite refusal, manifest, corruption, stock")
