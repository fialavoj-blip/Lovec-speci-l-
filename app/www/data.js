// název|šířka|délka|počet křížků v tabulce Kauflandu|region (přiřazení regionu a polohy měst jsou přibližné)
const STORES=`Ostrava - Zábřeh|49.80|18.24|6|O
Ostrava - Vítkovice|49.81|18.27|6|O
Prachatice|49.01|14.00|5|C
Cheb|50.08|12.37|5|K
Litoměřice|50.53|14.13|5|U
Lanškroun|49.91|16.61|4|N
Louny|50.36|13.80|5|U
Ostrov|50.31|12.94|5|K
Pardubice - Rosice|50.05|15.74|4|P
Mariánské Lázně|49.96|12.70|5|K
Chomutov - Otvice|50.48|13.43|5|U
Náchod|50.42|16.16|5|H
Děčín|50.78|14.21|6|U
Plzeň - Bory|49.72|13.37|4|Z
Vrchlabí|50.63|15.61|6|H
Most|50.50|13.64|5|U
Ostrava - Mariánské Hory|49.83|18.25|6|O
Varnsdorf|50.91|14.62|5|U
Kladno|50.14|14.10|5|S
Praha 8 - Kobylisy|50.13|14.45|6|S
Jaroměř|50.36|15.92|6|H
Mladá Boleslav|50.41|14.91|6|S
Brno - Slatina|49.18|16.68|6|B
Zlín - Vršava|49.23|17.68|6|W
Uherské Hradiště|49.07|17.46|6|R
Praha 15 - Horní Měcholupy|50.05|14.56|6|S
Liberec - Staré Pavlovice|50.79|15.05|6|L
Hranice|49.55|17.73|5|M
Plzeň - Roudná|49.76|13.38|4|Z
Beroun|49.96|14.07|4|S
Třebíč 2|49.22|15.88|4|V
České Budějovice|48.97|14.47|6|C
Mělník|50.35|14.47|5|S
Třinec|49.68|18.67|6|O
Šumperk|49.97|16.97|4|M
Písek|49.31|14.15|6|C
Teplice - Centrum|50.64|13.82|5|U
Frýdek Místek|49.68|18.35|6|O
Zlín - Čepkov|49.23|17.66|6|W
Přerov 2 - Želatovská|49.45|17.46|5|M
Sokolov|50.18|12.64|5|K
Chrudim|49.95|15.80|4|P
Kuřim|49.30|16.53|5|B
Teplice - Trnovany|50.65|13.84|5|U
Praha 6 - Podbaba|50.11|14.39|6|S
Znojmo - Dukelských bojovníků|48.85|16.05|5|B
Znojmo - Jarošova|48.86|16.05|5|B
Ústí nad Labem - Klíše|50.66|14.02|5|U
Praha 9 - Jarov|50.09|14.49|6|S
Prostějov - Okružní|49.47|17.11|5|M
Pelhřimov|49.43|15.22|4|V
Karlovy Vary|50.23|12.87|5|K
Brno - Židenice|49.20|16.65|6|B
Havířov - Prostřední Suchá|49.79|18.45|6|O
Domažlice|49.44|12.93|4|Z
Praha 6 - Vypich|50.08|14.35|6|S
Olomouc II Neředín|49.59|17.22|9|M
Tábor|49.41|14.66|5|C
Liberec - Rochlice|50.75|15.07|6|L
Jihlava|49.40|15.59|4|V
Žatec|50.33|13.55|5|U
Praha - Čestlice|50.00|14.58|9|S
Opava - Kateřinky|49.95|17.91|4|O
Svitavy|49.76|16.47|4|N
Šternberk|49.73|17.30|5|M
Jablonec nad Nisou - U Kostela|50.73|15.17|6|L
Benešov|49.78|14.69|5|S
Rakovník|50.10|13.73|5|S
Karviná|49.86|18.54|6|O
Kolín|50.03|15.20|4|S
Praha 4 - Modřany|50.01|14.41|6|S
Strakonice|49.26|13.90|6|C
České Budějovice II|48.99|14.48|6|C
Třebíč 1|49.21|15.88|4|V
Rokycany|49.74|13.59|4|Z
Havířov - Bludovice|49.77|18.44|6|O
Slaný|50.23|14.09|5|S
Brno - Ponava|49.22|16.60|6|B
Trutnov|50.56|15.91|6|H
Dvůr Králové|50.43|15.81|6|H
Praha 4 - Michle|50.05|14.46|6|S
Rožnov|49.46|18.14|5|W
Hradec Králové|50.21|15.83|6|H
Uherský Brod|49.03|17.65|6|R
Kroměříž|49.30|17.39|6|W
Hodonín - Dvořákova|48.85|17.13|6|R
Vsetín|49.34|17.99|4|W
Bohumín|49.90|18.36|6|O
Příbram|49.69|14.01|4|S
Nymburk|50.19|15.04|3|S
Přerov - Lipnická|49.46|17.45|5|M
Brandýs n. Labem|50.19|14.66|5|S
Nový Jičín|49.59|18.01|4|O
Vyškov|49.28|17.00|5|B
Hodonín - Konečná|48.86|17.12|6|R
Ostrava - Poruba|49.83|18.17|6|O
Jeseník|50.23|17.20|3|J
Praha 5 - Stodůlky|50.05|14.32|6|S
Česká Lípa|50.69|14.54|6|L
Orlová|49.85|18.43|6|O
Blansko|49.36|16.64|5|B
Bruntál|49.99|17.46|3|J
Kopřivnice|49.60|18.14|4|O
Praha 8 - Palmovka|50.10|14.47|6|S
Olomouc|49.59|17.25|9|M
Jičín|50.44|15.35|6|H
Žďár nad Sázavou|49.56|15.94|4|V
Český Krumlov|48.81|14.32|5|C
Brno - Bohunice|49.17|16.58|6|B
Česká Třebová|49.90|16.44|4|N
Zábřeh na Moravě|49.88|16.87|4|M
Kyjov|49.01|17.12|6|R
Český Těšín|49.75|18.62|6|O
Pardubice - Centrum|50.04|15.78|4|P
Havlíčkův Brod|49.61|15.58|4|V
Ústí nad Labem - Všebořice|50.69|13.98|5|U
Jindřichův Hradec|49.14|15.00|5|C
Klatovy|49.39|13.29|4|Z
Roudnice nad Labem|50.42|14.26|5|U
Krnov|50.09|17.70|3|J
Jablonec nad Nisou - Jateční|50.72|15.15|6|L
Kutná Hora|49.95|15.27|4|S
Veselí nad Moravou|48.95|17.38|6|R
Boskovice|49.49|16.66|5|B
Nový Bor|50.76|14.56|6|L
Litvínov|50.60|13.61|5|U
Chomutov - Centrum|50.46|13.42|5|U
Otrokovice|49.21|17.53|6|W
Opava - Předměstí|49.93|17.89|4|O
Čáslav|49.91|15.39|4|S
Prostějov - Olomoucká|49.48|17.12|5|M
Velké Meziříčí|49.36|16.01|4|V
Valašské Meziříčí|49.47|17.97|4|W
Rychnov nad Kněžnou|50.16|16.27|5|H
Kadaň|50.38|13.27|5|U
Mohelnice|49.78|16.92|4|M
Praha 14 - Hloubětín|50.11|14.54|6|S`.split("\n").map((l,i)=>{const[n,a,b,k,r]=l.split("|");return{id:"K"+i,n,pos:[+a,+b],k:+k,r}});
const BREW={"Únětický pivovar":[50.15,14.35],"Raven":[49.74,13.37],"Permon":[50.18,12.64],"Matuška":[49.95,13.86],"Lucky Bastard":[49.2,16.6],"Moravia":[49.2,16.6],"Slovácký pivovar":[49.07,17.46],"Hauskrecht":[49.2,16.6],"Cvikov":[50.78,14.63],"Krkonošský medvěd":[50.63,15.61],"Čížová":[49.37,14.11],"Falkenštejn":[50.91,14.5],"Zlatá kráva":[49.49,13.58],"Mazák":[48.86,17.03],"Ogar":[49.43,18.2],"Tvarg":[49.59,17.36],"Hanácký pivovar":[49.6,17.25],"Chomout":[49.65,17.24],"Chotoviny":[49.48,14.68],"Olivův pivovar":[49.96,14.46],"Kocour":[50.91,14.62],"Berounský medvěd":[49.96,14.07],"Krušnohor":[50.33,12.51],"Kyjovský pivovar":[49.01,17.12],"Welzl":[49.88,16.87],"Pivovárek Morava":[49.83,18.28],"Clock":[50.08,16.31],"Rampušák":[50.29,16.16],"Volt":[50.72,15.17],"Malešov":[49.91,15.22],"Solnice":[48.97,14.47],"Richard":[49.2,16.5],"Kamenice":[49.3,15.07],"Švihov":[49.48,13.28],"Jarošovský pivovar":[49.08,17.5],"Trilobit":[50.1,14.5],"Rychnovský pivovar":[50.16,16.27],"Hostivar":[50.05,14.53],"Hulvát":[49.10,14.16],"HoppyDog":[49.81,18.27],"Zenke":[49.55,18.10],"Gwern":[49.99,14.60],"Panaczech":[50.06,14.55],"Zichovec":[50.27,13.94],"Muflon":[50.01,14.48],"Nachmelená opice":[50.09,17.70],"Saxenberg":null};
// pivovary, které Kaufland u regionu sám uvádí
const LIST={K:["Permon","Krušnohor"],U:["Kocour"],L:["Krkonošský medvěd","Cvikov","Volt"],H:["Rampušák","Rychnovský pivovar"],P:[],S:["Olivův pivovar","Panaczech","Gwern","Berounský medvěd","Únětický pivovar","Trilobit","Hostivar"],Z:["Zlatá kráva"],C:["Hulvát","Solnice","Čížová","Chotoviny","Kamenice"],V:[],N:["Clock"],J:["Falkenštejn","Nachmelená opice","Raven"],O:["Ogar","Pivovárek Morava","Saxenberg","HoppyDog"],W:["Jarošovský pivovar","Zenke"],M:["Tvarg","Hanácký pivovar","Chomout"],B:["Richard","Hauskrecht","Moravia","Lucky Bastard"],R:["Kyjovský pivovar","Mazák","Slovácký pivovar"]};
const SPEC=[["Beershop Praha","Sokolovská 188, Praha 8",50.104,14.474,"https://www.beershop.cz/pivo-podle-kategorie","Tady umím ukázat konkrétní piva a počet kusů na prodejně."],["Beershop Brno","Minská 48, Brno",49.212,16.572,"https://www.beershop.cz/pivo-podle-kategorie","Tady umím ukázat konkrétní piva a počet kusů na prodejně."],["BeerGeek Pivotéka","Slavíkova 10, Praha",50.077,14.449,"https://pivoteka.beergeek.cz/","E-shop ukazuje počet kusů skladem."],["Pivovarský klub Benedict","Křižíkova 17, Praha 8",50.091,14.443,"","Pivnice s prodejem lahvových piv."],["To si vypiješ","Minská 1, Praha 10",50.072,14.462,"","Pivotéka zaměřená na minipivovary."],["Pivotéka.cz","Dolní Novosadská 48, Olomouc",49.572,17.254,"https://www.pivoteka.cz/pivo","E-shop ukazuje, co je skladem."],["Pivotéka Pivo7bou","Renneská třída 14, Brno",49.184,16.597,"",""],["Pivní lok","nám. Krále Jiřího z Poděbrad 30, Cheb",50.079,12.370,"",""],["Frankies Chmelotéka","J. Palacha 6, Břeclav",48.757,16.886,"",""]].map((x,i)=>({id:"S"+i,n:x[0],a:x[1],pos:[x[2],x[3]],url:x[4],t:x[5]}));
