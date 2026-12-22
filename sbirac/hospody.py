"""Hospody, u kterých mapa uvádí konkrétní nevelkou značku piva (OpenStreetMap, značka brewery=*)."""
import re
from osm import dotaz, misto
from spolecne import uloz
from vytez import seznam, vzory

def hlavni():
    V, o = vzory(seznam()), []
    for e in dotaz('nwr["amenity"~"^(pub|bar|restaurant|biergarten|cafe)$"]["brewery"](area.a)', "meta center"):
        z = e["tags"]["brewery"]
        if z in ("yes", "no", "various"): continue
        b = sorted({k for c in z.split(";") for k, zn, volny, _ in V if volny.search(c.strip().replace("_", " ").title()) or volny.search(c.strip())})
        m = misto(e)
        if b and m["n"]: o.append(m | {"typ": "hospoda", "b": b, "rok": e.get("timestamp", "")[:7]})
    uloz("hospody.json", o); print(len(o), "hospod s menší značkou")

if __name__ == "__main__": hlavni()
