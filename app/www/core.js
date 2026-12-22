// Čistá logika bez DOM událostí: čtení Pivního deníčku, šance, skládání seznamu. Testuje ji test.js.
const DAY=864e5;
const ascii=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
// Krátký klíč pivovaru, aby se potkalo "Únětický pivovar", "uneticke-pivo" i "Únětice 10°"
const ALIAS={dobrus:"rampus",kozel:"velkop",selsky:"selsky",policc:"polick",havlic:"rebel"};
function key(name){const w=ascii(name).split(/[^a-z0-9]+/).filter(x=>x&&!/^(\d+|pivovar\w*|piv[oa]|remeslny|rodinny|mestansky|zamecky|klasterni|minipivovar|v|u|na|sv|the)$/.test(x));const k=(w[0]||ascii(name)).slice(0,6);return ALIAS[k]||k}
// Velké značky, které má kdekdo; ve výchozím stavu je neukazujeme
const BIG=new Set("plzens velkop starop gambri krusov budejo radega branik stella brezna heinek hoegaa guinne zlatop zlaty master ostrav bernar svijan bakala lobkow rychta cerna holba zubr litove pardal birell klaste corona staror amstel krakon".split(" "));
const isBig=n=>BIG.has(key(n));
const NAMES={"uneticke-pivo":"Únětický pivovar","hubertus-kacov":"Hubertus Kácov","vysoky-chlumec":"Vysoký Chlumec","mestansky-pivovar-v-policce":"Polička","matuska":"Matuška","chotebor":"Chotěboř","zatec":"Žatec","chric":"Chříč","konrad":"Konrád","dudak":"Dudák","poutnik":"Poutník","primator":"Primátor","jezek":"Ježek","pernstejn":"Pernštejn","brevnovsky-klasterni-pivovat-sv-vojtecha":"Břevnovský Benedict","uhrineves":"Uhříněves","chyne":"Chýně","dalesice":"Dalešice","kynspersky-pivovar":"Kynšperský pivovar","clock-remeslny-pivovar-potstejn":"Clock","tambor":"Tambor","postriziny":"Postřižiny","kolcavka":"Kolčavka","zemske-pivo":"Zemské pivo","havlickobrodske-pivo-rebel":"Rebel","hostivar":"Hostivar","berounsky-medved":"Berounský medvěd","libocky-pivovar":"Libocký pivovar","bubenec":"Bubeneč","vserad":"Všerad","kbelsky-pivovar":"Kbelský pivovar","reporyje":"Řeporyje","trebonice":"Třebonice","tovarna":"Továrna","hradek":"Hrádek","dobruska":"Rampušák (Dobruška)","biskupsky-pivovar-u-sv-stepana":"Biskupský pivovar u sv. Štěpána","jihlavsky-radnicni-pivovar":"Jihlavský radniční pivovar","moravsky-zizkov":"Moravský Žižkov","valasek":"Valášek","nachmelena-opice":"Nachmelená opice","podkovan":"Podkováň","snezka":"Sněžka","lobec":"Lobeč","cesky-krumlov":"Český Krumlov","mestansky-pivovar-kojetin":"Kojetín","krusnohor":"Krušnohor","malesov":"Malešov","zlosin":"Zlosin","novopacke-pivo":"Nová Paka","mazak":"Mazák","falkenstejn":"Falkenštejn","antos":"Antoš","kynspersky-zajic":"Kynšperský zajíc","trebic-urban":"Třebíč Urban","podlesi":"Podlesí","dacicky":"Dačický","vinohradsky-pivovar":"Vinohradský pivovar"};
const slugName=s=>NAMES[s]||s.split("-").map((w,i)=>i&&/^(nad|pod|v|u|na|a)$/.test(w)?w:w[0].toUpperCase()+w.slice(1)).join(" ");
function parseMarkers(t,all){const seen=new Set();return JSON.parse(t).markers.map(m=>({id:+m.id,pos:[+m.lat,+m.lng],br:((m.icon||"").match(/([^/]+?)_v\d/)||(m.icon||"").match(/beer_icon_([a-z_]+)-/)||[])[1]?.replace(/_/g,"-")||""})).filter(m=>m.id&&isFinite(m.pos[0]+m.pos[1])&&(all||m.br&&!isBig(m.br))&&!seen.has(m.id)&&seen.add(m.id))}
// "asi měsícem", "téměř 3 roky", "24 hodinami" → dny
function ageDays(t){t=ascii(t);const u=/minut|sekund/.test(t)?0:/hodin/.test(t)?1/24:/mesic/.test(t)?30:/(rok|roky|lety|let\b|rokem)/.test(t)?365:/tydn/.test(t)?7:/(dn|den)/.test(t)?1:null;if(u==null)return null;const n=t.match(/\d+/);return u*(n?+n[0]:1)}
function parsePub(html,id){const d=new DOMParser().parseFromString(html,"text/html"),T=e=>e?e.textContent.replace(/\s+/g," ").trim():"";
 const th=n=>[...d.querySelectorAll("th")].find(x=>T(x)===n)?.nextElementSibling;const name=T(th("Název"))||T(d.querySelector("h1"));if(!name)return null;
 const box=th("Co se tu čepuje"),beers=[];
 box?.querySelectorAll("tr").forEach(r=>{const c=r.children;if(c.length!==4||c[0].tagName!=="TD")return;const age=ageDays(T(c[3])),n=T(c[1]);if(!n||age==null)return;beers.push({n,age,cnt:+(c[1].title.match(/\d+/)||[1])[0],price:(T(c[2]).match(/(\d+)(?:,\d+)? Kč/)||[])[1]||"",like:+(T(c[0]).match(/\+(\d+)/)||[0,0])[1]})});
 return{id,name,addr:T(th("Adresa")),beers,url:d.querySelector('link[rel=canonical]')?.href||""}}
const brewOf=n=>{const m=n.match(/^(.*?)[\s,]+\d+(?:[.,]\d+)?\s*°/);return(m&&m[1]||n.split(/,|\s+(?=IPA|APA|Ale|Stout|Porter)/)[0]).trim()};
// Šance, že pivo ještě teče: čím víckrát ho tam lidi pili, tím pomaleji stárne. Jednorázovka ztratí půlku asi za 18 dní, stálice za půl roku.
const TAPS=8,half=c=>Math.min(180,10+8*c);
const chance=(age,cnt)=>.92*.5**(age/half(cnt));
// Hlášení z jedné prodejny řetězce vypovídá i o ostatních: předpověď váží jako 4 pozorování, každá cizí prodejna jako jedno (poločas 60 dní)
function chainLearn(p,m,b,rep,ids,now){if(m.t!=="retez")return p;let a=4*p,n=4;for(const r of rep)if(r.b===b&&r.s!==m.i&&ids.get(r.s)===chainOf(m)){const w=.5**((now-r.t)/DAY/60);n+=w;if(r.ok)a+=w}return a/n}
const chainOf=m=>ascii(m.n).split(/[ ,-]/)[0];
function withReports(p,s,b,rep,now){const r=rep.filter(r=>r.s===s&&r.b===b).pop();if(!r)return p;const a=(now-r.t)/DAY;return r.ok?Math.max(p,.95*.5**(a/30)):p*(1-.95*.5**(a/14))}
const STYLES=[["Všechno",/./],["IPA a APA",/ipa|apa\b|pale ale|neipa|hazy/],["Ležáky",/(11|12)°(?!.*(ipa|apa|ale|stout|sour|gose))|lezak|pils/],["Tmavá a stouty",/stout|porter|tmav|cern[ey]|black/],["Kyselá a ovocná",/sour|gose|kysel|berliner|lambic|visen|malin|kriek|merun|mango|svestk/],["Silná od 14°",/(1[4-9]|2\d|3\d)(?:[.,]\d)?°|imperial|bock/]];
const styleOk=(n,i)=>STYLES[i][1].test(ascii(n).replace(/\s*°/g,"°"));
// Odkud víme, že tam pivo je (kódy vydává sbirac/model.py)
const SRC={1:"skladem v e-shopu obchodu",2:"v nabídce na webu obchodu",3:"obchod uvádí sám pivovar",4:"v aktuálním letáku",5:"regionální výběr Kauflandu",6:"přímo v pivovaru",7:"odhad modelu podle vzdálenosti a rozšířenosti",8:"uvádí mapa OpenStreetMap",9:"pivovar uvádí tenhle řetězec",10:"spočítané kusy na regálu",11:"ve stálém sortimentu řetězce",12:"na webu hospody",13:"řetězec uvádí mezi místními minipivovary"};
const HOME=new Set(["retez","pivoteka","napoje","pivovar"]),OUT=new Set(["hospoda","pivovar"]);
const fits=(t,mode)=>!mode||(mode===1?HOME:OUT).has(t);
// Data ze sběrače stárnou: po dvou dnech jistota konkrétních piv klesá na polovinu každých 10 dní, u pivovarů každých 60
const aging=(days,h)=>.5**(Math.max(0,days-2)/h);
// feed: data/app.json; pubs+det: volitelně ověřené hospody z Pivního deníčku; bottles: živě ověřený Beershop
function build({pos,radius,feed,pubs=[],det={},bottles=[],rep=[],now,mode=0,only=null,near:nr=radius}){
 const ids=rep.length?new Map(feed.mista.filter(m=>m.t==="retez").map(m=>[m.i,chainOf(m)])):new Map(),L=(p,m,n)=>rep.length?chainLearn(p,m,n,rep,ids,now):p;
 const B=new Map(),W=new Map(),old=Math.max(0,(now/1000-feed.cas)/86400);
 const beer=(n,brew,pl)=>{const k=ascii(n);const o=B.get(k)||B.set(k,{id:"b"+k,n,brew,pl:[]}).get(k);if(!o.pl.some(x=>x.s===pl.s))o.pl.push(pl)};
 const brew=(n,pl)=>{const k=key(n);const o=W.get(k)||W.set(k,{id:"w"+k,n,pl:[]}).get(k);const s=o.pl.find(x=>x.s===pl.s);if(!s)o.pl.push(pl);else{s.what.push(...pl.what);s.p=Math.min(.95,1-(1-s.p)*(1-pl.p));s.src=[...new Set([...s.src,...pl.src])]}};
 const fresh=(s,n)=>rep.some(r=>r.s===s&&r.b===n&&now-r.t<DAY);
 for(const m of feed.mista){if(!fits(m.t,mode)||Math.abs(m.p[0]-pos[0])*111>radius)continue;const d=km(pos,m.p);if(d>radius)continue;
  const base={s:m.i,name:m.n,addr:m.a,url:m.w,pos:m.p,d,t:m.t,age:old};const ex={};
  for(const[n,i,c,p,ks,vol]of m.x){const bn=feed.piv[i][1];if(only&&!only(n+" "+bn))continue;const q=withReports(L(p/100*aging(old,10),m,n),m.i,n,rep,now);(ex[i]??=[]).push(n);if(q>=.12||fresh(m.i,n))beer(n,bn,{...base,p:q,price:c||"",src:ks?[10]:m.t==="hospoda"?[12]:m.t==="retez"?(p>60?[4]:[11]):p>80?[1]:[2],ks,vol,rb:n})}
  for(const[i,p,src]of m.b){const bn=feed.piv[i][1];if(only&&!only(bn))continue;const q=withReports(L((mode===1&&m.h?m.h:p)/100*aging(old,60),m,bn),m.i,bn,rep,now);if(q>=.1||fresh(m.i,bn))brew(bn,{...base,p:q,src,what:(ex[i]||[]).slice(0,6),rb:bn})}}
 const near=pubs.map(p=>({...p,d:km(pos,p.pos)})).filter(p=>p.d<=radius).sort((a,b)=>a.d-b.d);
 if(mode!==1)for(const p of near){const t=det[p.id];if(!t)continue;const older=(now-t.t)/DAY,sum=t.beers.reduce((a,b)=>a+chance(b.age+older,b.cnt),0),cut=Math.min(1,TAPS/sum);
  // Hospoda má omezený počet píp: když součet šancí přeleze 8, úměrně je srazíme
  for(const b of t.beers){const age=b.age+older,s="P"+p.id,q=withReports(chance(age,b.cnt)*cut,s,b.n,rep,now),bn=brewOf(b.n),pl={s,name:t.name,addr:t.addr,url:t.url,pos:p.pos,d:p.d,t:"hospoda",p:q,age,cnt:b.cnt,price:b.price,src:[],rb:b.n};
   if(q>=.12||fresh(s,b.n))beer(b.n,bn,pl);if(q>=.12)brew(bn,{...pl,what:[b.n],rb:bn})}}
 if(mode!==2)for(const b of bottles){const d=km(pos,b.pos);if(d<=radius)beer(b.n,brewOf(b.n),{s:b.s,name:b.shop,addr:b.addr,url:b.url,pos:b.pos,d,t:"pivoteka",p:.95,price:b.price,stock:b.k,src:[1],age:0,rb:b.n})}
 const fin=o=>{o.pl.sort((a,b)=>rank(b,nr)-rank(a,nr));o.best=o.pl[0];o.rank=rank(o.best,nr);return o},by=(a,b)=>b.rank-a.rank;
 return{beers:[...B.values()].map(fin).sort(by),brews:[...W.values()].map(fin).sort(by),near}}
// Pořadí: šance krát blízkost. Dvacet kilometrů za jistým pivem je horší než kilometr za pravděpodobným.
const rank=(x,r)=>(x.p??.1)*Math.exp(-x.d/(r*.8));
// Které hospody mají nejspíš čerstvé záznamy: rotující pípa (váha 1) a nedávno založená piva (váha 2, patnáct nejnovějších ještě o 2 víc) a čerstvě přidaná hospoda (1)
function mergeSignals(pubs,rot,fresh,top=[]){const m=new Map(pubs.map(p=>[p.id,{...p,w:0}]));for(const[l,w]of[[rot,1],[fresh,2],[top,2]])for(const p of l){const o=m.get(p.id)||m.set(p.id,{...p,w:0}).get(p.id);o.w+=w}for(const o of m.values())if(o.id>5e4)o.w++;return[...m.values()]}
// Z odkazů na stránce hospody vezmeme oblast (kraj/okres) a z ní nejnovější čísla piv
const areaOf=h=>{const l=[...h.matchAll(/href="(\/restaurace-a-hospody\/ceska-republika\/[a-z0-9-]+(?:\/[a-z0-9-]+)?)(?:\/[a-z0-9-]+)*"/g)].map(m=>m[1]).filter(x=>!/\/\d+-[^/]*$/.test(x));const i=h.indexOf("Co se tu čepuje"),c={};for(const x of l)c[x]=(c[x]||0)+1;return Object.keys(c).sort((a,b)=>c[b]-c[a]||b.length-a.length)[0]||null};
const newBeers=h=>[...new Set([...h.matchAll(/\?pivo=(\d+)-/g)].map(m=>+m[1]))].sort((a,b)=>b-a).slice(0,60);
// Koho ověřit dřív: signál čerstvosti krát blízkost, nejvýš tři od stejného pivovaru v dávce
function nextPubs(near,det,n,r){const c={},a=[],z=[];const l=near.filter(p=>!det[p.id]).sort((a,b)=>score(b,r)-score(a,r));for(const p of l){if(p.br&&(c[p.br]=(c[p.br]||0)+1)>3)z.push(p);else a.push(p)}return[...a,...z].slice(0,n)}
const score=(p,r)=>((p.w||0)+.3)*Math.exp(-p.d/(r*.6));
// Druh piva určuje barvu ve sklenici i to, jak moc je pivo zajímavé pro tip dne
const KINDS={sour:["Kyselé a ovocné","#e2557c",1.25],dark:["Tmavé","#3a1d14",1.2],strong:["Silné","#a63f17",1.25],ipa:["IPA a APA","#ee8a1c",1.15],lager:["Ležák","#f3b51f",.8],other:["Speciál","#d9861f",1]};
function kind(n){const t=ascii(n).replace(/\s*°/g,"°"),deg=+(t.match(/(\d+(?:[.,]\d+)?)°/)||[0,"0"])[1].replace(",",".");
 if(STYLES[4][1].test(t))return"sour";if(STYLES[3][1].test(t))return"dark";if(deg>=18||/imperial|bock|barrel|barley/.test(t))return"strong";if(STYLES[1][1].test(t))return"ipa";if(deg>=14)return"strong";if(deg>=8&&deg<=13||/lezak|pils/.test(t))return"lager";return"other"}
// Pivní deník učí vkus: druh piva hodně, pivovar trochu. Hodnocení 2 skvělé, 1 dobré, 0 nic moc; bez záznamů je násobek 1.
function taste(log=[]){const S={2:1,1:.3,0:-1},k={},b={};for(const e of log){(k[kind(e.n)]??=[]).push(S[e.like]);(b[key(e.brew)]??=[]).push(S[e.like])}
 const m=(l,x)=>1+(l?x*l.reduce((a,v)=>a+v,0)/(l.length+2):0),had=new Map(log.map(e=>[ascii(e.n),e]));return o=>m(k[kind(o.n)],.8)*m(b[key(o.brew)],.4)*(had.has(ascii(o.n))?.5:1)}
// Co stojí za upozornění: šance aspoň 65 %, záznam nejvýš 14 dní starý, vybraný druh nebo hlídaný pivovar, a neposlané v posledních 21 dnech
function pickTip(beers,{kinds=[],watch=[],sent={},log=[],now}){const T=taste(log),had=new Set(log.map(e=>ascii(e.n)));return beers.filter(o=>!had.has(ascii(o.n))&&!isBig(o.brew)&&o.best.p>=.65&&(o.best.stock||o.best.age<=14)&&(watch.includes(key(o.brew))||kinds.includes(kind(o.n)))&&!(now-(sent[o.id]||0)<21*DAY)).map(o=>({o,v:o.rank*KINDS[kind(o.n)][2]*T(o)*(watch.includes(key(o.brew))?2:1)})).sort((a,b)=>b.v-a.v)[0]?.o||null}
