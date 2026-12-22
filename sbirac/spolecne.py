"""Společné: stahování s ohledem na robots.txt, text, názvy pivovarů."""
import gzip, html, json, re, threading, time, unicodedata, urllib.parse, urllib.request, urllib.robotparser, zlib
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
UA = "LovecSpecialuBot/1.0"
_robots, _posledni, _zamek = {}, {}, threading.Lock()


def nacti(jmeno, vychozi=None):
    p = DATA / jmeno
    return json.loads(p.read_text("utf8")) if p.exists() else vychozi


def uloz(jmeno, obsah):
    DATA.mkdir(exist_ok=True)
    (DATA / jmeno).write_text(json.dumps(obsah, ensure_ascii=False, separators=(",", ":"), sort_keys=False), "utf8")


def _get(url, data=None, limit=4_000_000, timeout=20):
    r = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept-Encoding": "gzip, deflate", "Accept-Language": "cs"})
    with urllib.request.urlopen(r, timeout=timeout) as o:
        b = o.read(limit)
        e = o.headers.get("Content-Encoding", "")
        if e == "gzip":
            b = zlib.decompressobj(31).decompress(b)
        elif e == "deflate":
            b = zlib.decompress(b)
        cs = o.headers.get_content_charset()
        if not cs:
            m = re.search(rb'charset=["\']?([\w-]+)', b[:3000])
            cs = m[1].decode() if m else "utf8"
        try:
            return o.geturl(), b.decode(cs, "replace"), o.headers.get_content_type()
        except LookupError:
            return o.geturl(), b.decode("utf8", "replace"), o.headers.get_content_type()


def smim(url):
    h = urllib.parse.urlsplit(url)
    k = f"{h.scheme}://{h.netloc}"
    if k not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            _, t, typ = _get(k + "/robots.txt", timeout=12)
            rp.parse([] if "html" in typ else t.splitlines())
        except urllib.error.HTTPError as e:
            rp.parse(["User-agent: *", "Disallow: /"] if e.code in (401, 403) else [])
        except Exception:
            return False
        _robots[k] = rp
    return _robots[k].can_fetch(UA, url)


def stahni(url, prodleva=1.0, limit=4_000_000):
    """Vrátí (konečná adresa, html), nebo None. Mezi dotazy na tentýž web drží rozestup."""
    if not smim(url):
        return None
    h = urllib.parse.urlsplit(url)
    d = max(prodleva, float(_robots[f"{h.scheme}://{h.netloc}"].crawl_delay(UA) or 0))
    if d > 20:
        return None
    with _zamek:
        ted = time.time()
        kdy = max(ted, _posledni.get(h.netloc, 0) + d)
        _posledni[h.netloc] = kdy
    time.sleep(max(0, kdy - ted))
    try:
        u, t, typ = _get(url, limit=limit)
        return (u, t) if "html" in typ or "xml" in typ or "json" in typ else None
    except Exception:
        return None


def bez(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()


def text(t):
    t = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


OBECNE = re.compile(r"^(minipivovar|mikropivovar|pivovar\w*|pivovarek|restauracni|restaurace|rodinny|mestansky|mestsky|zamecky|klasterni|remeslny|pivo|pivni|hotel|penzion|a\.?s\.?|s\.?r\.?o\.?|spol\.?|brewery|brewing|craft|beer|the|u|na|v|ve|nad|pod|a|sv\.?|svateho|dvur|hostinec|hospoda|akciovy|parostrojni|prvni|novy|nova|stary|stara)$")


def jadro(jmeno):
    """'Pivovar Zichovec s.r.o.' -> 'Zichovec' (výrazná část názvu v původním pravopise)"""
    j = re.sub(r"\b(s\. ?r\. ?o\.|a\. ?s\.|spol\. s.*)$", "", jmeno).strip(" ,-–")
    j = re.sub(r"[\"„“()|]", " ", j)
    w = j.split()
    while w and OBECNE.match(bez(w[0])):
        w.pop(0)
    while w and OBECNE.match(bez(w[-1])):
        w.pop()
    return " ".join(w)


def klic(jmeno):
    return re.sub(r"[^a-z0-9]+", "-", bez(jadro(jmeno) or jmeno)).strip("-")
