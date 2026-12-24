"""Zkoušky modelu na chybách, které už se staly. Spouští se po modelu; selhání zastaví uložení dat."""
from osm import km
from spolecne import nacti


def hlavni():
    d = nacti("app.json"); I = {p[0]: i for i, p in enumerate(d["piv"])}; p = lambda m, k: next((x[1] for x in m["b"] if x[0] == I[k]), 0)
    alb = [m for m in d["mista"] if m["t"] == "retez" and "albert" in m["n"].lower()]
    praha = [m for m in alb if km(m["p"], (50.0335, 14.3745)) < 5]
    # Raven z Plzně ukazoval v pražských Albertech 32 %, na místě nebyl. Řetězec bere minipivovary z okolí prodejny.
    assert praha and all(p(m, "raven") < 10 for m in praha), "Raven v pražském Albertu"
    # Samotná stránka o minipivovarech nesmí stačit na jistý tip a daleký pivovar se nesmí ukázat vůbec
    poz = {i: x[2] for i, x in enumerate(d["piv"])}
    for m in alb:
        for i, q, z in m["b"]:
            if z == [13]: assert q <= 50 and (not poz[i] or km(m["p"], poz[i]) < 80), (m["a"], d["piv"][i][1], q)
    q = d["test"]["dosah_retezce"]
    assert q[0] > .5 and q == sorted(q, reverse=True) and q[4] < .1, q
    print("zkouška z terénu OK:", len(alb), "Albertů")


if __name__ == "__main__": hlavni()
