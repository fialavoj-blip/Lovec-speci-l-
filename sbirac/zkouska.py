"""Zkoušky modelu na chybách, které už se staly. Spouští se po modelu; selhání zastaví uložení dat."""
from osm import km
from spolecne import nacti


def hlavni():
    d = nacti("app.json"); I = {p[0]: i for i, p in enumerate(d["piv"])}; p = lambda m, k: next((x[1] for x in m["b"] if x[0] == I[k]), 0)
    alb = [m for m in d["mista"] if m["t"] == "retez" and "albert" in m["n"].lower()]
    praha = [m for m in alb if km(m["p"], (50.0335, 14.3745)) < 5]
    # Raven z Plzně ukazoval v pražských Albertech 32 %, na místě nebyl. Řetězec bere minipivovary z okolí prodejny.
    assert praha and all(p(m, "raven") < 10 for m in praha), "Raven v pražském Albertu"
    # Únětický pivovar jmenuje "Albert Praha - Barrandov" přímo na svém webu
    barr = min(alb, key=lambda m: km(m["p"], (50.0316, 14.3745)))
    assert p(barr, "uneticky") >= 50, ("Únětice na Barrandově", p(barr, "uneticky"))
    # Zvíkov v mapě není označený jako pivovar, Písecký Hradební skončil, Obora je v jihočeských Albertech potvrzená na místě
    jm = {m["i"] for m in d["mista"] if m["t"] == "pivovar"}
    assert "p-zvikov" in jm and "p-pisecky-hradebni" not in jm, "pivovary u Písku"
    pisek = [m for m in alb if km(m["p"], (49.31, 14.15)) < 6]
    assert pisek and any(p(m, "obora") >= 15 for m in pisek), "Obora v Písku"
    ov = {m["i"]: m["b"][0][1] for m in d["mista"] if m["t"] == "pivovar"}
    assert ov["p-zvikov"] >= 80 and "p-brevnovsky-benedict" in jm and any("zelivsk" in i for i in jm), "známé pivovary"
    assert len(jm) > 480, ("málo pivovarů", len(jm))
    # Domény, které převzal někdo cizí, se nesmí dostat do odkazů
    assert not any("albrecht.com" in (x[3] or "") or "vendelin" in (x[3] or "") for x in d["piv"]), "cizí web"
    # Samotná stránka o minipivovarech nesmí stačit na jistý tip a daleký pivovar se nesmí ukázat vůbec
    poz = {i: x[2] for i, x in enumerate(d["piv"])}
    for m in alb:
        for i, q, z in m["b"]:
            if z == [13]: assert q <= 60 and (not poz[i] or km(m["p"], poz[i]) < 80), (m["a"], d["piv"][i][1], q)
    # Obora svítila v Táboře, kde to má do Albertu nejblíž, stejně slabě jako prodejna uprostřed Prahy: podíl táhl dolů průměr z velkých měst.
    # Pivovar zásobuje hlavně svoje nejbližší prodejny, takže tam musí být šance výrazně vyšší než ve vzdálenějších.
    tabor = [p(m, "obora") for m in alb if km(m["p"], (49.41, 14.67)) < 6]; budejovice = [p(m, "obora") for m in alb if km(m["p"], (48.97, 14.47)) < 6]
    # Až pivovar zveřejní vlastní seznam prodejen, má ten přednost a tohle porovnání přestane platit
    assert "obora" in nacti("rozvoz.json")["pivovary"] or len(tabor) >= 2 and min(tabor) >= 30 and min(tabor) > 1.5 * max(budejovice), ("Obora v Táboře", tabor, budejovice)
    r = d["test"]["dosah_albertu"]
    assert not r or [x[2] for x in r["poradi"]] == sorted((x[2] for x in r["poradi"]), reverse=True) and max(r["vahy"][1:]) < 0, ("dosah Albertu", r)
    q = d["test"]["dosah_retezce"]
    assert q[0] > .5 and q == sorted(q, reverse=True) and q[4] < .1, q
    print("zkouška z terénu OK:", len(alb), "Albertů")


if __name__ == "__main__": hlavni()
