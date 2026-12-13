#!/usr/bin/env python3
"""Make JLC assembly files (BOM + CPL) from EasyEDA exports, leaving out GPU0/GPU1 (hand-fitted
receptacles) and anything without an LCSC part (test points).  Usage: jlc_files.py FAB_DIR TAG"""
import csv, io, sys, openpyxl
d, tag = sys.argv[1].rstrip('/') + '/', sys.argv[2]
ws = openpyxl.load_workbook(d + 'BOM_%s.xlsx' % tag).active
rows = [r for r in ws.iter_rows(values_only=True) if r and r[0] not in (None, '')]; h = rows[0]
keep = set()
with open(d + 'JLC_BOM_%s_noGPU.csv' % tag, 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
    for r in rows[1:]:
        des = [x for x in r[h.index('Designator')].split(',') if not x.startswith('GPU')]
        if des and r[h.index('Supplier Part')]:
            keep |= set(des); w.writerow([r[h.index('Comment')], ','.join(des), r[h.index('Footprint')], r[h.index('Supplier Part')]])
raw = open(d + 'PickAndPlace_%s.csv' % tag, 'rb').read()
t = raw.decode('utf-16') if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else raw.decode()
rows = list(csv.reader(io.StringIO(t), delimiter='\t')); h = rows[0]; n = 0
with open(d + 'JLC_CPL_%s_noGPU.csv' % tag, 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    for r in rows[1:]:
        if r and r[0] in keep:
            n += 1; w.writerow([r[0], r[h.index('Mid X')], r[h.index('Mid Y')], 'Bottom' if r[h.index('Layer')] == 'B' else 'Top', r[h.index('Rotation')]])
print(tag, ': BOM refs', len(keep), '| CPL rows', n, '| match', n == len(keep))
