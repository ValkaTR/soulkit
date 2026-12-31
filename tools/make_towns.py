"""Makes places/towns.tsv.gz and places/countries.json from the lists of GeoNames (https://www.geonames.org, CC BY 4.0).
Usage: python tools/make_towns.py cities1000.zip countryInfo.txt     (both from https://download.geonames.org/export/dump/)
Russian names of countries come from the package iso-codes, if it is there."""
import gettext, gzip, io, json, pathlib, sys, zipfile

to = pathlib.Path(__file__).resolve().parents[1] / "places"; to.mkdir(exist_ok=True)
PARTS = {"PPLX", "PPLH", "PPLQ", "PPLW", "PPLCH"}  # a part of a town, or a place where nobody lives any more
rows = []
with zipfile.ZipFile(sys.argv[1]) as z, z.open("cities1000.txt") as f:
    for line in io.TextIOWrapper(f, "utf-8"):
        c = line.rstrip("\n").split("\t")
        if c[7] not in PARTS:
            rows.append((c[8], c[1].replace("\t", " "), f"{float(c[4]):.3f}", f"{float(c[5]):.3f}", c[14] or "0"))
with open(to / "towns.tsv.gz", "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as f:
    f.write("".join("\t".join(r) + "\n" for r in sorted(rows)).encode())
try:
    ru = gettext.translation("iso_3166-1", languages=["ru"]).gettext
    names = {c["alpha_2"]: c.get("common_name") or c["name"] for c in json.load(open("/usr/share/iso-codes/json/iso_3166-1.json"))["3166-1"]}
except OSError:
    ru, names = (lambda t: t), {}
USUAL = {"RU": "Россия", "US": "США", "GB": "Великобритания", "MD": "Молдова", "XK": "Косово"}  # as people say it
out = {}
for line in open(sys.argv[2], encoding="utf-8"):
    if not line.startswith("#"):
        c = line.split("\t")
        r = ru(names[c[0]]) if c[0] in names else c[4]
        out[c[0]] = {"en": c[4], "ru": USUAL.get(c[0], r)}
(to / "countries.json").write_text(json.dumps(out, ensure_ascii=False, indent=0) + "\n")
print(len(rows), "towns,", len(out), "countries,", (to / "towns.tsv.gz").stat().st_size, "bytes")
