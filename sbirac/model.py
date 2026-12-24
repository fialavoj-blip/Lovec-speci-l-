"""Model dostupnosti: pro každé místo a pivovar spojí důkazy a naučený odhad, prozkouší se a uloží data pro appku.

1. Důkazy: regál, skladem v e-shopu, sortiment na webu, web pivovaru, leták, seznam Kauflandu, vlastní pivovar, mapa.
2. Naučený odhad tam, kde sortiment neznáme (jadro_modelu.py).
3. Spojení: P = 1 - součin(1 - p_i), tedy stačí, aby platil aspoň jeden důkaz.
4. Zkoušky: naslepo na schovaných obchodech, proti skutečnému regálu, a každý den proti dalšímu sběru.
"""
import collections, datetime, json, math, re, time
import numpy as np
from jadro_modelu import *
from overeni import DOBRY, data, naslepo, shrnuti
from osm import km
from spolecne import bez, klic, nacti, uloz
from vytez import STEJNE, seznam

# Síla důkazů. "mereno": spočítáno z regálu Beershopu a z obchodů, které značí i vyprodané (viz zmer()); ostatní je předpoklad.
SILA = {"regal": .95, "sklad": .9, "web": .65, "vyprodano": .05, "odberatel": .5, "retez": .3, "letak": .7, "mapa": .6, "doma": .85, "sortiment": .5, "z_regionu": .5, "cep": .55, "lokalni": .5}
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


def denni_zkouska(stara, D, R, K, prodejny):
    """Známka z minula, jen tam, kde se dá ověřit: regál proti novému regálu, "skladem" proti novému stavu skladu.
    Piva známá jen ze zmínky na webu se neznámkují, protože jejich přítomnost nemáme čím potvrdit."""
    if not stara or D["cas"] - stara["cas"] < 12 * 3600: return
    jm = lambda n, k: bez((k in K and nazev(n, K[k])) or n)
    reg = {s: {jm(x[0], x[1]) for x in R["piva"] if x[s] > 0} for s in (2, 3)}
    v = {"regal": [], "sklad": []}
    for m in stara["mista"]:
        s = prodejny.get(m["i"])
        if s:
            if R["cas"] > stara["cas"]: v["regal"] += [(x[3] / 100, bez(x[0]) in reg[s]) for x in m["x"] if len(x) > 4 and x[4]]
        elif m["t"] != "retez" and D["piva"].get(m["w"]):
            nove = {jm(n, k): sk for n, k, c, sk, *_ in D["piva"][m["w"]]}
            v["sklad"] += [(x[3] / 100, nove.get(bez(x[0])) == 1) for x in m["x"] if x[3] > 80]
    zaz = {"den": datetime.date.today().isoformat(), "hodin": round((D["cas"] - stara["cas"]) / 3600)}
    for k, l in v.items():
        if len(l) >= 30: zaz[k] = [len(l), round(sum(a for a, _ in l) / len(l), 3), round(sum(b for _, b in l) / len(l), 3)]
    if len(zaz) == 2: return
    h = [x for x in nacti("historie.json", []) if x["den"] != zaz["den"]] + [zaz]
    uloz("historie.json", h[-400:]); print("denní zkouška", zaz)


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
    print(json.dumps(zprava, ensure_ascii=False))
    stara = nacti("app.json"); denni_zkouska(stara, D, R, piv, reg_id); zprava["denni"] = (nacti("historie.json") or [None])[-1]

    e = collections.defaultdict(lambda: collections.defaultdict(dict))   # místo -> pivovar -> zdroj -> p
    for k, d in D["dodavky"].items():
        if k in I:
            for i in d["mista"]: e[i][k]["odberatel"] = SILA["odberatel"]
    stari = max(0, (time.time() - D["cas"]) / 86400)
    letak = collections.defaultdict(dict); dnes = datetime.date.today().isoformat()
    for r, k, n, c, do, *ob in (nacti("letaky.json") or {"akce": []})["akce"]:
        if k in I and (do is None or do >= dnes): letak[r].setdefault(k, []).append([n, c, *ob])
    sort_ = [x for x in (nacti("retezce.json") or {"piva": []})["piva"] if x[1] in I]
    lokal = (nacti("retezce.json") or {}).get("mistni", [])
    kk = lambda n: STEJNE.get(klic(n), klic(n))
    kauf = nacti("kaufland.json")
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
                    if k in I and ks: q = SILA["regal"] * .5 ** (sr / 10) * (1 if ks > 2 else .85); E[k]["regal"] = max(q, E[k].get("regal", 0)); piva.append([n, k, c, q, ks])
            else:
                for n, k, c, sk, *ob in D["piva"].get(m["web"], []) if m["web"] else []:
                    if k not in I: continue
                    q = SILA["sklad"] * .5 ** (stari / 7) if sk == 1 else SILA["vyprodano"] if sk == 0 else SILA["web"] * .5 ** (stari / 30)
                    if sk == 1: E[k]["sklad"] = q
                    if sk != 0: piva.append([n, k, c, q, 0, *ob])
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
                q = SILA["z_regionu"] * (1 if dd < 60 else .6 if dd < 120 else .25) if reg else SILA["sortiment"]
                E[k]["sortiment"] = max(q, E[k].get("sortiment", 0))
                if not any(bez(x[0])[:14] == bez(n)[:14] and x[1] == k for x in piva): piva.append([n, k, c, q, 0, *ob])
            for r, k in lokal:
                if r == m["ret"] and k in I:
                    dd = d[I[k]]
                    # Místní výběr podle prodejny: blízko pivovaru spíš ano, daleko málokdy; bez polohy bereme střed
                    E[k]["lokalni"] = SILA["lokalni"] * (.45 if np.isnan(dd) else 1 if dd < 40 else .65 if dd < 80 else .3 if dd < 150 else .15)
            for k, x in D["dodavky"].items():
                if k in I and m["ret"] in x["ret"]:
                    dd = d[I[k]]
                    E[k]["retez"] = SILA["retez"] * (1 if dd < 40 else .4 if dd < 100 else .1)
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
            if 1 - q >= .1: b.append([I[k], round((1 - q) * 100), sorted(KOD[x] for x in z)])
        if b or piva:
            b.sort(key=lambda x: -x[1])
            out.append({"i": m["id"], "n": m["n"], "t": m["typ"], "p": m["pos"], "a": m["adr"], "w": m["web"], "b": b[:45], "x": [[z, I[k], round(c) if 9 <= c <= 400 else 0, round(q * 100)] + ks for n, k, c, q, *ks in piva for z in [nazev(n, piv[k])] if z][:200]})
    for k, v in piv.items():
        if v.get("web") is not None and v["pos"] and not (v.get("znacka") and not v["web"]):
            out.append({"i": "p-" + k, "n": v["n"], "t": "pivovar", "p": v["pos"], "a": "", "w": v["web"], "b": [[I[k], round(SILA["doma"] * 100), [KOD["doma"]]]], "x": [], "h": 75 if D["dodavky"].get(k, {}).get("sebou") else 30})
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
    out += [o for o in hosp.values() if o["b"]]
    if N < 15 or stara and len(out) < .7 * len(stara["mista"]) or stara and sum(len(x["x"]) for x in out) < .3 * sum(len(x["x"]) for x in stara["mista"]):
        raise SystemExit("Výsledek je podezřele malý, nechávám předchozí data")
    oteviraci = {m["id"]: m["oh"] for m in mista + nacti("hospody_web.json", []) + nacti("hospody.json", []) if m.get("oh")} | {"p-" + p["k"]: p["oh"] for p in nacti("pivovary.json", []) if p.get("oh")}
    for m in out:
        if m["i"] in oteviraci: m["o"] = oteviraci[m["i"]]
    print("otevírací doba u", sum("o" in m for m in out), "míst")
    uloz("app.json", {"v": 1, "cas": D["cas"], "test": zprava, "piv": [[k, jmeno(piv[k]), piv[k]["pos"], piv[k]["web"]] for k in K], "mista": out})
    uloz("overeni.json", zprava)
    print(len(out), "míst", collections.Counter(x["t"] for x in out), "piv", sum(len(x["x"]) for x in out))


if __name__ == "__main__": hlavni()
