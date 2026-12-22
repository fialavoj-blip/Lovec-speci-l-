"""Model dostupnosti: pro každé místo a pivovar spojí důkazy a naučený odhad a uloží data pro appku.

1. Naučený odhad (logistická regrese) z obchodů, jejichž sortiment známe z jejich webu:
   rozšířenost značky v ostatních obchodech, vzdálenost pivovaru, velikost sortimentu.
2. Důkazy: skladem v e-shopu, sortiment na webu obchodu, web pivovaru, leták, seznam Kauflandu, vlastní pivovar, mapa.
3. Spojení: P = 1 - součin(1 - p_i), tedy stačí, aby platil aspoň jeden důkaz.
"""
import collections, datetime, json, math, re, time
import numpy as np
from osm import km
from spolecne import bez, klic, nacti, uloz
from vytez import seznam

# Síla důkazů. Jde o předpoklady, ne naměřené hodnoty; zpřesní je hlášení Měli/Neměli.
SILA = {"sklad": .9, "web": .6, "vyprodano": .05, "odberatel": .5, "retez": .3, "letak": .7, "mapa": .5, "doma": .85}
KOD = {"sklad": 1, "web": 2, "odberatel": 3, "letak": 4, "kaufland": 5, "doma": 6, "model": 7, "mapa": 8, "retez": 9}
VEL = {"velkopopovicky", "excelent", "plzensky-prazdroj", "kozel", "birell", "bohemia", "louka", "restaurant", "automat-matuska"}
DOBRY = 8     # obchod s aspoň tolika pivovary bereme jako dobře popsaný


ODPAD = re.compile(r"(?i)\b(soud\w*|mixpack|výběr|balíček|dárkov\w*|sada|kazet\w*|sklenic\w*|půllitr\w*|tričk\w*|poukaz\w*|nealko\w*)\b")


def nazev(n, p):
    """'Pivo Pivovar Chříč Pazdrát 11° světlý ležák' -> 'Chříč Pazdrát 11° světlý ležák'; None u soudků, sad a sklenic"""
    if ODPAD.search(n): return None
    j = p["j"]
    n = re.sub(r"^[·•*\-–\s]*(např\.\s*)?", "", n)
    n = re.sub(r"(?i)^(pivo|pivovar|minipivovar)\s+(?=\S+\s)", "", re.sub(r"(?i)^pivo\s+(?=\S+\s)", "", n))
    if not re.match(re.escape(bez(j)), bez(n)):
        n = j + " " + re.sub(rf"(?i)\s*[-–]?\s*(pivovar\w*\s+)?{re.escape(j)}\w*", "", n).strip()
    n = re.sub(r"\s*[|/]?\s*\b(alk\.?\s*)?\d+(?:[.,]\d+)?\s*%.*$", "", n)
    n = re.sub(r"\s*[|›»]\s*", " ", n)
    n = re.sub(r"°+", "°", re.sub(r"\s+", " ", n)).strip(" -–,")
    return n if len(n) - len(j) > 2 else None


def jmeno(p):
    n = re.sub(r"(?i),?\s*(spol\. ?s ?r\. ?o\.?|s\. ?r\. ?o\.?|a\. ?s\.?)$", "", p["n"]).strip()
    return p["j"] if p.get("znacka") and not n.lower().endswith("pivovar") else n


def rysy(pop, d, vel):
    return np.stack([np.ones_like(pop), np.log(pop), np.where(np.isnan(d), 0, -np.log1p(np.nan_to_num(d) / 15)), np.isnan(d).astype(float), np.full_like(pop, math.log(vel))], -1)


def nauc(X, y, l2=1.0):
    w = np.zeros(X.shape[1])
    for _ in range(40):
        p = 1 / (1 + np.exp(-X @ w)); g = X.T @ (p - y) + l2 * np.r_[0, w[1:]]
        w -= np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X + l2 * np.eye(len(w)), g)
    return w


def auc(y, p):
    r = np.empty(len(p)); o = np.argsort(p); r[o] = np.arange(1, len(p) + 1); n = y.sum()
    return (r[y == 1].sum() - n * (n + 1) / 2) / (n * (len(y) - n))


def hlavni():
    piv = {k: v for k, v in seznam().items() if k not in VEL and not k.endswith("-n11202515837")}
    D, mista = nacti("dukazy.json"), nacti("mista.json")
    K = list(piv); I = {k: i for i, k in enumerate(K)}
    P = np.array([piv[k]["pos"] or [np.nan, np.nan] for k in K], float)
    vzd = lambda pos: 12742 * np.arcsin(np.sqrt(np.sin(np.radians(P[:, 0] - pos[0]) / 2) ** 2 + np.cos(np.radians(pos[0])) * np.cos(np.radians(P[:, 0])) * np.sin(np.radians(P[:, 1] - pos[1]) / 2) ** 2))
    podle = {}
    for m in mista:
        if m["web"] in D["obchody"] and m["typ"] != "retez": podle.setdefault(m["web"], m)
    S = [(w, m, {k for k in D["obchody"][w] if k in I}) for w, m in podle.items()]
    S = [s for s in S if len(s[2]) >= DOBRY]
    Y = np.array([[k in b for k in K] for _, _, b in S], float); N = len(S); tot = Y.sum(0)
    dist = np.array([vzd(m["pos"]) for _, m, _ in S])
    Xs = [rysy((tot - Y[i] + .3) / N, dist[i], Y[i].sum()) for i in range(N)]
    # Ověření: vždy vynecháme jeden obchod, naučíme se na zbytku a předpovíme ho
    pr, zak = np.zeros_like(Y), np.zeros_like(Y)
    for i in range(N):
        w = nauc(np.concatenate([Xs[j] for j in range(N) if j != i]), np.delete(Y, i, 0).ravel())
        pr[i] = 1 / (1 + np.exp(-Xs[i] @ w)); zak[i] = (tot - Y[i] + .3) / N
    y, p, z = Y.ravel(), pr.ravel(), np.minimum(1, zak.ravel())
    kos = [(round(float(p[q].mean()), 2), round(float(y[q].mean()), 2), int(q.sum())) for a, b in ((0, .05), (.05, .15), (.15, .3), (.3, .5), (.5, .7), (.7, 1.01)) for q in [(p >= a) & (p < b)] if q.any()]
    prvni = [float(Y[i][np.argsort(-pr[i])[:10]].mean()) for i in range(N)]
    w = nauc(np.concatenate(Xs), y)
    zprava = {"obchodu": N, "pivovaru": len(K), "auc": round(float(auc(y, p)), 3), "auc_jen_rozsirenost": round(float(auc(y, z)), 3), "brier": round(float(((p - y) ** 2).mean()), 4), "brier_prumer": round(float(((y.mean() - y) ** 2).mean()), 4), "z_deseti_nejpravdepodobnejsich": round(sum(prvni) / N * 10, 1), "kalibrace_[predpoved,skutecnost,pocet]": kos, "vahy": [round(float(x), 3) for x in w]}
    print(json.dumps(zprava, ensure_ascii=False, indent=1))
    med = {"pivoteka": float(np.median(Y.sum(1))), "napoje": 6.0}
    pop = (tot + .3) / (N + 1)

    e = collections.defaultdict(lambda: collections.defaultdict(dict))   # místo -> pivovar -> zdroj -> p
    for k, d in D["dodavky"].items():
        if k in I:
            for i in d["mista"]: e[i][k]["odberatel"] = SILA["odberatel"]
    stari = max(0, (time.time() - D["cas"]) / 86400)
    letak = collections.defaultdict(dict); dnes = datetime.date.today().isoformat()
    for r, k, n, c, do in (nacti("letaky.json") or {"akce": []})["akce"]:
        if k in I and (do is None or do >= dnes): letak[r].setdefault(k, []).append([n, c])
    kauf = nacti("kaufland.json"); kk = {klic(n): klic(n) for n in kauf["poloha"]}
    out = []
    for m in mista:
        E, piva, d = e[m["id"]], [], vzd(m["pos"])
        if m["typ"] != "retez":
            web = D["obchody"].get(m["web"], {}) if m["web"] else {}
            zn = len([k for k in web if k in I])
            for k in web:
                if k in I: E[k]["web"] = SILA["web"] * .5 ** (stari / 45)
            for n, k, c, sk in D["piva"].get(m["web"], []) if m["web"] else []:
                if k not in I: continue
                q = SILA["sklad"] * .5 ** (stari / 7) if sk == 1 else SILA["vyprodano"] if sk == 0 else SILA["web"] * .5 ** (stari / 30)
                if sk == 1: E[k]["sklad"] = q
                if sk != 0: piva.append([n, k, c, q])
            # Naučený odhad doplňuje obchody bez webu; kde sortiment známe, jen málo přidává
            q = 1 / (1 + np.exp(-rysy(pop, d, med.get(m["typ"], 6)) @ w)) * (.15 if zn >= DOBRY else .8)
            for i in np.argsort(-q)[:40]:
                if q[i] >= .08: E[K[i]]["model"] = float(q[i])
        else:
            for k, l in letak[m["ret"]].items():
                E[k]["letak"] = SILA["letak"]; piva += [[n, k, c, SILA["letak"]] for n, c in l]
            for k, x in D["dodavky"].items():
                if k in I and m["ret"] in x["ret"]:
                    dd = d[I[k]]
                    E[k]["retez"] = SILA["retez"] * (1 if dd < 40 else .4 if dd < 100 else .1)
            if m["ret"] == "Kaufland":
                pr_ = min(kauf["prodejny"], key=lambda s: km(s[1], m["pos"]))
                if km(pr_[1], m["pos"]) < 6:
                    reg = [klic(n) for n in kauf["seznam"][pr_[3]] if klic(n) in I]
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
            out.append({"i": m["id"], "n": m["n"], "t": m["typ"], "p": m["pos"], "a": m["adr"], "w": m["web"], "b": b[:45], "x": [[z, I[k], c if 15 <= c <= 400 else 0, round(q * 100)] for n, k, c, q in piva for z in [nazev(n, piv[k])] if z][:120]})
    for k, v in piv.items():
        if v.get("web") is not None and v["pos"] and not (v.get("znacka") and not v["web"]):
            out.append({"i": "p-" + k, "n": v["n"], "t": "pivovar", "p": v["pos"], "a": "", "w": v["web"], "b": [[I[k], round(SILA["doma"] * 100), [KOD["doma"]]]], "x": []})
    for h in nacti("hospody.json", []):
        b = [[I[k], round(SILA["mapa"] * 100), [KOD["mapa"]]] for k in h["b"] if k in I]
        if b: out.append({"i": h["id"], "n": h["n"], "t": "hospoda", "p": h["pos"], "a": h["adr"], "w": h["web"], "b": b, "x": []})
    stara = nacti("app.json")
    if N < 15 or stara and len(out) < .7 * len(stara["mista"]) or stara and sum(len(x["x"]) for x in out) < .3 * sum(len(x["x"]) for x in stara["mista"]):
        raise SystemExit("Výsledek je podezřele malý, nechávám předchozí data")
    uloz("app.json", {"v": 1, "cas": D["cas"], "piv": [[k, jmeno(piv[k]), piv[k]["pos"], piv[k]["web"]] for k in K], "mista": out})
    uloz("overeni.json", zprava)
    print(len(out), "míst", collections.Counter(x["t"] for x in out), "piv", sum(len(x["x"]) for x in out))


if __name__ == "__main__": hlavni()
