"""Kostra: pivovary, pivotéky, prodejny nápojů a řetězce z OpenStreetMap (ODbL)."""
import json, math, re, sys, time, urllib.parse
from spolecne import _get, bez, jadro, klic, uloz

SERVERY = ["https://overpass.openstreetmap.fr/api/interpreter", "https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
O = 'area["ISO3166-1"="CZ"][admin_level=2]->.a;'


def dotaz(q, vystup="center tags"):
    for u in SERVERY:
        for _ in range(2):
            try:
                _, t, _ = _get(u, urllib.parse.urlencode({"data": f"[out:json][timeout:120];{O}({q};);out {vystup};"}).encode(), 60_000_000, 150)
                e = json.loads(t)["elements"]
                if e:
                    return e
            except Exception as x:
                print(u, x, file=sys.stderr)
            time.sleep(3)
    raise SystemExit("OpenStreetMap neodpovídá, nechávám stará data")


km = lambda a, b: 12742 * math.asin(math.sqrt(math.sin(math.radians(b[0] - a[0]) / 2) ** 2 + math.cos(math.radians(a[0])) * math.cos(math.radians(b[0])) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2))
RET = {"kaufland": "Kaufland", "globus": "Globus", "lidl": "Lidl", "albert": "Albert", "tesco": "Tesco", "billa": "Billa", "penny": "Penny", "makro": "Makro", "norma": "Norma", "hruska": "Hruška", "coop": "COOP"}
VELKE = "plzensky prazdroj|pilsner|gambrinus|radegast|kozel|velke popovice|staropramen|krusovice|budvar|starobrno|branik|ostravar|bernard|svijany|cerna hora|holba|zubr|litovel|protivin|platan|jihlava jezek|rychtar|pivovar klaster|breznice|zlatopramen|heineken|budejovicky mestansky|samson|samson"


def misto(e):
    t = e["tags"]
    p = e.get("center", e)
    web = t.get("website") or t.get("contact:website") or t.get("url") or ""
    if web and not web.startswith("http"):
        web = "http://" + web
    ul = " ".join(x for x in (t.get("addr:street") or t.get("addr:place"), t.get("addr:housenumber")) if x)
    return {"id": e["type"][0] + str(e["id"]), "n": t.get("name") or t.get("brand") or "", "pos": [round(p["lat"], 5), round(p["lon"], 5)], "adr": ", ".join(x for x in (ul, t.get("addr:city")) if x), "web": web.split(";")[0].strip()} | ({"oh": t["opening_hours"][:160]} if t.get("opening_hours") else {})


def hlavni():
    piv = {}
    for e in dotaz('nwr["craft"="brewery"](area.a);nwr["microbrewery"="yes"](area.a);nwr["industrial"="brewery"](area.a)'):
        t = e["tags"]
        if not t.get("name") or any(k.startswith(("disused", "abandoned", "was:")) for k in t):
            continue
        m = misto(e)
        # Restaurace s vlastním varem bývá pojmenovaná jinak než pivo; "brewery" pak nese značku
        zn = t.get("brewery", "")
        jm = zn if t.get("craft") != "brewery" and zn and zn not in ("yes", "various", "no") and ";" not in zn else m["n"]
        k = klic(jm)
        if len(k) < 3 or not jadro(jm):
            continue
        m |= {"n": jm, "k": k, "velky": bool(re.search(VELKE, bez(jm)))}
        s = piv.get(k)
        if s and km(s["pos"], m["pos"]) < 15:
            s["web"] = s["web"] or m["web"]
        elif not s:
            piv[k] = m
        else:
            piv[k + "-" + m["id"]] = m | {"k": k + "-" + m["id"]}
    mista = []
    for e in dotaz('nwr["shop"~"^(beverages|alcohol|wine|beer)$"](area.a);nwr["shop"="supermarket"](area.a)'):
        t, m = e["tags"], misto(e)
        z = bez(f"{t.get('brand', '')} {m['n']}")
        r = next((v for k, v in RET.items() if re.search(rf"\b{k}\b", z)), None)
        if t["shop"] == "supermarket":
            if not r:
                continue
            m |= {"typ": "retez", "ret": r, "n": f"{r}" if bez(m["n"]).startswith(bez(r)) or not m["n"] else m["n"]}
        elif re.search(r"piv|beer|chmel|brew", bez(m["n"] + " " + m["web"])):
            m["typ"] = "pivoteka"
        elif t["shop"] in ("beverages", "alcohol", "beer"):
            m["typ"] = "napoje"
        else:
            continue
        if m["n"]:
            mista.append(m)
    uloz("pivovary.json", sorted(piv.values(), key=lambda x: x["k"]))
    from spolecne import nacti
    for m in mista: m["web"] = nacti("doplnky.json").get("weby_obchodu", {}).get(m["id"], m["web"])
    uloz("mista.json", sorted(mista, key=lambda x: x["id"]))
    import collections
    print(len(piv), "pivovarů,", collections.Counter(m.get("ret") or m["typ"] for m in mista))


if __name__ == "__main__":
    hlavni()
