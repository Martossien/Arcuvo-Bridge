#!/usr/bin/env python3
"""Build the JLCPCB impedance-control files for an Arcuvo board.

Usage: impedance_files.py BOARD.epro2 JLC_TEMPLATE.xlsx OUT_PREFIX

JLCPCB asks for its "Required_impedance_control" template (download it from the
"Impedance Control" tooltip on the quote page) plus a picture of the controlled
traces. This script reads the routed pairs from the EasyEDA Pro project, checks
their width and spacing, draws both outer layers with the controlled pairs
highlighted (OUT_PREFIX_position.png/.jpg), and fills the template
(OUT_PREFIX.xlsx: one row per layer, picture in the Position column).

Needs Pillow. The template is edited as XML, so openpyxl is not required.
"""
import io
import json
import math
import re
import sys
import zipfile
from collections import Counter

from PIL import Image, ImageDraw, ImageFont

MIL = 0.0254  # mm per mil
TARGET_OHM = 85
FONT = "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf"


def load_records(epro2):
    with zipfile.ZipFile(epro2) as z:
        name = next(n for n in z.namelist() if n.endswith(".epru"))
        text = z.read(name).decode("utf-8")
    for line in text.splitlines():
        parts = line.split("||")
        try:
            head = json.loads(parts[0])
            body = json.loads("||".join(parts[1:]).rstrip("|"))
        except (ValueError, IndexError):
            continue
        if body:
            yield head.get("type"), body


def arc_points(b, n=12):
    x1, y1, x2, y2 = b["startX"], b["startY"], b["endX"], b["endY"]
    th = math.radians(b.get("angle") or 0)
    chord = math.hypot(x2 - x1, y2 - y1)
    if abs(th) < 1e-6 or chord == 0:
        return [(x1, y1), (x2, y2)]
    r = chord / (2 * math.sin(abs(th) / 2))
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = (x2 - x1) / chord, (y2 - y1) / chord
    dd = math.sqrt(max(r * r - (chord / 2) ** 2, 0))
    s = 1 if th > 0 else -1
    cx, cy = mx - s * dy * dd, my + s * dx * dd
    a0 = math.atan2(y1 - cy, x1 - cx)
    return [(cx + r * math.cos(a0 + th * k / n), cy + r * math.sin(a0 + th * k / n)) for k in range(n + 1)]


def seg_dist(px, py, b):
    x1, y1, x2, y2 = b["startX"], b["startY"], b["endX"], b["endY"]
    dx, dy = x2 - x1, y2 - y1
    t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def pair_geometry(lines, layer):
    """Most common (width, edge spacing) in mm over the NVHS pairs of a layer."""
    nets = {}
    for b in lines:
        if b["layerId"] == layer and b["netName"].startswith("NVHS"):
            nets.setdefault(b["netName"], []).append(b)
    widths, gaps = Counter(), Counter()
    for name, segs in nets.items():
        if not name.endswith("+"):
            continue
        neg = nets.get(name[:-1] + "-", [])
        for a in segs:
            widths[round(a["width"] * MIL, 4)] += 1
            mx, my = (a["startX"] + a["endX"]) / 2, (a["startY"] + a["endY"]) / 2
            d = min(seg_dist(mx, my, b) for b in neg) * MIL
            gaps[round(d - a["width"] * MIL, 3)] += 1
    return len(nets) // 2, widths.most_common(1)[0][0], gaps.most_common(1)[0][0], sorted(nets)


def draw(lines, arcs, outline, title, w_mm, s_mm, out_prefix):
    x0, y0, w, h = outline
    ylo, yhi = y0 - h, y0
    S, M = 0.6, 60
    f1, f2 = ImageFont.truetype(FONT_B, 30), ImageFont.truetype(FONT, 22)
    pw, ph = int(w * S) + 2 * M, int(h * S) + 2 * M + 90
    img = Image.new("RGB", (pw * 2 + 40, ph + 120), "white")
    d = ImageDraw.Draw(img)

    def tr(px, x, y):
        return (px + M + (x - x0) * S, 90 + M + (yhi - y) * S)

    panels = [(1, "L1 (TOP) - ref L2 GND", "TX", (220, 0, 0)),
              (2, "L6 (BOTTOM) - ref L5 GND", "RX", (0, 70, 220))]
    for i, (layer, label, kind, col) in enumerate(panels):
        px = i * (pw + 40)
        a, bb = tr(px, x0, yhi), tr(px, x0 + w, ylo)
        d.rounded_rectangle([a, bb], radius=18, outline="black", width=3, fill=(235, 245, 235))
        for b in lines + arcs:
            if b["layerId"] != layer:
                continue
            nv = b["netName"].startswith("NVHS")
            c = col if nv else (150, 150, 150)
            ww = max(2, int(b["width"] * S * (1.6 if nv else 1)))
            pts = arc_points(b) if "angle" in b else [(b["startX"], b["startY"]), (b["endX"], b["endY"])]
            pts = [tr(px, *q) for q in pts]
            d.line(pts, fill=c, width=ww, joint="curve")
            for q in (pts[0], pts[-1]):
                d.ellipse([q[0] - ww / 2, q[1] - ww / 2, q[0] + ww / 2, q[1] + ww / 2], fill=c)
        d.text((px + M, 10), f"{title}  {label}", fill=col, font=f1)
        d.text((px + M, 50), f"16 pairs NVHS0..3_LANE0..3_{kind}+/-", fill=col, font=f2)
        d.text((a[0] + 20, a[1] + 8), "connector end", fill="black", font=f2)
        d.text((a[0] + 20, bb[1] - 34), "connector end", fill="black", font=f2)
    d.text((M, ph + 10), f"Highlighted pairs: {TARGET_OHM} ohm differential +/-10%, edge-coupled microstrip "
           f"(non coplanar), W={w_mm} mm ({w_mm / MIL:.2f} mil), S={s_mm} mm ({s_mm / MIL:.2f} mil)",
           fill="black", font=f2)
    d.text((M, ph + 45), "Stackup JLC06121H-3313, 1.2 mm. Grey traces (clocks) = no impedance control "
           "required. Both views seen from top.", fill="black", font=f2)
    img.save(out_prefix + "_position.png")
    img.save(out_prefix + "_position.jpg", quality=92)
    return img


def fill_template(template, out_xlsx, png_bytes, w_mil, s_mil):
    with zipfile.ZipFile(template) as zin:
        files = {n: zin.read(n) for n in zin.namelist()}
    ss = files["xl/sharedStrings.xml"].decode("utf-8")
    sh = files["xl/worksheets/sheet1.xml"].decode("utf-8")
    dr = files["xl/drawings/drawing1.xml"].decode("utf-8")
    strings = re.findall(r"<si>(.*?)</si>", ss, re.S)
    plain = [re.sub(r"<[^>]+>", "", s) for s in strings]
    for needed in ("Differential Pair (Non coplanar)",):
        if needed not in plain:
            sys.exit(f"template has changed: '{needed}' not found")
    base = len(strings)
    ss = re.sub(r'count="\d+" uniqueCount="\d+"', f'count="{base + 6}" uniqueCount="{base + 4}"', ss)
    ss = ss.replace("</sst>", "<si><t>L1</t></si><si><t>L2</t></si><si><t>L6</t></si><si><t>L5</t></si></sst>")
    diff = plain.index("Differential Pair (Non coplanar)")

    def row(r, sig, ref):
        return (f'<row r="{r}" ht="192" customHeight="1" spans="1:8">'
                f'<c r="A{r}" s="8" t="s"><v>{sig}</v></c><c r="B{r}" s="9" t="s"><v>{ref}</v></c>'
                f'<c r="C{r}" s="9" t="s"><v>{diff}</v></c><c r="D{r}" s="8"><v>{w_mil:.2f}</v></c>'
                f'<c r="E{r}" s="10"/><c r="F{r}" s="8"><v>{s_mil:.2f}</v></c>'
                f'<c r="G{r}" s="8"><v>{TARGET_OHM}</v></c><c r="H{r}" s="11"/></row>')

    if not re.search(r'<row r="2".*?</row>', sh, re.S):
        sys.exit("template has changed: example row 2 not found")
    sh = re.sub(r'<row r="2".*?</row>', row(2, base, base + 1) + row(3, base + 2, base + 3), sh, flags=re.S)
    sh = re.sub(r'<dimension ref="[^"]+"/>', '<dimension ref="A1:H3"/>', sh)
    sh = re.sub(r"<mergeCells.*?</mergeCells>",
                '<mergeCells count="4"><mergeCell ref="D1:E1"/><mergeCell ref="D2:E2"/>'
                '<mergeCell ref="D3:E3"/><mergeCell ref="H2:H3"/></mergeCells>', sh, flags=re.S)
    sh = re.sub(r'(<col min="8" max="8" width=")[\d.]+', r"\g<1>45", sh)
    cx, cy = 2900000, 2694000
    anchor = ('<xdr:oneCellAnchor><xdr:from><xdr:col>7</xdr:col><xdr:colOff>50000</xdr:colOff>'
              '<xdr:row>1</xdr:row><xdr:rowOff>50000</xdr:rowOff></xdr:from>'
              f'<xdr:ext cx="{cx}" cy="{cy}"/><xdr:pic><xdr:nvPicPr><xdr:cNvPr id="2" name="Position"/>'
              '<xdr:cNvPicPr><a:picLocks noChangeAspect="1"/></xdr:cNvPicPr></xdr:nvPicPr>'
              '<xdr:blipFill><a:blip r:embed="rId1"/><a:stretch><a:fillRect/></a:stretch></xdr:blipFill>'
              f'<xdr:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
              '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></xdr:spPr></xdr:pic>'
              '<xdr:clientData/></xdr:oneCellAnchor>')
    dr = re.sub(r"<xdr:(twoCellAnchor|oneCellAnchor)\b.*</xdr:\1>", anchor, dr, flags=re.S)
    files["xl/sharedStrings.xml"] = ss.encode("utf-8")
    files["xl/worksheets/sheet1.xml"] = sh.encode("utf-8")
    files["xl/drawings/drawing1.xml"] = dr.encode("utf-8")
    media = [n for n in files if n.startswith("xl/media/") and not n.endswith("/")]
    if len(media) != 1 or not media[0].endswith(".png"):
        sys.exit(f"template has changed: expected one PNG in xl/media, found {media}")
    files[media[0]] = png_bytes
    # The template carries the names of its JLC authors: do not republish them.
    if "docProps/core.xml" in files:
        core = files["docProps/core.xml"].decode("utf-8")
        core = re.sub(r"<dc:creator>.*?</dc:creator>", "<dc:creator>Arcuvo</dc:creator>", core)
        core = re.sub(r"<cp:lastModifiedBy>.*?</cp:lastModifiedBy>", "<cp:lastModifiedBy>Arcuvo</cp:lastModifiedBy>", core)
        files["docProps/core.xml"] = core.encode("utf-8")
    with zipfile.ZipFile(out_xlsx, "w", zipfile.ZIP_DEFLATED) as zout:
        for n, data in files.items():
            zout.writestr(n, data)


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    epro2, template, out_prefix = sys.argv[1:]
    lines, arcs, outline = [], [], None
    for t, b in load_records(epro2):
        if t == "LINE" and b.get("netName"):
            lines.append(b)
        elif t == "ARC" and b.get("netName"):
            arcs.append(b)
        elif t == "POLY" and b.get("layerId") == 11 and b.get("path", [None])[0] == "R":
            outline = b["path"][1:5]
    if not outline:
        sys.exit("board outline (rectangle on layer 11) not found")
    geo = {layer: pair_geometry(lines, layer) for layer in (1, 2)}
    for layer, (n, w, s, _) in geo.items():
        print(f"layer {layer}: {n} pairs, W={w} mm, S={s} mm")
    (n1, w1, s1, _), (n2, w2, s2, _) = geo[1], geo[2]
    if (n1, n2) != (16, 16) or (w1, s1) != (w2, s2):
        sys.exit("unexpected pair count or geometry differs between L1 and L6")
    title = re.sub(r"_RevA.*", "", epro2.rsplit("/", 1)[-1].replace(".epro2", ""))
    img = draw(lines, arcs, outline, title, w1, s1, out_prefix)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    fill_template(template, out_prefix + ".xlsx", buf.getvalue(), w1 / MIL, s1 / MIL)
    print("wrote", out_prefix + ".xlsx", out_prefix + "_position.png/.jpg")


if __name__ == "__main__":
    main()
