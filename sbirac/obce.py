"""Obce, čtvrti a místní části pro výběr místa v appce (OpenStreetMap). Mění se zřídka, spouští se ručně."""
import json
from pathlib import Path
from osm import dotaz, km

PORADI = {"city": 0, "town": 1, "suburb": 2, "quarter": 3, "village": 4, "neighbourhood": 5}


def hlavni():
    o, podle = [], {}
    e = dotaz('node["place"~"^(city|town|suburb|village|quarter|neighbourhood)$"]["name"](area.a)')
    for x in sorted(e, key=lambda x: PORADI[x["tags"]["place"]]):
        n, p = x["tags"]["name"].strip().replace("|", " "), (round(x["lat"], 3), round(x["lon"], 3))
        if len(n) < 2 or any(km(p, q) < 3 for q in podle.get(n, ())): continue
        podle.setdefault(n, []).append(p); o.append(f"{n}|{p[0]}|{p[1]}|{PORADI[x['tags']['place']]}")
    if len(o) < 8000: raise SystemExit("Málo obcí, nechávám stará data")
    t = "// Obce a čtvrti © přispěvatelé OpenStreetMap, ODbL. Vyrábí sbirac/obce.py. název|šířka|délka|druh\nconst PLACES=" + json.dumps("\n".join(o), ensure_ascii=False) + ".split(\"\\n\").map(l=>{const[n,a,b,t]=l.split(\"|\");return{n,pos:[+a,+b],t:+t}});\n"
    (Path(__file__).resolve().parent.parent / "app/www/places.js").write_text(t, "utf8"); print(len(o), "míst,", len(t.encode()) // 1024, "kB")


if __name__ == "__main__": hlavni()
