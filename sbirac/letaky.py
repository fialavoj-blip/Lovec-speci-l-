"""Letákové akce na pivo podle řetězců (kupi.cz): ukládá jen kdo, co, za kolik a do kdy."""
import datetime, re, time
from spolecne import nacti, stahni, uloz
from vytez import objem, radky, seznam, vzory

RET = r"^(Kaufland|Globus|Lidl|Albert(?: Hypermarket| Supermarket)?|Tesco|BILLA|Penny(?: Market)?|Makro|COOP|Hruška|Norma)$"
MES = None


def hlavni():
    V, o, dnes = vzory(seznam()), {}, datetime.date.today()
    pred = None
    for s in range(1, 13):
        r = stahni("https://www.kupi.cz/slevy/pivo" + (f"?page={s}" if s > 1 else ""), 2)
        if not r: break
        R, kdo = radky(r[1]), None; tady = [x for x in R if x.startswith("Pivo ") and len(x) < 110][2:]
        if not tady or tady == pred: break      # konec výpisu; stránka jen s velkými značkami konec neznamená
        pred = tady
        for i, x in enumerate(R):
            if x.startswith("Pivo ") and len(x) < 110: kdo = x[5:]
            m = re.match(RET, x)
            if not (m and kdo): continue
            k = next((k for k, zn, volny, _ in V if volny.search(kdo)), None)
            if not k: continue
            t = " ".join(R[i:i + 14])
            c, d = re.search(r"(\d+(?:,\d+)?) Kč", t), re.search(r"do \w+ (\d+)\. (\d+)\.", t)
            do = None
            if d:
                rok = dnes.year + (int(d[2]) < dnes.month - 6) - (int(d[2]) > dnes.month + 6)      # v lednu je "do 31. 12." loňský prosinec
                do = datetime.date(rok, int(d[2]), int(d[1])).isoformat()
            ret = {"BILLA": "Billa"}.get(m[1], m[1].split()[0])
            z = (ret, k, kdo)
            if z not in o: o[z] = [ret, k, kdo, float(c[1].replace(",", ".")) if c else 0, do, objem(t)]
    # Když web vrátí zlomek, platí i dřívější akce, které ještě neskončily
    stare = [x for x in (nacti("letaky.json") or {"akce": []})["akce"] if x[4] and x[4] >= dnes.isoformat()]
    if o and len(o) < .5 * len(stare):
        print("POZOR: letáků je málo", len(o), "z", len(stare), "- nechávám i dřívější platné")
        for x in stare: o.setdefault((x[0], x[1], x[2]), x)
    if o: uloz("letaky.json", {"cas": int(time.time()), "akce": sorted(o.values(), key=str)})
    print(len(o), "akcí;", list(o.values())[:12])


if __name__ == "__main__": hlavni()
