"""Phase 3 identity test: ndspy unpack + tools/ndsrom.py repack is byte-identical to the retail ROM."""
import hashlib
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import ndsrom  # noqa: E402
import ndspy.rom  # noqa: E402

ROM = ROOT / "rom" / "Tsubasa Chronicle (Japan).nds"
ROM_SHA1 = "3b31ac1d2af4b0438fe1de7803e1bbc8d7cb3254"
ROM_SIZE = 0x4000000
PADS = [
    (0x1BA8C4, 0x1BAA00),
    (0x1E1924, 0x1E1A00),
    (0x1E32E1, 0x1E3400),
    (0x1E43D0, 0x1E4400),
    (0x1E4C40, 0x1E4E00),
]

pytestmark = pytest.mark.skipif(not ROM.is_file(), reason="retail dump missing; copy it to rom/ (see README)")


@pytest.fixture(scope="module")
def orig():
    data = ROM.read_bytes()
    assert len(data) == ROM_SIZE
    assert hashlib.sha1(data).hexdigest() == ROM_SHA1
    return data


@pytest.fixture(scope="module")
def unpacked(orig):
    return ndspy.rom.NintendoDSRom(orig)


@pytest.fixture(scope="module")
def rebuilt(unpacked, orig):
    return ndsrom.save(unpacked, orig)


def paths_of(rom):
    return [rom.filenames.filenameOf(i) for i in range(len(rom.files))]


def test_unpack_components(unpacked):
    assert len(unpacked.files) == 506
    assert len(unpacked.arm9) == 0x1B68B8
    assert len(unpacked.arm7) == 0x026F24
    assert unpacked.arm9OverlayTable == b""
    assert unpacked.arm7OverlayTable == b""
    assert len(unpacked.iconBanner) == 2112
    paths = paths_of(unpacked)
    assert all(paths)
    assert len(paths) == 506
    assert sum(p.endswith(".bgd") for p in paths) == 502
    assert paths[0] == "time.txt"
    assert paths[466] == "graph/objrom.pcg"
    assert paths[504] == "sound/sound_data.sdat"
    assert paths[505] == "SWF_DATA/SWF_DATA.R00"


def test_repack_components_unchanged(unpacked, rebuilt):
    r2 = ndspy.rom.NintendoDSRom(rebuilt)
    assert len(r2.files) == 506
    assert r2.arm9 == unpacked.arm9
    assert r2.arm7 == unpacked.arm7
    assert r2.arm9PostData == unpacked.arm9PostData
    assert r2.iconBanner == unpacked.iconBanner
    assert paths_of(r2) == paths_of(unpacked)
    assert r2.files == unpacked.files


def test_five_pads_are_zero(orig, unpacked, rebuilt):
    assert ndsrom.pad_ranges(unpacked, rebuilt) == PADS
    for start, end in PADS:
        want = bytes(end - start)
        assert orig[start:end] == want
        assert rebuilt[start:end] == want


def test_repack_byte_identical(orig, rebuilt):
    assert len(rebuilt) == ROM_SIZE
    assert rebuilt == orig


def test_build_produces_identical_rom(orig):
    # --identity: once script/ holds English, a plain build inserts it
    out = ROOT / "build" / "identity.nds"
    result = subprocess.run(
        [sys.executable, "-X", "utf8", str(ROOT / "build.py"), "--identity", "--out", str(out)],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert out.is_file()
    built = out.read_bytes()
    assert len(built) == ROM_SIZE
    assert hashlib.sha1(built).hexdigest() == ROM_SHA1
    assert built == orig
