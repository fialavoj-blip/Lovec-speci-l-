"""Projde weby pivoték, prodejen nápojů a pivovarů a uloží z nich text vhodný k vytěžení.
Do repository jdou jen vytěžené údaje (dukazy.json), stránky zůstávají v místní mezipaměti."""
import concurrent.futures as cf, hashlib, json, re, sys, time, urllib.parse
from pathlib import Path
from spolecne import bez, nacti, stahni

CACHE = Path(__file__).resolve().parent.parent / ".cache"
OBCHOD = re.compile(r"piv|beer|nabidk|sortiment|sklad|na-?cepu|lahv|plech|produkt|e-?shop|obchod|speci|minipiv|craft|ipa|lezak|stout|sour|category|kategorie")
HOSPODA = re.compile(r"piv|cep|napoj|listek|beer|tap|menu|nabidk|jidel|drink")
PIVOVAR = re.compile(r"kde-?(nas|koup|toci|najd|pivo|sezen|dostan|se)|odber|prodejn|distribu|obchod|koupit|partner|e-?shop|nase-?piv|piva|nabidk|sortiment|hospod|restaurac|kam-|map[ay]|kontakt")
NE = re.compile(r"\.(jpe?g|png|gif|pdf|webp|svg|zip|docx?|mp4|ics)$|kosik|cart|login|prihla|registr|obchodni-podm|gdpr|cookie|blog|aktualit|clan(ek|ky)|novink|recept|mailto:|tel:|javascript:|add-to|[?&](do|sort|order|filter|add)", re.I)
CIZI = re.compile(r"facebook|instagram|google|business\.site|twitter|youtube|tripadvisor|foursquare|firmy\.cz|mapy\.cz|menicka|webnode\.cz/$")


SKLAD = {w for w, p in (nacti("dukazy.json") or {}).get("piva", {}).items() if any(x[3] is not None for x in p)}


def odkazy(zaklad, h, vzor):
    host = urllib.parse.urlsplit(zaklad).netloc.removeprefix("www.")
    o = {}
    for a, popis in re.findall(r'(?is)<a\b[^>]*?href=["\']([^"\'#]+)["\'#][^>]*>(.*?)</a>', h):
        try:
            u = urllib.parse.urljoin(zaklad, a.strip().replace("&amp;", "&"))
            p = urllib.parse.urlsplit(u)
        except ValueError:
            continue
        if p.netloc.removeprefix("www.") != host or NE.search(u):
            continue
        t = bez(urllib.parse.unquote(p.path + "?" + p.query)) + " " + bez(re.sub(r"<[^>]+>", " ", popis))[:80]
        n = len(set(m if isinstance(m, str) else m[0] for m in vzor.findall(t)))
        if n:
            o[u] = max(o.get(u, 0), n * 10 - p.path.count("/") - (3 if p.query else 0))
    return o


def projdi(web, druh, limit):
    """Vrátí seznam [adresa, html] nejslibnějších stránek jednoho webu."""
    f = CACHE / (hashlib.sha1((druh + web).encode()).hexdigest()[:16] + ".json")
    if f.exists() and time.time() - f.stat().st_mtime < (.15 if web in SKLAD else 8 if druh == "hospoda" else 5) * 86400:
        return json.loads(f.read_text())
    vzor, konec = {"pivovar": PIVOVAR, "hospoda": HOSPODA}.get(druh, OBCHOD), time.time() + (110 if limit > 14 else 60 if druh != "hospoda" else 35)
    r = stahni(web)
    if not r:
        return []
    out, fronta, videl = [list(r)], odkazy(*r, vzor), {web, r[0]}
    while fronta and len(out) < limit and time.time() < konec:
        u = max(fronta, key=fronta.get)
        fronta.pop(u)
        if u in videl:
            continue
        videl.add(u)
        x = stahni(u)
        if x:
            out.append(list(x))
            for k, v in odkazy(*x, vzor).items():
                if k not in videl:
                    fronta[k] = max(fronta.get(k, -99), v - 2)
    CACHE.mkdir(exist_ok=True)
    f.write_text(json.dumps(out, ensure_ascii=False))
    return out


def cile():
    c = {}
    for m in nacti("mista.json", []):
        if m["web"] and m["typ"] != "retez" and not CIZI.search(m["web"]):
            c.setdefault((m["web"], "obchod"), 30 if m["typ"] == "pivoteka" else 8)
    for m in nacti("hospody_web.json", []):
        c.setdefault((m["web"], "hospoda"), 5)
    from vytez import seznam
    for p in seznam().values():
        if p["web"] and not CIZI.search(p["web"]):
            c.setdefault((p["web"], "pivovar"), 8)
    return c


if __name__ == "__main__":
    c, t = cile(), time.time()
    if "--sklad" in sys.argv: c = {k: v for k, v in c.items() if k[0] in SKLAD}      # odpolední sběr: jen obchody, které značí sklad
    print(len(c), "webů")
    ok = n = 0
    with cf.ThreadPoolExecutor(64) as ex:
        for r in cf.as_completed([ex.submit(projdi, w, d, l) for (w, d), l in c.items()]):
            try:
                x = r.result()
            except Exception as e:
                print("chyba", e, file=sys.stderr); continue
            ok += bool(x); n += len(x)
    print(ok, "odpovědělo,", n, "stránek,", round(time.time() - t), "s")
