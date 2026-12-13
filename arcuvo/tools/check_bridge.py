#!/usr/bin/env python3
"""Geometry checks on an Open NVHS Bridge .epro2: continuity, lengths, skew, clearances."""
import json, math, sys, zipfile, collections
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree

def load(fn):
    z = zipfile.ZipFile(fn)
    txt = z.read([n for n in z.namelist() if n.endswith('.epru')][0]).decode()
    L = txt.split('\n'); s = next(i for i, l in enumerate(L) if '"docType":"PCB"' in l)
    recs = []
    for l in L[s + 1:]:
        if l.startswith('{"type":"DOCHEAD"'): break
        p = l.split('||', 1)
        if len(p) < 2 or len(p[1]) < 2: continue
        recs.append((json.loads(p[0]), json.loads(p[1][:-1])))
    return recs

def arcpts(b, n=12):
    x1, y1, x2, y2, a = b['startX'], b['startY'], b['endX'], b['endY'], math.radians(b['angle'])
    c = math.dist((x1, y1), (x2, y2)); r = c / 2 / math.sin(abs(a) / 2)
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2; h = math.sqrt(max(r * r - c * c / 4, 0))
    ux, uy = (x2 - x1) / c, (y2 - y1) / c
    sg = 1 if a > 0 else -1
    cx, cy = mx - sg * uy * h, my + sg * ux * h
    a0 = math.atan2(y1 - cy, x1 - cx)
    pts = [(cx + r * math.cos(a0 + a * i / n), cy + r * math.sin(a0 + a * i / n)) for i in range(n + 1)]
    if math.dist(pts[-1], (x2, y2)) > 0.01:   # wrong side convention -> flip
        cx, cy = mx + sg * uy * h, my - sg * ux * h
        a0 = math.atan2(y1 - cy, x1 - cx)
        pts = [(cx + r * math.cos(a0 + a * i / n), cy + r * math.sin(a0 + a * i / n)) for i in range(n + 1)]
    assert math.dist(pts[-1], (x2, y2)) < 0.01
    return pts, r * abs(a)

def analyse(fn):
    R = load(fn)
    segs = collections.defaultdict(list)
    geoms = []
    for h, b in R:
        if h['type'] in ('LINE', 'ARC') and b['layerId'] in (1, 2):
            if h['type'] == 'LINE':
                pts = [(b['startX'], b['startY']), (b['endX'], b['endY'])]; ln = math.dist(*pts)
            else:
                pts, ln = arcpts(b)
            segs[(b['netName'], b['layerId'])].append((pts[0], pts[-1], ln))
            g = LineString(pts) if ln > 1e-6 else Point(pts[0])
            geoms.append((b['layerId'], b['netName'], g.buffer(b['width'] / 2, 8)))
    # continuity: endpoints of each net/layer must form chains (degree<=2) with exactly 2 open ends
    lengths = {}; bad = []
    for k, ss in segs.items():
        pts = [p for a, c, _ in ss for p in (a, c)]
        ends = [p for p in pts if sum(math.dist(p, q) < 0.02 for q in pts) == 1]   # tolerance 0.02 mil
        if 'LANE' in k[0] and len(ends) != 2: bad.append((k, len(ends)))
        lengths[k] = sum(s[2] for s in ss)
    vias = [(b['centerX'], b['centerY'], b['viaDiameter'] / 2, b['netName']) for h, b in R if h['type'] == 'VIA']
    # clearances trace-trace (different net, same layer) and via-trace (different net)
    tree = STRtree([g for _, _, g in geoms])
    tt = 1e9
    for i, (ly, n, g) in enumerate(geoms):
        for j in tree.query(g.buffer(10)):
            ly2, n2, g2 = geoms[j]
            if ly2 == ly and n2 != n: tt = min(tt, g.distance(g2))
    vt = 1e9
    for x, y, r, n in vias:
        c = Point(x, y).buffer(r, 8)
        for j in tree.query(c.buffer(10)):
            ly2, n2, g2 = geoms[j]
            if n2 != n: vt = min(vt, c.distance(g2))
    vv = 1e9
    P = sorted((v[0], v[1]) for v in vias)
    for i in range(len(P)):
        for j in range(i + 1, len(P)):
            if P[j][0] - P[i][0] > vv: break
            vv = min(vv, math.dist(P[i], P[j]))
    comp = {b['attrs'].get('Unique ID', h['id']): (b['x'], b['y']) for h, b in R if h['type'] == 'COMPONENT' and 'Receptacle' in b['attrs'].get('DeviceName', '')}
    return dict(bad=bad, lengths=lengths, tt=tt, vt=vt, vv=vv, nvia=len(vias), comp=comp)

def main():
  base = analyse(sys.argv[1])
  for fn in [sys.argv[1]] + sys.argv[2:]:
      a = analyse(fn)
      print('==', fn.split('/')[-1])
      print('  receptacles:', a['comp'], ' vias:', a['nvia'])
      print('  broken lane chains:', a['bad'] or 'none')
      print('  min clearance mil: trace-trace %.2f  via-trace %.2f  via-via(center) %.2f' % (a['tt'], a['vt'], a['vv']))
      sk = []; dl = []
      for (n, ly), L in a['lengths'].items():
          if 'LANE' in n and n.endswith('+'):
              sk.append(abs(L - a['lengths'][(n[:-1] + '-', ly)]))
              dl.append(L - base['lengths'][(n, ly)])
      print('  max intra-pair skew %.3f mil (%.4f mm); added length per trace %.1f..%.1f mil (%.2f..%.2f mm)' % (
          max(sk), max(sk) * 0.0254, min(dl), max(dl), min(dl) * 0.0254, max(dl) * 0.0254))

if __name__ == '__main__':
    main()
