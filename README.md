# Lovec speciálů

Appka, která ukáže zajímavá piva a pivovary v okolí a šanci, že je tam opravdu koupíš nebo vypiješ.

## Jak to funguje

1. **Sběrač** (`sbirac/`) denně projde zdroje a uloží vytěžené údaje do `data/`. Spouští ho GitHub Actions (`.github/workflows/sber.yml`).
2. **Model** (`sbirac/model.py`) spojí důkazy a dopočítá místa, kde sortiment neznáme.
3. **Appka** (`app/`) si stáhne `data/app.json`. Poslední verzi má přibalenou i pro chvíle bez připojení.

| Zdroj | Co říká | Skript |
|---|---|---|
| OpenStreetMap | kde jsou pivovary, pivotéky, prodejny nápojů, supermarkety a hospody | `osm.py`, `hospody.py` |
| Weby a e-shopy obchodů | které pivovary a piva prodávají, za kolik a zda jsou skladem | `weby.py`, `vytez.py` |
| Weby pivovarů | kam dodávají | `weby.py`, `vytez.py` |
| Letáky (kupi.cz) | co je v akci ve kterém řetězci a do kdy | `letaky.py` |
| Kaufland Regionalita | regionální výběr podle prodejny | `data/kaufland.json` |
| Pivní deníček, Beershop | doplněk, appka se ptá živě jen na požádání, data se sem neukládají | `app/www/app.js` |

## Model

Logistická regrese se učí z obchodů, jejichž sortiment známe: rozšířenost značky, vzdálenost pivovaru, velikost sortimentu. Ověřuje se vždy na obchodě, který při učení neviděla. Poslední výsledek je v `data/overeni.json`.

Meze: ověření měří shodu s webem obchodu, ne s regálem. Síla jednotlivých důkazů (`SILA` v `model.py`) je zatím předpoklad.

## Spuštění

```bash
pip install numpy && python sbirac/spust.py --vse
```

Testy: `node app/test/unit.js`, `node app/test/watch.js` (potřebují Playwright). APK: `app/build.sh`. Podpisový klíč `key.jks` a heslo `key.pass` do repository nepatří.

## Pravidla sběru

Sběrač se představuje jako `LovecSpecialuBot`, ctí `robots.txt`, mezi dotazy na stejný web čeká aspoň sekundu a ukládá jen vytěžené údaje, ne stránky.

Data z mapy © přispěvatelé OpenStreetMap, licence [ODbL](https://opendatacommons.org/licenses/odbl/).
