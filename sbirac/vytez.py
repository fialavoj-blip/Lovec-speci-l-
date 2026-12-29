"""Z uložených stránek vytěží důkazy: [místo, pivovar, zdroj, čas] a konkrétní piva s cenou a skladem."""
import collections, concurrent.futures as cf, hashlib, html, json, re, sys, time, urllib.parse
from spolecne import bez, jadro, klic, nacti, uloz
from weby import CACHE, CIZI, cile

# Slova, která jsou i běžná čeština nebo cizí značka: samotná nic nedokazují, musí u nich být "pivovar" nebo stupňovitost
BLOK = re.compile(r"(?i)</?(div|li|p|br|h\d|a|td|tr|span|article|section|option|title|strong)\b[^>]*>")
STUPEN = r"(?:\d{1,2}(?:[.,]\d)?\s*(?:°|˚|º|%|stup))"
SKLAD = re.compile(r"(?i)\b(skladem|na sklad[eě]|do košíku|koupit|přidat do)\b")
NENI = re.compile(r"(?i)\b(vyprodáno|není skladem|nedostupn|není k dispozici|momentálně není(?!.{0,25}(?:recenz|hodnocen|komentář|přidán)))")
OBJEM = re.compile(r"(?<![\d.,])(0[.,]\s?\d{1,2}|1(?:[.,][05]\d?)?)\s*(?:l|L|litr)\b|(?<!\d)(330|440|500|750)\s*ml\b")


def objem(*texty):
    """Objem v litrech z názvu nebo okolí, 0 když není jasný"""
    for t in texty:
        m = OBJEM.search(t)
        if m: return round(int(m[2]) / 1000, 2) if m[2] else float(re.sub(r"\s", "", m[1]).replace(",", "."))
    return 0


NENI_KOD = re.compile(r"(?i)schema\.org/(?:OutOfStock|SoldOut)|\"availability\"\s*:\s*\"(?:OutOfStock|SoldOut)|availability[^>]{0,30}content=[\"']out ?of ?stock")


def rozlisuje(stranky):
    """Kolikrát obchod píše "vyprodáno". Kdo to nepíše nikdy, tomu nelze věřit ani "skladem": bývá to jen tlačítko do košíku"""
    return sum(len(NENI_KOD.findall(h)) + sum(bool(NENI.search(r)) for r in radky(h)) for _, h in stranky)


CENA = re.compile(r"(\d{2,4})(?:[.,]\d{2}|,-)?\s*(?:Kč|CZK)")


STEJNE = {"brevnovsky-klasterni-pivovar-svateho-vojtecha": "brevnovsky-benedict", "kamenice": "kamenice-nad-lipou", "saxenberg": "saxenberg", "knizeci": "knizeci-pivovar-plasy", "broumov": "opat", "bohemia": "regent", "nachod": "primator", "konicek-vojkovice": "konicek", "hostivar-1": "hostivar", "hostivar-h2": "hostivar", "beskydsky-pivovarek": "beskydsky", "obora-malsice": "obora"}
VYRAD = {"malt", "restaurant", "automat-matuska", "louka-", "kobyla", "sladovna", "lazne", "hotel", "burgr-s-fresh-burger-bistro"}


vzdalenost = lambda a, b: 111.2 * ((a[0] - b[0]) ** 2 + ((a[1] - b[1]) * .645) ** 2) ** .5


def seznam():
    v = {}
    for p in nacti("pivovary.json", []):
        if p["velky"] and "klastern" not in bez(p["n"]) or p["k"] in VYRAD: continue
        k = STEJNE.get(p["k"], re.sub(r"-[nwr]\d{6,}$", "", p["k"]))
        if k != p["k"] and k in v: continue
        p = p | {"k": k}
        v[p["k"]] = {"k": p["k"], "n": p["n"], "j": jadro(p["n"]), "pos": p["pos"], "web": p["web"]}
    dopl = nacti("doplnky.json")
    for c in (nacti("svaz.json") or {}).get("chybi", []) + dopl.get("pivovary_v_mape", []):      # skutečné pivovary, které mapa nemá označené
        k = klic(c["n"]); k = STEJNE.get(k, k)
        if k in v and v[k]["pos"] and vzdalenost(v[k]["pos"], c["pos"]) > 15: k += "-" + bez(c["n"].split()[-1])
        if k and k not in v and jadro(c["n"]): v[k] = {"k": k, "n": c["n"], "j": jadro(c["n"]), "pos": c["pos"], "web": c.get("web", "")}
    for k in dopl.get("zavrene", []): v.pop(k, None)
    for n, pos in dopl["pivovary"]:
        k = klic(n); k = STEJNE.get(k, k)
        s = v.get(k)
        v[k] = {"k": k, "n": n, "j": jadro(n) if "ivovar" in n else n, "pos": (s or {}).get("pos") or pos, "web": (s or {}).get("web", ""), "znacka": True}
    for k, w in nacti("doplnky.json").get("weby", {}).items():
        if k in v: v[k]["web"] = w
    for k in (nacti("dukazy.json") or {}).get("cizi", []):       # doménu mezitím převzal někdo cizí
        if k in v: v[k]["web"] = ""
    return v


def vzory(piv):
    v = []
    for p in piv.values():
        j = p["j"]
        if len(j) < 4 and not p.get("znacka"): continue
        w = [re.escape(x) for x in j.split()]
        kmen = r"\s+".join(w)
        # "Únětický" i "Únětické", "Nachmelená" i "Nachmelené"
        kmen = re.sub(r"(ý|á|é|í)(?=\\s|$)", "(?:ý|á|é|í|ého|ém)", kmen)
        jm = f"(?:{kmen}|{re.escape(j.upper())})"
        v.append((p["k"], bool(p.get("znacka")), re.compile(rf"(?<![\wÀ-ž]){jm}(?![\wà-ž])"), re.compile(rf"(?:[Pp]ivovar\w*|PIVOVAR|[Pp]ivo|[Bb]rewery)\s+{jm}(?![\wà-ž])|(?<![\wÀ-ž]){jm}(?:\s+\S+){{0,4}}?\s+{STUPEN}|(?<![\wÀ-ž]){jm}(?:ský|cký)?\s+(?:[Pp]ivovar|[Bb]rew)")))
    return v


def radky(h):
    h = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>|<!--.*?-->", " ", h)
    t = html.unescape(re.sub(r"<[^>]+>", " ", BLOK.sub("\n", h)))
    return [r for r in (re.sub(r"\s+", " ", x).strip() for x in t.split("\n")) if r]


def cisti(n):
    n = re.sub(r"\s*[-,|(]?\s*\b\d+(?:[.,]\d+)?\s*(?:l|ml|L|cl)\b\.?.*$", "", n)
    n = re.sub(r"(?i)\s*[-,|(]?\s*\b(plech\w*|lahev|láhev|sklo|pet|sud|can|alk\.?.*)\s*$", "", n)
    return re.sub(r"\s+", " ", n).strip(" -–,|(")


def obchod(web, stranky, V):
    """-> ({pivovar: počet stránek}, [pivo])"""
    c, piva = collections.Counter(), {}
    for u, h in stranky:
        R = [r for r in radky(h) if len(r) < 400]
        T = "\n".join(R)
        zde = set()
        for k, zn, volny, prisny in V:
            m = volny.search(T)
            if m and (zn or prisny.search(T)): zde.add(k)
        c.update(zde)
        for i, r in enumerate(R):
            if not (8 < len(r) < 95 and re.search(STUPEN.replace("|%", ""), r)): continue
            k = next((k for k, zn, volny, _ in V if k in zde and volny.search(r)), None)
            if not k: continue
            okoli = " | ".join(R[i + 1:i + 9])
            n = cisti(r)
            if not 8 < len(n) < 80: continue
            cena = CENA.search(okoli)
            sk = 0 if NENI.search(okoli) else 1 if SKLAD.search(okoli) else None
            s = piva.get(bez(n))
            if not s or (s[3] is None and sk is not None): piva[bez(n)] = [n, k, int(cena[1]) if cena else 0, sk, objem(r, " | ".join(R[i + 1:i + 4]))]
    return c, list(piva.values())


CHAINS = {"Kaufland": r"Kaufland\w*", "Globus": r"Globus\w*", "Lidl": r"Lidl\w*", "Albert": r"(?:[Vv]|[Hh]ypermarket\w*|[Ss]upermarket\w*|obchod\w*|prodejn\w*|síti|řetězc\w*) Albert\w*|Albert (?:[Hh]yper|[Ss]uper)\w*", "Tesco": r"Tesco|TESCO", "Billa": r"Bill[aeuy]|BILLA", "Penny": r"Penny|PENNY", "Makro": r"Makro|MAKRO", "COOP": r"COOP|Coop|Jednot[aeuy]", "Hruška": r"[Pp]otraviny Hruška|Hrušk[aeuy]"}
KDE = re.compile(r"kde|koup|odber|prodej|distrib|dostan|partner|toci|najd|kontakt|sezen")


SEBOU = re.compile(r"(?i)s sebou|podnikov\w+ prodejn|prodejna piva|pivovarsk\w+ prodejn|e-?shop|lahvov|lahve|láhve|plechov|\bPET\b|stáčen|stočíme|osobní odběr")


def pivovar(stranky, mista_web, mista_jmeno, mesta):
    """Kam pivovar podle vlastního webu dodává -> (řetězce, místa, města)"""
    ret, mi, me = set(), set(), collections.Counter()
    sebou = sum(bool(SEBOU.search("\n".join(radky(h)))) for _, h in stranky)
    for u, h in stranky:
        for a in re.findall(r'href=["\'](https?://[^"\'#]+)', h):
            d = urllib.parse.urlsplit(a).netloc.removeprefix("www.")
            mi.update(mista_web.get(d, ()))
        if not KDE.search(bez(u)): continue
        t = "\n".join(radky(h))
        ret |= {k for k, v in CHAINS.items() if re.search(rf"(?<!\w)(?:{v})(?!\w)", t)}
        for n, i in mista_jmeno.items():
            if n in t: mi.update(i)
        me.update(m for m in set(re.findall(r"[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ][a-zà-ž]{3,}(?: (?:nad|pod|u|v|na) [A-ZÁ-Ž][a-zà-ž]+| [A-ZÁ-Ž][a-zà-ž]{3,})?", t)) if m in mesta)
    return ret, mi, me, sebou


_V = None
def _start():
    global _V; _V = vzory(seznam())
def _prace(a):
    from domaci import oteviracka
    (web, druh), f = a; s = json.loads(f.read_text())
    return web, druh, obchod(web, s, _V), (oteviracka(s), rozlisuje(s)) if druh == "obchod" else (None, 0)


CIZI_WEB = re.compile(r"(?i)\b(togel|slot|casino|kasino|sázk\w+|judi|porno?|escort|viagra|lottery|domain for sale|doména je na prodej|websupport|parked)\b")


def cizi_web(stranky):
    """Web už nepatří pivovaru: o pivu ani slovo a hazard nebo prodej domény"""
    if not stranky: return False
    t = re.sub(r"<[^>]+>", " ", (re.search(r"(?is)<title[^>]*>(.*?)</title>", stranky[0][1]) or [""])[0]) + " " + " ".join(radky(stranky[0][1]))
    return len(CIZI_WEB.findall(t)) >= 2 and not re.search(r"(?i)pivov|piv[aou]\b|beer|brew", t)


def zije(stranky):
    """Web pivovaru se podařilo načíst a mluví o pivu: nejlepší dostupný doklad, že pivovar funguje"""
    return len(re.findall(r"(?i)pivov|piv[aou]\b|beer|brew", " ".join(" ".join(radky(h)) for _, h in stranky[:4]))) >= 3


def hlavni():
    t0 = time.time(); piv = seznam(); mista = nacti("mista.json", [])
    def soubor(w, d): return CACHE / (hashlib.sha1((d + w).encode()).hexdigest()[:16] + ".json")
    C = [(k, soubor(*k)) for k in cile() if soubor(*k).exists()]
    obch, piva, hosp, doby, rozl = {}, {}, {}, {}, {}
    with cf.ProcessPoolExecutor(4, initializer=_start) as ex:
        for w, d, (c, p), (oh, roz) in ex.map(_prace, [x for x in C if x[0][1] != "pivovar"], chunksize=8):
            if d == "hospoda":
                if c and len(c) <= 30: hosp[w] = [dict(c), [x for x in p if x[3] != 0]]
            else:
                obch[w] = dict(c); piva[w] = p
                if oh: doby[w] = oh
                if roz: rozl[w] = roz
    # Noční průchod celými e-shopy (eshopy.py) zná sortiment úplněji než běžných 30 stránek
    h_ = lambda w: urllib.parse.urlsplit(w).netloc.removeprefix("www."); cele = (nacti("eshopy.json") or {}).get("obchody", {}); pouzito, pokryti, cteni = 0, {}, {}
    for w in {m["web"] for m in mista if m["web"] and m["typ"] != "retez"}:
        x = cele.get(h_(w))
        if not x or time.time() - x["cas"] > 40 * 3600 or not (x["piva"] or x["vyprodanych"]): continue
        zna = {bez(z[0]) for z in x["piva"]}; pouzito += 1; cteni[w] = x.get("cteni", 1); pokryti[w] = "cele" if x["proslo"] >= .9 * x["mapa"] else "castecne"
        piva[w] = x["piva"] + [z for z in piva.get(w, []) if bez(z[0]) not in zna and (z[3] != 1 or x["proslo"] < .6 * x["mapa"])]
        obch[w] = dict(collections.Counter(obch.get(w, {})) + collections.Counter(z[1] for z in x["piva"])); rozl[w] = x["vyprodanych"]      # platí jen údaj u konkrétního piva
    print("celých e-shopů:", pouzito)
    podle_webu = collections.defaultdict(list); jmeno = collections.defaultdict(list); mesta = collections.Counter()
    for m in mista:
        d = urllib.parse.urlsplit(m["web"]).netloc.removeprefix("www.")
        if d and m["typ"] != "retez" and not CIZI.search(m["web"]): podle_webu[d].append(m["id"])
        if m["typ"] == "pivoteka" and len(m["n"]) > 9 and bez(m["n"]) not in ("vinoteka pivoteka", "pivovarska prodejna", "pivni sklep"): jmeno[m["n"]].append(m["id"])
        if ", " in m["adr"]: mesta[m["adr"].split(", ")[-1]] += 1
    from domaci import cerstvy, oteviracka, piva as domaci_piva
    dod, cizi, zive, vari, cerstve = {}, [], [], {}, []
    for p in piv.values():
        f = p["web"] and soubor(p["web"], "pivovar")
        if f and f.exists():
            s = json.loads(f.read_text())
            if cizi_web(s): cizi.append(p["k"]); print("POZOR: web pivovaru převzal někdo cizí:", p["k"], p["web"]); continue
            if zije(s): zive.append(p["k"])
            if cerstvy(s): cerstve.append(p["k"])
            if x := domaci_piva(s, p): vari[p["k"]] = x
            if x := oteviracka(s): doby["p-" + p["k"]] = x
            vlastni = urllib.parse.urlsplit(p["web"]).netloc.removeprefix("www.")
            r, mi, me, sb = pivovar(s, {k: v for k, v in podle_webu.items() if k != vlastni}, jmeno, mesta)
            if r or mi or me or sb: dod[p["k"]] = {"ret": sorted(r), "mista": sorted(mi), "mesta": sorted(me)[:80], "sebou": sb}
    uloz("dukazy.json", {"cas": int(time.time()), "obchody": {w: c for w, c in obch.items() if c}, "piva": {w: p for w, p in piva.items() if p}, "dodavky": dod, "hospody": hosp, "vari": vari, "doby": doby, "rozlisuje": rozl, "znaceni": 2, "pokryti": pokryti, "cteni": cteni, "cerstve": sorted(cerstve), "zive": sorted(zive), "cizi": sorted(set(cizi) | {k for k in (nacti("dukazy.json") or {}).get("cizi", []) if k in piv and not piv[k]["web"]})})
    print(round(time.time() - t0), "s; obchody s pivovary", sum(bool(c) for c in obch.values()), "/", len(obch), "; piv", sum(map(len, piva.values())), "; pivovary s odběrateli", len(dod), "; hospody s pivovary", len(hosp))
    return obch, piva, dod


if __name__ == "__main__":
    o, p, d = hlavni()
    for w, c in sorted(o.items(), key=lambda x: -len(x[1]))[:22]: print(len(c), w, len(p[w]), sum(x[3] == 1 for x in p[w]), sum(x[3] == 0 for x in p[w]), p[w][:2])
    a = collections.Counter(k for c in o.values() for k in c); print(a.most_common(70))
    print(collections.Counter(r for x in d.values() for r in x["ret"])); print([(k, x["ret"], len(x["mista"]), len(x["mesta"])) for k, x in list(d.items())[:40]])
