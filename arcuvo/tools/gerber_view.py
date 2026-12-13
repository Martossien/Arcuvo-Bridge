#!/usr/bin/env python3
"""Minimal Gerber viewer (lines/flashes with circle/rect apertures, G36 regions) for visual checks.
Usage: gerber_view.py OUT.png [--mirror] FILE:color [FILE:color ...]"""
import re, sys, zipfile, io
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Polygon

segs = {}
def draw(ax, text, color, mir):
    fs = re.search(r'%FSLAX(\d)(\d)Y', text); div = 10 ** int(fs.group(2))
    ap, cur, x, y, region, pts = {}, None, 0.0, 0.0, False, []
    for m in re.finditer(r'%ADD(\d+)([CRO]),([\d.]+)(?:X([\d.]+))?', text):
        ap[int(m.group(1))] = (m.group(2), float(m.group(3)), float(m.group(4) or m.group(3)))
    for cmd in re.split(r'\*', re.sub(r'%[^%]*%', '', text)):
        cmd = cmd.strip()
        if not cmd: continue
        if cmd.startswith('G36'): region, pts = True, []; continue
        if cmd.startswith('G37'):
            if len(pts) > 2: ax.add_patch(Polygon(pts, closed=True, color=color, lw=0))
            region = False; continue
        m = re.match(r'^(?:G54|G0?1)?D(\d+)$', cmd)
        if m and int(m.group(1)) >= 10: cur = int(m.group(1)); continue
        m = re.match(r'^(?:G0?[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I-?\d+)?(?:J-?\d+)?D0?([123])$', cmd)
        if not m: continue
        nx = int(m.group(1)) / div if m.group(1) else x; ny = int(m.group(2)) / div if m.group(2) else y
        d = int(m.group(3)); X = (lambda v: -v) if mir else (lambda v: v)
        if region:
            if d == 2: pts = [(X(nx), ny)]
            else: pts.append((X(nx), ny))
        elif d == 1 and cur in ap:
            segs.setdefault((color, ap[cur][1]), []).append([(X(x), y), (X(nx), ny)])
        elif d == 3 and cur in ap:
            t, w, h = ap[cur]
            if t == 'C': ax.add_patch(Circle((X(nx), ny), w / 2, color=color, lw=0))
            else: ax.add_patch(Rectangle((X(nx) - w / 2, ny - h / 2), w, h, color=color, lw=0))
        x, y = nx, ny

out, args = sys.argv[1], sys.argv[2:]
mir = '--mirror' in args; args = [a for a in args if a != '--mirror']
fig, ax = plt.subplots(figsize=(8, 13))
for a in args:
    path, color = a.rsplit(':', 1)
    if '!' in path:
        zf, member = path.split('!'); text = zipfile.ZipFile(zf).read(member).decode()
    else: text = open(path).read()
    draw(ax, text, color, mir)
from matplotlib.collections import LineCollection
xs=[p[0] for v in segs.values() for sg in v for p in sg]; ys=[p[1] for v in segs.values() for sg in v for p in sg]
ax.set_aspect('equal'); ax.set_xlim(min(xs)-1,max(xs)+1); ax.set_ylim(min(ys)-1,max(ys)+1)
fig.canvas.draw(); ppm = (ax.transData.transform((1,0))[0]-ax.transData.transform((0,0))[0]) * 72 / fig.dpi
for (c, w), sg in segs.items(): ax.add_collection(LineCollection(sg, colors=c, linewidths=max(w*ppm,0.3), capstyle='round'))
ax.axis("off"); fig.savefig(out, dpi=110)
