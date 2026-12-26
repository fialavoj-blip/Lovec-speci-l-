"""Jedno pivo, jeden název. Každý obchod píše totéž pivo jinak ("Clock Twist 14°", "Clock 14° Twist American Red IPA"),
bez sloučení by se počítalo jako různá piva a každý jiný zápis by vypadal jako novinka.

Názvy téhož pivovaru spojíme, když mají stejnou (nebo jednu chybějící) stupňovitost a stejné vlastní jméno. Vlastní jméno je to,
co zbude po odečtení pivovaru, stylu, obalu a popisu. Raději nespojit dvě stejná než spojit dvě různá."""
import collections, re
from spolecne import bez

STYL = [("cold", r"cold ipa"), ("wc", r"west ?coast(?: (?:india pale ale|double ipa|ipa|pils\w*|dipa|tipa))?|\bwc(?: ipa)?\b|westcoast(?: ipa)?"), ("ne", r"(?:double |triple |session |imperial )?(?:new ?england(?: india)?(?: pale ale| ipa)?|neipa|\bne ?d?ipa\b|\bne(?:pa|dipa)\b|hazy(?: (?:pale ale|india pale ale|double ipa|ipa|dipa))?)"),
        ("red", r"(?:american |irish )?red (?:ipa|ale|india pale ale)"), ("black", r"black ipa|black india pale ale|cascadian dark ale"), ("stout", r"(?:russian |american |irish |dry |milk |oatmeal |pastry |imperial |coffee |double )*stout|\bris\b"), ("porter", r"(?:baltic |baltsky |imperial |robust )*porter"),
        ("sour", r"(?:fruit(?:ed)? |pastry |double |smoothie )*sour(?: ale)?|kyselac|kysele? pivo|berliner(?: ?weisse)?|gose|lambic|kriek"), ("wild", r"wild ale"), ("wit", r"witbier|wit\b|blanche|weizen\w*|hefeweizen|weissbier|psenicn\w+"),
        ("dipa", r"(?:double|imperial) (?:india pale ale|ipa)|\b[dt]ipa\b|triple ipa"), ("apa", r"american pale ale|\bapa\b"), ("ipa", r"(?:american |english |session |brut |hoppy )*(?:india(?:n)? pale (?:ale|lager)|\bipa\b|\bipl\b)"), ("ale", r"(?:summer |winter |golden |amber |english |belgian |blonde? |brown |strong |cream |scotch )*(?:pale )?ale\b|bitter|tripel|dubbel|quadrupel|saison|barley ?wine"),
        ("tm", r"(?:cern\w+|tmav\w+)(?: (?:lezak|special|pivo|vycepni))?"), ("pt", r"(?:polotmav\w+|jantarov\w+|granat\w*|viden\w+|vienna|rezan\w+|marzen)(?: (?:lezak|special|pivo|lager))?"), ("ls", r"(?:svetl\w+ )?(?:lezak|special|vycepni|lager|pils\w*|pilsner)(?: pivo)?|svetl\w+")]
STYL = [(k, re.compile(r"\b" + p if not p.startswith("\\b") else p)) for k, p in STYL]
POPIS = set("nefiltrovane nefiltrovany nefiltrovana nefiltr nepasterizovane nepasterizovany nepasterovany pasterizovane kvasnicovy kvasnicove kvasnicak premium bohemian cesky ceske ceska pravy special speciál pivo pivni piva craft beer brew brewery pivovar pivovary rodinny minipivovar od edition edice limitovana limited novinka akce new nove novy american irish english czech bezlepkove bezlepkovy gluten free sklo plech plechovka lahev lahvove can bottle pet alk vol epm plato stupnu stupnovy ks obj vinoteka pivoteka lahvarna pivovaru oldschool old school style styl svrchne spodne kvasene chmeleny studena za dry hopped ddh tdh sdh single hop double india pale lager with and the of w ve se na pro".split())
CHMEL = set("citra mosaic simcoe galaxy nelson sauvin amarillo cascade centennial chinook columbus ekuanot el dorado idaho 7 sabro strata talus riwaka motueka nectaron saaz zatecky premiant sladek kazbek harmonie vital azacca enigma eclipse vic secret krush hbc 586 1019 loral cashmere magnum hallertau blanc mandarina bavaria malina visen boruvka merunka mango marakuja maracuja passion fruit guava ananas pineapple peach broskev jahoda jahoda ostruzina rybiz raspberry strawberry cherry blueberry blackcurrant black currant coconut kokos vanilla vanilka coffee kava kakao cacao chocolate cokolada lactose laktoza orange pomeranc grapefruit lime limetka lemon citron".split())


def rozeber(nazev, pivovar):
    """-> (stupňovitost nebo None, vlastní jméno jako množina slov, množina stylů, číslo dílu/ročník)"""
    t = bez(nazev); t = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", t)
    s = re.search(r"(?<![\d.,])(\d{1,2})(?:[.,]\d)?\s*(?:°|˚|º|stup\w*|plato)", t)
    dil = set(re.findall(r"#\s*0*(\d+)", t)); rok = set(re.findall(r"\b20[12]\d\b", t))
    t = re.sub(r"#\s*\d+|\b20[12]\d\b|\d{1,2}(?:[.,]\d)?\s*(?:°|˚|º|stup\w*|plato)|\d+[.,]\d+|%", " ", t)
    for w in sorted({w for w in re.split(r"[^a-z0-9]+", bez(pivovar)) if len(w) > 2}, key=len, reverse=True): t = re.sub(rf"\b{re.escape(w[:max(4, len(w) - 2)])}\w{{0,4}}\b", " ", t)
    t = re.sub(r"[^a-z0-9ø]+", " ", t.replace("'", "").replace("’", "")); styly = set()
    for k, r in STYL:
        t, n = r.subn(" ", t)
        if n: styly.add(k)
    j = frozenset(w for w in t.split() if w not in POPIS and (len(w) > 1 or w.isdigit()) and not (w.isdigit() and int(w) == 0))
    return int(s[1]) if s else None, j, frozenset(styly), (frozenset(dil), frozenset(rok))


OBECNE = {"ls", "ipa", "ale"}      # "IPA" se snese s "West Coast IPA", ale West Coast se nesnese s Cold


def totez(a, b):
    if a[0] and b[0] and a[0] != b[0]: return False
    if a[3][0] != b[3][0] or a[3][1] and b[3][1] and a[3][1] != b[3][1]: return False
    x, y = a[2] - OBECNE, b[2] - OBECNE
    if x and y and not x & y: return False
    if ("ls" in a[2]) != ("ls" in b[2]) and a[2] and b[2] and not a[2] & b[2]: return False      # ležák není ale
    if a[1] and b[1]:
        if a[1] == b[1]: return True
        m, v = sorted((a[1], b[1]), key=len)
        if m < v and not m <= CHMEL and v - m <= CHMEL: return True
        # překlep nebo jiná koncovka v jednom slově
        d1, d2 = a[1] - b[1], b[1] - a[1]
        if len(d1) == len(d2) == 1:
            p, q = min(d1), min(d2)
            return len(p) > 5 and len(q) > 5 and p[:max(5, min(len(p), len(q)) - 2)] == q[:max(5, min(len(p), len(q)) - 2)]
        return "".join(sorted(a[1])) == "".join(sorted(b[1]))
    if a[1] or b[1]: return False
    return a[0] is not None and a[0] == b[0] and (a[2] == b[2] or bool(x and x == y))


def skore(n, kolikrat):
    return (3 if re.search(r"\d\s?°", n) else 0) + (2 if bez(n) != n.lower() else 0) + min(3, kolikrat) + (1 if 14 <= len(n) <= 46 else -1 if len(n) > 60 else 0) - (2 if re.search(r" 0$|\s[-–,]\s|,$", n) else 0) - (1 if n.isupper() else 0)


def uprav(n):
    n = re.sub(r"\s+0$|\s*[-–,]\s*$", "", n); n = re.sub(r"(\d)\s+°", r"\1°", n); n = re.sub(r"\s*\|\s*", " ", n)
    n = re.sub(r"^(\S+(?: \S+){0,2}?)\s*[-–,:]\s+", r"\1 ", n)
    return re.sub(r"\s+", " ", n).strip()


def slouci(nazvy, pivovary):
    """nazvy: [(klíč pivovaru, název)] i s opakováním -> {(klíč, název): společný název}"""
    c, o = collections.Counter(nazvy), {}
    podle = collections.defaultdict(list)
    for k, n in c: podle[k].append(n)
    for k, L in podle.items():
        R = {n: rozeber(n, pivovary.get(k, k)) for n in L}; sk = []
        # nejdřív názvy se stupňovitostí; bez ní se název přidá, jen když sedí na jedinou skupinu
        for n in sorted((n for n in L if R[n][0]), key=lambda n: (-c[k, n], n)):
            g = next((g for g in sk if all(totez(R[n], R[m]) for m in g)), None)
            g.append(n) if g else sk.append([n])
        for n in sorted(n for n in L if not R[n][0]):
            g = [g for g in sk if all(totez(R[n], R[m]) for m in g)]
            g[0].append(n) if len(g) == 1 else sk.append([n])
        for g in sk:
            j = uprav(max(g, key=lambda n: (skore(n, c[k, n]), -len(n), n)))
            for n in g: o[k, n] = j
    return o


if __name__ == "__main__":
    P = "Clock"; T = lambda a, b, p=P: totez(rozeber(a, p), rozeber(b, p))
    ano = [("Clock Twist 14°", "Clock 14° Twist American Red IPA", P), ("Clock Zima NEIPA 13°", "Clock 13° Zima New England IPA", P), ("Falkon 15° All-In Talus Hazy IPA", "Falkon All-In Talus 15°", "Falkon"), ("Permon 8° Tropical Fruit Sour", "Permon Tropical Fruit Sour (guave-marakuja-mango) 8° 0", "Permon"),
           ("Chroust - Štědrá Westka 14° WC IPA", "Chroust, Štědrá Westka 14° 0", "Chroust"), ("Raven Cold Christmas Cold IPA 16°", "Raven 16° Cold Christmas IPA", "Raven"), ("Wild Creatures - Velvet Evolution 2024 Wild Ale 15°", "Wild-Creatures 15° Velvet Evolution 2024", "Wild Creatures"), ("Zichovec Ježíšek Double IPA 18°", "Ježíšek 18° - oldschool double india pale ale od pivovaru Zichovec", "Zichovec")]
    ne = [("Raven Christmas IPA West Coast IPA 16°", "Raven Cold Christmas Cold IPA 16°", "Raven"), ("Twinberg - Hoppy Whale #8 13° Hazy IPA", "Twinberg - Hoppy Whale #9 13° Hazy IPA", "Twinberg"), ("Krušnohor New England IPA 15° Malina", "Krušnohor New England IPA 15° Maracuja", "Krušnohor"), ("Únětice 12° světlý ležák", "Únětice 12° tmavý ležák", "Únětice"),
          ("Clock 12° Černá", "Clock 12°", P), ("Regent 12° světlý ležák", "Regent Vánoční 12°", "Regent"), ("Matuška 17° Zlatá raketa IPA", "Matuška 16° Raptor IPA", "Matuška")]
    for a, b, p in ano: print("OK  " if T(a, b, p) else "CHYBA má být totéž", a, "|", b, "" if T(a, b, p) else (rozeber(a, p), rozeber(b, p)))
    for a, b, p in ne: print("OK  " if not T(a, b, p) else "CHYBA má být jiné", a, "|", b)
