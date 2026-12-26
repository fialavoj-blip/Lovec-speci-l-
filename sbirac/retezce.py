"""Stálý sortiment řetězců z jejich webů. Jeden zdroj = stovky prodejen. Říká, že řetězec pivo vede, ne že je v konkrétní prodejně."""
import re, time
from spolecne import bez, nacti, stahni, uloz
from vytez import cisti, objem, radky, seznam, vzory

B, G = "https://www.billa.cz/produkty/", "https://www.globus.cz/globus/hypermarket/cela-nabidka/napoje/pivo/"
ZDROJE = [("Billa", B + x, 0) for x in ("ale-ipa-neipa-apa-2500", "lezaky-do-12-2482", "specialy-2502", "specialy-2499", "polotmava-2498", "cerna-a-polotmava-2496", "psenicna-a-kvasnicova-2503", "vycepni-do-10-2488", "pivo-2481")] + \
         [("Globus", G + x, r) for x, r in (("ipa-ale-a-specialy", 0), ("tmave-a-polotmave-pivo", 0), ("psenicne-a-kvasnicove-pivo", 0), ("lezaky", 0), ("pivo-z-regionu", 1))]


def hlavni():
    V, o = vzory(seznam()), {}
    for ret, u, region in ZDROJE:
        pred = None
        for s in range(1, 9):
            r = stahni(u + (f"?page={s}" if s > 1 else ""), 1.5)
            if not r: break
            R = radky(r[1]); nalez = []
            for i, x in enumerate(R):
                if not 6 < len(x) < 90 or "•" in x or re.search(r"(?i)nealko|kč|víno|likér|chips|recept", x): continue
                k = next((k for k, zn, v, _ in V if v.search(x)), None)
                if not k: continue
                c = re.search(r"(?<!\d)(\d{2,3})(?:[.,| ]+(\d{2}))?(?: \| | Kč|$)", " | ".join(y for y in R[i + 1:i + 6] if "100 ml" not in y and "%" not in y and y != "18+"))
                nalez.append((ret, k, cisti(x), int(c[1]) if c and 9 < int(c[1]) < 300 else 0, region, objem(x, " | ".join(y for y in R[i + 1:i + 4] if "100 ml" not in y))))
            if not nalez or nalez == pred: break
            pred = nalez
            for z in nalez: o.setdefault((z[0], z[1], bez(z[2])), z)
    # Albert: seznam minipivovarů s výběrem "dle lokality prodejny"
    mistni, r = set(), stahni("https://www.albert.cz/chci-jist-lepe/minipivovary")
    if r:
        for x in radky(r[1]):
            if len(x) > 90: continue
            k = next((k for k, zn, v, _ in V if v.search(x)), None) or next((k for t, k in (("Podorlický", "rychnovsky"), ("Rudohor", "rudohor")) if t in x), None)
            if k: mistni.add(("Albert", k))
    stara = nacti("retezce.json") or {}
    mistni = sorted(mistni) if len(mistni) > 8 else stara.get("mistni", [])
    print("místní výběr:", len(mistni), [k for _, k in mistni])
    # Když web řetězce vypadne nebo vrátí zlomek, platí jeho poslední známý sortiment
    for ret in {z[0] for z in ZDROJE}:
        byl = [z for z in stara.get("piva", []) if z[0] == ret]
        if sum(k[0] == ret for k in o) < .5 * len(byl):
            print("POZOR:", ret, "vrátil málo piv, nechávám předchozí sortiment")
            for z in byl: o.setdefault((z[0], z[1], bez(z[2])), tuple(z))
    if o: uloz("retezce.json", {"cas": int(time.time()), "piva": sorted(o.values()), "mistni": mistni})
    print(len(o), "piv v sortimentu řetězců:", [x[:4] + x[5:] for x in o.values()][:70])


if __name__ == "__main__": hlavni()
