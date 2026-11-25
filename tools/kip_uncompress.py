#!/usr/bin/env python3
"""Write a KIP1 with its segments stored uncompressed (as hactool --uncompressed).

    kip_uncompress.py IN.kip OUT.kip

Horizon-OC's hoc-clk edits the settings block inside hoc.kip on the SD card, so
the kip it is given must be uncompressed.
"""
import struct
import sys


def blz_decompress(data):
    compressed_and_header, header_size, additional = struct.unpack_from('<III', data, len(data) - 0xC)
    out = bytearray(data) + bytearray(additional)
    start = len(data) - compressed_and_header
    cmp_ofs = compressed_and_header - header_size
    out_ofs = compressed_and_header + additional
    while out_ofs:
        cmp_ofs -= 1
        control = out[start + cmp_ofs]
        for _ in range(8):
            if control & 0x80:
                cmp_ofs -= 2
                value = out[start + cmp_ofs] | (out[start + cmp_ofs + 1] << 8)
                size = ((value >> 12) & 0xF) + 3
                offset = (value & 0x0FFF) + 3
                size = min(size, out_ofs)
                out_ofs -= size
                for j in range(size):
                    out[start + out_ofs + j] = out[start + out_ofs + j + offset]
            else:
                cmp_ofs -= 1
                out_ofs -= 1
                out[start + out_ofs] = out[start + cmp_ofs]
            control = (control << 1) & 0xFF
            if out_ofs == 0:
                break
    return bytes(out)

HEADER = 0x100
SEGMENTS = 6  # text, ro, data, bss, reserved, reserved (the first three hold data)


def uncompress(data):
    if data[:4] != b'KIP1':
        raise SystemExit('not a KIP1')
    header = bytearray(data[:HEADER])
    flags = header[0x1F]
    offset = HEADER
    out = bytearray()
    for i in range(SEGMENTS):
        base = 0x20 + i * 0x10
        dst, size, stored, attr = struct.unpack_from('<IIII', header, base)
        if i >= 3:
            continue  # bss and the reserved ones carry no data
        blob = data[offset:offset + stored]
        offset += stored
        if flags & (1 << i):
            blob = blz_decompress(blob)
        if len(blob) != size:
            raise SystemExit(f'segment {i}: {len(blob)} bytes, header says {size}')
        struct.pack_into('<IIII', header, base, dst, size, size, attr)
        out += blob
    header[0x1F] = flags & ~0x07
    return bytes(header) + bytes(out)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    with open(sys.argv[1], 'rb') as f:
        result = uncompress(f.read())
    with open(sys.argv[2], 'wb') as f:
        f.write(result)
