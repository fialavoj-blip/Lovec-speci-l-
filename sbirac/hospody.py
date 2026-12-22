"""Hospody, u kterých mapa uvádí konkrétní nevelkou značku piva (OpenStreetMap, značka brewery=*)."""
import re
from osm import dotaz, misto
from spolecne import uloz
from weby import CIZI
from vytez import seznam, vzory

def hlavni():
    V, o = vzory(seznam()), []
    for e in dotaz('nwr["amenity"~"^(pub|bar|restaurant|biergarten|cafe)$"]["brewery"](area.a)', "meta center"):
        z = e["tags"]["brewery"]
        if z in ("yes", "no", "various"): continue
        b = sorted({k for c in z.split(";") for k, zn, volny, _ in V if volny.search(c.strip().replace("_", " ").title()) or volny.search(c.strip())})
        m = misto(e)
        if b and m["n"]: o.append(m | {"typ": "hospoda", "b": b, "rok": e.get("timestamp", "")[:7]})
    weby, vid = [], {}
    for e in dotaz('nwr["amenity"~"^(pub|bar|biergarten)$"](area.a);nwr["amenity"~"^(restaurant|cafe)$"]["name"~"[Pp]iv|[Bb]eer|[Hh]osp|[Vv]ýčep|[Šš]enk|[Kk]rčm|[Hh]ostin"](area.a)'):
        m = misto(e)
        if m["n"] and m["web"] and not CIZI.search(m["web"]): weby.append(m | {"typ": "hospoda"}); vid[m["web"]] = vid.get(m["web"], 0) + 1
    weby = [m for m in weby if vid[m["web"]] <= 3]      # společný web celé sítě o jedné hospodě nic neříká
    uloz("hospody_web.json", sorted(weby, key=lambda m: m["id"])); print(len(weby), "hospod s vlastním webem")
    uloz("hospody.json", o); print(len(o), "hospod s menší značkou")

if __name__ == "__main__": hlavni()
