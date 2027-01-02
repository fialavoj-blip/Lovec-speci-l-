"""Model dostupnosti: pro každé místo a pivovar spojí důkazy a naučený odhad, prozkouší se a uloží data pro appku.

1. Důkazy: regál, skladem v e-shopu, sortiment na webu, web pivovaru, leták, seznam Kauflandu, vlastní pivovar, mapa.
2. Naučený odhad tam, kde sortiment neznáme (jadro_modelu.py).
3. Spojení: P = 1 - součin(1 - p_i), tedy stačí, aby platil aspoň jeden důkaz.
4. Zkoušky: naslepo na schovaných obchodech, proti skutečnému regálu, a každý den proti dalšímu sběru.
"""
import bisect, collections, datetime, json, math, re, time
import numpy as np
from jadro_modelu import *
from overeni import DOBRY, data, naslepo, shrnuti
from osm import km
from spolecne import bez, klic, nacti, uloz
from kanon import slouci
from pamet import DEN, je_jisty, jisty_obchod, nove, pravdepodobnost
from vytez import STEJNE, seznam

# Síla důkazů. Web a odběratele měříme při každém sběru (zmer, sila_odberatel), dosah regionálních piv v řetězcích také (dosah_kauflandu); ostatní je předpoklad.
# Hospody a pivovary: vzorek 88 podniků proti čerstvým zápisům v Pivním deníčku (26. 12. 2026). Web hospody potvrdil zápis v 8 z 34 případů (dolní mez, Deníček
# nezachytí vše), pivovar s otevírací dobou a čerstvým webem žil ve 13 ze 14, bez důkazu provozu asi v 7 z 9, z toho 2 označené jako zavřené.
SILA = {"regal": .95, "sklad": .9, "web": .65, "vyprodano": .05, "retez": .3, "letak": .7, "mapa": .5, "doma": .8, "doma_otevreno": .92, "doma_doba": .85, "doma_nejiste": .6, "sortiment": .5, "z_regionu": .5, "cep": .35, "prodejna": .7}
KOD = {"sklad": 1, "web": 2, "odberatel": 3, "letak": 4, "kaufland": 5, "doma": 6, "model": 7, "mapa": 8, "retez": 9, "regal": 10, "sortiment": 11, "cep": 12, "lokalni": 13}
VEL = {"velkopopovicky", "excelent", "plzensky-prazdroj", "kozel", "birell"}


ODPAD = re.compile(r"(?i)\d\s*x\s*(?:0|\d|$)|\d\s*-?pack|multipack|\b(soud\w*|mixpack|výběr|balíček|dárkov\w*|sada|kazet\w*|sklenic\w*|půllitr\w*|tričk\w*|poukaz\w*|nealko\w*)\b")


def nazev(n, p):
    """'Pivo Pivovar Chříč Pazdrát 11° světlý ležák' -> 'Chříč Pazdrát 11° světlý ležák'; None u soudků, sad a sklenic"""
    if ODPAD.search(n): return None
    j = p["j"]
    if p["k"] == "regent": n = "Bohemia Regent " + re.sub(r"(?i)\b(bohemia|regent)\b", "", n).strip()
    n = re.sub(r"^[·•*\-–\s]*(např\.\s*)?", "", n)
    n = re.sub(r"(?i)^(pivo|pivovar|minipivovar)\s+(?=\S+\s)", "", re.sub(r"(?i)^pivo\s+(?=\S+\s)", "", n))
    if len(bez(j)) > 6 and bez(n)[:6] == bez(j)[:6]: pass      # "Únětické pivo" a "Únětický pivovar" je totéž
    elif not re.match(r"(\w+ )?" + re.escape(bez(j)).replace(r"\ ", "[ -]"), bez(n)) or re.match(r"(svetl|tmav|lezak|vycepni|nefiltr|premi|india|vanocn)", bez(n)):
        n = j + " " + re.sub(rf"(?i)\s*[-–]?\s*(pivovar\w*\s+)?{re.escape(j)}\w*", "", n).strip()
    n = re.sub(r"\s*[|/]?\s*\b(alk\.?\s*)?\d+(?:[.,]\d+)?\s*%.*$", "", n)
    n = re.sub(r"\s*[|›»]\s*", " ", n)
    n = re.sub(r"°+", "°", re.sub(r"\s+", " ", n)).strip(" -–,")
    n = re.sub(r"[ ,]+[01][.,]\d+$", "", n)
    return n if len(n) - len(j) > 2 else None


def jmeno(p):
    n = re.sub(r"(?i),?\s*(spol\. ?s ?r\. ?o\.?|s\. ?r\. ?o\.?|a\. ?s\.?)$", "", p["n"]).strip()
    return p["j"] if p.get("znacka") and not n.lower().endswith("pivovar") else n


def dosah_kauflandu(kauf, P, I, kk):
    """Jak daleko řetězec vozí regionální pivo? Kaufland má jako jediný veřejné seznamy podle krajů, proto slouží jako měřítko.
    -> funkce vzdálenost v km -> podíl prodejen, pro které je pivovar v regionálním výběru"""
    meze, ma, vse = [0, 20, 40, 60, 80, 120, 700], np.zeros(6), np.zeros(6)
    vsichni = {kk(n) for l in kauf["seznam"].values() for n in l if kk(n) in I}
    for s in kauf["prodejny"]:
        l, d = {kk(n) for n in kauf["seznam"].get(s[3], [])}, vzdal(P, s[1])
        for k in vsichni:
            if not np.isnan(d[I[k]]):
                b = min(5, int(np.searchsorted(meze, d[I[k]], "right")) - 1); vse[b] += 1; ma[b] += k in l
    q = np.minimum.accumulate(ma / np.maximum(1, vse))
    return (lambda d: .1 if np.isnan(d) else float(np.interp(d, [10, 30, 50, 70, 100, 200], q))), [round(float(x), 2) for x in q]


def logit(X, y, l2=1.0):
    """Obyčejná logistická regrese, první sloupec je konstanta bez stažení"""
    w, L = np.zeros(X.shape[1]), np.diag([1e-6] + [l2] * (X.shape[1] - 1))
    for _ in range(40):
        p = S(X @ w); w = w - np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X + L, X.T @ (p - y) + L @ w)
    return w


def dodavatele_albertu(D, K, jmenovani, kauf, celkem=60):
    """Albert odebírá 60 minipivovarů, na webu jmenuje 23. Kdo jsou ti zbylí? Logistická regrese podle rozšířenosti v pivotékách,
    regionálních seznamů Kauflandu a prodeje lahví; součet šancí odpovídá počtu nejmenovaných. -> ({pivovar: šance}, AUC křížově)"""
    X = np.stack([np.ones(len(K)), np.log1p([sum(k in b for b in D["obchody"].values()) for k in K]), [k in kauf for k in K], [bool(D["dodavky"].get(k, {}).get("sebou")) for k in K]], 1).astype(float)
    y = np.array([k in jmenovani for k in K], float)
    if y.sum() < 8: return {k: 1.0 for k in jmenovani}, None
    skup, z = np.random.RandomState(1).permutation(len(K)) % 10, np.zeros(len(K))
    for f in range(10): z[skup == f] = X[skup == f] @ logit(X[skup != f], y[skup != f])
    c = X @ logit(X, y); ne = y == 0; q = np.ones(len(K)); q[ne] = S(c[ne] + posun(c[ne], max(1, celkem - y.sum())))
    return dict(zip(K, map(float, q))), round(auc(y, z), 3)


def dosah_albertu(rozvoz, mista, mini, piv):
    """Který Albert s výběrem minipivovarů pivovar zásobuje? Učíme se na pivovarech, které zveřejňují seznam prodejen.
    Rozhoduje hlavně to, kolikátá nejbližší prodejna to pro pivovar je, teprve pak kilometry: Born má v okolí 9 Albertů a zásobuje všechny,
    Únětice jich mají 65 a zásobují třetinu. Průměr jen podle vzdálenosti určovala velká města a venkovské pivovary podceňoval na polovinu.
    -> funkce (pivovar, km) -> podíl, a naměřené podíly podle pořadí"""
    alb = [m for m in mista if m["typ"] == "retez" and m["ret"] == "Albert" and mini(m["pos"]) == 1]
    blizko = {k: sorted(km(m["pos"], v["pos"]) for m in alb) for k, v in piv.items() if v["pos"]}
    poradi = lambda k, d: 1 + bisect.bisect_left(blizko[k], d - 1e-6)
    rada, y, jm = [], [], 0
    for k, z in rozvoz.items():
        if k not in blizko or sum(m["id"] in z for m in alb) < 2: continue
        jm += 1
        for m in alb:
            d = km(m["pos"], piv[k]["pos"])
            if d < 120: rada.append([poradi(k, d), d]); y.append(z.get(m["id"], 0))
    rada, y = np.array(rada, float).reshape(-1, 2), np.array(y, float)
    rys = lambda n, d: np.stack([np.ones_like(n), np.log(n), d / 30], -1)
    w = logit(rys(*rada.T), y) if jm >= 4 else np.array([1.2, -.72, -.73])      # záloha: váhy naměřené 28. 12. 2026
    w[1:] = np.minimum(0, w[1:])
    def dosah(k, d):
        if k not in blizko: return .05
        return float(S(rys(np.float64(poradi(k, d)), d) @ w)) if d < 80 else 0      # dál než 80 km pivovary do Albertů prakticky nevozí
    if jm < 4: return dosah, None
    pas = [(1, 3), (4, 10), (11, 20), (21, 40), (41, 999)]
    return dosah, {"pivovaru": jm, "poradi": [[a, b, round(float(y[(rada[:, 0] >= a) & (rada[:, 0] <= b)].mean()), 2)] for a, b in pas], "vahy": [round(float(x), 2) for x in w]}


def sila_odberatel(D, mista, T, I, pr, Y, m0=6):
    """Pivovar uvádí obchod mezi odběrateli. Jak často ho ten obchod na svém webu opravdu má? Měřeno tam, kde známe obojí,
    u každého pivovaru stažené k průměru. Odečítáme, co by řekl samotný model, aby se totéž nepočítalo dvakrát."""
    radek, podle, videno, z = {w: i for i, (w, _, _) in enumerate(T)}, {m["id"]: m for m in mista}, set(), collections.defaultdict(list)
    for k, x in D["dodavky"].items():
        for i in x["mista"]:
            r = radek.get(podle.get(i, {}).get("web"))
            if k in I and r is not None and (r, k) not in videno: videno.add((r, k)); z[k].append((Y[r, I[k]], pr[r, I[k]]))
    vse = [x for l in z.values() for x in l]
    if len(vse) < 15: return (lambda k: .2), None
    prum, mod = (sum(y for y, _ in vse) + 2) / (len(vse) + 6), float(np.mean([p for _, p in vse]))
    sila = lambda k: float(np.clip(1 - (1 - (sum(y for y, _ in z[k]) + m0 * prum) / (len(z[k]) + m0)) / (1 - mod), .05, .6))
    return sila, [len(vse), round(float(np.mean([y for y, _ in vse])), 2)]


def regaly(mista):
    """{id prodejny: (sloupec v regal.json)}"""
    b = [m for m in mista if "beershop.cz" in m["web"]]
    return {min(b, key=lambda m: km(m["pos"], c))["id"]: s for c, s in (((50.104, 14.474), 2), ((49.212, 16.572), 3))} if b else {}


def zmer(D, R, web_bs):
    """Kolik toho, co web obchodu uvádí, je opravdu k mání? -> po obchodech [pivovarů uvedených, z nich k mání]"""
    o = {}
    for w, p in D["piva"].items():
        f = collections.defaultdict(list)
        for n, k, c, s, *_ in p:
            if s is not None: f[k].append(s)
        if sum(0 in v for v in f.values()) >= 2 and any(1 in v for v in f.values()): o[w] = [len(f), sum(1 in v for v in f.values())]
    for s, n in ((2, "Beershop Praha"), (3, "Beershop Brno")):
        reg = {x[1] for x in R if x[s] > 0}
        if web_bs and reg: o[n] = [len(web_bs), len(web_bs & reg)]
    return o


def sjednot(out, piv, K):
    """Stejné pivo pod jedním názvem napříč obchody; v jednom obchodě jen jednou, s nejlepším důkazem"""
    N = [(K[x[1]], x[0]) for m in out for x in m["x"] + m.get("y", [])]; J = slouci(N, {k: v["n"] for k, v in piv.items()})
    for m in out:
        for pole in ("x", "y"):
            o = {}
            for x in m.get(pole, []):
                x = list(x) + [0] * (7 - len(x)); x[0] = J[K[x[1]], x[0]]; s = o.get((x[1], x[0]))
                if not s: o[x[1], x[0]] = x; continue
                if x[3] > s[3]: s[3], s[2] = x[3], x[2] or s[2]
                s[2] = s[2] or x[2]; s[4] = max(s[4], x[4]); s[5] = s[5] or x[5]; s[6] = min(filter(None, (s[6], x[6])), default=0) if s[6] and x[6] else 0
            for x in o.values():
                while len(x) > 4 and not x[-1]: x.pop()
            if pole in m: m[pole] = sorted(o.values(), key=lambda x: -x[3])
    return len(set(N)), len({(k, j) for (k, _), j in J.items()})


def hlavni():
    piv = {k: v for k, v in seznam().items() if k not in VEL}
    D, mista, R = nacti("dukazy.json"), nacti("mista.json"), (nacti("regal.json") or {"piva": [], "cas": 0})
    K = list(piv); I = {k: i for i, k in enumerate(K)}
    P = np.array([piv[k]["pos"] or [np.nan, np.nan] for k in K], float)
    vzd = lambda pos: vzdal(P, pos)
    T = data(D, mista, K, I); N = len(T); reg_id = regaly(mista)
    Y = np.array([[k in b for k in K] for _, _, b in T], float); SP = np.array([m["pos"] for _, m, _ in T]); dist = np.array([vzd(s) for s in SP])
    w = nauc([rysy(Y, SP, i, SP[i], dist[i]) for i in range(N)], Y)
    # Kolik pivovarů vedou obchody daného typu: skutečná rozdělení. Pivotéka bez údajů něco vede jistě, prodejna nápojů často nic.
    zna = [(m["typ"], len([k for k in D["obchody"].get(m["web"], {}) if k in I])) for m in {m["web"]: m for m in mista if m["web"] and m["typ"] != "retez"}.values()]
    vel = {"pivoteka": kvantily([n for t, n in zna if t == "pivoteka" and n > 0]), "napoje": kvantily([n for t, n in zna if t == "napoje"])}

    # --- Zkoušky ---
    pr = naslepo(Y, SP, dist)
    obl = collections.defaultdict(list)          # vždy schováme celou oblast 25 km
    for b in range(N):
        d = vzdal(SP, SP[b]); q = np.where(d <= 25)[0]
        if len(q) < 2: continue
        d = vzdal(SP[q], SP[b] + .01)
        for k in range(len(K)):
            if 0 < Y[q, k].sum() < len(q): obl["nejblizsi"].append(Y[q, k][np.argmin(d)])
    web_bs = {k for w_, b in D["obchody"].items() if "beershop.cz" in w_ for k in b if k in I}
    Z = zmer(D, [x for x in R["piva"] if x[1] in I], web_bs)
    prevod = sum(b for a, b in Z.values()) / sum(a for a, b in Z.values()) if Z else SILA["web"]
    SILA["web"] = round(min(.85, max(.4, prevod)), 2)
    # Totéž po jednotlivých pivech: web pivo vypisuje, ale o skladu mlčí. Podíly obchodů se hodně liší, proto průměr přes obchody
    podily = [sum(z) / len(z) for p in D["piva"].values() for z in [[x[3] for x in p if x[3] is not None]] if len(z) >= 8 and 0 in z]
    SILA["web_pivo"] = round((sum(podily) + 1) / (len(podily) + 2), 2)
    regal = []
    bez_bs = [i for i in range(N) if "beershop.cz" not in T[i][0]]
    w2 = nauc([rysy(Y[bez_bs], SP[bez_bs], a, SP[i], dist[i]) for a, i in enumerate(bez_bs)], Y[bez_bs])
    for m in mista:
        s = reg_id.get(m["id"])
        if not s or not R["piva"]: continue
        je = {x[1] for x in R["piva"] if x[s] > 0}; y = np.array([k in je for k in K], float)
        p = odhad(rysy(Y[bez_bs], SP[bez_bs], None, m["pos"], vzd(m["pos"])), w2, kvantily(Y[bez_bs].sum(1))); o = np.argsort(-p)[:10]
        regal.append({"mesto": {2: "Praha", 3: "Brno"}[s], "auc": round(auc(y, p), 3), "tipy": [[jmeno(piv[K[i]]), round(float(p[i]), 2), int(y[i])] for i in o], "nahoda": round(float(10 * y.mean()), 1)})
    nej = float(np.mean(obl["nejblizsi"])) if obl["nejblizsi"] else 0
    zprava = {"obchodu": N, "pivovaru": len(K), "naslepo": shrnuti(Y, pr), "kalibrace": kalibrace(Y.ravel(), pr.ravel()), "regal": regal,
              "cesta": {"situaci": len(obl["nejblizsi"]), "nejblizsi_pivoteka": round(10 * nej * prevod, 1), "podle_appky": round(10 * prevod, 1)}, "web_na_regal": Z, "vahy": [round(float(x), 3) for x in w]}
    # Přehled zdrojů pro "Jak to vím?": [název, kolik případů, jak často to sedělo, jestli to stačí na "skoro jistě"]
    pm = nacti("pamet.json") or {"sklad": {}, "regal": {}}
    def soucet(t, ano): z = [x for k, x in pm[t].items() if (jisty_obchod(pm, k) if t == "sklad" else je_jisty(x)) == ano]; n = sum(x[0] for x in z); return [round(n), round(sum(x[1] for x in z) / n, 2), int(ano)] if n >= 15 else None
    prehled = [["Spočítané kusy na regálu, 3 a víc", soucet("regal", True)], ["Skladem v e-shopu, prověřené obchody", soucet("sklad", True)], ["Poslední dva kusy na regálu", soucet("regal", False)], ["Ostatní e-shopy, hlavně ty, co neznačí vyprodané", soucet("sklad", False)],
               ["Pivo jen vypsané na webu obchodu", [sum(len(p) for p in D["piva"].values() if sum(x[3] is not None for x in p) >= 8 and any(x[3] == 0 for x in p)), SILA["web_pivo"], 0]]]
    zprava["zdroje"] = [[n, *x] for n, x in prehled if x]
    kk = lambda n: STEJNE.get(klic(n), klic(n))
    kauf = nacti("kaufland.json"); dosah, krivka = dosah_kauflandu(kauf, P, I, kk); odber, mereno = sila_odberatel(D, mista, T, I, pr, Y)
    zprava["dosah_retezce"], zprava["odberatele"] = krivka, mereno
    print(json.dumps(zprava, ensure_ascii=False))
    stara = nacti("app.json"); zprava["denni"] = (nacti("historie.json") or [None])[-1]

    e = collections.defaultdict(lambda: collections.defaultdict(dict))   # místo -> pivovar -> zdroj -> p
    for k, d in D["dodavky"].items():
        if k in I:
            for i in d["mista"]: e[i][k]["odberatel"] = odber(k)
    stari = max(0, (time.time() - D["cas"]) / 86400)
    pam = nacti("pamet.json") or {"sklad": {}, "regal": {}, "zminky": {}, "videno": {}, "pivovary": {}}; dnes_ = DEN(D["cas"])
    # Nad 90 % smí jen zdroj, který to doložil měřením (pamet.py); jinak zůstane těsně pod
    def zmereno(t, k):
        q = pravdepodobnost(pam[t].get(k))
        if jisty_obchod(pam, k) if t == "sklad" else je_jisty(pam[t].get(k)): return max(.9, min(.98, q))
        return min(.89, q) if t == "regal" or pam.get("rozlisuje", {}).get(k, 0) >= 3 else min(.8, q)      # bez značení vyprodaných je "skladem" slabší důkaz
    hist = [x["jiste"] for x in nacti("historie.json", [])[-30:] if x.get("jiste")]
    if hist: zprava["jiste"] = [sum(x[0] for x in hist), round(sum(x[0] * x[2] for x in hist) / sum(x[0] for x in hist), 3), len(hist)]
    letak = collections.defaultdict(dict); dnes = datetime.date.today().isoformat()
    for r, k, n, c, do, *ob in (nacti("letaky.json") or {"akce": []})["akce"]:
        if k in I and (do is None or do >= dnes): letak[r].setdefault(k, []).append([n, c, *ob])
    sort_ = [x for x in (nacti("retezce.json") or {"piva": []})["piva"] if x[1] in I]
    lokal = (nacti("retezce.json") or {}).get("mistni", [])
    # Alberty s vlastním výběrem minipivovarů podle webu prodejny; prodejnu z mapy párujeme do 400 m
    alb = (nacti("albert.json") or {}).get("prodejny", {}).values(); alb = [a for a in alb if a["pos"]]
    podil = sum(a["mini"] for a in alb) / len(alb) if alb else .5
    def prodejna_albertu(pos):
        a = min(alb, key=lambda a: km(a["pos"], pos), default=None)
        return a if a and km(a["pos"], pos) < .4 else None
    def minipivovary(pos): return a["mini"] if (a := prodejna_albertu(pos)) else podil
    def adresa(m):
        """Mapa u 47 Albertů adresu nemá, jejich web ano: 'Soběslavská 3045 , 39005 Tábor' -> 'Soběslavská 3045, Tábor'"""
        a = None if m["adr"] or m.get("ret") != "Albert" else prodejna_albertu(m["pos"])
        return re.sub(r"\s*,\s*\d{3} ?\d\d ", ", ", a["adr"]) if a else m["adr"]
    rozvoz = (nacti("rozvoz.json") or {}).get("pivovary", {}); podle_id = {m["id"]: m for m in mista}
    rozvoz = {k: {i: q for i, q in z.items() if i in podle_id} for k, z in rozvoz.items()}
    seznamy = {k: {podle_id[i]["ret"] for i in z} for k, z in rozvoz.items()}
    dosah_a, zprava["dosah_albertu"] = dosah_albertu(rozvoz, mista, minipivovary, piv); print("Albert podle pořadí prodejny:", zprava["dosah_albertu"])
    potvrzene = set(nacti("doplnky.json").get("albert", [])) | {k for k, z in seznamy.items() if "Albert" in z}
    dodava, zprava["dodavatele_auc"] = dodavatele_albertu(D, K, {k for r, k in lokal if r == "Albert" and k in I}, {kk(n) for l in kauf["seznam"].values() for n in l})
    dodava |= {k: 1.0 for k in potvrzene if k in I}
    ztrata = [n for l in kauf["seznam"].values() for n in l if kk(n) not in I]
    if ztrata: print("POZOR: pivovary Kauflandu bez záznamu:", sorted(set(ztrata)))
    out = []
    for m in mista:
        E, piva, d = e[m["id"]], [], vzd(m["pos"])
        if m["typ"] != "retez":
            web = D["obchody"].get(m["web"], {}) if m["web"] else {}
            zn = len([k for k in web if k in I])
            stavy = collections.defaultdict(list)
            for n, k, c, sk, *ob in D["piva"].get(m["web"], []) if m["web"] else []: stavy[k].append(sk)
            for k in web:
                # Když obchod u pivovaru značí jen vyprodaná piva, zmínka na webu nic neznamená
                vse_pryc = stavy[k] and all(x == 0 for x in stavy[k])
                if k in I: E[k]["web"] = .1 if vse_pryc else SILA["web"] * .5 ** (stari / 45)
            s = reg_id.get(m["id"])
            if s and R["piva"]:
                sr = max(0, (time.time() - R["cas"]) / 86400); E.clear()
                for n, k, a, b, c, u in R["piva"]:
                    ks = (a, b)[s - 2]
                    if k in I and ks: q = zmereno("regal", str(min(ks, 4))) * .5 ** (sr / 10); E[k]["regal"] = max(q, E[k].get("regal", 0)); piva.append([n, k, c, q, ks, 0, nove(pam, "regal", n, dnes_)])
            else:
                for n, k, c, sk, *ob in D["piva"].get(m["web"], []) if m["web"] else []:
                    if k not in I: continue
                    q = zmereno("sklad", m["web"]) * .5 ** (stari / 7) if sk == 1 else SILA["vyprodano"] if sk == 0 else SILA["web_pivo"] * .5 ** (stari / 30)
                    if sk == 1: E[k]["sklad"] = q
                    if sk != 0: piva.append([n, k, c, q, 0, ob[0] if ob else 0, nove(pam, m["web"], n, dnes_)])
            if not s:
                q = odhad(rysy(Y, SP, None, m["pos"], d), w, [zn] if zn >= DOBRY else vel[m["typ"]]) * (.3 if zn >= DOBRY else 1)
                for i in np.argsort(-q)[:40]:
                    if q[i] >= .08 and not (zn >= DOBRY and K[i] in web): E[K[i]]["model"] = float(q[i])
        else:
            for k, l in letak[m["ret"]].items():
                E[k]["letak"] = SILA["letak"]; piva += [[n, k, c, SILA["letak"], 0, *ob] for n, c, *ob in l]
            for r, k, n, c, reg, *ob in sort_:
                if r != m["ret"] or k not in I: continue
                dd = d[I[k]]
                # Kategorie "Pivo z regionu" platí hlavně pro prodejny blízko pivovaru
                q = SILA["z_regionu"] * max(.1, dosah(dd)) if reg else SILA["sortiment"]
                E[k]["sortiment"] = max(q, E[k].get("sortiment", 0))
                if not any(bez(x[0])[:14] == bez(n)[:14] and x[1] == k for x in piva): piva.append([n, k, c, q, 0, *ob])
            for k, x in D["dodavky"].items():
                if k in I and m["ret"] in x["ret"]:
                    dd = d[I[k]]
                    E[k]["retez"] = SILA["retez"] * max(.1, dosah(dd))
            # Místní výběr: jen prodejny, které ho na webu uvádějí, a jen v míře naměřené u pivovarů se seznamem prodejen.
            ma = minipivovary(m["pos"]) if lokal and m["ret"] == "Albert" else 0
            if ma:
                for k, x in dodava.items():
                    # Měřítkem jsou seznamy prodejen, takže i tady platí, že "dodává tam" ještě neznamená "zrovna stojí v regálu"
                    q = ma * x * dosah_a(k, float(d[I[k]])) * SILA["prodejna"]
                    if q >= .03: E[k]["lokalni"] = q
            # Pivovar jmenuje přímo tuhle prodejnu. Kdo zveřejňuje seznam a prodejna na něm není, tam spíš nedodává.
            for k, z in rozvoz.items():
                if k not in I: continue
                if m["id"] in z: E[k]["odberatel"] = SILA["prodejna"] * z[m["id"]]
                elif m["ret"] in seznamy[k]:
                    for x in ("lokalni", "retez"):
                        if x in E[k]: E[k][x] *= .25
            if m["ret"] == "Kaufland":
                pr_ = min(kauf["prodejny"], key=lambda s: km(s[1], m["pos"]))
                if km(pr_[1], m["pos"]) < 6:
                    reg = [kk(n) for n in kauf["seznam"][pr_[3]] if kk(n) in I]
                    celost = [k for k in ("zichovec", "nachmelena-opice" if pr_[3] in "JOWMBR" else "muflon") if k in I]
                    for k in celost: E[k]["kaufland"] = .7
                    zbyva = max(.5, pr_[2] - 2)
                    vahy = {k: math.exp(-(d[I[k]] if d[I[k]] == d[I[k]] else 60) / 25) + .02 for k in reg if k not in celost}
                    su = sum(vahy.values()) or 1
                    for k, v in vahy.items(): E[k]["kaufland"] = min(.7, .75 * zbyva * v / su)
        b = []
        for k, z in E.items():
            q = 1.0
            for x in z.values(): q *= 1 - x
            if not {"sklad", "regal"} & set(z): q = max(q, .15)      # bez změřeného zdroje nejvýš 85 %
            if 1 - q >= .1: b.append([I[k], round((1 - q) * 100), sorted(KOD[x] for x in z)])
        if b or piva:
            b.sort(key=lambda x: -x[1])
            out.append({"i": m["id"], "n": m["n"], "t": m["typ"], "p": m["pos"], "a": adresa(m), "w": m["web"], "b": b[:45], "x": [[z, I[k], round(c) if 9 <= c <= 400 else 0, round(q * 100)] + ks for n, k, c, q, *ks in piva for z in [nazev(n, piv[k])] if z][:200]})
    # Plnou šanci "přímo v pivovaru" má jen ten, jehož web žije nebo je členem svazu; u ostatních nevíme, jestli ještě vaří (podíl je předpoklad)
    sv = nacti("svaz.json") or {}
    clenove = {STEJNE.get(k, k) for k in sv.get("v_mape", [])} | {STEJNE.get(klic(c["n"]), klic(c["n"])) for c in sv.get("chybi", [])}   # členství ve svazu je také doklad
    zive = set(D.get("zive", [])) | clenove & set(piv); doby = D.get("doby", {}) | {"p-" + p["k"]: p["oh"] for p in nacti("pivovary.json", []) if p.get("oh") and "p-" + p["k"] not in D.get("doby", {})}
    # Jistý cíl je jen pivovar s otevírací dobou (výčep nebo prodejna pro lidi z ulice) a doloženou aktivitou za poslední rok
    from domaci import spor
    cerstve = set(D.get("cerstve", [])) | clenove
    mapa_oh = {"p-" + p["k"]: p["oh"] for p in nacti("pivovary.json", []) if p.get("oh")}
    sporne = {k for k, o in D.get("doby", {}).items() if k in mapa_oh and spor(o, mapa_oh[k])}
    doma = lambda k: SILA["doma_nejiste"] if k not in zive and len(zive) >= 150 else (SILA["doma_otevreno"] if k in cerstve else SILA["doma_doba"]) if "p-" + k in doby and "p-" + k not in sporne else SILA["doma"]
    def doma_piva(k):
        """Konkrétní piva z webu pivovaru. Naráz jich bývá k mání asi šest z nabídky, deset z výčepního lístku; tenhle podíl je předpoklad"""
        L = [x for x in D.get("vari", {}).get(k, []) if x[1]]; pocet = collections.Counter(x[1] for x in L); o = []
        for n, druh, c, ob in L:
            q = {3: .85, 2: .75 * min(1, 10 / max(1, pocet[2])), 1: .7 * min(1, 6 / max(1, pocet[1]))}[druh] * (1 if k in zive else .6)
            z = nazev(n, piv[k])
            if z and q >= .15: o.append([z, I[k], c if 15 <= c <= 400 else 0, round(q * 100), 0, ob])
        return sorted(o, key=lambda x: -x[3])[:30]
    zprava["pivovary_doba"] = [sum("p-" + k in doby for k in zive), len(sporne)]
    zprava["pivovary_overene"] = [sum(k in zive for k in piv), len(piv)]
    for k, v in piv.items():
        if v.get("web") is not None and v["pos"] and not (v.get("znacka") and not v["web"]):
            out.append({"i": "p-" + k, "n": v["n"], "t": "pivovar", "p": v["pos"], "a": "", "w": v["web"], "b": [[I[k], round(doma(k) * 100), [KOD["doma"]]]], "x": [], "y": doma_piva(k), "h": 75 if D["dodavky"].get(k, {}).get("sebou") and k in zive else 30})
    hosp = {}
    for h in nacti("hospody_web.json", []):
        z = D.get("hospody", {}).get(h["web"])
        if not z: continue
        b = [[I[k], round(SILA["cep"] * 100), [KOD["cep"]]] for k in z[0] if k in I]
        x = [[y, I[k], c if 15 <= c <= 200 else 0, round((SILA["cep"]) * 100)] for n, k, c, sk, *ob in z[1] if k in I for y in [nazev(n, piv[k])] if y]
        if b: hosp[h["id"]] = {"i": h["id"], "n": h["n"], "t": "hospoda", "p": h["pos"], "a": h["adr"], "w": h["web"], "b": b, "x": x[:25]}
    for h in nacti("hospody.json", []):
        st = max(0, datetime.date.today().year + datetime.date.today().month / 12 - (int(h["rok"][:4]) + int(h["rok"][5:7]) / 12)) if h.get("rok") else 3
        p_ = round(SILA["mapa"] * .5 ** (st / 4) * 100)
        o = hosp.setdefault(h["id"], {"i": h["id"], "n": h["n"], "t": "hospoda", "p": h["pos"], "a": h["adr"], "w": h["web"], "b": [], "x": []})
        for k in h["b"]:
            if k not in I or p_ < 10: continue
            s_ = next((y for y in o["b"] if y[0] == I[k]), None)
            if s_: s_[1] = round(100 - (100 - s_[1]) * (100 - p_) / 100); s_[2].append(KOD["mapa"])
            else: o["b"].append([I[k], p_, [KOD["mapa"]]])
    # Pivovar s výčepem je v mapě často ještě jednou jako hospoda. Je to jedno místo: nesmí se počítat dvakrát ani hlásit jako "a 2 další místa"
    jadro = lambda n: " ".join(w for w in bez(n).split() if w not in ("pivovar", "minipivovar", "pivovarska", "restaurace", "hospoda", "hostinec", "pivnice", "pub", "rodinny", "mestsky", "a"))
    doma_m = {m["b"][0][0]: m for m in out if m["t"] == "pivovar"}
    def totez_misto(o, b):
        m = doma_m.get(b[0])
        return m and not any(x[1] == b[0] for x in o["x"]) and km(m["p"], o["p"]) < .15 and (jadro(m["n"]) == jadro(o["n"]) or m["w"] and m["w"] == o["w"])
    for o in hosp.values(): o["b"] = [b for b in o["b"] if not totez_misto(o, b)]
    out += [o for o in hosp.values() if o["b"]]
    if N < 15 or stara and len(out) < .7 * len(stara["mista"]) or stara and sum(len(x["x"]) for x in out) < .3 * sum(len(x["x"]) for x in stara["mista"]):
        raise SystemExit("Výsledek je podezřele malý, nechávám předchozí data")
    nazvu, ruznych = sjednot(out, piv, K); print("názvů", nazvu, "-> piv", ruznych); zprava["nazvy"] = [nazvu, ruznych]
    for m in out:
        if "y" in m and not m["y"]: del m["y"]
    oteviraci = {m["id"]: m["oh"] for m in mista + nacti("hospody_web.json", []) + nacti("hospody.json", []) if m.get("oh")} | doby | nacti("doplnky.json").get("doby", {})
    web_doby = {m["id"]: D.get("doby", {})[m["web"]] for m in mista if m["web"] in D.get("doby", {})}
    for i, o in web_doby.items(): oteviraci.setdefault(i, o)
    for m in out:
        if m["i"] in oteviraci: m["o"] = oteviraci[m["i"]]
    print("otevírací doba u", sum("o" in m for m in out), "míst")
    uloz("app.json", {"v": 1, "cas": D["cas"], "test": zprava, "piv": [[k, jmeno(piv[k]), piv[k]["pos"], piv[k]["web"]] for k in K], "mista": out})
    uloz("overeni.json", zprava)
    print(len(out), "míst", collections.Counter(x["t"] for x in out), "piv", sum(len(x["x"]) for x in out))


if __name__ == "__main__": hlavni()
