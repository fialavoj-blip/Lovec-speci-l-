"""Celý sběr, s přepínačem --sklad jen rychlé obnovení skladu a regálu. Když jeden zdroj selže, použijí se jeho poslední data; model hlídá, že výsledek není podezřele malý."""
import datetime, subprocess, sys
from pathlib import Path
Z = Path(__file__).resolve().parent
kroky = (["osm.py", "svaz.py", "hospody.py"] if datetime.date.today().weekday() == 0 or "--vse" in sys.argv else []) + ["weby.py", "letaky.py", "retezce.py", "albert.py", "regal.py"]
sklad = "--sklad" in sys.argv
if sklad: kroky = ["weby.py", "regal.py"]
if (Z.parent / ".eshopy").exists(): kroky.append("eshopy.py")      # rychlé obnovení toho, co noční průchod našel skladem
for k in kroky:
    r = subprocess.run([sys.executable, Z / k] + (["--jen-sklad", "--minut", "12"] if k == "eshopy.py" else ["--sklad"] if sklad else []))
    if r.returncode: print("POZOR:", k, "selhal, zůstávají stará data", flush=True)
for k in ("vytez.py", "pamet.py", "rozvoz.py", "model.py", "zkouska.py"):
    subprocess.run([sys.executable, Z / k], check=True)
