#!/usr/bin/env python3
"""Swap the Y1 oscillator part data in an Arcuvo EasyEDA Pro project.

    swap_y1.py IN.epro2 OUT.epro2

Epson SG3225VEN 156.250000M-CJGA3 (LCSC C1988840, out of stock in Dec 2026) becomes
SiTime SiT9121AI-2B1-33E156.250000 (LCSC C832635): same 3225-6P package and pinout
(1 OE, 2 NC, 3 GND, 4 OUT+, 5 OUT-, 6 VDD), so symbol and footprint are kept.

Only displayed/BOM data change: the device META record (title and part attributes),
the device name shown on component instances, and the symbol's Name attribute.
Internal ids (partId "SG3225VEN 156.250000M-CJGA3.1") are left as they are.
"""
import json
import sys
import zipfile

OLD = "SG3225VEN 156.250000M-CJGA3"
NEW = "SiT9121AI-2B1-33E156.250000"
NEW_ATTRS = {
    "LCSC Part Name": NEW,
    "Supplier Part": "C832635",
    "Manufacturer": "SiTime",
    "Manufacturer Part": NEW,
    "Datasheet": "https://www.lcsc.com/product-detail/C832635.html",
}


def patch(lines):
    n_meta = n_comp = n_attr = 0
    out = []
    for line in lines:
        if OLD not in line:
            out.append(line)
            continue
        head, sep, body = line.partition("||")
        try:
            h = json.loads(head)
        except ValueError:
            out.append(line)
            continue
        t = h.get("type")
        tail = body[len(body.rstrip().rstrip("|")):]
        data = body[: len(body) - len(tail)]
        if t == "META":
            d = json.loads(data)
            if d.get("title") == OLD and d.get("attributes", {}).get("Supplier Part") == "C1988840":
                d["title"] = NEW
                d["attributes"].update(NEW_ATTRS)
                line = head + sep + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + tail
                n_meta += 1
        elif t == "COMPONENT":
            d = json.loads(data)
            dn = d.get("attrs", {}).get("DeviceName")
            if dn and OLD in dn:
                dd = json.loads(dn)
                dd["name"] = NEW
                d["attrs"]["DeviceName"] = json.dumps(dd, ensure_ascii=False, separators=(",", ":"))
                line = head + sep + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + tail
                n_comp += 1
        elif t == "ATTR":
            d = json.loads(data)
            if d.get("key") == "Name" and d.get("value") == OLD:
                d["value"] = NEW
                line = head + sep + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + tail
                n_attr += 1
        out.append(line)
    return out, (n_meta, n_comp, n_attr)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            raw = zin.read(info.filename)
            if info.filename.endswith(".epru"):
                lines, counts = patch(raw.decode("utf-8").split("\n"))
                print("META %d, COMPONENT %d, Name ATTR %d" % counts)
                if counts[0] != 1 or counts[1] < 1:
                    sys.exit("unexpected project content, nothing written")
                raw = "\n".join(lines).encode("utf-8")
            zout.writestr(info, raw)


if __name__ == "__main__":
    main()
