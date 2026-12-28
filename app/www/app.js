// Obrazovka a síť. Základ jsou data ze sběrače (feed.js, v Androidu čerstvá z GitHubu), Pivní deníček a Beershop se ptají jen na požádání.
const $=i=>document.getElementById(i),KEY="lovec",APP=!!window.Android,PD="https://www.pivnidenicek.cz",BS="https://www.beershop.cz";
const GAP=2500,BATCH=10,TTL_PUB=DAY/2,TTL_MAP=3*DAY;
let st={pos:null,name:"",km:10,rep:[],push:false,kinds:["ipa","sour","dark","strong","other"],watch:[],mode:0,want:[],sentAt:0},tab=0,query="",hits=[],sty=0,order=0,big=false,shown=30,cur=null;
const FEED_URL="https://raw.githubusercontent.com/fialavoj-blip/Lovec-speci-l-/main/data/app.json";
let feed=FEED,pubs=[],det={},bottles=[],busy=false,prog="",frac=.08,run=0,shop={};
const read=(k,d)=>{try{return JSON.parse(localStorage.getItem(k))??d}catch(e){return d}},write=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}};
Object.assign(st,read(KEY,{}));
// Paměť stránky se občas načte prázdná; nastavení a hlášení proto drží i Android a vezmeme si je zpátky
if(APP&&!st.pos&&!st.rep.length)try{const z=JSON.parse(Android.kept?.()||"null");if(z&&Array.isArray(z.rep)&&(z.pos||z.rep.length)){Object.assign(st,z);write(KEY,st)}}catch(e){}
const save=()=>{write(KEY,st);if(APP&&!/^#(watch|here)$/.test(location.hash))try{Android.keep?.(JSON.stringify(st))}catch(e){}};
const esc=t=>String(t??"").replace(/[&<>"']/g,c=>"&#"+c.charCodeAt(0)+";");
const say=t=>{$("msg").hidden=!t;$("msg").textContent=t||""},wait=ms=>new Promise(r=>setTimeout(r,ms));
const far=d=>d<.95?"asi "+Math.max(1,Math.round(d*10))*100+" m":"asi "+Math.round(d)+" km";
const ten=p=>Math.min(9,Math.max(1,Math.round(p*10)))+" z 10";
const ago=a=>{const n=(x,one,few)=>x<2?one:`před ${x} ${few}`;return a<1.5?"dnes nebo včera":a<14?n(Math.round(a),"včera","dny"):a<50?n(Math.round(a/7),"před týdnem","týdny"):n(Math.round(a/30),"před měsícem","měsíci")};
const nav=x=>"https://www.google.com/maps/dir/?api=1&destination="+encodeURIComponent(x.pos?x.pos.join(","):x.name+(x.addr?", "+x.addr:""));
const web=u=>/^https?:\/\//.test(u)?u.replace(/^http:/,"https:"):"";

const jobs={};let jid=0;window.got=(i,t)=>{jobs[i]?.(t);delete jobs[i]};
const load=u=>new Promise(r=>{const i=++jid;jobs[i]=r;setTimeout(()=>window.got(i,null),35000);Android.load(i,u)});

// Mezipaměť hospod: 12 hodin, nejvýš 400 posledních
const cache=read("lovec-pubs",{});for(const k in cache)if(Date.now()-cache[k].t<TTL_PUB)det[k]=cache[k];
const keep=()=>write("lovec-pubs",Object.fromEntries(Object.entries(det).sort((a,b)=>b[1].t-a[1].t).slice(0,400)));

async function loadMap(){
 const c=read("lovec-map3",null);if(c&&Date.now()-c.t<TTL_MAP&&c.r>=st.km&&km(c.pos,st.pos)<=c.r-st.km+.5){pubs=c.pubs;return true}
 const r=st.km+2,la=r/111,lo=r/(111*Math.cos(rad(st.pos[0])));const[a,b]=st.pos,f=x=>x.toFixed(4),box=`bounds=${f(a-la)},${f(b-lo)},${f(a+la)},${f(b+lo)}`;
 const get=async(q,all)=>{const t=await load(`${PD}/map/markers?${q}${box}`);return parseMarkers(t,all)};
 try{pubs=await get("")}catch(e){pubs=[];return false}
 // Signály čerstvosti jsou bonus: když některý dotaz nevyjde, jede se dál bez něj
 let rot=[],fresh=[],top=[];try{await wait(GAP/2);rot=await get("prop_ids[]=14&",true)}catch(e){}
 try{const c=mergeSignals(pubs,rot,[]).map(p=>({...p,d:km(st.pos,p.pos)})).sort((a,b)=>score(b,r)-score(a,r))[0];if(c){await wait(GAP/2);const h=await load(`${PD}/restaurace-a-hospody/x/${c.id}-x`),d=h&&parsePub(h,c.id);if(d){d.t=Date.now();det[c.id]=d;keep()}
  const ar=h&&areaOf(h);if(ar){await wait(GAP/2);const l=await load(PD+ar),ids=l?newBeers(l):[];if(ids.length){await wait(GAP/2);const q=l=>get(l.map(i=>`beer_ids[]=${i}&`).join(""),true);fresh=await q(ids);await wait(GAP/2);top=await q(ids.slice(0,15))}}}}catch(e){}
 pubs=mergeSignals(pubs,rot,fresh,top);write("lovec-map3",{t:Date.now(),pos:st.pos,r,pubs});return true}
const nearPubs=()=>pubs.map(p=>({...p,d:km(st.pos,p.pos)})).filter(p=>p.d<=st.km).sort((a,b)=>a.d-b.d);

async function verify(list){if(!APP||busy||!list.length)return;busy=true;const me=run;let bad=0;
 for(let i=0;i<list.length;i++){frac=(i+1)/list.length;prog=`Ověřuji hospody, ${i+1} z ${list.length}`;drawProg();const p=list[i];
  const h=await load(`${PD}/restaurace-a-hospody/x/${p.id}-x`),d=h&&parsePub(h,p.id);if(me!==run)break;
  if(d){d.t=Date.now();det[p.id]=d;bad=0;keep();draw()}else if(++bad>=3){say("Pivní deníček teď neodpovídá. Zkus to za chvíli.");break}
  if(i<list.length-1)await wait(GAP);if(me!==run)break}
 busy=false;prog="";draw()}

// Nová data ze sběrače. Net.java je drží v souboru a ptá se nejvýš jednou za 6 hodin
let feedAt=0;
async function loadFeed(){if(!APP||feed!==FEED&&Date.now()-feedAt<6*36e5)return;const t=await load(FEED_URL);try{const f=JSON.parse(t);if(f.v===1&&f.cas>=feed.cas&&f.mista.length>500){feed=f;feedAt=Date.now()}}catch(e){}}
async function start(){const me=++run;while(busy)await wait(100);if(me!==run)return;say("");shown=30;bottles=[];shop={};pubs=[];diary=0;draw();await loadFeed();if(me===run){targets();draw()}}
// Doplněk: hospody z Pivního deníčku se ověří, až když o to člověk požádá
let diary=0;
async function askDiary(){if(!APP||busy)return;const me=run;if(!pubs.length){busy=true;diary=1;prog="Hledám hospody v Pivním deníčku";frac=.08;draw();const ok=await loadMap();busy=false;prog="";if(me!==run)return;if(!ok){say("Pivní deníček teď neodpovídá.");draw();return}}
 await verify(nextPubs(nearPubs(),det,BATCH,st.km))}

// Lahvová piva z prodejny Beershopu, když je v dosahu
const shopNear=()=>SPEC.filter(s=>s.n.startsWith("Beershop ")&&km(st.pos,s.pos)<=st.km)[0];
async function loadShop(cat){const s=shopNear();if(!s||busy||!APP)return;busy=true;const me=run,city=s.n.slice(9),c=shop[cat]??={i:0,list:null};shop.err="";
 if(!c.list){prog="Stahuji nabídku Beershopu";drawProg();const h=await load(BS+cat);c.list=h?parseList(h):[];if(!c.list.length){shop.err="Nabídku Beershopu se nepodařilo přečíst.";delete shop[cat]}}
 const end=Math.min(c.list.length,c.i+10);let bad=0;
 for(;c.i<end&&me===run;c.i++){frac=(c.i+1)/end;prog=`Kontroluji regál, ${c.i+1} z ${end}`;drawProg();const o=c.list[c.i],h=await load(BS+o.url),k=h&&parseStock(h,city);
  if(k==null){if(++bad>3){shop.err="Počty kusů se nepodařilo přečíst.";break}}else if(k>0&&!bottles.some(b=>b.url===BS+o.url)){bottles.push({n:o.n,k,price:o.price.replace(/\D/g,""),s:s.id,shop:s.n,addr:s.a,pos:s.pos,url:BS+o.url});draw()}await wait(500)}
 busy=false;prog="";draw()}

function drawProg(){$("prog").innerHTML=prog?`<p class="s">${prog}</p><div class="bar"><i style="width:${Math.round(frac*100)}%"></i></div>`:""}

// Sklenice: barva je druh piva, hladina je šance
function glass(p,k,cls=""){const c=KINDS[k]?.[1]||k,h=p==null?0:Math.round(18+p*92),y=122-h;
 return`<svg class="${cls}" viewBox="0 0 88 130" aria-hidden="true"><g clip-path="url(#sklo)"><rect width="88" height="130" fill="#fff" opacity=".22"/>${p==null?"":`<rect y="${y}" width="88" height="130" fill="${c}"/><path d="M58 ${y}H88V130H52Z" opacity=".16"/><path d="M20 ${y+16}L25 112" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity=".4"/><path d="M0 ${y+4}V${y-9}Q10 ${y-17} 22 ${y-11}Q34 ${y-19} 47 ${y-11}Q60 ${y-18} 70 ${y-10}Q80 ${y-15} 88 ${y-8}V${y+4}Q76 ${y+10} 64 ${y+4}Q50 ${y+11} 36 ${y+4}Q18 ${y+10} 0 ${y+4}Z" fill="#fffdf6"/>`}</g><path d="M9 6H79L70 118Q69 123 64 123H24Q19 123 18 118Z" fill="none" stroke="var(--glass)" stroke-width="4" stroke-linejoin="round"${p==null?' stroke-dasharray="7 7"':""}/></svg>`}
const ICON=["M6 4h12l-2 17H8zM7 10h10","M3 21V10l6 4v-4l6 4V4h6v17zM8 21v-3M13 21v-3","M6 17V10a6 6 0 0 1 12 0v7l2 2H4zM10 22h4"];
const TABS=["Piva","Pivovary","Hlídání"];
const bg=k=>`background:${{sour:"#f58fab",dark:"#3a1d14",strong:"#dd7a45",ipa:"#ffae45",lager:"#ffd057",other:"#f0b04f"}[k]}`,dk=k=>k==="dark"?"dk":"";
const liquid=k=>k==="dark"?"#7a4029":k;
const op=x=>{const s=openState(x,Date.now());return s?s.text:""};
const kindOf=o=>o.own?(o.best.what?.length?kind(o.best.what[0]):"other"):kind(o.id[0]==="b"?o.n:o.best.what?.[0]||"ležák");
const many=(c,a,b,z)=>`${c} ${c===1?a:c<5?b:z}`;
const price=x=>x.price?`${x.price} Kč${x.vol?` za ${String(x.vol).replace(".",",")} l`:""}`:"";
const seen=x=>x.stock||x.ks?`${x.stock||(x.ks>9?"10 a víc":x.ks)} ks na regálu`:x.cnt?ago(x.age):SRC[x.src[0]].replace(/ podle vzdál.*/,"");
const TYP={retez:"Supermarket",pivoteka:"Pivotéka",napoje:"Prodejna nápojů",pivovar:"Pivovar",hospoda:"Hospoda"};
function row(o){const x=o.best,k=o.pl.length;
 return`<button class="li" data-open="${esc(o.id)}">${glass(x.p,kindOf(o))}<span><h3>${esc(o.n)}${o.nov?` <i class="nw">${o.nov<2?"dnes nové":"nové"}</i>`:""}</h3>${o.own&&x.what?.length?`<p>${esc(varList(o).slice(0,2).join(", "))}${varList(o).length>2?" a další":""}</p>`:o.vyber?"<p>Které pivo zrovna mají, nevím.</p>":""}<p>${esc(x.name)}${k>1?` a ${many(k-1,"další místo","další místa","dalších míst")}`:""}</p><p class="s">${far(x.d)}, ${seen(x)}${op(x)?`<br>${op(x)}`:x.t==="pivovar"?"<br>otevírací dobu neznám, ověř ji":""}</p></span><span class="n">${ten(x.p)}${x.price?`<small>${esc(x.price)} Kč${x.vol?`<br>${String(x.vol).replace(".",",")} l`:""}</small>`:""}</span></button>`}
// "Lobeč 12° Irish Dry Stout" u Lobče zkrátíme na "12° Irish Dry Stout": slova z názvu pivovaru na začátku vynecháme
const short=(n,b)=>{const B=new Set(ascii(b).split(/[^a-z0-9]+/).filter(x=>x.length>2).map(x=>x.slice(0,5))),w=n.split(" ");while(w.length>1&&(B.has(ascii(w[0]).replace(/[^a-z0-9]/g,"").slice(0,5))||/^[-–]$/.test(w[0])))w.shift();const t=w.join(" ");return t[0].toUpperCase()+t.slice(1)};
const varList=o=>[...new Set(o.best.what.map(w=>short(w,o.brew)))];
let last={beers:[],brews:[],near:[]},listed={title:"",items:[]};
const shareBtn=l=>l.length?`<button class="sh" data-share="1">Sdílet</button>`:"",around=()=>`${st.name||hereName(st.pos)||"moje okolí"}, do ${st.km} km`;
// Po „Neměli“ zůstává pivo den v datech, aby šlo překlep vrátit, ale v seznamu už není
const visible=()=>last.beers.filter(o=>o.best.p>=.12&&(big||!isBig(o.brew)));
let farL=[];
const ORD=[["Nejlepší trefa",null],["Nejblíž",(a,b)=>a.best.d-b.best.d],["Nejjistější",(a,b)=>b.best.p-a.best.p]];
const modes=()=>`<div class="seg mode" role="group" aria-label="Co hledáš">${["Všude","Koupit domů","Na místě"].map((n,i)=>`<button data-mode="${i}" aria-pressed="${i===st.mode}">${n}</button>`).join("")}</div>`;
const updated=()=>{const d=Math.round((Date.now()/1000-feed.cas)/86400);return d<1?"dnes":d<2?"včera":`před ${d} dny`};
const more=(l)=>l.length>shown?`<button class="more" data-more="1">Ukázat další (${l.length-shown})</button>`:"";
const about=()=>`<button class="peek" data-how="1"><span><b>Jak to vím?</b>Podívej se, odkud beru data, kam pivo doteče a jak jsem dopadl proti skutečnému regálu.</span>${[["lager",.4],["ipa",.65],["strong",.9]].map(([k,p])=>glass(p,k)).join("")}</button>`;
// Nová verze appky: při otevření i návratu, nejvýš jednou za hodinu, se podívá do verze.json, stažení i instalaci potvrzuje člověk. Android přijme jen APK se stejným podpisem.
const VER_URL="https://raw.githubusercontent.com/fialavoj-blip/Lovec-speci-l-/main/verze.json",APK_URL="https://raw.githubusercontent.com/fialavoj-blip/Lovec-speci-l-/main/apk/lovec-specialu.apk";
let ver=read("lovec-ver",{});const newer=()=>APP&&Android.version&&ver.kod>Android.version()&&!(ver.kod===ver.skip&&Date.now()<ver.until);
const HOUR=3600000;let verMsg="",verBusy=false;
async function checkVersion(hand){if(!APP||!Android.version||verBusy||!hand&&Date.now()-(ver.t||0)<HOUR)return;verBusy=true;if(hand){verMsg="Zjišťuji…";draw()}let ok=false;
 try{const v=JSON.parse(await load(VER_URL));if(Number.isInteger(v.kod)){ok=true;ver={...ver,kod:v.kod,nazev:String(v.nazev||"").slice(0,12),co:String(v.co||"").slice(0,200),t:Date.now()};if(hand)ver.until=0;write("lovec-ver",ver)}}catch(e){}
 verBusy=false;if(hand)verMsg=!ok?"Nepodařilo se to zjistit. Zkontroluj připojení a zkus to znovu.":newer()?"":"Máš nejnovější verzi.";if(hand||newer())draw()}
// Vzkaz z dílny: krátký text ze zprava.json, třeba na čem se zrovna pracuje. Sám zmizí po uplynutí platnosti, jde i zavřít.
const MSG_URL="https://raw.githubusercontent.com/fialavoj-blip/Lovec-speci-l-/main/zprava.json";let msg=read("lovec-msg",{});
async function checkMsg(){if(!APP||Date.now()-(msg.t||0)<10*6e4)return;try{const m=JSON.parse(await load(MSG_URL));if(m&&typeof m.text==="string"){msg={...msg,t:Date.now(),id:String(m.id),text:m.text.slice(0,400),kdy:+m.kdy||0,do:+m.do||0};write("lovec-msg",msg);if(!cur&&!query)draw()}}catch(e){}}
// Avatar vzkazů: sklenice se zaměřovačem místo monoklu. Rozsvítí se, rozhlédne a mrkne; kdo má v telefonu vypnuté animace, vidí ho v klidu.
const AVATAR=`<svg class="ava" viewBox="0 0 100 124" aria-hidden="true"><circle class="glow" cx="50" cy="66" r="48" fill="#f3b51f"/><path d="M17 40L25 112Q26 119 33 119H67Q74 119 75 112L83 40Z" fill="#f3b51f"/><path d="M62 40H83L75 112Q74 119 67 119H56Z" fill="#d9861f" opacity=".55"/><path class="foam" d="M13 42Q6 27 21 21Q24 7 40 13Q52 1 63 13Q79 7 81 22Q95 28 87 42Q77 50 67 43Q53 52 40 43Q25 51 13 42Z" fill="#fffdf6"/><path d="M17 42L25 112Q26 119 33 119H67Q74 119 75 112L83 42" fill="none" stroke="#21130d" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/><path d="M13 42Q6 27 21 21Q24 7 40 13Q52 1 63 13Q79 7 81 22Q95 28 87 42Q77 50 67 43Q53 52 40 43Q25 51 13 42Z" fill="none" stroke="#21130d" stroke-width="4" stroke-linejoin="round"/>
<path class="brow" d="M27 55Q35 48 43 53" fill="none" stroke="#21130d" stroke-width="4.5" stroke-linecap="round"/><g class="eyes"><ellipse cx="36" cy="69" rx="8.5" ry="9.5" fill="#fffdf6"/><ellipse cx="63" cy="69" rx="8.5" ry="9.5" fill="#fffdf6"/><g class="pup"><circle cx="37" cy="70" r="4.6" fill="#21130d"/><circle cx="64" cy="70" r="4.6" fill="#21130d"/><circle cx="38.600" cy="68.200" r="1.500" fill="#fffdf6"/><circle cx="65.600" cy="68.200" r="1.500" fill="#fffdf6"/></g></g><circle cx="63" cy="69" r="14" fill="none" stroke="#21130d" stroke-width="3.500"/><path d="M63 50v9M63 79v9M44 69h9M73 69h9" stroke="#21130d" stroke-width="3.500" stroke-linecap="round"/><path d="M36 96Q46 102 58 95" fill="none" stroke="#21130d" stroke-width="4.500" stroke-linecap="round"/></svg>`;
const vMsg=()=>APP&&msg.text&&msg.id!==msg.zav&&Date.now()<msg.do?`<div class="note msg">${AVATAR}<section><b>Vzkaz z dílny</b><p>${esc(msg.text)}</p></section><div><span class="s">${new Date(msg.kdy).toLocaleString("cs-CZ",{weekday:"short",hour:"numeric",minute:"2-digit"})}, píše Claude</span><button data-msgx="1">Zavřít</button></div></div>`:"";
const vVersion=()=>APP&&Android.version?`<span class="lb">Verze appky</span>${update()||`<p class="s" role="status">${verMsg||"Novou verzi hledám při otevření appky."}</p>`}<button class="more" id="verNow" ${verBusy?"disabled":""}>Zkontrolovat novou verzi</button>${locinfo()?`<span class="lb">Poloha v telefonu</span><p class="s" id="linfo">${esc(locinfo())}</p>`:""}`:"";
const update=()=>newer()?`<div class="note upd"><b>Je nová verze ${esc(ver.nazev)}</b><p>${esc(ver.co)}</p><div><a class="cta" href="${APK_URL}">Stáhnout</a><button data-later="1">Později</button></div><p class="s">Po stažení soubor otevři a dej Aktualizovat. Nastavení ti zůstane.</p></div>`:"";
// Stará data přiznáme rovnou nad seznamem; šance konkrétních piv mezitím klesá sama (aging v core.js)
const stale=()=>{const d=Math.floor((Date.now()/1000-feed.cas)/86400);return d>=3?`<p class="note" style="margin-top:12px"><b>Data jsou ${d} ${d<5?"dny":"dní"} stará.</b> ${APP?"Připoj se k internetu a otevři appku znovu, novější si stáhnu.":"Novější má appka v Androidu."}</p>`:""};
function vBeers(){const raw=visible().filter(o=>sty<0?o.nov:o.own||o.vyber?!sty:styleOk(o.n,sty)&&(sty||!o.vari)),now=Date.now(),os=o=>openState(o.best,now),SRT=l=>order?[...l].sort(ORD[order][1]):varied(l,o=>o.rank*worth(o,feed)*(o.nov?1.25:1)*(os(o)?.open===false?.6:1)),
  jis=SRT(raw.filter(o=>sure(o.best))),moz=SRT(raw.filter(o=>!sure(o.best))),t=!order&&!sty?jis.find(o=>os(o)?.open&&!os(o).unsure)||jis.find(o=>!os(o)?.unsure)||jis[0]:null,l=t?jis.filter(o=>o!==t):jis,s=APP&&st.mode!==2&&shopNear(),left=last.near.filter(p=>!det[p.id]).length,nn=visible().filter(o=>o.nov).length;
 const br=jis.length+moz.length<10&&!sty?last.brews.filter(o=>!isBig(o.n)).slice(0,8):[];
 // Nic jistého v okruhu: řekneme to a ukážeme nejbližší jistotu dál
 farL=[];if(!jis.length&&!sty){const f=build({pos:st.pos,radius:80,feed,rep:st.rep,mode:st.mode,now,near:st.km}).beers.filter(o=>sure(o.best)&&!isBig(o.brew)).sort((a,b)=>a.best.d-b.best.d)[0];if(f)farL=[f]}
 listed={title:`${sty>0?STYLES[sty][0]:sty<0?"Nová piva":"Piva"} v okolí: ${around()}`,items:[...(t?[t]:farL),...l,...moz]};
 const J=feed.test?.jiste,nj=Math.min(shown,Math.max(12,shown-18));
 return modes()+update()+vMsg()+stale()+(holiday(new Date(now))?`<p class="note" style="margin-top:12px"><b>Dnes je svátek.</b> Malé obchody a hospody můžou mít zavřeno, i když tu svítí otevřeno. Radši to ověř.</p>`:"")+(t?`<button class="tip ${dk(kindOf(t))}" style="${bg(kindOf(t))}" data-open="${esc(t.id)}"><div><b>Nejlepší trefa</b><h2>${esc(t.n)}</h2>${t.nov?`<b>Nové od ${t.nov<2?"dneška":t.nov<3?"včerejška":"tohoto týdne"}</b>`:""}<b class="n">Skoro jistě</b>${esc(t.best.name)}, ${far(t.best.d)}<br>${op(t.best)?op(t.best)[0].toUpperCase()+op(t.best).slice(1):"Otevírací dobu neznám"}</div>${glass(t.best.p,liquid(kindOf(t)))}</button>`:"")
 +(farL.length?`<div class="note" style="margin-top:14px"><b>Do ${st.km} km nemám nic jistého</b><p>Nejblíž je tohle. Níž jsou věci, které tu být můžou, ale neručím za ně.${TT("poust")}</p></div>${farL.map(row).join("")}`:"")
 +`<div class="chips" role="group" aria-label="Druh piva">${STYLES.map((x,i)=>`<button data-sty="${i}" aria-pressed="${i===sty}">${x[0]}</button>${!i&&nn?`<button data-sty="-1" aria-pressed="${sty<0}">Nové (${nn})</button>`:""}`).join("")}</div><div class="ord"><label for="ord">Řadit podle</label><select id="ord">${ORD.map((x,i)=>`<option value="${i}" ${i===order?"selected":""}>${x[0]}</option>`).join("")}</select>${shareBtn(listed.items)}</div>`
 +(l.length?`<h2 class="h tier">Skoro jistě</h2><p class="s">${J?`Kontroluju to každý den. Co jsem takhle označil, to měl obchod na skladě i další den v ${Math.floor(J[1]*100)} % z ${cz0(J[0])} případů.`:"Znám sklad, regál nebo přímo pivovar."}</p>${l.slice(0,nj).map(row).join("")}`:"")+(l.length>nj?`<button class="more" data-more="1">Ukázat další jisté (${l.length-nj})</button>`:"")
 +(moz.length?`<h2 class="h tier">Možná</h2><p class="s">Letáky, supermarkety a místa, kde neznám sklad nebo otevírací dobu. Ber to jako bonus cestou, nebo předem zavolej.</p>${moz.slice(0,shown).map(row).join("")}`:"")
 +(jis.length+moz.length||busy?"":`<div class="empty"><h2>${sty?"Tenhle druh tu neznám":"Konkrétní pivo tu neznám"}</h2><p>Zkus větší vzdálenost nebo jiný druh. Pivovary, na které tu máš šanci, jsou v záložce Pivovary.</p></div>`)+more(moz)
 +(br.length?`<h2 class="h">Pivovary, na které tu máš šanci</h2><p class="s">Konkrétní pivo neznám, ale něco od nich čekám.</p>${br.map(row).join("")}`:"")
 +(APP&&st.mode!==1&&(!diary||left)?`<h2 class="h">Co se teď čepuje</h2><p class="s">Zeptám se Pivního deníčku, co lidé v okolních hospodách nedávno pili.</p><button class="more" data-ver="*" ${busy?"disabled":""}>${diary?"Prověřit další hospody":"Prověřit hospody"}</button>`:"")
 +(s?`<h2 class="h">Regál Beershopu naživo</h2><p class="s">${esc(s.n)}, ${far(km(st.pos,s.pos))}. Vyber druh a ověřím počty kusů na prodejně.</p><div class="chips wrap">${CATS.map(([n,p])=>`<button data-cat="${p}" aria-pressed="${!!shop[p]}" ${busy||shop[p]?.list&&shop[p].i>=shop[p].list.length?"disabled":""}>${n}</button>`).join("")}</div>${shop.err?`<p>${shop.err}</p>`:""}`:"")+addBtn+about()}
const cz0=n=>String(n).replace(/\B(?=(\d{3})+$)/g,"\u00a0"),addBtn=`<button class="more" data-add="1">Vidím pivo, které tu nemáš</button>`;
// Pivo, které appka nezná: název a jedno z nejbližších míst
let addTo=null;
const nearShops=()=>feed.mista.map(m=>({m,d:km(st.pos,m.p)})).sort((a,b)=>a.d-b.d).slice(0,8);
function vAdd(){return`<div><div class="hero" style="background:#f0b04f"><button class="bk" data-back="1"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>Zpět</button><div class="tx"><b>Vidím pivo, které tu nemáš</b><h2 id="dt">Co jsi našel?</h2></div></div>
 <div class="in"><label class="lb" for="addN">Pivovar a pivo</label><input class="fld" id="addN" placeholder="Třeba Obora 12° IPA" autocomplete="off" maxlength="60"><span class="lb">Kde to je</span><div class="places" id="addP">${nearShops().map(({m,d})=>`<button data-addto="${esc(m.i)}" aria-pressed="${addTo===m.i}">${esc(m.n)}<span class="s">${TYP[m.t]}, ${m.a?esc(m.a)+", ":""}${far(d)}</span></button>`).join("")}</div>
 <p class="s">${st.gps?"Podle tvojí polohy.":"Místa kolem vybrané obce. Stojíš jinde? Nahoře změň místo."}</p><button class="cta" id="addOk">Uložit</button><p class="s" id="addE" role="status"></p></div></div>`}
function vBrews(){const l=last.brews.filter(o=>big||!isBig(o.n)).sort(order?ORD[order][1]:(a,b)=>b.rank-a.rank);listed={title:`Čí pivo tu seženeš: ${around()}`,items:l};
 return modes()+`<div class="ord"><label for="ord">Řadit podle</label><select id="ord">${ORD.map((x,i)=>`<option value="${i}" ${i===order?"selected":""}>${x[0]}</option>`).join("")}</select>${shareBtn(l)}</div>`+(l.slice(0,shown).map(row).join("")||`<div class="empty"><h2>Žádný pivovar v dosahu</h2><p>Zkus větší vzdálenost.</p></div>`)+more(l)+about()}
const tipNow=sent=>pickTip(last.beers,{kinds:st.kinds,watch:st.watch.map(w=>w.k),wants:st.want,sent,now:Date.now(),feed});
function vWatch(){const t=tipNow({});
 return`<h2 class="h">Dám vědět, když se objeví něco dobrého</h2><p>Dohromady nejvýš 3 upozornění denně, jedno z nich je vždy vyhrazené pro pivo, které sis nechal připomenout. Odpoledne hlídám okolí místa, kde jsi appku naposledy použil${st.name?` (${esc(st.name)})`:""}, do ${st.km} km.</p>
 <button class="sw" role="switch" id="push" aria-checked="${st.push}">Posílat upozornění<i></i></button>${APP?"":`<p class="s" style="margin-top:8px">Upozornění chodí jen z appky v Androidu.</p>`}
 <button class="sw" role="switch" id="here" aria-checked="${!!st.here}">Všimni si, kde jsem<i></i></button><p class="s" style="margin-top:8px">Když se někde zastavíš a do 3 km bude něco dobrého, ozvu se. Jen mezi 10. a 21. hodinou. Android se zeptá na polohu, zvol „Povolit vždy“. Poloha zůstává v telefonu.</p>
 <span class="lb">Co tě zajímá</span><div class="chips wrap">${Object.entries(KINDS).map(([k,v])=>`<button data-kind="${k}" aria-pressed="${st.kinds.includes(k)}">${v[0]}</button>`).join("")}</div>
 <span class="lb">Připomenout, až budu poblíž</span>${st.want.length?st.want.map(w=>`<div class="wl"><span><b>${esc(w.n)}</b><br><span class="s">${wantState(w)}</span></span><button data-want="${esc(w.n)}" data-wb="${w.b?"1":""}" aria-label="Zrušit připomenutí ${esc(w.n)}">Zrušit</button></div>`).join(""):`<p class="s">Nic. Zapneš to v detailu piva, nebo pivo pošli z Untappdu přes Sdílet a vyber Lovec speciálů.</p>`}
 <span class="lb">Hlídané pivovary</span>${st.watch.length?`<div class="chips wrap">${st.watch.map(w=>`<button data-un="${esc(w.k)}" aria-pressed="true" aria-label="Přestat hlídat ${esc(w.n)}">${esc(w.n)} ×</button>`).join("")}</div>`:`<p class="s">Zatím žádné. Přidáš je v detailu piva nebo pivovaru.</p>`}
 <span class="lb">Teď by přišlo</span>${t?`<div class="note"><b>${esc(tipText(t)[0])}</b><p>${esc(tipText(t)[1])}</p></div>`:`<p class="s">Nic dost jistého a čerstvého. V takový den mlčím.</p>`}${APP&&st.push?`<button class="more" id="test">Poslat zkušební upozornění</button>`:""}${vReport()}${vVersion()}`}
const tipText=o=>[`${o.n}: ${sure(o.best)?"skoro jistě":`šance ${ten(o.best.p)}`}`,`${o.best.name}, ${far(o.best.d)}. ${seen(o.best)[0].toUpperCase()+seen(o.best).slice(1)}${o.best.price?`, ${price(o.best)}`:""}.`];

// Stejný řetězec se stejnou šancí je jedna karta s nejbližší prodejnou, ostatní jsou pod rozkliknutím
const openG=new Set(),groups=pl=>{const m=new Map();for(const x of pl){const k=x.t==="retez"?chainOf({n:x.name}):x.s;m.has(k)?m.get(k).push(x):m.set(k,[x])}return[...m.values()]};
function vSearch(){const w=ascii(query).split(/\s+/).filter(Boolean),only=t=>{t=ascii(t);return w.every(x=>t.includes(x))},r=build({pos:st.pos,radius:500,near:40,feed,rep:st.rep,mode:st.mode,now:Date.now(),only}),B=r.brews.slice(0,12),P=r.beers.filter(o=>o.best.p>=.12).slice(0,40);hits=[...r.beers,...r.brews];
 const far=[...B,...P].length&&![...B,...P].some(o=>o.pl.some(x=>x.d<=st.km));
 listed={title:`Hledám „${query}“ kolem: ${st.name||hereName(st.pos)||"moje okolí"}${far?`. Do ${st.km} km nic, nejblíž je tohle`:""}`,items:[...B,...P.filter(o=>!o.own||!B.length)]};
 const pl=findPlace(query,3).filter(p=>ascii(p.n).startsWith(ascii(query)));
 return(pl.length&&B.length+P.length<1||pl.some(p=>ascii(p.n)===ascii(query))?`<div class="places"><p class="s">Hledáš místo?</p>${pl.map(placeBtn).join("")}</div>`:"")+modes()+(far?`<p class="note" style="margin-top:14px">V okruhu ${st.km} km ho nevidím. Tady je nejblíž.</p>`:"")+(listed.items.length?`<div class="ord"><span>${many(listed.items.length,"výsledek","výsledky","výsledků")}</span>${shareBtn(listed.items)}</div>`:"")+(B.length?`<h2 class="h">Pivovary</h2>${B.map(row).join("")}`:"")+(P.length?`<h2 class="h">Piva</h2>${P.map(row).join("")}`:"")+(B.length||P.length||pl.length?"":`<div class="empty"><h2>„${esc(query)}“ teď nikde nevidím</h2><p>Zkus kratší část názvu, třeba jen pivovar. Nebo si ho nech připomenout, až se objeví.${TT("nikde")}</p><button class="cta" style="margin-top:16px" data-want="${esc(query)}" data-wb="">${st.want.some(w=>ascii(w.n)===ascii(query))?"Zrušit připomenutí":"Připomeň mi ho"}</button></div>`)}
const fresh=()=>st.rep.filter(r=>r.t>st.sentAt).length;
function vReport(){const n=fresh(),y=st.rep.filter(r=>r.ok).length;return`<h2 class="h">Pomoz tipům</h2><p>${st.rep.length?`Zatím jsi odklikl ${y}× Měli a ${st.rep.length-y}× Neměli. `:"Když u piva klepneš na Měli nebo Neměli, tipy se zpřesní. "}Zůstává to v telefonu, dokud to sám nepošleš. Autorovi hlášení ukáže, kde se appka plete.</p><button class="more" id="send" ${st.rep.length?"":"disabled"}>${n?`Poslat hlášení (${n} ${n===1?"nové":n<5?"nová":"nových"})`:st.rep.length?"Poslat hlášení znovu":"Zatím není co poslat"}</button>${addBtn}`}
function report(){const d=t=>new Date(t).toLocaleDateString("cs-CZ"),y=st.rep.filter(r=>r.ok).length;return[`Lovec speciálů, hlášení ${d(Date.now())}`,`Měli ${y}, neměli ${st.rep.length-y}`,"",...st.rep.slice(-150).map(r=>`${r.nov?"NOVÉ":r.ok?"MĚLI":"NEMĚLI"} | ${r.b} | ${r.w||"?"} | ${r.s} | tip ${r.p!=null?Math.round(r.p*100)+" %":"?"} | ${d(r.t)}`),...(locinfo()?["",`POLOHA | ${locinfo()}`]:[])].join("\n")}
// Jak je na tom telefon s polohou (bez souřadnic): bez toho se chyba polohy na dálku hledá naslepo
const locinfo=()=>{try{return APP&&Android.locinfo?.()||""}catch(e){return""}};
async function shareOut(b){try{const o=b.dataset.share==="d"&&find(cur);if(await shareText(o?shDetail(o):shList(listed),"Sdílet"))b.textContent="Zkopírováno"}catch(e){b.textContent="Nejde to"}}
async function sendReport(){const t=report();try{if(await shareText(t,"Poslat hlášení"))say("Hlášení je zkopírované, vlož ho do zprávy.");st.sentAt=Date.now();save();draw()}catch(e){say("Hlášení se nepodařilo předat.")}}
// Připomenutí: přepnutí uloží přání, pošle Androidu místa k hlídání a případně si vyžádá polohu na pozadí
// U „vlastního piva“ a regionálního výběru konkrétní pivo neznáme, připomíná se tedy pivovar
const wantKey=o=>o.id[0]==="w"?[o.n,true]:o.own||o.vyber?[o.brew,true]:[o.n,false],wants=o=>{const[n,b]=wantKey(o);return st.want.some(w=>w.b===b&&ascii(w.n)===ascii(n))};
function targets(){if(APP&&Android.targets)Android.targets(wantPlaces(st.want,feed).slice(0,300).map(x=>x.p.join(",")).join(";"))}
function toggleWant(n,b){const i=st.want.findIndex(w=>w.b===b&&ascii(w.n)===ascii(n));if(i>=0)st.want.splice(i,1);else st.want.push(wantOf(n,b));save();targets();draw();if(i<0){if(!APP)say("Zapamatováno. Upozornění na cestě posílá jen appka v Androidu.");else if(!st.here)Android.here(true)}}
const wantState=w=>{const l=wantPlaces([w],feed);if(!l.length)return"zatím ho nikde nevidím, hlídám dál";const d=Math.min(...l.map(x=>km(st.pos,x.p)));return`znám ${many(l.length,"místo","místa","míst")}, nejblíž ${far(d)}`};
function vDetail(o){const beer=o.id[0]==="b",k=kindOf(o),x=o.best,b=beer?o.brew:o.n,w=st.watch.some(v=>v.k===key(b));
 const place=x=>{const r=st.rep.filter(r=>r.s===x.s&&r.b===x.rb).pop();return`<div class="pl"><h3>${esc(x.name)}<span>${ten(x.p)}</span></h3><p>${TYP[x.t]}, ${x.addr?esc(x.addr)+", ":""}${far(x.d)}${beer&&x.price?`, ${esc(price(x))}`:""}</p>${x.what?.length?`<p>${x.what.map(esc).join(", ")}</p>`:""}${op(x)?`<p><b>${op(x)[0].toUpperCase()+op(x).slice(1)}</b></p>`:""}<p class="s">Proč: ${x.stock?`na prodejně ${x.stock} ks`:x.cnt?`naposledy tam bylo ${ago(x.age)}, celkem ${many(x.cnt,"zapsané pivo","zapsaná piva","zapsaných piv")}`:x.src.map(s=>SRC[s]).join(", ")}</p>
  <div class="act"><a class="cta" href="${nav(x)}">Navigovat</a>${x.stock?"":`<button data-rep="1" data-s="${x.s}" data-b="${esc(x.rb)}" data-w="${esc(x.name)}" data-p="${x.p.toFixed(2)}" class="${r?.ok?"on":""}">Měli</button><button data-rep="0" data-s="${x.s}" data-b="${esc(x.rb)}" data-w="${esc(x.name)}" data-p="${x.p.toFixed(2)}" class="${r&&!r.ok?"on":""}">Neměli</button>`}</div>${r?`<p class="s" role="status">${r.ok?"Zapsáno, díky.":T("nemeli")}</p>`:""}${web(x.url)?`<a class="t" href="${esc(x.url)}">Web místa</a>`:""}</div>`};
 const mate=beer?visible().filter(y=>y.id!==o.id&&y.pl.some(p=>p.s===x.s)).slice(0,6):visible().filter(y=>key(y.brew)===key(o.n)).slice(0,8);
 return`<div><div class="hero ${dk(k)}" style="${bg(k)}"><button class="bk" data-back="1"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>Zpět</button><button class="sh" data-share="d">Sdílet</button><div class="tx"><b>${beer?KINDS[k][0]:"Pivovar"}</b><h2 id="dt">${esc(o.n)}</h2><p class="n">${sure(x)?"Skoro jistě":`Šance ${ten(x.p)}`}</p><button class="why" data-how="${esc(b)}">Proč zrovna tolik?</button></div>${glass(x.p,liquid(k),"g")}</div>
 <div class="in">${groups(o.pl).slice(0,8).map(g=>place(g[0]).replace(/<\/div>$/,g.length>1?`<details data-g="${esc(o.id+chainOf({n:g[0].name}))}" ${openG.has(o.id+chainOf({n:g[0].name}))?"open":""}><summary>${many(g.length-1,"další prodejna","další prodejny","dalších prodejen")} ${esc(g[0].name)}</summary>${g.slice(1,9).map(place).join("")}</details></div>`:"</div>")).join("")}
 ${beer?`<a class="t" href="https://untappd.com/search?q=${encodeURIComponent(o.own||o.vyber?b:o.n.replace(/\s*\d+([.,]\d+)?\s*°/,""))}">Najít na Untappd</a>`:""}
 <button class="sw" role="switch" data-want="${esc(wantKey(o)[0])}" data-wb="${wantKey(o)[1]?"1":""}" aria-checked="${wants(o)}">Připomeň mi, až budu poblíž<i></i></button>
 <button class="sw" role="switch" data-watch="${esc(b)}" aria-checked="${w}">Hlídat pivovar ${esc(b)}<i></i></button>
 ${mate.length?`<h2 class="h">${beer?"Když už tam budeš":"Jejich piva v okolí"}</h2>${mate.map(row).join("")}`:""}</div></div>`}
const find=id=>[...farL,...hits,...last.beers,...last.brews].find(o=>o.id===id);
function draw(){if(WATCH)return;const on=!!st.pos;$("intro").hidden=on;$("top").hidden=$("nav").hidden=!on;$("view").hidden=!on;if(!on)return;
 $("where").innerHTML=`${esc(st.name||hereName(st.pos)||"Kolem mě")}, do ${st.km} km<span>Změnit</span>`;$("km").innerHTML=[5,10,25,50].map(k=>`<button data-k="${k}" aria-pressed="${k===st.km}">${k} km</button>`).join("");
 last=build({pos:st.pos,radius:st.km,pubs,det,feed,bottles,rep:st.rep,mode:st.mode,now:Date.now()});
 [...$("nav").children].forEach((b,i)=>{b.innerHTML=`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICON[i]}"/></svg>${TABS[i]}`;i===tab?b.setAttribute("aria-current","page"):b.removeAttribute("aria-current")});
 const ch=document.querySelector("#view .chips")?.scrollLeft||0;$("view").innerHTML=query?vSearch():[vBeers,vBrews,vWatch][tab]();const c2=document.querySelector("#view .chips");if(c2)c2.scrollLeft=ch;drawProg();
 if(cur==="+"){if($("detail").hidden||!$("addN")){$("detail").innerHTML=vAdd();$("detail").hidden=false;$("detail").scrollTop=0;document.body.style.overflow="hidden"}return}
 const o=cur&&find(cur);if(o){const y=$("detail").hidden?0:$("detail").scrollTop;$("detail").innerHTML=vDetail(o);$("detail").hidden=false;$("detail").scrollTop=y;document.body.style.overflow="hidden"}else if(!busy&&!prog||!cur){$("detail").hidden=true;cur=null;document.body.style.overflow=""}}
// Detail a tlačítko Zpět v Androidu. window.back vrací true, když bylo co zavřít.
// Tip z cesty nese i místo ("b…@50.1,14.4"), ať se detail otevře tam, kde vznikl
const openItem=x=>{const[,id,la,lo]=x.match(/^(.*?)(?:@([\d.-]+),([\d.-]+))?$/s);if(la){st.pos=[+la,+lo];st.gps=true;st.name="";st.km=Math.max(5,st.km);save()}cur=id;$("detail").hidden=true;draw();$("detail").querySelector(".bk")?.focus({preventScroll:true})};window.openItem=openItem;
window.back=()=>{if(aiming){$("aimX").click();return true}if(!$("how").hidden){closeHow();return true}if(cur&&later){const p=later;cur=later=null;usePos(p);return true}if(cur){const id=cur;cur=null;draw();document.querySelector(`[data-open="${CSS.escape(id)}"]`)?.focus({preventScroll:true});return true}if(query){query="";$("q").value="";hits=[];draw();return true}if(tab){tab=0;draw();return true}return false};

// Běh na pozadí: appka otevře stránku s #watch, ta najde tip, předá ho systému a skončí
const WATCH=/^#(watch|here)$/.test(location.hash);
// Jedno upozornění denně a historii odeslaných hlídá nativní část (Watch.java)
async function watch(){try{const h=new Date().getHours();if(!st.push||!st.pos||h<13||h>=21)return;await loadFeed();
  last=build({pos:st.pos,radius:st.km,feed,rep:st.rep,mode:st.mode,now:Date.now()});const o=tipNow(JSON.parse(Android.sent()));if(o)Android.notify(...tipText(o),o.id)}catch(e){}finally{Android.done()}}

// Zastavil ses někde: nejlepší pivo do 3 km, a když žádné konkrétní neznám, pivovar podložený skutečným zdrojem (ne odhadem modelu)
function hereTip(pos,sent){const r=build({pos,radius:HERE_KM,feed,rep:st.rep,mode:st.mode,now:Date.now()}),w=st.watch.map(x=>x.k),t=pickTip(r.beers,{kinds:st.kinds,watch:w,sent,now:Date.now(),feed});if(t)return t;
 const ok=o=>!isBig(o.n)&&(s=>!s||s.open&&!s.unsure)(openState(o.best,Date.now()))&&sure(o.best)&&["pivovar","pivoteka","napoje"].includes(o.best.t)&&o.best.src.some(s=>s!==7)&&!(Date.now()-(sent[o.id]||0)<21*DAY);
 return r.brews.filter(ok).sort((a,b)=>w.includes(key(b.n))-w.includes(key(a.n))||b.rank-a.rank)[0]||null}
const HERE_KM=3;
// Přání do 1,5 km: stačí šance 65 % a otevřeno, totéž připomene nejdřív za tři dny
function hereWant(pos,sent){if(!st.want.length)return null;const now=Date.now(),r=build({pos,radius:1.5,feed,rep:st.rep,now}),ok=o=>o.best.p>=.65&&!(openState(o.best,now)?.open===false)&&!(now-(sent[o.id]||0)<3*DAY);
 return[...r.beers.filter(o=>ok(o)&&st.want.some(w=>!w.b&&meets(w,o.n,o.brew))),...r.brews.filter(o=>ok(o)&&st.want.some(w=>w.b&&meets(w,o.n,"")))].sort((a,b)=>b.rank-a.rank)[0]||null}
async function here(){try{const[la,lo,full]=JSON.parse(Android.place())||[],p=[la,lo];if(!la||!st.here)return;await loadFeed();targets();const w=hereWant(p,JSON.parse(Android.sent()));
 if(w){Android.notifyWant(`Chtěl jsi: ${w.n}`,`${w.best.name}, ${far(w.best.d)} od tebe. ${op(w.best)?op(w.best)[0].toUpperCase()+op(w.best).slice(1)+", š":"Š"}ance ${ten(w.best.p)}${w.best.price?`, ${price(w.best)}`:""}.`,`${w.id}@${p}`);return}if(!full)return;const o=hereTip(p,JSON.parse(Android.sent()));if(o)Android.notify(`Jsi kousek od: ${o.n}`,`${o.best.name}, ${far(o.best.d)}. ${seen(o.best)[0].toUpperCase()+seen(o.best).slice(1)}, šance ${ten(o.best.p)}.`,`${o.id}@${p}`)}catch(e){}finally{Android.done()}}

// Výběr místa: obce i čtvrti; u stejných jmen pomůže nejbližší město
const PA=PLACES.map(p=>ascii(p.n));
const bigNear=p=>{let b=null,bd=1e9;for(const c of PLACES){if(c.t>1)break;if(c===p)continue;const d=km(c.pos,p.pos)*(c.t?1:.35);if(d<bd){bd=d;b=c}}return b};
const placeLabel=p=>p.t<2?p.n:`${p.n} (${bigNear(p).n})`;
function findPlace(q,n=7){const w=ascii(q).trim();if(w.length<2)return[];const o=[];for(let i=0;i<PA.length;i++){const a=PA[i],k=a===w?0:a.startsWith(w)?1:a.includes(" "+w)||a.includes("-"+w)?2:-1;if(k>=0)o.push([k*10+PLACES[i].t,PLACES[i].n.length,PLACES[i]])}return o.sort((a,b)=>a[0]-b[0]||a[1]-b[1]).slice(0,n).map(x=>x[2])}
// Jméno místa, kde stojíme podle polohy: ukáže, jestli se telefon trefil
const nearPlace=pos=>{let b=null,bd=4;for(const p of PLACES){if(p.t===5||Math.abs(p.pos[0]-pos[0])>.05)continue;const d=km(p.pos,pos);if(d<bd){bd=d;b=p}}return b},hereName=pos=>nearPlace(pos)?.n||"";
function goPlace(p){ceka=later=null;st.name=p.n;st.pos=p.pos;st.gps=false;query="";$("q").value="";hits=[];for(const i of["city","city2"]){$(i).value="";$(i+"L").innerHTML=""}save();panel(false);start();scrollTo(0,0)}
const placeBtn=p=>`<button data-pl="${PLACES.indexOf(p)}">${esc(placeLabel(p))}</button>`;
for(const i of["city","city2"]){const f=()=>{const l=findPlace($(i).value);$(i+"L").innerHTML=l.map(placeBtn).join("")||($(i).value.trim().length>2?`<p class="s">Takové místo neznám. Zkus vedlejší obec nebo čtvrť.</p>`:"")};$(i).oninput=f;$(i).onkeydown=e=>{if(e.key==="Enter"){const p=findPlace($(i).value)[0];if(p)goPlace(p)}};$(i+"L").onclick=e=>{const b=e.target.closest("[data-pl]");if(b)goPlace(PLACES[+b.dataset.pl])}}
let qT;$("q").oninput=e=>{clearTimeout(qT);qT=setTimeout(()=>{const v=e.target.value.trim();query=v.length>1?v:"";if(!query)hits=[];draw()},150)};
$("detail").addEventListener("toggle",e=>{const g=e.target.dataset.g;if(g)e.target.open?openG.add(g):openG.delete(g)},true);
const panel=o=>{$("panel").hidden=!o;$("where").setAttribute("aria-expanded",o)};
// Telefon odpovídá nejdřív rychle a pak případně přesněji. quiet = tichá odpověď (obnovení při otevření appky, nebo zpřesnění po první odpovědi).
// min = stáří ukázané polohy v minutách a telefon ještě měří; null = zatím žádnou nemá a hledá dál; nevyplněné = konečná odpověď
let ceka=null,later=null;const stari=m=>m<60?`${m} min`:`${Math.round(m/60)} h`;
const usePos=p=>{st.pos=p;st.gps=true;st.name="";save();panel(false);start()};
const typing=()=>/^city2?$/.test(document.activeElement?.id)&&!!document.activeElement.value.trim();
const sayLoc=t=>{say(t);if(APP&&Android.locset)$("msg").insertAdjacentHTML("beforeend",'<button id="locset">Otevřít nastavení</button>')};
window.gps=(p,e,quiet,min)=>{
 // Dokud visí zaměřovač, bere se každá odpověď jako odpověď na něj; tichá bez polohy ho jen nechá čekat dál
 if(aiming){if(quiet&&!p)return;quiet=false;aim(false)}else if(!quiet)return;
 $("loc").disabled=$("loc2").disabled=false;const c=ceka;
 if(quiet&&c){ceka=null;
  if(!p)return c.min==null?sayLoc(e):sayLoc(`Novou polohu telefon neposlal, platí ta stará ${stari(c.min)}. Nesedí? Změň místo nahoře.`);
  if(typing()||st.gps&&st.pos&&km(p,st.pos)<.5)return say("");
  // Rozečtený detail nezavíráme pod rukama, nové okolí se ukáže po návratu
  if(cur)later=p;else usePos(p);return}
 if(quiet&&(!p||!st.gps||cur||st.pos&&km(p,st.pos)<.5))return;
 ceka=min===undefined||quiet?null:{min};if(!p)return ceka?say(e):sayLoc(e);
 usePos(p);if(min>=10)say(`Ukazuju okolí podle polohy staré ${stari(min)}, zpřesňuju ji.`)};
$("msg").onclick=e=>{if(e.target.id==="locset")Android.locset()};
// Návrat z nastavení polohy: zkusíme to rovnou znovu
window.znovu=()=>{if(!aiming)$("loc").click()};
$("loc").onclick=$("loc2").onclick=()=>{$("loc").disabled=$("loc2").disabled=true;say("");aim(true);try{Android.locate()}catch(e){gps(null,NOLOC,false)}};
// Zaměřovač při čekání na polohu; ruční výběr čekání ukončí a pozdní odpověď už nic nepřepíše
// Pojistka: zaměřovač se zavře i bez odpovědi telefonu. Nejdřív minuta na dialog s povolením, od začátku měření 18 s (telefon se ozve nejpozději po 12 s, třeba jen že hledá dál, viz Kde.java).
const NOLOC="Telefon polohu neposlal. Vyber místo ručně, nebo to zkus znovu.",AIMTXT=$("aimT").textContent;let aimT,aimS;
const watchAim=ms=>{clearTimeout(aimT);aimT=setTimeout(()=>{if(aiming)gps(null,NOLOC,false)},ms)};
window.locating=()=>{if(!aiming)return;watchAim(18000);clearTimeout(aimS);aimS=setTimeout(()=>{$("aimT").textContent="Trvá to déle než obvykle. Nemusíš čekat, místo jde vybrat i ručně."},6000)};
let aiming=false;const aim=on=>{aiming=on;clearTimeout(aimT);clearTimeout(aimS);$("aimT").textContent=AIMTXT;if(on)watchAim(60000);$("aim").hidden=!on;if(on)$("aimX").focus({preventScroll:true})};
$("aimB").innerHTML=["ipa","sour","lager","dark","strong","other","lager","ipa","sour"].map((k,i)=>glass([.8,.6,.9,.7,.95,.5,.65,.85,.75][i],k==="dark"?"#7a4029":k)).join("");
$("aimX").onclick=()=>{ceka=null;aim(false);$("loc").disabled=$("loc2").disabled=false;const f=$("intro").hidden?"city2":"city";if(f==="city2")panel(true);$(f).focus()};
$("hw").onclick=()=>openHow();$("where").onclick=()=>{panel($("panel").hidden);if(!$("panel").hidden)$("city2").focus()};$("km").onclick=e=>{const k=e.target.dataset.k;if(k){st.km=+k;save();panel(false);start()}};
$("nav").onclick=e=>{const b=e.target.closest("button");if(b){query="";$("q").value="";hits=[];tab=+b.dataset.tab;shown=30;draw();scrollTo(0,0)}};
// Volá Android při návratu do appky. Kdo si vybral město ručně, tomu ho poloha nepřepíše.
window.resumed=()=>{checkVersion();checkMsg();if(st.gps&&!busy)Android.refresh()};
// Text sdílený z jiné appky (třeba Untappd): bez odkazů a omáčky ho dáme do hledání
window.sharedText=t=>{let q=String(t).replace(/https?:\/\/\S+/g," ").replace(/\s+(?:on|via|at)\s+@?untappd\b.*$/i," ").replace(/#\S+|@\S+/g," ");const m=q.match(/["„“”]([^"„“”]{3,80})["„“”]/);q=(m?m[1]:q.replace(/^.*?\b(?:drinking|check out|checked in to|enjoying)\b\s*(?:an?\s+)?/i,"")).replace(/\s+(by|from|od)\s+/i," ").replace(/[()\-–,!]+/g," ").replace(/\s+/g," ").trim().slice(0,80);if(q.length<3)return;cur=null;closeHowIf();tab=0;query=q;$("q").value=q;draw();scrollTo(0,0)};
const closeHowIf=()=>{if(!$("how").hidden)closeHow()};
// Povolení upozornění žádáme až po zapnutí přepínače
window.pushed=(ok,off)=>{st.push=ok;save();say(ok||off?"":"Upozornění jsou v telefonu zakázaná. Povolíš je v Nastavení, Aplikace, Lovec speciálů.");draw()};
window.hereSet=(ok,off)=>{st.here=ok;const now=ok&&!st.gps;if(now)st.gps=true;save();if(now)Android.refresh();say(ok||off?"":"Bez polohy „Povolit vždy“ a upozornění si nevšimnu, kde jsi. Změníš to v Nastavení, Aplikace, Lovec speciálů, Oprávnění.");draw()};
function tap(e){const b=e.target.closest("button");if(!b)return;const D=b.dataset;
 if(D.back)back();else if(D.add){addTo=null;cur="+";$("detail").hidden=true;draw();$("addN").focus({preventScroll:true})}
 else if(D.addto){addTo=D.addto;for(const x of $("addP").children)x.setAttribute("aria-pressed",x.dataset.addto===addTo)}
 else if(b.id==="addOk"){const n=$("addN").value.replace(/\s+/g," ").trim(),m=addTo&&mista(feed).get(addTo);if(n.length<4||!m){$("addE").textContent=n.length<4?"Napiš pivovar a pivo.":"Vyber, kde to je.";return}st.rep.push({s:m.i,b:n,ok:true,w:m.n,p:null,t:Date.now(),nov:true});save();cur=null;draw();say(`Uloženo: ${n}, ${m.n}.${TT("nalez")}`);scrollTo(0,0)}
 else if(D.pl)goPlace(PLACES[+D.pl]);else if(D.how)openHow(D.how==="1"?null:D.how);else if(D.open)openItem(D.open);else if(D.more){shown+=30;draw()}else if(D.sty){sty=+D.sty;shown=30;draw()}else if(D.cat)loadShop(D.cat);else if(D.mode){st.mode=+D.mode;shown=30;save();draw()}
 else if(b.id==="send")sendReport();else if(D.share)shareOut(b);
 else if(D.kind){st.kinds=st.kinds.includes(D.kind)?st.kinds.filter(k=>k!==D.kind):[...st.kinds,D.kind];save();draw()}
 else if(D.un){st.watch=st.watch.filter(w=>w.k!==D.un);save();draw()}
 else if(D.msgx){msg={...msg,zav:msg.id};write("lovec-msg",msg);draw()}
 else if(b.id==="verNow")checkVersion(true);
 else if(D.later){ver={...ver,skip:ver.kod,until:Date.now()+3*DAY};write("lovec-ver",ver);draw()}
 else if(D.want)toggleWant(D.want,!!D.wb);
 else if(D.watch){const k=key(D.watch);st.watch=st.watch.some(w=>w.k===k)?st.watch.filter(w=>w.k!==k):[...st.watch,{k,n:D.watch}];save();draw()}
 else if(b.id==="push"){if(!APP)say("Upozornění chodí jen z appky v Androidu.");else Android.push(!st.push)}
 else if(b.id==="here"){if(!APP)say("Tohle umí jen appka v Androidu.");else Android.here(!st.here)}
 else if(b.id==="test"){const t=tipNow({})||visible()[0];t?Android.notify(...tipText(t),t.id):Android.notify("Zkouška","Upozornění fungují.","")}
 else if(D.ver)askDiary();
 else if(D.rep){const ok=D.rep==="1",day=new Date().toDateString(),i=st.rep.findIndex(r=>r.s===D.s&&r.b===D.b&&new Date(r.t).toDateString()===day),old=i>=0?st.rep.splice(i,1)[0]:null;if(!old||old.ok!==ok)st.rep.push({s:D.s,b:D.b,ok,w:D.w,p:old?.p??+D.p,t:Date.now()});save();draw()}}
$("view").onclick=$("detail").onclick=tap;$("view").onchange=e=>{if(e.target.id==="ord"){order=+e.target.value;draw()}};
addEventListener("keydown",e=>{if(e.key==="Escape"&&(aiming||cur||query||!$("how").hidden))back()});
$("shelf").innerHTML=[[.55,"lager"],[.75,"sour"],[.9,"ipa"],[.7,"dark"],[.5,"strong"]].map(([p,k])=>glass(p,k)).join("");
if(!APP){$("loc").hidden=$("loc2").hidden=true;}
if(WATCH)location.hash==="#here"?here():watch();else{const id=APP&&Android.opened?.();if(id)openItem(id);
 // Pivo z upozornění může být až v čerstvých datech, proto se detail otevře znovu po jejich načtení
 if(st.pos)start().then(()=>{if(id&&!cur)openItem(id)});else draw();
 // Kdo má zapnuté „Všimni si, kde jsem“, chce i seznam podle skutečné polohy (oprava pro verzi 8.0)
 if(APP&&st.here&&!st.gps&&!st.fix81){st.gps=st.fix81=true;save()}
 if(APP&&st.gps&&!id)Android.refresh();
 // První spuštění: o polohu si řekneme hned, bez klepání. Jen jednou, po odmítnutí už rozhoduje tlačítko.
 if(APP&&!st.pos&&!st.asked){st.asked=true;save();setTimeout(()=>{if(!st.pos)$("loc").click()},500)}const sh=APP&&Android.shared?.();if(sh&&st.pos)sharedText(sh)}
// Ne přes requestAnimationFrame: dokud Android drží úvodní obrazovku, stránka se nekreslí a nezavolalo by se
if(APP&&!WATCH){if(st.pos||st.rep.length)save();setTimeout(()=>Android.ready?.(),60);setTimeout(checkVersion,3000);setTimeout(checkMsg,1500)}
