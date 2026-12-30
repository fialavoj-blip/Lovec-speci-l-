# Stav projektu

Aktualizováno 30. 12. 2026. Venku je **verze 9.1** (versionCode 91), vše je ve větvi `main`.

## Co přináší 9.1 (zpětná vazba testera z 28. 12. 2026)
1. **Místní pivovary v Albertu.** Obora měla v Táboře jen 25 %, protože podíl zásobovaných prodejen táhla dolů velká města. Teď se počítá podle toho, kolikátá nejbližší prodejna to pro pivovar je (`dosah_albertu`), a vychází 38–52 %. Tester čeká skoro jistotu, tu ale zatím nic nedokládá: web Obory Albert nejmenuje a stránku Albertu se 28. 12. ověřit nepodařilo (403). Rozhodnou hlášení Měli a Neměli z těch tří prodejen.
2. **„Obora: regionální výběr“ v seznamu piv.** Dřív byl pivovar z regionální lednice vidět jen v detailu pivovaru.
3. **Poloha hned, zpřesnění potom** (`Kde.java`). Příčina potíží na telefonu testera **není ověřená**, nejspíš má zapnutou jen GPS. Proto je v záložce Hlídání dole a v hlášení na řádku `POLOHA` vidět, co telefon umí a jak dopadl poslední pokus.
4. **Sdílení** z detailu, ze seznamu i z hledání (`sdileni.js`).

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
| `domaci.py` | piva a otevírací doba z webu pivovaru |
| `kanon.py` | jedno pivo = jeden název |
| `eshopy.py` | celé sortimenty e-shopů přes mapu produktů (v noci) |
| `pamet.py` | spolehlivost každého zdroje a novinky, `data/pamet.json`, `data/historie.json` |
| `rozvoz.py` | konkrétní prodejny řetězců, které pivovary jmenují |
| `retezce.py`, `letaky.py`, `albert.py`, `regal.py` | sortiment, letáky, služby prodejen Albertu, kusy na regálu Beershopu |
| `model.py` | spojí důkazy, spočítá šance, zapíše `data/app.json` |
| `zkouska.py` | pojistky na chyby, které už se staly; selhání zastaví uložení dat |

`data/doplnky.json` jsou ruční opravy faktů: chybějící a zavřené pivovary, správné weby, potvrzení z místa.

## Co je změřené (30. 12. 2026)
| Zdroj | Výsledek | Jak |
|---|---|---|
| Regál Beershopu, 3 a víc kusů | 99 % z 2 250 | pivo tam bylo i další den |
| Poslední dva kusy na regálu | 82 % z 129 | totéž |
| E-shop „skladem“, prověřené obchody, které značí i vyprodané | 97 % z 1 519 | totéž |
| E-shopy, které vyprodané neznačí nebo kolísají | 98 %, ale **nic to nedokazuje** | „skladem“ tam bývá jen tlačítko do košíku |
| Tipy předem označené jako jisté | **98,3 % z 3 364**, sedm dní po sobě 97,0–99,7 % | vždy jen s tím, co bylo známo předem |
| Pivo jen vypsané na webu, bez skladu | 28 % po pivech, 16–70 % podle obchodu | obchody, které značí i vyprodané |
| Pivovar s otevírací dobou a aktivitou za poslední rok | 13 ze 14 žije | Pivní deníček nebo datum na vlastním webu |
| Pivovar bez důkazu provozu | asi 7 z 9, z toho 2 vedené jako zavřené | Pivní deníček |
| Co hospoda uvádí na webu | 8 z 34 (dolní mez) | zápis v Deníčku do 90 dnů |
| Pivo z nabídky pivovaru | 6 z 26, čekali jsme 6,2 | totéž |
| Otevírací doba z webu proti mapě | 94 % shoda | 95 pivovarů |
| Pivovar uvádí obchod mezi odběrateli | 43 % z 69 | proti webu obchodu |
| Místní pivovar v Albertu s výběrem minipivovarů, podle pořadí prodejny od pivovaru | 1.–3. nejbližší 53 %, 4.–10. 39 %, 11.–20. 17 %, 21.–40. 8 %, dál než 80 km 0 | 11 pivovarů se seznamem prodejen; „zásobuje“ neznamená „zrovna stojí v regálu“, proto se násobí ještě předpokladem 70 % |
| Naučený odhad neznámého obchodu | AUC 0,91, dobře kalibrovaný | naslepo po obchodech |

„Bylo tam i další den“ znamená podle skladu obchodu. Fyzicky to nikdo neověřoval, to umí jen hlášení uživatele.

**Předpoklady (nezměřené):** leták 70 %, sortiment řetězce 50 %, prodejna jmenovaná pivovarem 70 %, mapa hospod 50 %. Vzorek z Deníčku je malý (88 podniků), čísla z něj ber s rezervou.

## Rozhodnutí a proč
- „Skoro jistě“ jen u měřených zdrojů nad 90 %, a u e-shopu jen když prokazatelně značí i vyprodané, všechno ostatní je „Možná“. Upozornění chodí jen ze skupiny „Skoro jistě“ (u vlastních přání stačí 65 %).
- Šance se spojují jako P = 1 − součin(1 − pᵢ); bez měřeného zdroje nejvýš 85 %.
- Řazení podle ceny jednoho úspěchu (cesta + námaha) / šance, takže jistá pivotéka o kus dál porazí nejistý supermarket za rohem.
- Nejvýš 3 upozornění denně, z toho jedno vyhrazené pro přání.
- Pivní deníček slouží jen jako doplněk na požádání a jako měřítko na vzorku. Data se neukládají, `Crawl-delay` je 20 s.

**Vynechané zdroje:** Untappd (podmínky zakazují stahování i vlastní databázi piv; oficiální API vyžaduje klíč), Tesco, Makro, Wolt, BeerGeek a web Kauflandu (zákaz robotů), Globus po prodejnách (robots.txt), foodora (odmítla robota). Adresář pivnici.cz jen ke kontrole děr, nekopírovat.

**Hlas appky** (`app/www/texty.js`): věcný, nadhled jen na čtyřech místech, kde si appka dělá legraci ze sebe. Uživatel si vtipy na povel nepřeje.

## Chyby, ze kterých plyne pojistka
- Raven (Plzeň) svítil v pražských Albertech, protože seznam minipivovarů platil pro všechny prodejny.
- Zvíkov chyběl, protože ho mapa vede jako restauraci. Klášterní pivovary vyřazoval filtr velkopivovaru Klášter.
- Domény několika zavřených pivovarů převzal hazard; kontroluje `vytez.cizi_web`.
- Výpadek webu řetězce smazal jeho sortiment; teď platí poslední známý.
- Změna zdroje dat u obchodu není změna sortimentu: `pamet.py` při přechodu na úplný průchod začíná měřit znovu a nic nehlásí jako novinku. Piva se mezi dny porovnávají podle totožnosti (`kanon.totez`), ne podle zápisu.
- Sklad se četl od prvního výskytu názvu na stránce, tedy často z menu nebo z podobných produktů. Teď platí první údaj za skutečným nadpisem (`eshopy.produkt`). Sudy a „na objednání“ nejsou pivo skladem. Po každé opravě čtení zvýšit `eshopy.CTENI`: nejasné stránky se přečtou hned a `pamet.py` změnu nezapočítá obchodu jako chybu.
- Vyprodané se počítá jen u konkrétního piva. Dřív stačila zmínka kdekoliv na webu, a tak se mezi jisté dostal obchod s větou „momentálně není přidána žádná recenze“. Když se změní způsob poznání, zvyšuje se `znaceni` ve `vytez.py` a dřívější maxima přestanou platit.
- Sud se pozná i z objemu v nadpisu a z popisu. Pozor na zápis „0, 5 l“ s mezerou: filtr ho četl jako pětilitr a smazal celý obchod. Po každé úpravě `eshopy.produkt` porovnat, která piva v obchodech ubyla. Pivo, kterému čtení najednou nerozumí, se zkouší znovu hned další noc.
- Letáky končily na první stránce bez menších pivovarů a sběr 29. 12. kvůli tomu spadl na pojistce. Teď se čte až do prázdné stránky, a když web vrátí jen zlomek, zůstávají platné dřívější akce. Do cloudu někdy nevrátí nic (30. 12. znovu 0, platí tedy akce z 29. 12.); až všechny skončí, zůstane jen předpoklad sortimentu řetězců.
- Mapa webu obsahuje i smazané produkty; 404 se odškrtne, jinak se průchod každou noc zasekl na stejném místě.
- Obrazovka zjišťování polohy visela bez odpovědi telefonu; má pojistku 18 s.
- Obora v Táboře svítila stejně slabě jako prodejna uprostřed Prahy. Průměr přes různě velká města není vlastnost prodejny; `zkouska.py` hlídá, že nejbližší prodejny mají výrazně víc než vzdálenější.
- Stránka otevřená ze souboru (`file://`) má v Chromiu občas prázdnou paměť, v pokusu 2 až 5 z 12 otevření, přes webovou adresu ani jednou. Appka v telefonu se otevírá také ze souboru, takže to nejspíš vysvětluje dřívější mizení nastavení. Nastavení a hlášení drží záloha v Androidu, ale „Později“ u nové verze a zavřený vzkaz se můžou ukázat znovu.

## Co běží samo
- `sber.yml`: 11:23 UTC celý sběr, 15:23 UTC jen sklad a regál.
- `eshopy.yml`: 0:17 UTC, až 5 hodin, projde celé e-shopy produkt po produktu (`eshopy.py`). Stav drží mezipaměť GitHubu (`.eshopy`), výsledek `data/eshopy.json`. První průchod spuštěn 26. 12. 2026. Obchod se do „skoro jistě“ dostane, až když má v datech aspoň 3 vyprodaná piva a 15 pozorování s výdrží 90 %.
- `./vzkaz.sh "Text" [hodin]`: krátký vzkaz do appky (od verze 9.0). Repozitář je veřejný, žádná jména.

## Další kroky
1. **E-shopy, stav 30. 12.:** jistých piv v obchodech 801 (28. 12. jich bylo 554). Jisté jsou Domácí pivotéka (Uherské Hradiště), Expres nápoje (Liberec), JASO CC (Brno, dvě prodejny), Pivotéka U Kačera (pivkodomu.cz), Klub malých pivovarů (Plzeň), Pivotéka.cz (Olomouc), Betelné škopek (Brno), TREK Cash & Carry a nově Beer Butik (Brno). **Chmelbouda** 30. 12. z jistých vypadla správně: před Silvestrem se tam za den vyprodalo 13 ze 47 piv, výdrž klesla na 83 %. **Pivní ochutnávka** (Pardubicko) přešla na úplný průchod až při odpoledním sběru, první srovnávací den má proto 30. 12. a vrátit se může 31. 12. po poledním sběru. Mimo jisté zůstává Drink & Wine (vyprodané neznačí) a Pivní maják (13 pozorování, chybí dvě; prodává hlavně sudy). Okolí Barrandova má 151 jistých piv (28. 12. 163), protože se vyprodával Beershop.
   **Rojal: odloženo na příští větší verzi** (rozhodnutí autora 29. 12.). eshop.rojal.cz píše u každého piva kusy zvlášť pro sedm prodejen: Uherský Brod, Uherské Hradiště, Kroměříž, Kyjov, Valašské Meziříčí, Zlín, Opava. Zatím se to nečte a sklad se přisuzuje jen Kyjovu, takže je správně jen „Možná“. V nabídce je asi 20 speciálů, z toho 12 od Nachmelené opice, zbytek jsou ležáky. Přínos: první doklad pro menší města na Moravě, pro Prahu nic.
2. Untappd: **odloženo.** Osobní RSS kanál už v nastavení účtu není (ověřeno na běžném účtu 26. 12. 2026), API nové žádosti podle posledních zpráv nepřijímá, stahování webu zakazují podmínky. Zbývá jen export historie (placený Insider, CSV/JSON) jako jednorázový import. Stavět, až když ho tester opravdu bude mít. Mezitím funguje odkaz „Najít na Untappd“ a sdílení piva do Lovce.
3. Od testera si vyžádat hlášení s řádkem `POLOHA` a zjistit, proč mu poloha nešla.
4. Zvážit otevírání stránky v appce přes `https://appassets.androidplatform.net/` místo `file://` (spolehlivější paměť). Pozor, se změnou adresy se paměť stránky vyprázdní, takže se musí spolehlivě obnovit ze zálohy.
5. E-shopy pivovarů na vlastní doméně sběrač nečte. Obora prodává přes pivovarobora.shop, a proto o jejích konkrétních pivech přímo z pivovaru nic nevíme.
6. Vyhodnotit hlášení testera po dvou týdnech. Do té doby neměnit čísla kvůli jednotlivým hlášením.

## Nápady na potom
- Vyhodnotit hlášení testera (Hlídání → Poslat hlášení): hlavně supermarkety a hospody, tam měřítko chybí.
- Další otevírací doby pivovarů: bez nich pivovar nemůže být „skoro jistě“.
