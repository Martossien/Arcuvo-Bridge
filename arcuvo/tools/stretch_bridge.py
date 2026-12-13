#!/usr/bin/env python3
"""Stretch the Open NVHS Bridge (Rev2A, 2-slot) EasyEDA Pro project to 3 or 4 slots.

Usage: stretch_bridge.py IN.epro2 OUT.epro2 PERIODS
  PERIODS=1 -> +800 mil (20.32 mm) -> 3-slot (60.96 mm pitch)
  PERIODS=2 -> +1600 mil (40.64 mm) -> 4-slot (81.28 mm pitch)

Method (all units mil, EasyEDA Y axis: GPU0 at y=0, GPU1 at y=-1600):
  * Cut line at the y=-1210.4 zig-zag apex (below the clock circuit).
  * Everything below the cut moves down by 800*PERIODS.
  * Each of the 64 lane traces (32 pairs x TX/RX layers) gets PERIODS extra
    zig-zag periods of 800 mil (two 400 mil legs at the original 10 deg),
    built from translated copies of the trace's own apex arcs, so pair
    coupling, arc radii and intra-pair length balance are preserved.
  * The REFCLK_1 vertical lines are lengthened.
  * GND stitching vias: zig-zag columns are rebuilt by mirroring / translating
    the original via field; straight columns are refilled at the original pitch.
  * Outline, GND pour, inner plane shapes, keepouts, GPU1 and silkscreen move.
  * Computed pour results (POURED) are dropped: rebuild pours in EasyEDA Pro.
"""
import json, math, os, random, shutil, sys, tempfile, zipfile, copy

IN, OUT, K = sys.argv[1], sys.argv[2], int(sys.argv[3])
DY = 800.0 * K
CUT = -1210.414          # apex line of the third zig-zag vertex
XR = 480.0               # x >= XR : straight via columns / refclk region
LEG = 400.0              # new leg height
DELTA = 35.0             # via apex window half-height

rnd = random.Random(1234)


def newid():
    return '%016x' % rnd.getrandbits(64)


# ---------------------------------------------------------------- read
tmp = tempfile.mkdtemp()
with zipfile.ZipFile(IN) as z:
    z.extractall(tmp)
epru = [f for f in os.listdir(tmp) if f.endswith('.epru')][0]
lines = open(os.path.join(tmp, epru), encoding='utf-8').read().split('\n')

# locate PCB document
start = next(i for i, l in enumerate(lines) if '"docType":"PCB"' in l)
end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith('{"type":"DOCHEAD"')), len(lines))


def parse(l):
    p = l.split('||', 1)
    h = json.loads(p[0])
    rest = p[1] if len(p) > 1 else ''
    b = json.loads(rest[:-1]) if rest.endswith('|') and len(rest) > 1 else None
    return h, b


def dump(h, b):
    return json.dumps(h, separators=(',', ':'), ensure_ascii=False) + '||' + \
        (json.dumps(b, separators=(',', ':'), ensure_ascii=False) + '|' if b is not None else '|')


recs = []  # [h, b, raw or None]
for l in lines[start:end]:
    if not l.strip():
        continue
    h, b = parse(l)
    recs.append([h, b, l])

maxticket = max(h.get('ticket', 0) for h, b, r in recs)
for l in lines:  # tickets are project-wide
    if l.startswith('{"type"'):
        try:
            maxticket = max(maxticket, json.loads(l.split('||', 1)[0]).get('ticket', 0))
        except Exception:
            pass


def mk(template_h, b):
    global maxticket
    maxticket += 1
    h = {'type': template_h['type'], 'ticket': maxticket, 'id': newid()}
    return [h, b, None]


below = lambda y: y < CUT
R4 = lambda v: round(v, 4)
added = []
stats = {}


def bump(k):
    stats[k] = stats.get(k, 0) + 1


def shift_path_tokens(p):
    """EasyEDA path: [x,y,'L',x,y,...,'ARC',ang,x,y,...] -> shift points below cut."""
    out = []
    i = 0
    mode = 'P'
    expect_angle = False
    pend = []
    while i < len(p):
        t = p[i]
        if isinstance(t, str):
            out.append(t)
            mode = t
            expect_angle = (t in ('ARC', 'CARC'))
            i += 1
            continue
        if expect_angle:
            out.append(t)
            expect_angle = False
            i += 1
            continue
        x, y = p[i], p[i + 1]
        out += [x, y - DY if below(y) else y]
        i += 2
        if mode in ('ARC', 'CARC'):
            expect_angle = False
    return out


def shift_rect(r):
    # ["R", x, yTop, w, h, rot, radius]
    x, yt, w, hh = r[1], r[2], r[3], r[4]
    yb = yt - hh
    if below(yt):
        r[2] = R4(yt - DY)
    elif below(yb):
        r[4] = R4(hh + DY)
        bump('rect_stretched')
    return r


# ------------------------------------------------- lane trace geometry
lane = lambda b: 'LANE' in (b.get('netName') or '')
arcs = {}
for h, b, raw in recs:
    if h['type'] == 'ARC' and lane(b):
        arcs.setdefault((b['netName'], b['layerId']), []).append(b)

Ts = []
for key, al in arcs.items():
    A = [a for a in al if (a['startY'] - CUT) * (a['endY'] - CUT) < 0]
    assert len(A) == 1, (key, len(A))
    A = A[0]
    # orient: lo = lower endpoint, hi = upper endpoint
    A770 = [a for a in al if abs((a['startY'] + a['endY']) / 2 + 768.504) < 15]
    assert len(A770) == 1, key
    B = A770[0]
    Alo = (A['startX'], A['startY']) if A['startY'] < A['endY'] else (A['endX'], A['endY'])
    Ahi = (A['endX'], A['endY']) if A['startY'] < A['endY'] else (A['startX'], A['startY'])
    Blo = (B['startX'], B['startY']) if B['startY'] < B['endY'] else (B['endX'], B['endY'])
    Bhi = (B['endX'], B['endY']) if B['startY'] < B['endY'] else (B['startX'], B['startY'])
    y770 = (B['startY'] + B['endY']) / 2
    ymid = (A['startY'] + A['endY']) / 2
    # leg Lu: from Ahi up to Blo ; slope dx/dy
    s = (Blo[0] - Ahi[0]) / (Blo[1] - Ahi[1])
    Ty = (ymid - LEG) - y770
    # B' hi end must lie on mirrored Lu through Alo: x = Alo.x - s*(y - Alo.y)
    yb = Bhi[1] + Ty
    Tx = Alo[0] - s * (yb - Alo[1]) - Bhi[0]
    # check other side: B' lo end on Lu shifted by -800 through Ahi-800
    ylo = Blo[1] + Ty
    xexp = Ahi[0] + s * (ylo - (Ahi[1] - 2 * LEG))
    err = abs(Blo[0] + Tx - xexp)
    assert err < 0.05, (key, err)
    Ts.append((Tx, Ty))
    w = A['width']
    tmplA = next(h for h, b, r in recs if b is A)
    for j in range(K):
        o = -2 * LEG * j
        Bt = dict(B, startX=R4(B['startX'] + Tx), startY=R4(B['startY'] + Ty + o),
                  endX=R4(B['endX'] + Tx), endY=R4(B['endY'] + Ty + o))
        added.append(mk(tmplA, Bt))
        line = lambda p, q: dict(partitionId='', groupId=0, netName=A['netName'], layerId=A['layerId'],
                                 startX=R4(p[0]), startY=R4(p[1]), endX=R4(q[0]), endY=R4(q[1]),
                                 width=w, locked=False, zIndex=-1)
        LT = {'type': 'LINE'}
        added.append(mk(LT, line((Alo[0], Alo[1] + o), (Bhi[0] + Tx, Bhi[1] + Ty + o))))
        added.append(mk(LT, line((Blo[0] + Tx, Blo[1] + Ty + o), (Ahi[0], Ahi[1] + o - 2 * LEG))))
        An = dict(A, startY=R4(A['startY'] + o - 2 * LEG), endY=R4(A['endY'] + o - 2 * LEG))
        added.append(mk(tmplA, An))
        bump('lane_period')
    A['_keep'] = True

tx = [t[0] for t in Ts]; ty = [t[1] for t in Ts]
print('apex translation T: x %.4f..%.4f  y %.4f..%.4f' % (min(tx), max(tx), min(ty), max(ty)))

# ------------------------------------------------------------ vias
vias = [(h, b) for h, b, r in recs if h['type'] == 'VIA']
newvias = []


def addvia(b, x, y):
    nb = dict(b, centerX=R4(x), centerY=R4(y))
    newvias.append(nb)


Y770 = -768.504
for h, b in vias:
    x, y = b['centerX'], b['centerY']
    if x >= XR or b['netName'] != 'GND' or abs(b['viaDiameter'] - 13.8) > 0.01:
        continue   # only small stitching vias follow the zig-zag (skip decoupling vias)
    d = y - CUT
    for j in range(K):
        o = -2 * LEG * j
        if 0 < d < LEG - DELTA:                        # S1: mirror
            addvia(b, x, CUT - d + o)
        if 0 <= d < LEG - DELTA:                       # S3: shift
            addvia(b, x, y - 2 * LEG + o)
        if abs(y - Y770) <= DELTA:                     # S2: apex
            addvia(b, x + Ts[0][0], y + Ts[0][1] + o)

# straight columns on the right: refill gaps at original pitch
cols = {}
for h, b in vias:
    if b['centerX'] >= XR and b['netName'] == 'GND':
        cols.setdefault(round(b['centerX'], 2), []).append(b)
for x, vs in cols.items():
    above = [b for b in vs if not below(b['centerY'])]
    under = [b for b in vs if below(b['centerY'])]
    if not above or not under:
        continue
    a = min(above, key=lambda b: b['centerY'])
    u = max(under, key=lambda b: b['centerY'])
    if a['centerY'] - CUT > 30 or CUT - u['centerY'] > 30:
        # column already had a gap at the cut: stretching would widen it by DY,
        # so fill the whole gap at the column's normal pitch (dedup keeps >= 21 mil)
        if a['centerY'] - u['centerY'] > 200:
            continue
        ys = sorted(b['centerY'] for b in vs)
        pitch = min(y2 - y1 for y1, y2 in zip(ys, ys[1:]))
        gap = a['centerY'] - (u['centerY'] - DY)
        n = round(gap / pitch) - 1
        for i in range(1, n + 1):
            addvia(a, a['centerX'], a['centerY'] - gap * i / (n + 1))
        bump('filled_gapped_column')
        continue
    pitch = a['centerY'] - u['centerY']
    gap = a['centerY'] - (u['centerY'] - DY)
    n = round(gap / pitch) - 1
    for i in range(1, n + 1):
        addvia(a, a['centerX'], a['centerY'] - gap * i / (n + 1))
    bump('refilled_column')

# ------------------------------------------------ transform originals
out = []
for rec in recs:
    h, b, raw = rec
    t = h['type']
    if b is None:
        out.append(rec); continue
    mod = False
    if t == 'POURED':
        bump('poured_dropped'); continue
    if t in ('LINE', 'ARC'):
        if b.get('_keep'):
            del b['_keep']; mod = True
        else:
            sb, eb = below(b['startY']), below(b['endY'])
            if sb and eb:
                b['startY'] = R4(b['startY'] - DY); b['endY'] = R4(b['endY'] - DY); mod = True
            elif sb != eb:
                assert t == 'LINE' and abs(b['startX'] - b['endX']) < 1e-6, ('crossing', b)
                if sb: b['startY'] = R4(b['startY'] - DY)
                else: b['endY'] = R4(b['endY'] - DY)
                mod = True; bump('line_stretched')
    elif t == 'VIA':
        if below(b['centerY']):
            b['centerY'] = R4(b['centerY'] - DY); mod = True
    elif t == 'COMPONENT':
        if below(b['y']):
            b['y'] = R4(b['y'] - DY); mod = True; bump('component_moved')
    elif t in ('ATTR', 'STRING'):
        if b.get('y') is not None and below(b['y']):
            b['y'] = R4(b['y'] - DY); mod = True
    elif t == 'FILL':
        p = b['path']
        if p and isinstance(p[0], list) and p[0][0] == 'CIRCLE':
            if below(p[0][2]):
                p[0][2] = R4(p[0][2] - DY); mod = True
        else:
            raise SystemExit('unknown fill path')
    elif t in ('REGION', 'POUR'):
        p = b['path']
        for i, e in enumerate(p):
            if isinstance(e, list) and e[0] == 'R':
                shift_rect(e); mod = True
            else:
                raise SystemExit('unknown %s path' % t)
    elif t == 'POLY':
        p = b['path']
        if p[0] == 'R':
            shift_rect(p); mod = True
        else:
            b['path'] = shift_path_tokens(p); mod = True
    elif t == 'LAYER_FILL':
        for f in b.get('fill', []):
            f['path'] = [shift_path_tokens(sp) if isinstance(sp, list) else sp for sp in f['path']]
            mod = True
    if mod:
        rec[2] = None
    out.append(rec)

# dedupe new vias against everything already present
allv = [(b['centerX'], b['centerY']) for h, b, r in out if h['type'] == 'VIA']
grid = {}
def gk(x, y): return (int(x // 25), int(y // 25))
for x, y in allv:
    grid.setdefault(gk(x, y), []).append((x, y))
MIN = 21.0   # new vias keep >= 21 mil centre spacing (original min 20.08)
kept = 0
for nb in newvias:
    x, y = nb['centerX'], nb['centerY']
    gx, gy = gk(x, y)
    if any(math.dist((x, y), q) < MIN for i in (-1, 0, 1) for j in (-1, 0, 1) for q in grid.get((gx + i, gy + j), [])):
        bump('via_dedup'); continue
    grid.setdefault((gx, gy), []).append((x, y))
    added.append(mk({'type': 'VIA'}, nb)); kept += 1
stats['vias_added'] = kept

out += added
print(stats)

# ------------------------------------------------------------- write
newlines = lines[:start] + [r[2] if r[2] is not None else dump(r[0], r[1]) for r in out] + lines[end:]
open(os.path.join(tmp, epru), 'w', encoding='utf-8').write('\n'.join(newlines))
pj = json.load(open(os.path.join(tmp, 'project2.json')))
slots = 2 + K
pj['title'] = 'Open NVHS Bridge %dS (stretched from 2S2W Rev2A)' % slots
json.dump(pj, open(os.path.join(tmp, 'project2.json'), 'w'), indent=2)
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
    for root, _, files in os.walk(tmp):
        for f in files:
            full = os.path.join(root, f)
            z.write(full, os.path.relpath(full, tmp))
shutil.rmtree(tmp)
print('wrote', OUT)
