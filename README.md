# Lovec speciálů

Appka, která ukáže zajímavá piva a pivovary v okolí a šanci, že je tam opravdu koupíš nebo vypiješ.

## Jak to funguje

1. **Sběrač** (`sbirac/`) denně projde zdroje a uloží vytěžené údaje do `data/`. Spouští ho GitHub Actions (`.github/workflows/sber.yml`).
2. **Model** (`sbirac/model.py`) spojí důkazy a dopočítá místa, kde sortiment neznáme.
3. **Appka** (`app/`) si při otevření stáhne `data/app.json`, nejvýš jednou za 6 hodin. Bez připojení použije naposledy stažená data, při úplně prvním spuštění přibalená. Stará data sama snižují šance a od tří dnů na ně appka upozorní.

| Zdroj | Co říká | Skript |
|---|---|---|
| OpenStreetMap | kde jsou pivovary, pivotéky, prodejny nápojů, supermarkety a hospody | `osm.py`, `hospody.py` |
| Svaz minipivovarů (minipivo.cz) | pivovary, které v mapě chybí nebo nejsou označené | `svaz.py` |
| Weby pivovarů | zda pivovar ještě funguje: web žije a mluví o pivu; jinak nižší šance „přímo v pivovaru“ | `vytez.py` |
| OpenStreetMap | obce a čtvrti pro výběr místa, spouští se ručně | `obce.py` |
| Celé e-shopy (v noci, produkt po produktu) | co je opravdu skladem a zda obchod přiznává i vyprodané | `eshopy.py` |
| Weby a e-shopy obchodů | které pivovary a piva prodávají, za kolik a zda jsou skladem | `weby.py`, `vytez.py` |
| Weby pivovarů | kam dodávají | `weby.py`, `vytez.py` |
| Beershop | skutečné počty kusů na prodejnách Praha a Brno | `regal.py` |
| Sortiment řetězců | co stále vede Billa a Globus, které minipivovary Albert odebírá | `retezce.py` |
| Weby prodejen Albertu | která prodejna má „Výběr z českých minipivovarů“ | `albert.py` |
| Weby pivovarů | které konkrétní prodejny řetězců pivovar jmenuje, z toho i měřítko pro ostatní | `rozvoz.py` |
| Weby hospod | co hospoda uvádí na čepu | `hospody.py`, `weby.py` |
| Letáky (kupi.cz) | co je v akci ve kterém řetězci a do kdy | `letaky.py` |
| Kaufland Regionalita | regionální výběr podle prodejny | `data/kaufland.json` |
| Pivní deníček | doplněk, appka se ptá živě jen na požádání, data se sem neukládají | `app/www/app.js` |

## Model

- **Důkazy** se spojují jako P = 1 − součin(1 − pᵢ). **Skoro jistě** smí appka říct jen u zdroje, který doložil aspoň 90 % (`pamet.py`), všechno ostatní je **Možná**. Naměřené jsou: regál a web obchodu (kolik z uvedeného je opravdu k mání), odběratelé z webů pivovarů (kolikrát je potvrdí web obchodu) a dosah regionálních piv v řetězcích podle vzdálenosti (z krajských seznamů Kauflandu). Podíl Albertů, které místní pivovar opravdu zásobuje, se měří na pivovarech se zveřejněným seznamem prodejen (`dosah_albertu`); rozhoduje hlavně to, kolikátá nejbližší prodejna to pro pivovar je, a až potom kilometry. Albert jmenuje jen 23 ze 60 dodavatelů, zbylé odhaduje `dodavatele_albertu`. Ruční opravy (chybějící a zavřené pivovary, potvrzení z místa) jsou v `data/doplnky.json`. Leták, mapa, vlastní pivovar a síla přímo jmenované prodejny jsou zatím předpoklad (`SILA` v `model.py`).
- **Naučený odhad** pro místa bez známé nabídky (`jadro_modelu.py`): rozšířenost značky, obliba v okolí a vzdálenost pivovaru. Součet šancí odpovídá velikosti sortimentu, kterou u neznámého obchodu bereme ze skutečných rozdělení.

Zkoušky běží při každém sběru, výsledek je v `data/overeni.json` a appka ho ukazuje v „Jak to vím?“:

1. **Naslepo:** schovaný obchod předpovíme jen z polohy a typu, bez znalosti velikosti sortimentu.
2. **Regál:** tip pro prodejny Beershopu bez jejich dat proti skutečným počtům kusů.
3. **Nejbližší pivotéka:** hledám konkrétní pivovar a mám jeden pokus. „Podle appky“ je podíl uvedeného, co je opravdu k mání; nejbližší obchod se násobí stejně.
4. **Případy z terénu** (`sbirac/zkouska.py`): co se ukázalo jako chyba, nesmí se vrátit.
5. **Každý den:** předpověď konkrétních piv proti dalšímu sběru, `data/historie.json`.

Meze: naslepo model nepozná, který z neznámých obchodů je lepší. Regál známe jen u dvou prodejen jedné sítě. U Albertu známe seznamy prodejen jen od několika pivovarů a ty se mezi sebou hodně liší. Pro hospody měřítko chybí.

## Hlášení

Měli a Neměli zůstávají v telefonu a upravují šanci na místě a slaběji v celém řetězci. „Poslat hlášení“ v záložce Hlídání předá textový výpis systémovému sdílení. Řádek `MĚLI | pivo | místo | id | tip 50 % | datum` stačí k porovnání předpovědi se skutečností. Hodnocení piv appka nedělá, od toho je Untappd.

## Sdílení

„Sdílet“ v detailu, u seznamu i u hledání předá systému čitelný text: pivo, místa s adresou, jistotu a u detailu odkaz do mapy (`app/www/sdileni.js`). Vzdálenosti v něm nejsou, protože by z nich šlo dopočítat, kde člověk stojí; obec nebo čtvrť, kolem které se hledalo, tam u seznamu je.

## Poloha

`Kde.java` nenechá člověka čekat: poslední známou polohu do 2 hodin ukáže hned a zpřesní ji na pozadí, jinak se ozve do 12 s a hledá dál, celkem minutu. Stav polohy v telefonu (zdroje, povolení, poslední pokus, bez souřadnic) je dole v záložce Hlídání a v hlášení na řádku `POLOHA`.

## Upozornění

Společný strop (`Moves.allow`): nejvýš 3 denně, běžné tipy nejvýš 2 s rozestupem 2 hodin, zbytek patří hledaným pivům.

- **Denní tip** (`Watch.java`): nejvýš jeden denně odpoledne, pro místo posledního použití appky.
- **Připomeň mi, až budu poblíž**: pivo nebo pivovar z detailu, z hledání, nebo sdílením textu z jiné appky (Untappd). Appka předá Androidu místa, kde ho nejspíš mají; do 1,5 km se ozve i za jízdy, totéž nejdřív za tři dny.
- **Všimni si, kde jsem** (`Here.java`): dobrovolné, vyžaduje polohu „Povolit vždy“. Zhruba po čtvrthodině zjistí přibližnou polohu bez GPS. Tip pošle, až když se člověk zastaví, do 3 km, mezi 10. a 21. hodinou, nejvýš dvakrát denně a na stejném místě nejvýš jednou týdně. Poloha zůstává v telefonu.

## Spuštění

```bash
pip install numpy && python sbirac/spust.py --vse
```

Testy: `for t in unit poloha here watch how hlaseni misto doba prani zamereni verze jistota sdileni; do node app/test/$t.js; done` (potřebují Playwright), `app/test/MovesTest.java` a `app/test/android/spust.sh` (poloha na knihovnách Androidu, potřebuje Maven). APK: `app/build.sh`. Podpisový klíč `key.jks` a heslo `key.pass` do repository nepatří.

## Vydání nové verze

Appka při otevření, nejvýš jednou za hodinu, čte `verze.json` a nabídne stažení `apk/lovec-specialu.apk`. Vydává se skriptem `app/vydej.sh`. APK musí být podepsané stále stejným klíčem, jinak ho Android odmítne nainstalovat přes starou verzi.

## Vzkaz do appky

`./vzkaz.sh "Text" 24` ukáže nahoře v appce krátký vzkaz, tady na 24 hodin.

## Pravidla sběru

Sběrač se představuje jako `LovecSpecialuBot`, ctí `robots.txt`, mezi dotazy na stejný web čeká aspoň sekundu a ukládá jen vytěžené údaje, ne stránky.

Weby, které roboty odmítají nebo je zakazují v podmínkách (Tesco, Makro, Kaufland, BeerGeek, Wolt), sběrač vynechává.

Untappd: stránky zakazují roboty, proto je appka nečte. Napojení na účet (seznam přání, vypitá piva) by šlo jen přes oficiální API s přiděleným klíčem; podmínky zakazují stavět z dat vlastní databázi a vyžadují mazání mezipaměti do 24 hodin.

Data z mapy © přispěvatelé OpenStreetMap, licence [ODbL](https://opendatacommons.org/licenses/odbl/).
