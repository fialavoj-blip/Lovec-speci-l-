# Stav projektu

Aktualizováno 26. 12. 2026. Venku je **verze 8.3** (versionCode 83). Rozdělaná je **verze 9.0** ve větvi `verze-9`.

## O co jde
Appka pro Android (a webový náhled) pro milovníka speciálů: ukáže konkrétní piva a pivovary v okolí a šanci, že tam opravdu jsou. Musí být lepší než hledání v mapách a fungovat kdekoliv v ČR bez ručního ladění. Uživatel má Untappd, takže appka nedělá deník ani hodnocení. Autor sám Android nemá, první skutečný tester je jeho kamarád.

**Cíl verze 9.0:** když appka řekne „jdi sem“, pivo tam v 9 z 10 případů je, a je to změřené.

## Jak to drží pohromadě
1. `sbirac/spust.py` běží denně v GitHub Actions (11:23 UTC, `.github/workflows/sber.yml`) a commitne `data/`.
2. Appka si stáhne `data/app.json` z větve `main` (nejvýš jednou za 6 h). **Změna dat nebo modelu se tedy k uživateli dostane bez instalace.** Jen změna v `app/` potřebuje novou verzi.
3. Novou verzi appka pozná z `verze.json`, stáhne `apk/lovec-specialu.apk`, instalaci potvrzuje člověk. APK musí být podepsané stejným klíčem. Klíč v repozitáři není, má ho autor; při práci na vydání ho vlož jako `app/key.jks` a `app/key.pass`.
4. APK se staví bez Gradle (`app/build.sh`: aapt2, javac, d8, apksigner). V emulátoru padá WebView, celá appka se tam spustit nedá; testuje se v prohlížeči (Playwright) s náhražkou `window.Android`.

| Skript | Co dělá |
|---|---|
| `osm.py`, `hospody.py`, `obce.py` | místa z OpenStreetMap (týdně) |
| `svaz.py` | pivovary ze svazu minipivovarů, které mapa nezná; členství = doklad provozu |
| `weby.py` → `vytez.py` | stažení a vytěžení webů obchodů, pivovarů a hospod |
| `domaci.py` | (9.0) piva a otevírací doba z webu pivovaru |
| `kanon.py` | (9.0) jedno pivo = jeden název |
| `pamet.py` | (9.0) spolehlivost každého zdroje a novinky, `data/pamet.json`, `data/historie.json` |
| `rozvoz.py` | konkrétní prodejny řetězců, které pivovary jmenují |
| `retezce.py`, `letaky.py`, `albert.py`, `regal.py` | sortiment, letáky, služby prodejen Albertu, kusy na regálu Beershopu |
| `model.py` | spojí důkazy, spočítá šance, zapíše `data/app.json` |
| `zkouska.py` | pojistky na chyby, které už se staly; selhání zastaví uložení dat |

`data/doplnky.json` jsou ruční opravy faktů: chybějící a zavřené pivovary, správné weby, potvrzení z místa.

## Co je změřené (26. 12. 2026)
| Zdroj | Výsledek | Jak |
|---|---|---|
| Regál Beershopu, 3 a víc kusů | 91–99 % | pivo tam bylo i další den |
| E-shop „skladem“, 12 ze 16 obchodů | 93–96 % po opatrném zprůměrování | totéž |
| Klub malých pivovarů, Pivko domů, Chmelbouda | 57 %, 79 %, 89 % | totéž, proto nejsou „jisté“ |
| Zdroje předem označené jako jisté | **99 % z 1 081 kontrol** | vždy jen s tím, co bylo známo předem |
| Pivo jen vypsané na webu, bez skladu | 28 % po pivech, 16–70 % podle obchodu | obchody, které značí i vyprodané |
| Pivovar uvádí obchod mezi odběrateli | 43 % (69 dvojic) | proti webu obchodu |
| Místní pivovar v Albertu s výběrem minipivovarů | do 40 km 25–28 %, 40–60 km 8–10 %, nad 80 km 0 | 11 pivovarů se seznamem prodejen |
| Naučený odhad neznámého obchodu | AUC 0,91, dobře kalibrovaný | naslepo po obchodech |
| Mapa hospod proti webu hospody | 19 z 21 | |

**Předpoklady (nezměřené):** leták 70 %, sortiment řetězce 50 %, pivo na webu hospody 55 %, pivovar s živým webem 80 %, s otevírací dobou 92 %, bez důkazu provozu 50 %, piva z nabídky pivovaru.

## Rozhodnutí a proč
- „Skoro jistě“ jen u měřených zdrojů nad 90 %, všechno ostatní je „Možná“. Upozornění chodí jen ze skupiny „Skoro jistě“ (u vlastních přání stačí 65 %).
- Šance se spojují jako P = 1 − součin(1 − pᵢ); bez měřeného zdroje nejvýš 85 %.
- Řazení podle ceny jednoho úspěchu (cesta + námaha) / šance, takže jistá pivotéka o kus dál porazí nejistý supermarket za rohem.
- Nejvýš 3 upozornění denně, z toho jedno vyhrazené pro přání.
- Pivní deníček slouží jen jako doplněk na požádání a jako měřítko na vzorku. Data se neukládají, `Crawl-delay` je 20 s.

**Vynechané zdroje:** Untappd (podmínky zakazují stahování i vlastní databázi piv; oficiální API vyžaduje klíč), Tesco, Makro, Wolt, BeerGeek a web Kauflandu (zákaz robotů), Globus po prodejnách (robots.txt), foodora (odmítla robota). Adresář pivnici.cz jen ke kontrole děr, nekopírovat.

## Chyby, ze kterých plyne pojistka
- Raven (Plzeň) svítil v pražských Albertech, protože seznam minipivovarů platil pro všechny prodejny.
- Zvíkov chyběl, protože ho mapa vede jako restauraci. Klášterní pivovary vyřazoval filtr velkopivovaru Klášter.
- Domény několika zavřených pivovarů převzal hazard; kontroluje `vytez.cizi_web`.
- Výpadek webu řetězce smazal jeho sortiment; teď platí poslední známý.
- Obrazovka zjišťování polohy visela bez odpovědi telefonu; má pojistku 18 s.

## Rozdělané: verze 9.0 (větev `verze-9`)
- [x] sloučení názvů, spolehlivost zdrojů, novinky, piva a otevírací doby pivovarů
- [x] appka: Skoro jistě / Možná, nejbližší jistota, novinky, svátky, „Vidím pivo, které tu nemáš“
- [ ] měření pivovarů a hospod proti Pivnímu deníčku (vzorek 88 podniků) a naladění předpokladů
- [ ] opravit testy `unit`, `hlaseni`, `verze` na nové chování, přidat testy nových funkcí
- [ ] obrazovka „Jak to vím?“ podle nových měření
- [ ] druhý denní sběr skladu (odpoledne)
- [ ] vydat 9.0, aktualizovat náhled a složku pro testera

## Nápady na potom
- Vyhodnotit hlášení testera (Hlídání → Poslat hlášení): hlavně supermarkety a hospody, tam měřítko chybí.
- Další otevírací doby pivovarů: bez nich pivovar nemůže být „skoro jistě“.
