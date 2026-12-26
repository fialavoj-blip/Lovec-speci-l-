"""Co pivovar píše sám o sobě: která piva vaří, co má na čepu nebo skladem a kdy má otevřeno."""
import collections, datetime, json, re
from spolecne import bez
from kanon import rozeber, uprav
from vytez import CENA, NENI, SKLAD, cisti, objem, radky

ST = re.compile(r"(?<![\d.,])(\d{1,2})(?:[.,]\d)?\s*(?:°|˚|º)(?!\s*[CcFf]\b)")
CEP = re.compile(r"(?i)\bna čepu|točíme|čepujeme|právě teče|na pípě|aktuálně (?:na|v)|dnes na|teče u nás|on tap")
KONEC_CEPU = re.compile(r"(?i)^(kontakt|jídeln|menu|předkrm|polévk|hlavní jíd|nealko|víno|rezervac|o nás|e-?shop)")
SUM = re.compile(r"(?i)°\s*c\b|nealko|bezalko|teplot|skladuj|plato|otevř|hodin|\d{1,2}:\d\d|https?:|@|\btel\b|adresa|rezerv|dárk|poukaz|sklenic|půllitr|tričk|sada|balíček|etiket|\bkeg\b|\bsud\b|\d+ ?ks\b|množství|quantity|ročník|epm|oblíbené|degusta|exkurz|festival|mix|akce |soutěž|medail|cen[ay] |\bl\b.*\bl\b|polév|guláš|svíčkov|kuře|vepř|hověz|sýr|omáčk|marinovan|steak|burger|žebr|kolen|nakládan|klobás")
NEVLASTNI = set("epm alk ibu obj stupen stupnu stupne pivo piva nabidka aktualni sklad kus cena vice detail typ ebc horkost barva obsah alkoholu extrakt puvodni mladiny".split())


def piva(stranky, p):
    """-> [[název, druh, cena, objem]]; druh 3 = skladem v e-shopu pivovaru, 2 = na čepu, 1 = v nabídce, 0 = vyprodáno"""
    o = {}
    for u, h in stranky:
        R = [r for r in radky(h) if len(r) < 200]; cep = -99
        url_cep = bool(re.search(r"cep|toci|tap|pivni-listek", bez(u)))
        for i, r in enumerate(R):
            if CEP.search(r): cep = i
            elif KONEC_CEPU.search(r): cep = -99
            m = ST.search(r)
            if not m or not 7 <= int(m[1]) <= 32 or not 5 < len(r) < 78 or SUM.search(r) or len(r.split()) > 10 or re.search(r"[.!?:;]$|[.!?] [A-ZÁ-Ž]", r) or len(ST.findall(r)) > 1: continue
            n = cisti(re.sub(r"(?i)\s*[-–|(]?\s*(?:alk\.?|abv|obj\.?|epm|ibu)\b.*$", "", r)); n = re.sub(r"^[\W_]+|^\d+\s*[.)x]\s+", "", n)
            n = re.sub(r"(?i)^(?:(?:aktuálně |právě |stále |nyní )?(?:na čepu|čepujeme|točíme|ujeme|zraje|teče|nově|novinka|naše|náš|tank \d+)\s*[-–:]?\s*(?:pivo\b)?\s*)+", "", n)
            if re.search(r"(?i)čepova|čepuj|na čepu|sez[oó]n[ěyu]|\bnaše\b|\bnáš\b|k obědu|zraje|nabíd|v prodeji|prodejn|\bu nás\b|\bjsme\b|\bje\b|\bjsou\b|\bpro\b|poslední|\bvar\b|várk", n): continue
            if not ST.search(n): continue
            st, j, sty, _ = rozeber(n, p["n"])
            j = {w for w in j if w not in NEVLASTNI and not w.isdigit()}
            if not j and not sty or any(len(w) > 22 for w in n.split()): continue
            okoli = " | ".join(R[i + 1:i + 8])
            d = 0 if NENI.search(okoli) else 3 if SKLAD.search(okoli) and re.search(r"(?i)košík|skladem", okoli) else 2 if i - cep < 26 or url_cep else 1
            c = CENA.search(okoli) if d in (0, 3) else None
            k = bez(n); s = o.get(k)
            if not s or d and d > s[1] or s[1] == 1 and d == 0: o[k] = [n, d, int(c[1]) if c else 0, objem(r, " | ".join(R[i + 1:i + 4]))]
    return list(o.values())[:60]


DNY = [("Mo", r"po(?:nděl[íi]?)?"), ("Tu", r"[úu]t(?:erý|ery)?"), ("We", r"st(?:řed[ay]|reda)?"), ("Th", r"[čc]t(?:vrtek)?"), ("Fr", r"p[áa](?:tek)?"), ("Sa", r"so(?:bota)?"), ("Su", r"ne(?:děle|dele)?")]
DEN = "(?:" + "|".join(d for _, d in DNY) + r")\b\.?"
CAS = r"(\d{1,2})(?:[:.](\d\d))?\s*(?:h\b\.?|hod\w*\.?)?\s*(?:[-–—]|až|do)\s*(\d{1,2})(?:[:.](\d\d))?(?!\d|\s*(?:Kč|let|osob|°|%|\.\s*\d))"
RAD = re.compile(rf"(?i)\b({DEN})(?:\s*(?:[-–—,+]|až|a)\s*({DEN}))?\s*:?\s*(?:od\s*)?(?:{CAS}|(zavřeno|zavreno|closed))")
KOD = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]


def den(x): return next((k for k, r in DNY if re.fullmatch(rf"(?i){r}\.?", x.strip())), None)


def sloz(W):
    """{den: 'HH:MM-HH:MM' nebo 'off'} -> zápis OpenStreetMap"""
    o, i = [], 0
    while i < 7:
        k = KOD[i]
        if k not in W: i += 1; continue
        j = i
        while j + 1 < 7 and W.get(KOD[j + 1]) == W[k]: j += 1
        o.append((KOD[i] + ("-" + KOD[j] if j > i else "")) + " " + W[k]); i = j + 1
    return "; ".join(o)


def z_jsonld(h):
    for b in re.findall(r"(?is)<script[^>]+ld\+json[^>]*>(.*?)</script>", h):
        W = {}
        for m in re.finditer(r"\{[^{}]*\"dayOfWeek\"[^{}]*\}", b):
            s = m[0]; a, z = re.search(r'"opens"\s*:\s*"(\d\d?:\d\d)', s), re.search(r'"closes"\s*:\s*"(\d\d?:\d\d)', s)
            if not a or not z or a[1] == z[1] or "validFrom" in s: continue
            for d in re.findall(r"(Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day", s): W[{"Mon": "Mo", "Tues": "Tu", "Wednes": "We", "Thurs": "Th", "Fri": "Fr", "Satur": "Sa", "Sun": "Su"}[d]] = f"{a[1]:0>5}-{z[1]:0>5}"
        if len(W) >= 2: return sloz(W)
        m = re.search(r'"openingHours"\s*:\s*(\[[^\]]*\]|"[^"]*")', b)
        if m:
            t = "; ".join(re.findall(r'"((?:Mo|Tu|We|Th|Fr|Sa|Su)[^"]*\d\d:\d\d-\d\d:\d\d[^"]*)"', m[1] if m[1][0] == "[" else "[" + m[1] + "]"))
            if t: return t
    return None


VYCEP = re.compile(r"(?i)restaurac|pivnic|hospod|hostin|výčep|nálevn|\bbar\b|\bpub\b|taproom|šenk")
JINE = re.compile(r"(?i)prohlídk|exkurz|recepc|wellness|lázn|koupel|sauna|e-?shop|kancelář|sekretari|volejte|objednáv|rozvoz|infolin|infocentr|muze|zámek|kuchyn|pekárn|kavárn|cukrárn|snídan|menu|velikono|vánoc|silvestr|\b24\. ?12|prázdnin|leden|únor|březen|duben|květen|červen|srpen|září|říjen|listopad|prosinec|sezón")
KAZDY = re.compile(rf"(?i)(?:každý den|denně|nonstop každý den)\s*:?\s*(?:od\s*)?{CAS}|{CAS}\s*(?:hod\w*\.?\s*)?(?:každý den|denně)")


def rozvrhy(text):
    """Všechny týdenní rozvrhy v textu: [(zápis, kontext před ním, má vlastní nadpis)]"""
    text = re.sub(rf"(?i)\b({DEN})\s*:?\s*\n+\s*(?=(?:od )?\d|zav)", r"\1 ", text); o, W, zac, kon = [], {}, 0, -999
    def uloz_():
        if len(W) >= 4 and any(v != "off" for v in W.values()): o.append((sloz(W | {d: "off" for d in KOD if d not in W}), text[max(0, zac - 160):zac]))
    for m in RAD.finditer(text):
        a, b = den(m[1]), den(m[2]) if m[2] else None
        if not a: continue
        if m[7]: v = "off"
        else:
            x, y = int(m[3]), int(m[5])
            if x > 24 or y > 24 or x == y or int(m[4] or 0) > 59 or int(m[6] or 0) > 59: continue
            v = f"{x:02d}:{m[4] or '00'}-{y:02d}:{m[6] or '00'}"
        spoj = m[0][len(m[1]):m[0].find(m[2], len(m[1]))] if b else ""
        L = [a] if not b else [a, b] if re.search(r"(?i),|\+|\ba\b", spoj) else [KOD[(KOD.index(a) + q) % 7] for q in range((KOD.index(b) - KOD.index(a)) % 7 + 1)]
        if m.start() - kon > 90 or any(d in W for d in L): uloz_(); W, zac = {}, m.start()
        for d in L: W.setdefault(d, v)
        kon = m.end()
    uloz_()
    for m in KAZDY.finditer(text):
        g = [q for q in m.groups()]; g = g[:4] if g[0] else g[4:8]
        if g[0] and int(g[0]) <= 24 and int(g[2]) <= 24 and g[0] != g[2]: o.append((f"Mo-Su {int(g[0]):02d}:{g[1] or '00'}-{int(g[2]):02d}:{g[3] or '00'}", text[max(0, m.start() - 160):m.start()]))
    return o


def oteviracka(stranky):
    """Otevírací doba výčepu z webu. Web často uvádí víc rozvrhů (výčep, prodejna, prohlídky); bereme ten u výčepu, jinak jediný možný"""
    for _, h in stranky:
        z = z_jsonld(h)
        if z: return z
    body = collections.Counter(); stran = collections.defaultdict(set)
    for u, h in stranky:
        for z, k in rozvrhy("\n".join(radky(h))):
            blizko = k[-70:]
            if JINE.search(blizko) and not VYCEP.search(blizko): continue
            stran[z].add(u); body[z] = max(body[z], (3 if VYCEP.search(blizko) else 0) + (2 if re.search(r"(?i)otev[íi]rac|otevřeno|provozní", k) else 0) + 1)
    if not body: return None
    for z in body: body[z] += min(2, len(stran[z]) - 1)
    L = body.most_common(2)
    return L[0][0] if len(L) == 1 or L[0][1] > L[1][1] else None


def mrizka(oh):
    """Půlhodiny v týdnu, kdy je otevřeno; None, když zápisu nerozumíme"""
    if oh.strip() == "24/7": return set(range(336))
    W = {}
    for r in re.split(r";|(?<=\d\d:\d\d),\s*(?=[A-Z])", oh):
        r = r.strip()
        if not r or r.startswith(("PH", "SH")): continue
        m = re.fullmatch(r"((?:(?:Mo|Tu|We|Th|Fr|Sa|Su|PH)(?:-(?:Mo|Tu|We|Th|Fr|Sa|Su))?\s*,?\s*)*)(off|closed|\d\d?:\d\d-\d\d?:\d\d(?:\s*,\s*\d\d?:\d\d-\d\d?:\d\d)*)", r)
        if not m: return None
        dny = set() if m[1].strip() else set(range(7))
        for d in filter(None, (x.strip() for x in m[1].split(","))):
            a, _, b = d.partition("-")
            if a not in KOD: continue
            i = KOD.index(a); j = KOD.index(b) if b else i
            dny |= {(i + q) % 7 for q in range((j - i) % 7 + 1)}
        for d in dny: W[d] = [] if m[2][0] in "oc" else re.findall(r"(\d\d?):(\d\d)-(\d\d?):(\d\d)", m[2])
    o = set()
    for d, T in W.items():
        for a, b, c, e in T:
            x, y = int(a) * 60 + int(b), int(c) * 60 + int(e)
            if y <= x: y += 1440
            o |= {(d * 48 + t // 30) % 336 for t in range(x, y, 30)}
    return o


def spor(a, b):
    """Dva zdroje si o otevírací době odporují: společná je méně než polovina kratší z nich"""
    x, y = mrizka(a), mrizka(b)
    return bool(x and y) and len(x & y) < .5 * min(len(x), len(y))


MESICE = ["led", "únor", "břez", "dub", "květ", "červn|červen", "červenc", "srp", "září", "říj", "listop", "prosin"]


def cerstvy(stranky, dnes=None):
    """Doložená aktivita za poslední rok: datum v textu, letošní rok ve větě (ne v patičce ©), nebo datum změny stránky či obrázku"""
    dnes = dnes or datetime.date.today(); od = dnes - datetime.timedelta(days=365); do = dnes + datetime.timedelta(days=240)
    T = "\n".join("\n".join(radky(h)) for _, h in stranky)
    for d, m, r in re.findall(r"\b(\d{1,2})\. ?(\d{1,2})\. ?(20\d\d)\b", T):
        try:
            if od <= datetime.date(int(r), int(m), int(d)) <= do: return True
        except ValueError: pass
    for m, r in re.findall(r"(?i)\b(leden|ledna|únor|února|březen|března|duben|dubna|květen|května|červen|června|červenec|července|srpen|srpna|září|říjen|října|listopad|listopadu|prosinec|prosince)\s+(20\d\d)\b", T):
        i = next((i for i, x in enumerate(MESICE) if re.match(x, m.lower())), None)
        if i is not None and od <= datetime.date(int(r), i + 1, 15) <= do: return True
    rok = str(dnes.year) if dnes.month > 2 else rf"(?:{dnes.year}|{dnes.year - 1})"
    if any(re.search(rf"\b{rok}\b", x) and not re.search(r"(?i)©|\(c\)|copyright|práva|created|webdesign|\bby\b", x) for x in T.split("\n")): return True
    mez = f"{od.year}{od.month:02d}"
    return any(mez <= a + b <= f"{do.year}{do.month:02d}" for _, h in stranky for a, b in re.findall(r"(?:dateModified|modified_time|lastmod|uploads)[^0-9]{0,20}(20\d\d)[-/](\d\d)", h))
