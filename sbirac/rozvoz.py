"""Konkrétní prodejny řetězců, které pivovary samy uvádějí na webu ("Albert Praha - Barrandov", "Albert, Dlouhá 576/1, Brno").
Přímý důkaz pro prodejnu a zároveň měřítko, jakou část prodejen v okolí pivovar opravdu zásobuje."""
import collections, hashlib, json, re, time
from spolecne import bez, nacti, uloz
from vytez import radky, seznam
from weby import CACHE

RET = {"Albert": r"albert\w*", "Kaufland": r"ka?ufland\w*", "Globus": r"globus\w*", "Billa": r"bill[aey]\b", "Tesco": r"tesco", "Penny": r"penny", "COOP": r"coop\b|jednota"}
KTERY = re.compile(r"(?<!\w)(?:" + "|".join(f"(?P<{k}>{v})" for k, v in RET.items()) + r")")
VATA = set("hypermarket supermarket hyper super market prodejna prodejny prodejnach obchod oc nc od nakupni centrum obchodni pet lahve lahvi lahvove plechovky pivo piva web mapa ul ulice nam namesti trida tr u v na nad pod the a i nas nase v siti".split())
CLANEK = re.compile(r"(?i)restaurac\w* globus|recept|\d{1,2}\. ?\d{1,2}\. ?20\d\d|michler|menu")
slova = lambda t: [w for w in re.split(r"[^a-z0-9]+", bez(t)) if len(w) > 1 and w not in VATA]


def prodejny(mista, alb):
    """{řetězec: [(id, slova popisu, ulice, čísla)]}; u Albertu popis doplní název a adresa z jeho webu"""
    from osm import km
    o = collections.defaultdict(list)
    for m in mista:
        if m["typ"] != "retez" or m["ret"] not in RET: continue
        adr = [m["adr"]]
        if m["ret"] == "Albert":
            a = min(alb.items(), key=lambda a: km(a[1]["pos"], m["pos"]), default=None)
            if a and km(a[1]["pos"], m["pos"]) < .4: adr += [a[0].replace("-", " "), a[1].get("adr", "")]
        t = " ".join(adr)
        if not t.strip(): continue
        ulice = {" ".join(slova(re.sub(r"\d.*", "", x.split(",")[0]))) for x in (adr[0], adr[-1])} - {""}
        cisla = {c for x in (adr[0], adr[-1]) for c in re.findall(r"\d+[a-z]?", bez(x.split(",")[0]))}
        o[m["ret"]].append((m["id"], set(slova(t)), ulice, cisla))
    return o


def podle_adresy(P, t):
    b = " ".join(slova(t)); c = set(re.findall(r"\d+[a-z]?", b))
    return [i for i, _, ul, ci in P if ci & c and any(len(u) > 3 and u[:max(5, len(u) - 2)] in b for u in ul)]


def podle_nazvu(P, t):
    """Všechna slova názvu musí být v popisu prodejny (koncovky smí být jiné); samotné velkoměsto nestačí"""
    w = [x for x in slova(re.sub(r"\(.*?\)", "", t)) if not x.isdigit()]
    if not w or len(w) > 6: return []
    sedi = lambda x, s: any(x == y or min(len(x), len(y)) > 4 and x[:max(5, len(x) - 2)] == y[:max(5, len(x) - 2)] for y in s)
    n = [i for i, s, _, _ in P if all(sedi(x, s) for x in w)]
    return n if len(n) <= 3 else []


def vytahni(html, P, dal_od=lambda i: 0):
    """-> {id prodejny: jistota 0..1}; dal_od = vzdálenost prodejny od pivovaru, shoda jen podle názvu platí do 120 km"""
    R, o, seznam_ret = [x for x in radky(html)], {}, None
    def pridej(n, t=""):
        q = 1 if len(n) == 1 or re.search(r"(?i)\bob[ěa]\b|všechny", t) else 1 / max(1, len(n))
        for i in n: o[i] = max(o.get(i, 0), q)
        return bool(n)
    nazev = lambda r, t: [i for i in podle_nazvu(P[r], t) if dal_od(i) < 120]
    for i, x in enumerate(R):
        if len(x) > 140 or CLANEK.search(x): seznam_ret = None; continue
        m = KTERY.search(bez(x))
        if m:
            r = m.lastgroup; zbytek = KTERY.sub(" ", bez(x)); seznam_ret = r if not slova(zbytek) else None
            dal = []
            for y in R[i + 1:i + 5]:
                if KTERY.search(bez(y)) or len(y) > 120: break
                dal.append(y)
            if pridej(podle_adresy(P[r], " ".join([x, *dal]))): continue
            if slova(zbytek): pridej(nazev(r, zbytek), x)
        elif seznam_ret:                           # nadpis "Albert" a pod ním města
            if len(x) > 45 or x.endswith(":"): seznam_ret = None
            elif slova(x): pridej(nazev(seznam_ret, x), x)
    return o


def hlavni():
    P, o = prodejny(nacti("mista.json"), {k: v for k, v in (nacti("albert.json") or {}).get("prodejny", {}).items() if v["pos"]}), {}
    from osm import km
    kde = {m["id"]: m["pos"] for m in nacti("mista.json")}
    for k, p in seznam().items():
        f = p.get("web") and CACHE / (hashlib.sha1(("pivovar" + p["web"]).encode()).hexdigest()[:16] + ".json")
        if not f or not f.exists(): continue
        z = {}
        for u, h in json.loads(f.read_text()):
            for i, q in vytahni(h, P, (lambda i: km(kde[i], p["pos"])) if p["pos"] else (lambda i: 0)).items(): z[i] = max(z.get(i, 0), q)
        if z: o[k] = {i: round(q, 2) for i, q in sorted(z.items())}
    stara = nacti("rozvoz.json") or {"pivovary": {}}
    if len(o) < .5 * len(stara["pivovary"]): print("POZOR: podezřele málo prodejen z webů pivovarů, nechávám stará data"); return
    # Výpadek webu nebo starší mezipaměť seznam nesmaže, měsíc platí poslední známý
    ted = int(time.time()); videno = {k: ted for k in o}
    for k, z in stara["pivovary"].items():
        t = stara.get("videno", {}).get(k, stara.get("cas", 0))
        if k not in o and ted - t < 30 * 86400: o[k] = z; videno[k] = t
    uloz("rozvoz.json", {"cas": ted, "videno": dict(sorted(videno.items())), "pivovary": dict(sorted(o.items()))})
    print("prodejny řetězců podle pivovarů:", {k: len(v) for k, v in o.items()})


if __name__ == "__main__": hlavni()
