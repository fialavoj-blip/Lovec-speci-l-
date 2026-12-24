"""Prodejny Albertu z jejich webu: která má "Výběr z českých minipivovarů". Denně obnoví jen nejstarší část, celek zhruba za týden."""
import gzip, re, sys, time, urllib.request
from spolecne import UA, nacti, smim, stahni, uloz
from vytez import radky

MAPA = "https://www.albert.cz/sitemap/albertcz_sitemap_stores-0.xml.gz"


def prodejna(html):
    R = radky(html)
    if "Služby" not in R: return None
    i = R.index("Služby"); j = next((n for n in range(i, len(R)) if R[n] == "Otevírací doba"), i + 15)
    g = re.search(r'"latitude":\s*"?([\d.]+)"?,\s*"longitude":\s*"?([\d.]+)', html)
    return {"pos": [float(g[1]), float(g[2])] if g else None, "adr": next((x for x in R if re.search(r"\d{3} ?\d\d [A-ZÁ-Ž]", x)), "")[:90], "mini": int(any("minipivovar" in x.lower() for x in R[i + 1:j])), "cas": int(time.time())}


def hlavni(kolik=60):
    d = (nacti("albert.json") or {}).get("prodejny", {})
    adresy = set(d)
    if smim(MAPA):
        try:
            with urllib.request.urlopen(urllib.request.Request(MAPA, headers={"User-Agent": UA}), timeout=30) as r: b = r.read()
            if b[:2] == b"\x1f\x8b": b = gzip.decompress(b)
            nove = {u.rsplit("/", 1)[1] for u in re.findall(r"<loc>([^<]+)", b.decode("utf-8", "replace")) if "/nase-prodejny/" in u}
            if len(nove) > 200: adresy = nove; d = {k: v for k, v in d.items() if k in nove}
        except Exception as e: print("seznam prodejen nedostupný:", e)
    for u in sorted(adresy, key=lambda u: d.get(u, {}).get("cas", 0))[:kolik]:
        r = stahni("https://www.albert.cz/nase-prodejny/" + u, 1)
        p = r and prodejna(r[1])
        if p: d[u] = p
    if d: uloz("albert.json", {"cas": int(time.time()), "prodejny": dict(sorted(d.items()))})
    print("Albert:", len(d), "prodejen,", sum(p["mini"] for p in d.values()), "s výběrem minipivovarů")


if __name__ == "__main__": hlavni(int(sys.argv[1]) if len(sys.argv) > 1 else 60)
