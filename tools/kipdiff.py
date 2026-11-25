#!/usr/bin/env python3
"""Compare two KIP1 files segment by segment after BLZ decompression.

    kipdiff.py a.kip b.kip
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


def segments(path):
    data = open(path, 'rb').read()
    if data[:4] != b'KIP1':
        sys.exit('%s is not a KIP1' % path)
    flags = data[0x1F]
    cursor = 0x100
    result = {'name': data[4:0x10].rstrip(b'\0').decode(), 'caps': data[0x80:0x100]}
    for i, name in enumerate(('text', 'ro', 'data')):
        out_offset, size, compressed_size, _ = struct.unpack_from('<IIII', data, 0x20 + 0x10 * i)
        blob = data[cursor:cursor + compressed_size]
        cursor += compressed_size
        result[name] = blz_decompress(blob) if flags & (1 << i) else blob
        assert len(result[name]) == size, (path, name, len(result[name]), size)
    result['bss'] = struct.unpack_from('<II', data, 0x50)
    return result


a, b = segments(sys.argv[1]), segments(sys.argv[2])
print('name', a['name'], b['name'])
for name in ('text', 'ro', 'data'):
    x, y = a[name], b[name]
    diff = sum(1 for i in range(min(len(x), len(y))) if x[i] != y[i])
    print('%-4s size %7d vs %7d, %d differing bytes in the common part' % (name, len(x), len(y), diff))
print('bss ', a['bss'], b['bss'], 'caps equal' if a['caps'] == b['caps'] else 'caps differ')
