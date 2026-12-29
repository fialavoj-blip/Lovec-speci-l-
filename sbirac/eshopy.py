"""Celé sortimenty e-shopů přes jejich mapu stránek (sitemap) a údaj o skladu u každého produktu.

Běžný sběr čte z obchodu nejvýš 30 stránek. Tenhle projde postupně všechna piva, pamatuje si je ve složce .eshopy (jen mezipaměť)
a do data/eshopy.json zapíše, co je právě skladem a kolik vyprodaných kusů obchod přiznává. Na jeden obchod jeden dotaz za 1,2 s.

  python sbirac/eshopy.py --minut 300              noční průchod: nové a dlouho neviděné produkty
  python sbirac/eshopy.py --minut 10 --jen-sklad   rychlé obnovení toho, co bylo skladem"""
import collections, concurrent.futures as cf, gzip, html, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from spolecne import UA, _get, bez, nacti, smim, uloz
from vytez import CENA, NENI, cisti, objem, radky, seznam, vzory
from weby import CIZI

STAV = Path(__file__).resolve().parent.parent / ".eshopy"
PIVO = re.compile(r"pivo|piva|ipa\b|ipa-|lezak|stout|-ale\b|ale-|sour|porter|\d\d-?(?:stup|°|%c2%b0)|beer|gose|weizen|lager|pils|speci")
NE = re.compile(r"blog|clan(?:ek|ky)|novink|aktual|recept|kontakt|sklenic|trick|poukaz|darkov|kategorie|category|/tag/|stitek|znacka|vyrobce|nealko|vino|rum-|whisk|vodka|gin-|likér|liker|\.(?:jpe?g|png|webp|pdf)$|/(?:en|de|sk|pl)/")
DOSTUP = re.compile(r"(?i)\"availability\"\s*:\s*\"[^\"]*?(InStock|OutOfStock|PreOrder|SoldOut|LimitedAvailability|BackOrder|Discontinued)|itemprop=[\"']availability[\"'][^>]*?(InStock|OutOfStock|SoldOut|LimitedAvailability)|availability[\"'][^>]*content=[\"']\s*(in ?stock|out ?of ?stock|instock|outofstock)")
SKL = re.compile(r"(?i)\bskladem\b(?!\s*(?:není|0\b))|\bna sklad[ěe]\b|\bihned k (?:odeslání|odběru)|\d+\s*ks skladem")
ODPAD = re.compile(r"(?i)\d\s*x\s*\d|multipack|degusta|balíček|sada|kazet|sklenic|soud(?:ek)?\b|\bkeg\b|poukaz|trič|nealko|předplat|dárk|otvírák|\bset\b|mix\b|whisk|\brum\b|vodka|\bgin\b|likér|palírna|chivas|\byears\b|\d{2} ?y\.?o\b|expirac|\bpack\b|^(?:plechovkové|lahvové|sudové|točené|čepované) pivo$")
PRYC = "pryc"
CTENI = 4      # zvýšit při každé opravě produkt(), která mění údaj o skladu
TEDNE = re.compile(NENI.pattern + r"|\bna (?:objednání|objednávku|dotaz)\b|\bod objednání\b|\bskladem do \d+ (?:prac\w* )?dn")      # "skladem do 10 dnů od objednání" není pivo, pro které se dá dojít
SUD = re.compile(r"(?i)\b(sud(y|ek|ov[éýá])?|soud(ek|ky|kov[éýá])?|kegy?)\b")
VELKY = re.compile(r"(?i)(?<![\d.,x×])(?<!\b[01][.,]\s)(?:5|10|15|20|25|30|50)\s*l(?:itr\w*)?\b")      # "0, 5 l" s mezerou je půllitr, ne pětilitr
VELKY_POPIS = re.compile(r"(?i)\bsud keg\b|\b(?:balení|obal|typ obalu):?[ |]*(?:sud|soudek|keg)\b|\b(?:obsah|objem):?[ |]*(?:5|10|15|20|25|30|50)\s*l\b")
host = lambda u: urllib.parse.urlsplit(u).netloc.removeprefix("www.")


def surove(u, limit=8_000_000):
    if not smim(u): return None
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=25) as r: b = r.read(limit)
        return (gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b).decode("utf8", "replace")
    except Exception: return None


def mapa(web, slugy):
    """-> {adresa produktu: datum změny}"""
    z = "{0.scheme}://{0.netloc}".format(urllib.parse.urlsplit(web))
    if not smim(z + "/"): return {}
    L = re.findall(r"(?im)^sitemap:\s*(\S+)", surove(z + "/robots.txt") or "") or [z + "/sitemap.xml", z + "/sitemap_index.xml"]; o, videl = {}, set()
    while L and len(videl) < 25:
        u = L.pop(0)
        if u in videl: continue
        videl.add(u); x = surove(u); time.sleep(.6)
        if not x or "<loc" not in x: continue
        p = [(re.sub(r"<!\[CDATA\[|\]\]>", "", a).strip().replace("&amp;", "&"), (re.search(r"<lastmod>\s*(\d{4}-\d\d-\d\d)", c) or [0, ""])[1]) for c in re.findall(r"(?s)<(?:url|sitemap)>(.*?)</(?:url|sitemap)>", x) for a in re.findall(r"(?s)<loc>\s*(.*?)\s*</loc>", c)]
        if "<sitemapindex" in x: L = sorted((a for a, _ in p), key=lambda a: not re.search("prod|zbo|item", a)) + L
        else:
            for a, d in p:
                c = bez(urllib.parse.unquote(urllib.parse.urlsplit(a).path))
                if host(a) == host(web) and len(c) > 6 and not NE.search(c) and (PIVO.search(c) or slugy.search(c)): o[a] = d
    return o


def produkt(h, u, V, SL):
    """-> [název, pivovar, cena, sklad 1/0/None, objem], nebo None, když to není pivo známého pivovaru"""
    ld = " ".join(re.findall(r"(?is)<script[^>]+ld\+json[^>]*>(.*?)</script>", h)); n = None
    for m in re.finditer(r'"@type"\s*:\s*"Product"', ld):
        q = re.search(r'"name"\s*:\s*"((?:[^"\\]|\\.)*)"', ld[max(0, m.start() - 300):m.start() + 1500])
        if q:
            try: n = json.loads('"' + q[1] + '"')
            except ValueError: n = q[1]
            break
    nadpis = re.search(r"(?is)<h1[^>]*>(.*?)</h1>", h); t1 = html.unescape(re.sub(r"<[^>]+>", " ", nadpis[1])).strip() if nadpis else ""
    if not n or re.search(r"\d\s*°", t1) and not re.search(r"\d\s*°", n): n = t1 or n
    n = cisti(re.sub(r"\s+", " ", html.unescape(n or "")))
    n = re.sub(r"(?<=[A-Za-zÀ-ž])(\d{1,2}(?:,\d)?\s*°)", r" \1", n)
    n = re.sub(r"(?i)^výprodej\W+", "", re.sub(r"°(?=[A-Za-zÀ-ž])", "° ", n))
    if SUD.search(t1 + " " + re.sub(r"[-_/.]+", " ", urllib.parse.urlsplit(u).path.rstrip("/").rsplit("/", 1)[-1])): return None      # "sud 30 l" bývá jen v nadpisu nebo v adrese
    if not re.search(r"\d\s*°", n): n = re.sub(r"(?<![\d,.#])([7-9]|[12]\d|30)(?![\d,.]|\s*(?:%|ks|let|l\b|ml|cl|x\s?\d|x\b))", r"\1°", n, count=1)      # "Polička 12 Záviš" -> 12°
    if not 5 < len(n) < 95 or ODPAD.search(n) or re.search(r"(?i)\bpivo v\b|\bpiva\b|a\. ?s\.$|s\. ?r\. ?o", n): return None
    zn = " ".join(re.findall(r'"brand"\s*:\s*(?:\{[^{}]*?"name"\s*:\s*)?"([^"]{3,50})"', ld)[:1]); cesta = re.sub(r"[-_/]+", " ", urllib.parse.unquote(urllib.parse.urlsplit(u).path))
    k = next((k for k, z, volny, prisny in V if volny.search(n)), None) or next((k for k, z, volny, _ in V if zn and volny.search(zn)), None)
    R = radky(h); i = next((i for i, r in enumerate(R) if t1 and r.startswith(t1[:25]) and i > 3), 0); okoli = " | ".join(radky(h[nadpis.start():])[:45] if nadpis else R[i:i + 45])      # od skutečného nadpisu, ne od stejného textu v menu
    if not k:      # pivovar bývá jen v adrese nebo v drobečkové navigaci nad nadpisem
        useky = [x for x in re.split(r"[/_.]+", bez(urllib.parse.unquote(urllib.parse.urlsplit(u).path))) if x]
        k = next((SL[x] for x in useky if x in SL), None) or next((SL[x] for y in useky for x in SL if len(x) > 5 and (y.startswith(x + "-") or y.endswith("-" + x) or "-" + x + "-" in y)), None)
        k = k or next((k for r in R[max(0, i - 7):i] if len(r) < 40 for k, z, volny, _ in V if volny.search(r)), None)
    if not k: return None
    if '"Product"' not in ld and not re.search(r"\d\s*°|\d,\d+\s*[lL]\b", n) and not re.search(r"\d", urllib.parse.urlsplit(u).path.rstrip("/").rsplit("/", 1)[-1]): return None      # kategorie
    if not (re.search(r"\d\s*°", n + okoli[:900]) or re.search(r"(?i)\bpiv[oa]\b|ležák|ipa\b|\bapa\b|stout|\bale\b", n + " " + cesta + " " + okoli[:150])): return None
    if VELKY.search(t1) or VELKY_POPIS.search(okoli[:500]): return None      # sud poznáme i podle objemu v nadpisu nebo podle řádku "Balení: sud KEG"
    d = DOSTUP.search(ld) or DOSTUP.search(h); s = re.sub(" ", "", next(g for g in d.groups() if g).lower()) if d else ""
    ne, ano = TEDNE.search(okoli), SKL.search(okoli); text = None if not (ne or ano) else 0 if ne and (not ano or ne.start() <= ano.start()) else 1      # platí první údaj za nadpisem, další patří podobným produktům
    if s in ("instock", "limitedavailability"): sk = 0 if text == 0 and ne.start() < 700 else 1      # doplněk hlásí skladem, ale stránka píše vyprodáno
    elif s in ("", "preorder", "backorder"): sk = text if s == "" or text else 0      # "Skladem - na prodejně" hlásí Shoptet strojově jako předobjednávku
    else: sk = 0
    c = re.search(r'"price"\s*:\s*"?(\d{2,4})(?:[.,]\d+)?"?', ld) or CENA.search(okoli)
    return [n, k, int(c[1]) if c and 15 <= int(c[1]) <= 900 else 0, sk, objem(n, t1, okoli[:600])]


class Tempo:
    """Ohleduplné čtení jednoho webu. Odmítnutí (403, 429, 503) bereme jako prosbu o zpomalení: pauza a delší rozestup, napotřetí na dnešek konec"""
    ROZESTUP, PAUZA = (1.2, 4, 8), (60, 240)

    def __init__(self): self.stupen, self.posledni, self.konec = 0, 0.0, False

    def stahni(self, u, konec):
        if self.konec or not smim(u): return None
        while True:
            time.sleep(max(0, self.posledni + self.ROZESTUP[self.stupen] - time.time())); self.posledni = time.time()
            try:
                a, t, typ = _get(u); return (a, t) if "html" in typ else None
            except urllib.error.HTTPError as e:
                if e.code in (404, 410): return PRYC
                if e.code not in (403, 429, 503): return None
                if self.stupen == 2: self.konec = True; return None
                time.sleep(min(self.PAUZA[self.stupen], max(0, konec - time.time()))); self.stupen += 1
                if time.time() >= konec: self.konec = True; return None
            except Exception: return None


def obchod(web, konec, jen_sklad, V, slugy, strop, SL):
    f = STAV / (re.sub(r"[^a-z0-9.-]", "_", host(web)) + ".json"); S = json.loads(f.read_text()) if f.exists() else {"mapa": {}, "cas_mapy": 0, "p": {}}
    ted = time.time()
    if not jen_sklad and ted - S["cas_mapy"] > 20 * 3600:
        m = mapa(web, slugy)
        if m: S["mapa"], S["cas_mapy"] = m, ted
    P = S["p"]
    if not jen_sklad and S.get("cteni") != CTENI:      # opravené čtení stránky: nejasné výsledky přečíst znovu hned, a když je vyprodaných málo, i je: stojí na nich, jestli obchodu věříme
        S["cteni"] = CTENI; malo = sum(bool(x[1]) and x[1][3] == 0 for x in P.values()) <= 250
        for x in P.values():
            if x[1] and x[1][3] != 1 and (x[1][3] is None or malo): x[0] = 0
        nic = [u for u, x in P.items() if not x[1] and re.search(r"(?<!\d)0-\d+-?l(?!\w)", u)]
        for u in nic if len(nic) <= 300 else []: P[u][0] = 0      # "0-5l" v adrese, a přitom to prý není pivo
    # Obchod, který o skladu nic neříká, nemá smysl procházet dál; jednou za měsíc zkusíme, jestli se to nezměnilo
    zna = sum(bool(x[1]) and x[1][3] is not None for x in P.values())
    if len(P) > 300 and zna < .02 * len(P) and ted - max(x[0] for x in P.values()) < 30 * 86400: strop = 0
    sklad = [u for u, x in P.items() if x[1] and x[1][3] == 1 and ted - x[0] > (3 if jen_sklad else 10) * 3600]
    if jen_sklad: fronta = sklad
    else:
        nove = sorted((u for u in S["mapa"] if u not in P), key=lambda u: (bool(re.search(r"\d", u.rstrip("/").rsplit("/", 1)[-1])), S["mapa"][u]), reverse=True)      # číslo v adrese = stupně nebo objem, tedy produkt; kategorie až nakonec
        zmena = lambda u: S["mapa"].get(u, "") > time.strftime("%Y-%m-%d", time.gmtime(P[u][0]))
        znovu = sorted((u for u, x in P.items() if u in S["mapa"] and not (x[1] and x[1][3] == 1) and (ted - x[0] > (6 if x[1] else 30) * 86400 or zmena(u))), key=lambda u: P[u][0])
        fronta = sklad + nove + znovu
    n = chyb = 0; tempo = Tempo()
    for u in fronta[:strop]:
        if time.time() > konec or chyb > 12 or tempo.konec: break
        r = tempo.stahni(u, konec)
        if tempo.konec: break
        if r == PRYC: P[u] = [round(time.time()), None]; n += 1; continue      # smazaný produkt, který v mapě webu zůstal; za měsíc se zkusí znovu
        if not r:
            chyb += 1; x = P.get(u)
            if x: x[2] = x[2] + 1 if len(x) > 2 else x.append(1) or 1
            if x and len(x) > 2 and x[2] and x[2] > 2: del P[u]
            continue
        chyb = 0; n += 1
        q = produkt(r[1], r[0], V, SL) if host(r[0]) == host(web) and len(urllib.parse.urlsplit(r[0]).path) > 2 else None
        P[u] = [round(time.time()) - (30 * 86400 if not q and (P.get(u) or [0, None])[1] else 0), q]      # pivo, kterému najednou nerozumíme, zkusit hned příště, ne až za měsíc
        if n % 50 == 0: STAV.mkdir(exist_ok=True); f.write_text(json.dumps(S, ensure_ascii=False))
    STAV.mkdir(exist_ok=True); f.write_text(json.dumps(S, ensure_ascii=False))
    piva = [x[1] for x in P.values() if x[1] and x[1][3] == 1 and time.time() - x[0] < 40 * 3600]
    return {"cteni": S.get("cteni", 1), "cas": round(max([x[0] for x in P.values()] or [0])), "mapa": len(S["mapa"]), "proslo": len(P), "vyprodanych": sum(bool(x[1]) and x[1][3] == 0 for x in P.values()), "bez_udaje": sum(bool(x[1]) and x[1][3] is None for x in P.values()), "piva": sorted(piva)}, n, tempo.stupen + tempo.konec


def hlavni():
    a = sys.argv; cislo = lambda j, v: float(a[a.index(j) + 1]) if j in a else v
    konec, jen = time.time() + cislo("--minut", 60) * 60, "--jen-sklad" in a; strop = int(cislo("--strop", 2500))
    P = seznam(); V = vzory(P); slugy = re.compile("|".join(sorted({re.sub(r"[^a-z0-9]+", "-", bez(p["j"])).strip("-") for p in P.values() if len(p["j"]) > 5}, key=len, reverse=True)))
    SL = {re.sub(r"[^a-z0-9]+", "-", bez(p["j"])).strip("-"): k for k, p in P.items() if len(p["j"]) > 3}
    W = {}
    for m in nacti("mista.json", []):
        if m["web"] and m["typ"] != "retez" and not CIZI.search(m["web"]) and "beershop.cz" not in m["web"]: W.setdefault(host(m["web"]), m["web"])
    if "--jen" in a: W = {h: w for h, w in W.items() if a[a.index("--jen") + 1] in h}
    vys = (nacti("eshopy.json") or {}).get("obchody", {}); t = time.time()
    with cf.ThreadPoolExecutor(80) as ex:
        B = {ex.submit(obchod, w, konec, jen, V, slugy, strop, SL): (h, w) for h, w in W.items()}
        for b in cf.as_completed(B):
            h, w = B[b]
            try: r, n, brzda = b.result()
            except Exception as e: print("chyba", h, repr(e)[:120]); continue
            if r["proslo"] and (r["piva"] or r["vyprodanych"]): vys[h] = r
            if n or brzda: print(f"{h}: {n} stránek{['', ', zpomaleno na 4 s', ', zpomaleno na 8 s', ', web nás odmítl, dnes konec'][brzda]}, v mapě {r['mapa']}, prošlo {r['proslo']}, skladem {len(r['piva'])}, vyprodaných {r['vyprodanych']}, bez údaje {r['bez_udaje']}", flush=True)
            uloz("eshopy.json", {"cas": round(time.time()), "obchody": dict(sorted(vys.items()))})
    print("hotovo za", round((time.time() - t) / 60), "min,", len(vys), "e-shopů, skladem", sum(len(x["piva"]) for x in vys.values()), "piv")


if __name__ == "__main__": hlavni()
