"""Skutečné počty kusů na prodejnách Beershopu v Praze a Brně: nejlepší zdroj a zároveň měřítko pro model."""
import gzip, json, re, sys, time, urllib.request
from spolecne import UA, bez, nacti, smim, stahni, text, uloz
from vytez import cisti, seznam

MAPA = "https://www.beershop.cz/sitemap-products.xml.gz"


def hlavni():
    if not smim(MAPA): return
    b = urllib.request.urlopen(urllib.request.Request(MAPA, headers={"User-Agent": UA}), timeout=30).read()
    x = (gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b).decode("utf8")
    J = {re.sub("[^a-z0-9]+", "-", bez(p["j"])).strip("-"): k for k, p in seznam().items() if len(p["j"]) > 2}
    cil = []
    for a in sorted(set(re.findall(r"https://www\.beershop\.cz/p/[\w-]+", x))):
        s = a.rsplit("/", 1)[1]; c = [j for j in J if s.startswith(j + "-")]
        if c: cil.append((a, J[max(c, key=len)]))
    o, chyb = [], 0
    for a, k in cil[:600]:
        r = stahni(a, .8)
        if not r: chyb += 1; continue
        t = text(r[1]); h = re.search(r"(?s)<h1[^>]*>(.*?)</h1>", r[1])
        q = [int(m[1]) if (m := re.search(rf"Prodejna {c}\s*:?\s*>?\s*(\d+)(?:\s*-\s*\d+)?\s*ks", t)) else 0 for c in ("Praha", "Brno")]
        c = re.search(r"(\d{2,4}) Kč", t[t.find(text(h[1])) if h else 0:])
        if any(q) or "Prodejna Praha" in t: o.append([cisti(text(h[1])) if h else a, k, q[0], q[1], int(c[1]) if c else 0, a])
    if len(o) < 40 or chyb > len(cil) / 3: raise SystemExit("Regál se nepodařilo přečíst")
    uloz("regal.json", {"cas": int(time.time()), "piva": o}); print(len(o), "piv na regálu nebo v e-shopu z", len(cil))


if __name__ == "__main__": hlavni()
