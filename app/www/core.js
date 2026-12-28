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
const SRC={1:"skladem v e-shopu obchodu",2:"v nabídce na webu obchodu",3:"obchod uvádí sám pivovar",4:"v aktuálním letáku",5:"regionální výběr Kauflandu",6:"přímo v pivovaru",7:"odhad modelu podle vzdálenosti a rozšířenosti",8:"uvádí mapa OpenStreetMap",9:"pivovar uvádí tenhle řetězec",10:"spočítané kusy na regálu",11:"ve stálém sortimentu řetězce",12:"na webu hospody",13:"prodejna má výběr minipivovarů a tenhle je z okolí",14:"pivovar ho má ve své nabídce",15:"viděl jsi ho tam"};
// Důkazy, které mluví o pivovaru v konkrétní prodejně řetězce: jmenuje ji pivovar, regionální seznam Kauflandu, výběr minipivovarů v Albertu
const LOKAL=new Set([3,5,13]);
const HOME=new Set(["retez","pivoteka","napoje","pivovar"]),OUT=new Set(["hospoda","pivovar"]);
const fits=(t,mode)=>!mode||(mode===1?HOME:OUT).has(t);
// Skoro jistě: jen zdroj, který 90 % doložil měřením (sklad, regál), pivovar s potvrzeným provozem a otevírací dobou, nebo vlastní čerstvé hlášení
const sure=x=>x.p>=.895&&(!!x.stock||x.src?.some(s=>s===1||s===10||s===15)||!!x.src?.includes(6)&&!!x.o||!!x.seen);
// Data ze sběrače stárnou: po dvou dnech jistota konkrétních piv klesá na polovinu každých 10 dní, u pivovarů každých 60
const aging=(days,h)=>.5**(Math.max(0,days-2)/h);
// Otevírací doba ve formátu OpenStreetMap. Čemu nerozumíme, to nehádáme: vrací null.
const DN=["Su","Mo","Tu","We","Th","Fr","Sa"],hm=x=>{const[h,m]=x.split(":");return+h*60+ +m},clock=m=>`${Math.floor(m/60)%24}:${String(m%60).padStart(2,"0")}`;
function weekHours(oh){if(/^24\/7$/.test(oh.trim()))return Array(7).fill([[0,1440]]);const W=Array(7).fill(null);
 for(let r of oh.replace(/(\d\d:\d\d|off)\s*,\s*(?=[A-Z])/g,"$1;").split(";")){r=r.trim();if(!r||/^(PH|SH)\b/.test(r)||/^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d+ off$/.test(r))continue;const m=r.match(/^((?:(?:Mo|Tu|We|Th|Fr|Sa|Su|PH)(?:\s*-\s*(?:Mo|Tu|We|Th|Fr|Sa|Su))?\s*,?\s*)+)?\s*:?\s*(off|closed|\d{1,2}:\d\d\s*-\s*\d{1,2}:\d\d(?:\s*,\s*\d{1,2}:\d\d\s*-\s*\d{1,2}:\d\d)*)$/);if(!m)return null;
  const days=new Set();if(!m[1])for(let i=0;i<7;i++)days.add(i);else for(const d of m[1].split(",")){const[a,b]=d.trim().split(/\s*-\s*/).map(x=>DN.indexOf(x));if(a<0)continue;if(b==null)days.add(a);else for(let i=a;;i=(i+1)%7){days.add(i);if(i===b)break}}
  const T=/off|closed/.test(m[2])?[]:m[2].split(",").map(x=>{let[a,b]=x.trim().split(/\s*-\s*/).map(hm);if(b<=a)b+=1440;return[a,b]});for(const d of days)W[d]=T}
 return W.map(x=>x||[])}
const easterMon=y=>{const a=y%19,b=Math.floor(y/100),c=y%100,d=(19*a+b-Math.floor(b/4)-Math.floor((b-Math.floor((b+8)/25)+1)/3)+15)%30,e=(32+2*(b%4)+2*Math.floor(c/4)-d-c%4)%7,f=d+e-7*Math.floor((a+11*d+22*e)/451)+114;return new Date(y,Math.floor(f/31)-1,f%31+2)};
// Zákon 223/2016 Sb.: velké prodejny mají ve vybrané svátky zavřeno a 24. 12. od 12 hodin
function lawClosed(d){const k=`${d.getDate()}.${d.getMonth()+1}`,e=easterMon(d.getFullYear());if(["1.1","8.5","28.9","28.10","25.12","26.12"].includes(k)||d.getDate()===e.getDate()&&d.getMonth()===e.getMonth())return 0;return k==="24.12"?720:null}
// Svátky, kdy malé podniky často zavírají, aniž by to jejich běžná otevírací doba říkala
function holiday(d){const k=`${d.getDate()}.${d.getMonth()+1}`,e=easterMon(d.getFullYear()),f=new Date(e.getFullYear(),e.getMonth(),e.getDate()-3),same=x=>x.getDate()===d.getDate()&&x.getMonth()===d.getMonth();return["1.1","1.5","8.5","5.7","6.7","28.9","28.10","17.11","24.12","25.12","26.12","31.12"].includes(k)||same(e)||same(f)}
function openState(m,now){const s=openRaw(m,now),d=new Date(now);if(!s||m.t==="retez"||!holiday(d))return s;const ph=(m.o||"").match(/PH(?:,SH)?\s+(off|closed|\d\d?:\d\d)/);if(ph)return/off|closed/.test(ph[1])?{open:false,text:"dnes zavřeno (svátek)"}:s;return{...s,unsure:true,text:s.text}}
function openRaw(m,now){const W=m.o?weekHours(m.o):null,big=m.t==="retez",d0=new Date(now),day=k=>{const d=new Date(d0.getFullYear(),d0.getMonth(),d0.getDate()+k),lim=big?lawClosed(d):null;let T=W?W[d.getDay()]:null;if(lim===0)T=[];else if(lim&&T)T=T.filter(x=>x[0]<lim).map(([a,b])=>[a,Math.min(b,lim)]);return{T,lim}};
 const t=d0.getHours()*60+d0.getMinutes(),a=day(0);if(!W)return a.lim===0||a.lim&&t>=a.lim?{open:false,text:"dnes zavřeno (svátek)"}:null;
 for(const[x,y]of day(-1).T)if(y>1440&&t<y-1440)return{open:true,left:y-1440-t,text:`otevřeno do ${clock(y)}`};
 for(const[x,y]of a.T)if(t>=x&&t<y)return{open:true,left:y-t,text:y-x>=1440?"otevřeno nonstop":y-t<=60?`za ${y-t} min zavírá`:`otevřeno do ${y%1440?clock(y):"půlnoci"}`};
 for(let k=0;k<8;k++)for(const[x]of day(k).T)if(k||x>t)return{open:false,text:`zavřeno, otevírá ${k?k===1?"zítra ":["v neděli","v pondělí","v úterý","ve středu","ve čtvrtek","v pátek","v sobotu"][(d0.getDay()+k)%7]+" ":""}v ${clock(x)}`};return{open:false,text:"zavřeno"}}
// Zajímavost: čím méně míst v republice pivovar vede, tím vzácnější kousek
let rarF=null,rar=null;function rarity(feed){if(rarF===feed)return rar;const c={};for(const m of feed.mista)for(const[i]of m.b)c[i]=(c[i]||0)+1;rar=new Map(feed.piv.map((p,i)=>[key(p[1]),Math.max(.6,Math.min(1.2,1.3-.2*Math.log10(c[i]||1)))]));rarF=feed;return rar}
const worth=(o,feed)=>(o.own?1.25:KINDS[kind(o.n)][2])*(rarity(feed).get(key(o.brew))||1);
// Pestrost: další pivo ze stejného místa ustupuje, aby první obrazovku nezabral jeden obchod
function varied(l,val){let own=0;const seen={},pool=l.map(o=>({o,v:val(o)})).sort((a,b)=>b.v-a.v),out=[];while(pool.length&&out.length<40){let bi=0,bv=-1;for(let i=0;i<pool.length&&i<120;i++){const v=pool[i].v*.82**(seen[pool[i].o.best.s]||0)*(pool[i].o.own?.85**own:1);if(v>bv){bv=v;bi=i}}const[x]=pool.splice(bi,1);seen[x.o.best.s]=(seen[x.o.best.s]||0)+1;if(x.o.own)own++;out.push(x.o)}return[...out,...pool.map(x=>x.o)]}
let mF=null,mM=null;const mista=feed=>{if(mF!==feed){mF=feed;mM=new Map(feed.mista.map(m=>[m.i,m]))}return mM};
// feed: data/app.json; pubs+det: volitelně ověřené hospody z Pivního deníčku; bottles: živě ověřený Beershop
function build({pos,radius,feed,pubs=[],det={},bottles=[],rep=[],now,mode=0,only=null,near:nr=radius}){
 const ids=rep.length?new Map(feed.mista.filter(m=>m.t==="retez").map(m=>[m.i,chainOf(m)])):new Map(),L=(p,m,n)=>rep.length?chainLearn(p,m,n,rep,ids,now):p;
 const B=new Map(),W=new Map(),day=Math.floor(now/DAY),old=Math.max(0,(now/1000-feed.cas)/86400);
 const beer=(n,brew,pl)=>{const k=ascii(n);const o=B.get(k)||B.set(k,{id:"b"+k,n,brew,pl:[]}).get(k);if(!o.pl.some(x=>x.s===pl.s))o.pl.push(pl)};
 const brew=(n,pl)=>{const k=key(n);const o=W.get(k)||W.set(k,{id:"w"+k,n,pl:[]}).get(k);const s=o.pl.find(x=>x.s===pl.s);if(!s)o.pl.push(pl);else{s.what.push(...pl.what);s.p=Math.min(.95,1-(1-s.p)*(1-pl.p));s.src=[...new Set([...s.src,...pl.src])]}};
 const fresh=(s,n)=>rep.some(r=>r.s===s&&r.b===n&&now-r.t<DAY);
 for(const m of feed.mista){if(!fits(m.t,mode)||Math.abs(m.p[0]-pos[0])*111>radius)continue;const d=km(pos,m.p);if(d>radius)continue;
  const base={s:m.i,name:m.n,addr:m.a,url:m.w,pos:m.p,d,t:m.t,age:old,o:m.o};const ex={};
  for(const[n,i,c,p,ks,vol,nov]of m.x){const bn=feed.piv[i][1];if(only&&!only(n+" "+bn))continue;const q=withReports(L(p/100*aging(old,10),m,n),m.i,n,rep,now);(ex[i]??=[]).push(n);if(q>=.12||fresh(m.i,n))beer(n,bn,{...base,p:q,price:c||"",src:ks?[10]:m.t==="hospoda"?[12]:m.t==="retez"?(p>60?[4]:[11]):p>=79&&m.t!=="hospoda"?[1]:[2],ks,vol,nov:nov&&day-nov<=7?day-nov+1:0,rb:n})}
  // Pivovar na místě: konkrétní pivo neznáme, ale vlastní pivo tam je, a to je lepší tip než ležák z letáku
  if(m.t==="pivovar"&&!m.x.length)for(const[i,p]of m.b){const bn=feed.piv[i][1],n=`${bn}: vlastní pivo`,vari=(m.y||[]).map(y=>y[0]);
   // Konkrétní piva z webu pivovaru: vaří je, ale co zrovna teče, web často neříká
   for(const[yn,,c,yp,,vol]of m.y||[]){if(only&&!only(yn+" "+bn))continue;const q=withReports(yp/100*(mode===1&&m.h&&m.h<75?.45:1)*aging(old,60),m.i,yn,rep,now);if(q>=.12||fresh(m.i,yn))beer(yn,bn,{...base,p:q,price:c||"",vol,src:[14],rb:yn})}
   if(only&&!only(bn))continue;const q=withReports((mode===1&&m.h?m.h:p)/100*aging(old,60),m.i,n,rep,now);if(q>=.12||fresh(m.i,n)){beer(n,bn,{...base,p:q,src:[6],what:vari.slice(0,14),rb:n});B.get(ascii(n)).own=true}}
  for(const[i,p,src]of m.b){const bn=feed.piv[i][1];if(only&&!only(bn))continue;const q=withReports(L((mode===1&&m.h?m.h:p)/100*aging(old,60),m,bn),m.i,bn,rep,now);if(q>=.1||fresh(m.i,bn))brew(bn,{...base,p:q,src,what:(ex[i]||[]).slice(0,6),rb:bn});
   // Supermarket s regionální lednicí: víme od koho, ne které pivo. Patří do seznamu piv, jinak by ho člověk hledal marně
   if(m.t==="retez"&&!ex[i]&&src.some(s=>LOKAL.has(s))&&(q>=.3||fresh(m.i,bn))){const n=`${bn}: regionální výběr`;beer(n,bn,{...base,p:q,src,rb:bn});B.get(ascii(n)).vyber=true}}}
 // Piva, která člověk sám nahlásil, i když je appka neznala
 for(const r of rep)if(r.nov&&r.ok){const m=mista(feed).get(r.s);if(!m||!fits(m.t,mode)||only&&!only(r.b))continue;const d=km(pos,m.p);if(d>radius)continue;const q=withReports(0,r.s,r.b,rep,now);if(q>=.12)beer(r.b,brewOf(r.b),{s:m.i,name:m.n,addr:m.a,url:m.w,pos:m.p,d,t:m.t,age:0,o:m.o,p:q,src:[15],rb:r.b})}
 const near=pubs.map(p=>({...p,d:km(pos,p.pos)})).filter(p=>p.d<=radius).sort((a,b)=>a.d-b.d);
 if(mode!==1)for(const p of near){const t=det[p.id];if(!t)continue;const older=(now-t.t)/DAY,sum=t.beers.reduce((a,b)=>a+chance(b.age+older,b.cnt),0),cut=Math.min(1,TAPS/sum);
  // Hospoda má omezený počet píp: když součet šancí přeleze 8, úměrně je srazíme
  for(const b of t.beers){const age=b.age+older,s="P"+p.id,q=withReports(chance(age,b.cnt)*cut,s,b.n,rep,now),bn=brewOf(b.n),pl={s,name:t.name,addr:t.addr,url:t.url,pos:p.pos,d:p.d,t:"hospoda",p:q,age,cnt:b.cnt,price:b.price,src:[],rb:b.n};
   if(q>=.12||fresh(s,b.n))beer(b.n,bn,pl);if(q>=.12)brew(bn,{...pl,what:[b.n],rb:bn})}}
 if(mode!==2)for(const b of bottles){const d=km(pos,b.pos);if(d<=radius)beer(b.n,brewOf(b.n),{s:b.s,name:b.shop,addr:b.addr,url:b.url,pos:b.pos,d,t:"pivoteka",p:.95,price:b.price,stock:b.k,src:[1],age:0,rb:b.n})}
 const fin=o=>{o.pl.sort((a,b)=>rank(b,nr)-rank(a,nr));o.best=o.pl[0];o.rank=rank(o.best,nr);o.vari=o.pl.every(x=>x.src?.[0]===14);o.nov=Math.min(...o.pl.map(x=>x.nov||99));if(o.nov>90)o.nov=0;return o},by=(a,b)=>b.rank-a.rank;
 return{beers:[...B.values()].map(fin).sort(by),brews:[...W.values()].map(fin).sort(by),near}}
// Pořadí podle toho, kolik cesty stojí jeden úspěch: (cesta + pevná námaha za zastávku) / šance. Námaha odpovídá 60 % zvoleného okruhu,
// takže jistá pivotéka 4,5 km daleko porazí nejistý supermarket za rohem, ale při slušné šanci vyhraje ten bližší.
const rank=(x,r)=>(x.p??.1)*.6*r/(x.d+.6*r)*(sure(x)?1.15:1);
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
// Přání: pivo nebo pivovar, který chci najít. Porovnává se podle význačných slov, protože každý obchod píše název jinak.
const PLAIN=new Set("pivo piva svetly svetle svetla lezak vycepni special nefiltrovany nefiltrovane nefiltr nepasterizovane pivovar minipivovar pivovarek brewery brewing beer craft the and".split(" "));
function wantOf(n,brewery){const all=ascii(n).replace(/[^a-z0-9]+/g," ").split(" ").filter(Boolean),w=[...new Set(all.filter(x=>x.length>2&&!/^\d/.test(x)&&!PLAIN.has(x)))],deg=(ascii(n).match(/(\d{1,2})(?=(?:[.,]\d+)?\s*(?:°|stup))/)||[])[1];return{n,w:w.length?w:all,deg:!brewery&&w.length<2?deg||"":"",b:!!brewery}}
const meets=(w,n,brew)=>{const t=" "+ascii(n+" "+brew).replace(/[^a-z0-9]+/g," ")+" ";return w.w.every(x=>t.includes(x))&&(!w.deg||t.includes(" "+w.deg+" "))};
// Místa, kde přání nejspíš mají: ta si Android hlídá na pozadí
function wantPlaces(wants,feed,min=.4){const o=[];if(wants.length)for(const m of feed.mista){let p=0;for(const[n,i,,q]of m.x)if(q/100>=min&&wants.some(w=>meets(w,n,feed.piv[i][1])))p=Math.max(p,q);for(const[i,q]of m.b)if(q/100>=min+.1&&wants.some(w=>w.b&&meets(w,feed.piv[i][1],"")))p=Math.max(p,q);if(p)o.push({p:m.p,q:p,m})}return o.sort((a,b)=>b.q-a.q)}
// Co stojí za upozornění: skoro jisté pivo (u vlastního přání stačí 65 %), záznam nejvýš 14 dní starý, vybraný druh nebo hlídaný pivovar, a neposlané v posledních 21 dnech
function pickTip(beers,{kinds=[],watch=[],wants=[],sent={},now,feed}){const wish=o=>wants.some(w=>meets(w,o.n,o.brew));const op=x=>{const s=openState(x,now);return!s||!s.unsure&&s.open&&s.left>=30};return beers.filter(o=>op(o.best)&&!isBig(o.brew)&&(sure(o.best)||wish(o)&&o.best.p>=.65)&&(o.best.stock||o.best.age<=14)&&(wish(o)||watch.includes(key(o.brew))||(o.own?kinds.includes("other"):kinds.includes(kind(o.n))))&&!(now-(sent[o.id]||0)<21*DAY)).map(o=>({o,v:o.rank*worth(o,feed)*(o.nov?1.4:1)*(wish(o)?6:watch.includes(key(o.brew))?2:1)})).sort((a,b)=>b.v-a.v)[0]?.o||null}
