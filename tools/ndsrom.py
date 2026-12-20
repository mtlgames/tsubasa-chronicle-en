"""ndsrom.py ROM.nds   -- ndspy unpack/repack for this retail ROM; exit 0 if byte-identical.

In a build: `out = ndsrom.save(rom, orig)` instead of `rom.save()` (copy this file into tools/). ndspy's save is
not byte-exact against this retail dump; save() undoes it:
  - ndspy writes its RSA-signature offset into the zero gap at 0x1000;
  - it trims the image to the used size, a cart is 0xFF-padded to its full size;
  - it zero-pads the last file to 0x20 and rounds header 0x80 (used size) up, where a retail ROM with no
    signature (0xFF there) ends at the last file's unaligned end. Header 0x80 and its CRC must still follow an
    edit (trimmers cut at 0x80), so they are recomputed, not copied;
  - it fills the inter-section alignment pads with 0xFF, whereas this ROM's five pads (after ARM9+post-data,
    ARM7, FNT, FAT and icon/banner) are zero-filled.
"""
import struct
import sys

import ndspy.rom
from ndspy import _common

ALIGN = 0x200


def _padded_end(offset):
	return (offset + ALIGN - 1) & ~(ALIGN - 1)


def pad_ranges(rom, out):
	"""Return the (start, end) byte ranges of ndspy's inter-section alignment pads in rebuilt image `out`."""
	hdr = lambda off: struct.unpack_from("<I", out, off)[0]
	arm9_off, arm9_len = hdr(0x20), hdr(0x2C)
	arm7_off, arm7_len = hdr(0x30), hdr(0x3C)
	fnt_off, fnt_len = hdr(0x40), hdr(0x44)
	fat_off, fat_len = hdr(0x48), hdr(0x4C)
	a9ovt_off, a9ovt_len = hdr(0x50), hdr(0x54)
	a7ovt_off, a7ovt_len = hdr(0x58), hdr(0x5C)
	icon_off = hdr(0x68)
	debug_off, debug_len = hdr(0x160), hdr(0x164)

	ranges = []

	def add(end):
		pad_end = _padded_end(end)
		if pad_end > end:
			ranges.append((end, pad_end))

	def add_overlays(offset, length, table):
		if not length:
			return
		add(offset + length)
		next_off = _padded_end(offset + length)
		for i in range(0, length, 32):
			file_id, = struct.unpack_from("<I", table, i + 0x18)
			end = next_off + len(rom.files[file_id])
			add(end)
			next_off = _padded_end(end)

	add(arm9_off + arm9_len + len(rom.arm9PostData))
	add_overlays(a9ovt_off, a9ovt_len, rom.arm9OverlayTable)
	add(arm7_off + arm7_len)
	add_overlays(a7ovt_off, a7ovt_len, rom.arm7OverlayTable)
	add(fnt_off + fnt_len)
	add(fat_off + fat_len)
	if icon_off:
		add(icon_off + len(rom.iconBanner))
	if debug_off:
		add(debug_off + debug_len)
	return ranges


def save(rom, orig):
	out = bytearray(rom.save())
	out[0x1000:0x1004] = orig[0x1000:0x1004]
	for start, end in pad_ranges(rom, out):
		out[start:end] = b"\x00" * (end - start)
	used = struct.unpack_from("<I", orig, 0x80)[0]
	if set(orig[used:used + 0x88]) <= {0xFF}:  # no signature: shortcut, a signed (download play) ROM keeps ndspy's layout
		fat, size = struct.unpack_from("<II", out, 0x48)
		end = max(struct.unpack_from("<%dI" % (size // 4), out, fat)[1::2], default=used)
		del out[end:]
		struct.pack_into("<I", out, 0x80, end)
		struct.pack_into("<H", out, 0x15E, _common.crc16(out[:0x15E]))
	return bytes(out + b"\xff" * (len(orig) - len(out)))


if __name__ == "__main__":
	if sys.argv[1:] in (["-h"], ["--help"]):
		sys.exit(print(__doc__))
	if len(sys.argv) != 2:
		sys.exit(__doc__)
	orig = open(sys.argv[1], "rb").read()
	new = save(ndspy.rom.NintendoDSRom(orig), orig)
	if new == orig:
		sys.exit(print("identical"))
	diffs = [c for c in range(0, max(len(new), len(orig)), 0x1000) if new[c:c + 0x1000] != orig[c:c + 0x1000]]
	print("sizes %#x %#x; %d differing 4 KiB blocks, first at %s" % (len(orig), len(new), len(diffs), ", ".join(hex(c) for c in diffs[:8])))
	sys.exit(1)
