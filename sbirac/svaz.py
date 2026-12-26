"""Členové Českomoravského svazu minipivovarů (minipivo.cz): název, poloha, web. Doplňuje pivovary, které v OpenStreetMap chybí nebo tam nejsou označené jako pivovar."""
import html, json, re, time, urllib.parse
from osm import km
from spolecne import bez, nacti, stahni, uloz

KOREN = "https://www.minipivo.cz/"
FIRMA = re.compile(r"(?i)polygrafie|thermotechnika|sladovn|technolog|etiket|obaly|kovo|servis|chmel|nerez|equipment|ročník|novinky|členové|kraj$|o nás|činnost|festival|kontakt|gdpr|akademie|univerzit|poji[sš]")


def clen(h):
    # Profil má odkaz do mapy ve tvaru "location":["49.43"," 14.19"]
    g = re.search(r'"location"\s*:\s*\[\s*"\s*([\d.]+)\s*"\s*,\s*"\s*([\d.]+)', html.unescape(h).replace("\\/", "/"))
    if not g: return None
    pos = [round(float(g[1]), 5), round(float(g[2]), 5)]
    weby = [w for w in re.findall(r'href=["\'](https?://[^"\'\s]+)', h) if not re.search(r"minipivo\.cz|google|facebook|instagram|youtube|twitter|w3\.org|seznam\.cz|mapy\.|toplist|gmpg|jquery|cloudflare|gov\.cz", w)]
    return {"pos": pos, "weby": weby} if 48.4 < pos[0] < 51.2 and 12 < pos[1] < 19 else None


OBECNA = set("pivovar pivovarsky pivovarek minipivovar rodinny remeslny mestansky mestsky zamecky klasterni restaurace dvur dum pivo hotel penzion pod nad brewery beer spol sro and".split())
znaky = lambda n: {w[:5] for w in re.split(r"[^a-z0-9]+", bez(n)) if len(w) > 2 and w not in OBECNA}


def mame(c):
    """Je pivovar už v mapě? Do 3 km se shodným slovem v názvu, nebo na stejném místě"""
    for p in nacti("pivovary.json", []):
        d = km(p["pos"], c["pos"])
        if d < .15 or d < 3 and znaky(p["n"]) & znaky(c["n"]): return p["k"]
    return None


def hlavni():
    r = stahni(KOREN)
    if not r: print("svaz nedostupný, nechávám stará data"); return
    L = {}
    for a, t in re.findall(r'(?is)<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', r[1]):
        u, t = urllib.parse.urljoin(r[0], a), html.unescape(re.sub(r"<[^>]+>", "", t)).replace("®", "").strip()
        if re.match(re.escape(KOREN) + r"cz/[a-z0-9-]+/$", u) and re.search(r"(?i)piv|beer|brew|bad flash|bombarď", t) and not FIRMA.search(t): L.setdefault(u, t)
    o, cetnost = [], {}
    for u, n in L.items():
        x = stahni(u); c = x and clen(x[1])
        if c:
            o.append({"n": re.sub(r"(?i),?\s*(s\. ?r\. ?o\.|a\. ?s\.)$", "", n).strip(), **c})
            for w in set(c["weby"]): cetnost[w] = cetnost.get(w, 0) + 1
    for c in o:                                    # odkazy společné všem stránkám jsou partneři svazu, ne pivovar
        c["web"] = next((w for w in c.pop("weby") if cetnost[w] <= 2 and re.match(r"https?://[\w.-]+\.[a-z]{2,}(/|$)", w) and not re.search(r"\.pdf|netnews", w)), "")
    stara = nacti("svaz.json") or {}
    if len(o) < .6 * stara.get("clenu", 0) or len(o) < 40: print("svaz: podezřele málo členů", len(o)); return
    chybi = [c for c in o if not mame(c)]
    uloz("svaz.json", {"cas": int(time.time()), "clenu": len(o), "v_mape": sorted({k for k in map(mame, o) if k}), "chybi": sorted(chybi, key=lambda c: c["n"])})
    print("svaz:", len(o), "pivovarů,", len(chybi), "z nich v mapě chybí")


if __name__ == "__main__": hlavni()
