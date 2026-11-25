#!/usr/bin/env python3
"""Build a package3 from an existing one with the kernel and/or KIPs replaced.

    make_package3.py BASE OUT [--kernel mesosphere.bin] [--kip Name=file.kip ...]

Everything not replaced stays byte for byte. KIPs are repacked in their original
order after emummc (16-byte aligned, 0xCC padding, as fusee/build_package3.py
lays them out), and their content headers and metas (offset, size, SHA-256) are
rewritten. The format is the one fusee/build_package3.py writes.
"""
import argparse
import hashlib
import struct
import sys

CONTENT_HEADER = struct.Struct('<IIBBBBI16s')
KIP_META = struct.Struct('<8sII32s')
KIP_TYPE = 6
EMUMMC_TYPE = 8
KIP_AREA_START = 0x100000
KIP_AREA_END = 0x400000
KIP_META_OFFSET = 0x400


def parse(data):
    if data[:4] != b'PK31':
        sys.exit('not a package3 (no PK31 magic)')
    header_offset, count = struct.unpack_from('<II', data, 0x2C)
    entries = []
    for i in range(count):
        offset, size, kind, a, b, c, reserved, name = CONTENT_HEADER.unpack_from(data, header_offset + CONTENT_HEADER.size * i)
        entries.append(dict(index=i, offset=offset, size=size, kind=kind, extra=(a, b, c, reserved),
                            name=name.rstrip(b'\0').decode()))
    return header_offset, entries


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('base')
    parser.add_argument('out')
    parser.add_argument('--kernel')
    parser.add_argument('--kip', action='append', default=[], help='Name=file.kip')
    args = parser.parse_args()

    data = bytearray(open(args.base, 'rb').read())
    header_offset, entries = parse(data)
    by_name = {e['name']: e for e in entries}

    if args.kernel:
        kernel = open(args.kernel, 'rb').read()
        meso = by_name['mesosphere']
        following = min(e['offset'] for e in entries if e['offset'] > meso['offset'])
        if meso['offset'] + len(kernel) > following:
            sys.exit('kernel does not fit before the next content (0x%X > 0x%X)' % (meso['offset'] + len(kernel), following))
        data[meso['offset']:meso['offset'] + meso['size']] = b'\xCC' * meso['size']
        data[meso['offset']:meso['offset'] + len(kernel)] = kernel
        meso['size'] = len(kernel)
        struct.pack_into('<I', data, 0x0C, len(kernel))

    replacements = {}
    for item in args.kip:
        name, path = item.split('=', 1)
        if name not in by_name or by_name[name]['kind'] != KIP_TYPE:
            sys.exit('no KIP named %s' % name)
        replacements[name] = open(path, 'rb').read()

    if replacements:
        emummc = next(e for e in entries if e['kind'] == EMUMMC_TYPE)
        kips = sorted((e for e in entries if e['kind'] == KIP_TYPE), key=lambda e: e['offset'])
        blobs = [bytes(data[k['offset']:k['offset'] + k['size']]) for k in kips]
        for i, k in enumerate(kips):
            if k['name'] in replacements:
                blobs[i] = replacements[k['name']]

        area = bytearray(b'\xCC' * (KIP_AREA_END - KIP_AREA_START))
        emummc_blob = bytes(data[emummc['offset']:emummc['offset'] + emummc['size']])
        area[0:len(emummc_blob)] = emummc_blob
        cursor = (KIP_AREA_START + len(emummc_blob) + 0xF) & ~0xF
        for k, blob in zip(kips, blobs):
            if cursor + len(blob) > KIP_AREA_END:
                sys.exit('KIPs do not fit below 0x%X' % KIP_AREA_END)
            area[cursor - KIP_AREA_START:cursor - KIP_AREA_START + len(blob)] = blob
            k['offset'], k['size'] = cursor, len(blob)
            cursor = (cursor + len(blob) + 0xF) & ~0xF
        data[KIP_AREA_START:KIP_AREA_END] = area

        # Metas: emummc first, then the KIPs in package order.
        metas = [(emummc, emummc_blob)] + list(zip(kips, blobs))
        for i, (entry, blob) in enumerate(metas):
            offset = KIP_META_OFFSET + KIP_META.size * i
            program_id = bytes(data[offset:offset + 8])
            if program_id != blob[0x10:0x18]:
                sys.exit('KIP meta %d does not match %s' % (i, entry['name']))
            KIP_META.pack_into(data, offset, program_id, entry['offset'] - KIP_AREA_START, len(blob),
                               hashlib.sha256(blob).digest())

    for e in entries:
        a, b, c, reserved = e['extra']
        name = e['name'].encode()
        CONTENT_HEADER.pack_into(data, header_offset + CONTENT_HEADER.size * e['index'],
                                 e['offset'], e['size'], e['kind'], a, b, c, reserved, name)

    open(args.out, 'wb').write(data)
    for e in sorted(entries, key=lambda e: e['offset']):
        blob = bytes(data[e['offset']:e['offset'] + e['size']])
        print('%-16s 0x%06X size 0x%06X sha %s' % (e['name'], e['offset'], e['size'], hashlib.sha256(blob).hexdigest()[:16]))


if __name__ == '__main__':
    main()
