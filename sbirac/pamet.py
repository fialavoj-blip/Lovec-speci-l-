"""Paměť sběrače: jak spolehlivý je který zdroj a co je kde nové.

Spolehlivost: pivo, které obchod vedl jako skladem (nebo stálo na regálu), hledáme při dalším denním sběru znovu. Podíl nalezených
je dolní odhad toho, jak často ho tam člověk během dne opravdu najde. Platí to jen u obchodu, který prokazatelně značí i vyprodané
(M["rozlisuje"]); kdo to nedělá, má "skladem" u všeho a výdrž nic nedokazuje. "Skoro jistě" smí appka říct jen u zdroje, který doloží 90 %.
Novinka: pivo, které v obchodě při předchozích sběrech nebylo, a to ani pod jiným zápisem."""
import collections, datetime, json, sys, time
from kanon import rozeber, totez
from spolecne import bez, nacti, uloz

PRAH, NEJMENE, UTLUM = .9, 15, .97      # starší pozorování slábnou, poločas asi 23 dní
DEN = lambda t: int(t // 86400)


def pravdepodobnost(nk):
    """Průměr s opatrným výchozím předpokladem 85 % o váze deseti pozorování"""
    n, k = nk or (0, 0); return (k + 8.5) / (n + 10)


def je_jisty(nk): return bool(nk) and nk[0] >= NEJMENE and pravdepodobnost(nk) >= PRAH


def jisty_obchod(M, w): return je_jisty(M["sklad"].get(w)) and M.get("rozlisuje", {}).get(w, 0) >= 3


def pridej(M, D, R, jmena):
    """Zapíše jeden sběr do paměti M. -> záznam do historie, nebo None, když od minula neuplynul aspoň den bez pár hodin"""
    dnes, zaz = DEN(D["cas"]), None
    sklad = {w: sorted({bez(x[0]) for x in p if x[3] == 1}) for w, p in D["piva"].items()}
    zminky = {w: sorted({bez(x[0]) for x in p if x[3] != 0}) for w, p in D["piva"].items()}
    regal = {x[5]: [x[2], x[3]] for x in (R or {"piva": []})["piva"]}
    if M.get("znaceni", 1) != D.get("znaceni", 1): M["rozlisuje"], M["znaceni"] = dict(D.get("rozlisuje", {})), D.get("znaceni", 1)      # zpřesněné poznání vyprodaných: dřívější maxima neplatí
    znacil = dict(M.get("rozlisuje") or {})
    for w, n in D.get("rozlisuje", {}).items(): M.setdefault("rozlisuje", {})[w] = max(n, M["rozlisuje"].get(w, 0) if "rozlisuje" in M else 0)
    # Přechod obchodu na úplný průchod produktů je jiný zdroj: dosavadní měření pro něj neplatí a nic z toho, co teď uvidíme poprvé, není novinka
    prechod = set()
    for w, r in D.get("pokryti", {}).items():
        if r == "cele" and M.setdefault("rezim", {}).get(w) != "cele":
            prechod.add(w); M["rezim"][w] = "cele"; M["sklad"].pop(w, None); M["zminky"].pop(w, None)
            for t in ("sklad", "zminky"): ((M.get("minule") or {}).get(t) or {}).pop(w, None)
        if w in prechod or r == "castecne": M["videno"].setdefault(w, {"od": dnes, "piva": {}})["od"] = dnes
    otisk = lambda w, jen: [[bez(x[0]), x[1]] for x in D["piva"].get(w, []) if (x[3] == 1 if jen else x[3] != 0)]
    # Po opravě čtení stránek (eshopy.CTENI) se nabídka změní, i když se v obchodě nic nestalo: včerejšek nahradíme dneškem, naměřená spolehlivost zůstává.
    for w, c in D.get("cteni", {}).items():
        if M.setdefault("cteni", {}).get(w, 1) != c and w not in prechod:
            if w in M["videno"]: M["videno"][w]["od"] = dnes
            for t, jen in (("sklad", True), ("zminky", False)):
                if M.get("minule") and w in M["minule"][t]: M["minule"][t][w] = otisk(w, jen)
        M["cteni"][w] = c
    # Obchod, u kterého teprve teď vidíme vyprodané, dostával dosud výdrž zadarmo a začíná znovu
    for w, n in D.get("rozlisuje", {}).items():
        if n >= 3 and znacil.get(w, 0) < 3 and w in M["sklad"]:
            M["sklad"].pop(w); M["zminky"].pop(w, None)
            for t, jen in (("sklad", True), ("zminky", False)):
                if M.get("minule") and w in M["minule"][t]: M["minule"][t][w] = otisk(w, jen)
    def zustalo(stare, ted):
        """Kolik včerejších piv je dnes zase; stejné pivo jinak zapsané se počítá"""
        S = {n for n, _ in ted}; T = [(k, rozeber(n, jmena.get(k, k))) for n, k in ted]; c = 0
        for x in stare:
            n, k = (x, None) if isinstance(x, str) else x
            c += n in S or any((k is None or k == q) and totez(rozeber(n, jmena.get(q, q)), r) for q, r in T)
        return c
    m = M.get("minule")
    if m and D["cas"] - m["cas"] >= 18 * 3600:
        c = collections.defaultdict(lambda: [0, 0, 0.0]); sp, rg, zm = M["sklad"], M["regal"], M["zminky"]
        for t in (sp, rg, zm):
            for k in t: t[k] = [round(x * UTLUM, 2) for x in t[k]]
        def zapis(t, klic, n, k, druh):
            if not n: return
            p = pravdepodobnost(t.get(klic)); c[druh][0] += n; c[druh][1] += k; c[druh][2] += n * p
            if jisty_obchod(M, klic) if druh == "sklad" else je_jisty(t.get(klic)): c["jiste"][0] += n; c["jiste"][1] += k; c["jiste"][2] += n * p
            a = t.get(klic, [0, 0]); t[klic] = [round(a[0] + n, 2), round(a[1] + k, 2)]
        for w, L in m["sklad"].items():
            if w in sklad and zminky.get(w) and w not in prechod: zapis(sp, w, len(L), zustalo(L, otisk(w, True)), "sklad")
        for w, L in m["zminky"].items():
            if zminky.get(w) and w not in prechod: a = zm.get(w, [0, 0]); zm[w] = [round(a[0] + len(L), 2), round(a[1] + zustalo(L, otisk(w, False)), 2)]
        if regal and m["regal"]:
            ks = collections.defaultdict(lambda: [0, 0])
            for u, q in m["regal"].items():
                for i in (0, 1):
                    if q[i] > 0: a = ks[str(min(q[i], 4))]; a[0] += 1; a[1] += u in regal and regal[u][i] > 0
            for q, (n, k) in ks.items(): zapis(rg, q, n, k, "regal")
        zaz = {"den": datetime.date.fromtimestamp(D["cas"]).isoformat(), "hodin": round((D["cas"] - m["cas"]) / 3600)} | {d: [n, round(p / n, 3), round(k / n, 3)] for d, (n, k, p) in c.items() if n >= 30}
    if not m or zaz: M["minule"] = {"cas": D["cas"], "sklad": {w: otisk(w, True) for w in sklad}, "zminky": {w: otisk(w, False) for w in zminky}, "regal": regal}
    # Pivovar, který jsme dřív neznali, by jinak zaplavil novinky svými starými pivy
    for k in jmena: M["pivovary"].setdefault(k, dnes)
    # Novinky: první den, kdy jsme pivo v obchodě viděli
    for w, p in list(D["piva"].items()) + [("regal", [[x[0], x[1], x[4], 1] for x in (R or {"piva": []})["piva"] if x[2] or x[3]])]:
        if not p: continue
        v = M["videno"].setdefault(w, {"od": dnes, "piva": {}})
        for n, k, *z in p:
            if z[1] == 0: continue
            b = bez(n)
            if b in v["piva"]: v["piva"][b][1] = dnes; continue
            r = rozeber(n, jmena.get(k, k)); stare = [q[0] for m_, q in v["piva"].items() if q[2] == k and totez(r, rozeber(m_, jmena.get(k, k)))]
            v["piva"][b] = [min(stare) if stare else dnes, dnes, k]
        for b in [b for b, q in v["piva"].items() if dnes - q[1] > 60]: del v["piva"][b]
    return zaz


def nove(M, w, n, dnes, okno=7):
    """Den prvního výskytu, když je pivo v obchodě nejvýš týden a obchod sledujeme déle a spolehlivě; jinak 0"""
    v = M.get("videno", {}).get(w)
    if not v or w != "regal" and pravdepodobnost(M["zminky"].get(w)) < .88: return 0
    q = v["piva"].get(bez(n))
    if not (q and q[0] > v["od"] and q[0] > M["pivovary"].get(q[2], q[0]) and dnes - q[0] <= okno): return 0
    # Velký katalog čteme pokaždé trochu jinak: když se u obchodu bez ověřeného skladu objeví celá dávka "nových" piv naráz, změnilo se čtení, ne nabídka
    davka = sum(x[0] == q[0] for x in v["piva"].values())
    return 0 if w != "regal" and not jisty_obchod(M, w) and davka > max(6, .1 * len(v["piva"])) else q[0]


prazdna = lambda: {"sklad": {}, "regal": {}, "zminky": {}, "videno": {}, "pivovary": {}, "rozlisuje": {}, "rezim": {}, "cteni": {}, "minule": None}


def hlavni():
    from vytez import seznam
    D, R = nacti("dukazy.json"), nacti("regal.json"); M = nacti("pamet.json") or prazdna()
    jm = {k: v["n"] for k, v in seznam().items()}; z = pridej(M, D, R, jm)
    if z:
        h = [x for x in nacti("historie.json", []) if x["den"] != z["den"]] + [z]; uloz("historie.json", h[-400:]); print("denní zkouška", z)
    uloz("pamet.json", M); d = DEN(D["cas"])
    print("jisté obchody:", sum(jisty_obchod(M, w) for w in M["sklad"]), "z", len(M["sklad"]), "| nejistí:", {w[:40]: round(pravdepodobnost(x), 2) for w, x in M["sklad"].items() if not jisty_obchod(M, w)},
          "| regál:", {q: round(pravdepodobnost(x), 2) for q, x in sorted(M["regal"].items())}, "| novinek za týden:", sum(bool(nove(M, w, n, d)) for w, v in M["videno"].items() for n in v["piva"]))


if __name__ == "__main__": hlavni()
