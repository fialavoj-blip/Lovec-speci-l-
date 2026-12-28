# Lovec speciálů: pokyny pro další session

**Nejdřív přečti [`STAV.md`](STAV.md)** (co je hotové, co je rozdělané, co dál a proč) a [`README.md`](README.md) (zdroje, model, spuštění).

## Pravidla
- Komunikace, kód, komentáře i commity **česky**, obyčejnými celými větami, závěr první, bez lichocení. Fakta oddělit od názoru a přiznat, co není ověřené.
- Repozitář je **veřejný**. Nepatří sem: podpisový klíč (`app/key.jks`, `app/key.pass`), osobní údaje, jména a bydliště uživatelů, kopie cizích databází. APK jen jako `apk/lovec-specialu.apk`.
- Cizí weby: respektovat robots.txt, `Crawl-delay` a podmínky, obecný User-Agent (`spolecne.UA`). Vynechané zdroje a důvody jsou ve `STAV.md`, znovu je nezkoušet obcházet.
- **Číslo, které jde změřit, se neodhaduje.** Odhady v kódu označit jako předpoklad. „Skoro jistě“ smí appka říct jen u zdroje, který doložil aspoň 90 %.
- Neladit čísla ručně pro jedno místo. Chyba z terénu = najít obecnou příčinu a přidat pojistku do `sbirac/zkouska.py`.
- Před vydáním musí projít všechny testy v `app/test/` a `sbirac/zkouska.py`.
- **Po každé větší změně aktualizuj `STAV.md`** (stav, naměřená čísla, další kroky) ve stejném commitu.

## Nejčastější příkazy
```bash
python sbirac/spust.py                 # celý sběr a model (jinak denně GitHub Actions)
python sbirac/model.py && python sbirac/zkouska.py
python app/feed.py                     # data do náhledu appky (app/www/feed.js)
for t in unit doba watch here prani misto poloha how zamereni verze hlaseni jistota sdileni; do node app/test/$t.js; done
app/test/android/spust.sh              # poloha (Kde.java) na knihovnách Androidu, potřebuje Maven
cd app && ./vydej.sh "Co je nového"    # nová verze APK, potřebuje podpisový klíč
./vzkaz.sh "Text" 24                  # vzkaz do appky, třeba na čem se pracuje a kdy to bude
```
