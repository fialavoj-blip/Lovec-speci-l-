// Obrazovka a síť. Základ jsou data ze sběrače (feed.js, v Androidu čerstvá z GitHubu), Pivní deníček a Beershop se ptají jen na požádání.
const $=i=>document.getElementById(i),KEY="lovec",APP=!!window.Android,PD="https://www.pivnidenicek.cz",BS="https://www.beershop.cz";
const GAP=2500,BATCH=10,TTL_PUB=DAY/2,TTL_MAP=3*DAY;
let st={pos:null,name:"",km:10,rep:[],push:false,kinds:["ipa","sour","dark","strong","other"],watch:[],mode:0,log:[],sentAt:0},tab=0,query="",hits=[],sty=0,order=0,big=false,shown=30,cur=null;
const FEED_URL="https://raw.githubusercontent.com/fialavoj-blip/Lovec-speci-l-/main/data/app.json";
let feed=FEED,pubs=[],det={},bottles=[],busy=false,prog="",frac=.08,run=0,shop={};
const read=(k,d)=>{try{return JSON.parse(localStorage.getItem(k))??d}catch(e){return d}},write=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}};
Object.assign(st,read(KEY,{}));const save=()=>write(KEY,st);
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
async function start(){const me=++run;while(busy)await wait(100);if(me!==run)return;say("");shown=30;bottles=[];shop={};pubs=[];diary=0;draw();await loadFeed();if(me===run)draw()}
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
const ICON=["M6 4h12l-2 17H8zM7 10h10","M3 21V10l6 4v-4l6 4V4h6v17zM8 21v-3M13 21v-3","M6 3h12v18l-6-4-6 4z","M6 17V10a6 6 0 0 1 12 0v7l2 2H4zM10 22h4"];
const TABS=["Piva","Pivovary","Deník","Hlídání"];
const bg=k=>`background:${{sour:"#f58fab",dark:"#3a1d14",strong:"#dd7a45",ipa:"#ffae45",lager:"#ffd057",other:"#f0b04f"}[k]}`,dk=k=>k==="dark"?"dk":"";
const liquid=k=>k==="dark"?"#7a4029":k;
const kindOf=o=>kind(o.id[0]==="b"?o.n:o.best.what?.[0]||"ležák");
const many=(c,a,b,z)=>`${c} ${c===1?a:c<5?b:z}`;
const price=x=>x.price?`${x.price} Kč${x.vol?` za ${String(x.vol).replace(".",",")} l`:""}`:"";
const seen=x=>x.stock||x.ks?`${x.stock||(x.ks>9?"10 a víc":x.ks)} ks na regálu`:x.cnt?ago(x.age):SRC[x.src[0]].replace(/ podle vzdál.*/,"");
const TYP={retez:"Supermarket",pivoteka:"Pivotéka",napoje:"Prodejna nápojů",pivovar:"Pivovar",hospoda:"Hospoda"};
function row(o){const x=o.best,k=o.pl.length;
 return`<button class="li" data-open="${esc(o.id)}">${glass(x.p,kindOf(o))}<span><h3>${esc(o.n)}</h3>${o.id[0]==="b"&&hadIt(o)?`<p><b>${LIKE[hadIt(o).like]}, už jsi měl</b></p>`:""}<p>${esc(x.name)}${k>1?` a ${many(k-1,"další místo","další místa","dalších míst")}`:""}</p><p class="s">${far(x.d)}, ${seen(x)}</p></span><span class="n">${ten(x.p)}${x.price?`<small>${esc(x.price)} Kč${x.vol?`<br>${String(x.vol).replace(".",",")} l`:""}</small>`:""}</span></button>`}
const LIKE=["Nic moc","Dobré","Skvělé"],hadIt=o=>st.log.find(e=>ascii(e.n)===ascii(o.n));let T=()=>1;
let last={beers:[],brews:[],near:[]};
// Po „Neměli“ zůstává pivo den v datech, aby šlo překlep vrátit, ale v seznamu už není
const visible=()=>last.beers.filter(o=>o.best.p>=.12&&(big||!isBig(o.brew)));
const ORD=[["Nejlepší trefa",(a,b)=>b.rank*KINDS[kind(b.n)][2]*T(b)-a.rank*KINDS[kind(a.n)][2]*T(a)],["Nejblíž",(a,b)=>a.best.d-b.best.d],["Nejjistější",(a,b)=>b.best.p-a.best.p]];
const modes=()=>`<div class="seg mode" role="group" aria-label="Co hledáš">${["Všude","Koupit domů","Na místě"].map((n,i)=>`<button data-mode="${i}" aria-pressed="${i===st.mode}">${n}</button>`).join("")}</div>`;
const updated=()=>{const d=Math.round((Date.now()/1000-feed.cas)/86400);return d<1?"dnes":d<2?"včera":`před ${d} dny`};
const more=(l)=>l.length>shown?`<button class="more" data-more="1">Ukázat další (${l.length-shown})</button>`:"";
const about=()=>`<button class="peek" data-how="1"><span><b>Jak to vím?</b>Podívej se, odkud beru data, kam pivo doteče a jak jsem dopadl proti skutečnému regálu.</span>${[["lager",.4],["ipa",.65],["strong",.9]].map(([k,p])=>glass(p,k)).join("")}</button>`;
function vBeers(){const all=visible().filter(o=>styleOk(o.n,sty)).sort(ORD[order][1]),t=!order&&!sty&&all[0]?.best.p>=.5?all[0]:null,l=t?all.slice(1):all,s=APP&&st.mode!==2&&shopNear(),left=last.near.filter(p=>!det[p.id]).length;
 const br=all.length<10&&!sty?last.brews.filter(o=>!isBig(o.n)).slice(0,8):[];
 return modes()+(t?`<button class="tip ${dk(kind(t.n))}" style="${bg(kind(t.n))}" data-open="${esc(t.id)}"><div><b>Nejlepší trefa</b><h2>${esc(t.n)}</h2><b class="n">Šance ${ten(t.best.p)}</b>${esc(t.best.name)}, ${far(t.best.d)}<br>${seen(t.best)[0].toUpperCase()+seen(t.best).slice(1)}</div>${glass(t.best.p,liquid(kind(t.n)))}</button>`:"")
 +`<div class="chips" role="group" aria-label="Druh piva">${STYLES.map((x,i)=>`<button data-sty="${i}" aria-pressed="${i===sty}">${x[0]}</button>`).join("")}</div><div class="ord"><label for="ord">Řadit podle</label><select id="ord">${ORD.map((x,i)=>`<option value="${i}" ${i===order?"selected":""}>${x[0]}</option>`).join("")}</select></div>`
 +(l.slice(0,shown).map(row).join("")||(t||busy?"":`<div class="empty"><h2>Konkrétní pivo tu neznám</h2><p>Zkus větší vzdálenost nebo jiný druh. Pivovary, na které tu máš šanci, jsou níž a v záložce Pivovary.</p></div>`))+more(l)
 +(br.length?`<h2 class="h">Pivovary, na které tu máš šanci</h2><p class="s">Konkrétní pivo neznám, ale něco od nich čekám.</p>${br.map(row).join("")}`:"")
 +(APP&&st.mode!==1&&(!diary||left)?`<h2 class="h">Co se teď čepuje</h2><p class="s">Zeptám se Pivního deníčku, co lidé v okolních hospodách nedávno pili.</p><button class="more" data-ver="*" ${busy?"disabled":""}>${diary?"Prověřit další hospody":"Prověřit hospody"}</button>`:"")
 +(s?`<h2 class="h">Regál Beershopu naživo</h2><p class="s">${esc(s.n)}, ${far(km(st.pos,s.pos))}. Vyber druh a ověřím počty kusů na prodejně.</p><div class="chips wrap">${CATS.map(([n,p])=>`<button data-cat="${p}" aria-pressed="${!!shop[p]}" ${busy||shop[p]?.list&&shop[p].i>=shop[p].list.length?"disabled":""}>${n}</button>`).join("")}</div>${shop.err?`<p>${shop.err}</p>`:""}`:"")+about()}
function vBrews(){const l=last.brews.filter(o=>big||!isBig(o.n)).sort(order?ORD[order][1]:(a,b)=>b.rank-a.rank);
 return modes()+`<div class="ord"><label for="ord">Řadit podle</label><select id="ord">${ORD.map((x,i)=>`<option value="${i}" ${i===order?"selected":""}>${x[0]}</option>`).join("")}</select></div>`+(l.slice(0,shown).map(row).join("")||`<div class="empty"><h2>Žádný pivovar v dosahu</h2><p>Zkus větší vzdálenost.</p></div>`)+more(l)+about()}
const tipNow=sent=>pickTip(last.beers,{kinds:st.kinds,watch:st.watch.map(w=>w.k),sent,log:st.log,now:Date.now()});
function vWatch(){const t=tipNow({});
 return`<h2 class="h">Dám vědět, když se objeví něco dobrého</h2><p>Nejvýš jednou denně odpoledne. Hlídám okolí místa, kde jsi appku naposledy použil${st.name?` (${esc(st.name)})`:""}, do ${st.km} km.</p>
 <button class="sw" role="switch" id="push" aria-checked="${st.push}">Posílat upozornění<i></i></button>${APP?"":`<p class="s" style="margin-top:8px">Upozornění chodí jen z appky v Androidu.</p>`}
 <button class="sw" role="switch" id="here" aria-checked="${!!st.here}">Všimni si, kde jsem<i></i></button><p class="s" style="margin-top:8px">Když se někde zastavíš a do 3 km bude něco dobrého, ozvu se. Nejvýš dvakrát denně, mezi 10. a 21. hodinou. Android se zeptá na polohu, zvol „Povolit vždy“. Poloha zůstává v telefonu.</p>
 <span class="lb">Co tě zajímá</span><div class="chips wrap">${Object.entries(KINDS).map(([k,v])=>`<button data-kind="${k}" aria-pressed="${st.kinds.includes(k)}">${v[0]}</button>`).join("")}</div>
 <span class="lb">Hlídané pivovary</span>${st.watch.length?`<div class="chips wrap">${st.watch.map(w=>`<button data-un="${esc(w.k)}" aria-pressed="true" aria-label="Přestat hlídat ${esc(w.n)}">${esc(w.n)} ×</button>`).join("")}</div>`:`<p class="s">Zatím žádné. Přidáš je v detailu piva nebo pivovaru.</p>`}
 <span class="lb">Teď by přišlo</span>${t?`<div class="note"><b>${esc(tipText(t)[0])}</b><p>${esc(tipText(t)[1])}</p></div>`:`<p class="s">Nic dost jistého a čerstvého. V takový den mlčím.</p>`}${APP&&st.push?`<button class="more" id="test">Poslat zkušební upozornění</button>`:""}`}
const tipText=o=>[`${o.n}: šance ${ten(o.best.p)}`,`${o.best.name}, ${far(o.best.d)}. ${seen(o.best)[0].toUpperCase()+seen(o.best).slice(1)}${o.best.price?`, ${price(o.best)}`:""}.`];

// Stejný řetězec se stejnou šancí je jedna karta s nejbližší prodejnou, ostatní jsou pod rozkliknutím
const openG=new Set(),groups=pl=>{const m=new Map();for(const x of pl){const k=x.t==="retez"?chainOf({n:x.name}):x.s;m.has(k)?m.get(k).push(x):m.set(k,[x])}return[...m.values()]};
function vSearch(){const w=ascii(query).split(/\s+/).filter(Boolean),only=t=>{t=ascii(t);return w.every(x=>t.includes(x))},r=build({pos:st.pos,radius:500,near:40,feed,rep:st.rep,mode:st.mode,now:Date.now(),only}),B=r.brews.slice(0,12),P=r.beers.filter(o=>o.best.p>=.12).slice(0,40);hits=[...r.beers,...r.brews];
 const far=[...B,...P].length&&![...B,...P].some(o=>o.pl.some(x=>x.d<=st.km));
 return modes()+(far?`<p class="note" style="margin-top:14px">V okruhu ${st.km} km ho nevidím. Tady je nejblíž.</p>`:"")+(B.length?`<h2 class="h">Pivovary</h2>${B.map(row).join("")}`:"")+(P.length?`<h2 class="h">Piva</h2>${P.map(row).join("")}`:"")+(B.length||P.length?"":`<div class="empty"><h2>„${esc(query)}“ neznám</h2><p>Zkus kratší část názvu, třeba jen pivovar.</p></div>`)}
const fresh=()=>st.rep.filter(r=>r.t>st.sentAt).length+st.log.filter(e=>e.t>st.sentAt).length;
function vDiary(){const L=[...st.log].sort((a,b)=>b.t-a.t),by={};L.forEach(e=>(by[kind(e.n)]??=[]).push(e.like));const fav=Object.entries(by).filter(([,l])=>l.length>1).map(([k,l])=>[k,l.reduce((a,b)=>a+b,0)/l.length]).sort((a,b)=>b[1]-a[1])[0],n=fresh();
 return`<h2 class="h">Pivní deník</h2>${L.length?`<p>${many(L.length,"pivo","piva","piv")} od ${many(new Set(L.map(e=>key(e.brew))).size,"pivovaru","pivovarů","pivovarů")}.${fav&&fav[1]>1?` Nejvíc ti sedí: ${KINDS[fav[0]][0]}.`:""}</p><div class="cabinet" role="img" aria-label="Sbírka ${L.length} sklenic">${L.slice(0,60).map(e=>glass([.35,.65,.95][e.like],kind(e.n))).join("")}</div>${L.map(e=>`<div class="log"><div><h3>${esc(e.n)}</h3><p>${LIKE[e.like]}, ${esc(e.w)}</p><p class="s">${new Date(e.t).toLocaleDateString("cs-CZ")}</p></div><button data-del="${e.t}" aria-label="Smazat ${esc(e.n)}">Smazat</button></div>`).join("")}`:`<div class="empty">${glass(null,"ipa").replace("<svg",'<svg style="width:84px"')}<h2>Zatím prázdná police</h2><p>U piva klepni na Měli a řekni, jak chutnalo. Sklenice se ti tu budou řadit a tipy se přizpůsobí tvému vkusu.</p></div>`}
 <h2 class="h">Pomoz tipům</h2><p>Měli a Neměli zůstávají v telefonu, dokud je sám nepošleš. Autorovi ukážou, kde se appka plete.</p><button class="more" id="send" ${st.rep.length+st.log.length?"":"disabled"}>${n?`Poslat hlášení (${n} ${n===1?"nové":n<5?"nová":"nových"})`:st.rep.length+st.log.length?"Poslat hlášení znovu":"Zatím není co poslat"}</button>`}
function report(){const d=t=>new Date(t).toLocaleDateString("cs-CZ"),y=st.rep.filter(r=>r.ok).length;return[`Lovec speciálů, hlášení ${d(Date.now())}`,`Měli ${y}, neměli ${st.rep.length-y}`,"",...st.rep.slice(-150).map(r=>`${r.ok?"MĚLI":"NEMĚLI"} | ${r.b} | ${r.w||"?"} | ${r.s} | tip ${r.p!=null?Math.round(r.p*100)+" %":"?"} | ${d(r.t)}`),...(st.log.length?["","Ochutnal:",...st.log.map(e=>`${LIKE[e.like]} | ${e.n} | ${e.w} | ${d(e.t)}`)]:[])].join("\n")}
async function sendReport(){const t=report();try{if(APP&&Android.share)Android.share(t);else{await navigator.clipboard.writeText(t);say("Hlášení je zkopírované, vlož ho do zprávy.")}st.sentAt=Date.now();save();draw()}catch(e){say("Hlášení se nepodařilo předat.")}}
function vDetail(o){const beer=o.id[0]==="b",k=kindOf(o),x=o.best,b=beer?o.brew:o.n,w=st.watch.some(v=>v.k===key(b));
 const place=x=>{const r=st.rep.filter(r=>r.s===x.s&&r.b===x.rb).pop();return`<div class="pl"><h3>${esc(x.name)}<span>${ten(x.p)}</span></h3><p>${TYP[x.t]}, ${x.addr?esc(x.addr)+", ":""}${far(x.d)}${beer&&x.price?`, ${esc(price(x))}`:""}</p>${x.what?.length?`<p>${x.what.map(esc).join(", ")}</p>`:""}<p class="s">Proč: ${x.stock?`na prodejně ${x.stock} ks`:x.cnt?`naposledy tam bylo ${ago(x.age)}, celkem ${many(x.cnt,"zapsané pivo","zapsaná piva","zapsaných piv")}`:x.src.map(s=>SRC[s]).join(", ")}</p>
  <div class="act"><a class="cta" href="${nav(x)}">Navigovat</a>${x.stock?"":`<button data-rep="1" data-s="${x.s}" data-b="${esc(x.rb)}" data-w="${esc(x.name)}" data-p="${x.p.toFixed(2)}" class="${r?.ok?"on":""}">Měli</button><button data-rep="0" data-s="${x.s}" data-b="${esc(x.rb)}" data-w="${esc(x.name)}" data-p="${x.p.toFixed(2)}" class="${r&&!r.ok?"on":""}">Neměli</button>`}${beer&&(r?.ok||x.stock)?`<div class="ask" role="group" aria-label="Chutnalo ti?"><b>Dal sis ho? Jak chutnalo?</b><div>${[2,1,0].map(i=>`<button data-like="${i}" data-id="${esc(o.id)}" data-w="${esc(x.name)}" class="${hadIt(o)?.like===i?"on":""}">${LIKE[i]}</button>`).join("")}</div></div>`:""}</div>${web(x.url)?`<a class="t" href="${esc(x.url)}">Web místa</a>`:""}</div>`};
 const mate=beer?visible().filter(y=>y.id!==o.id&&y.pl.some(p=>p.s===x.s)).slice(0,6):visible().filter(y=>key(y.brew)===key(o.n)).slice(0,8);
 return`<div><div class="hero ${dk(k)}" style="${bg(k)}"><button class="bk" data-back="1"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>Zpět</button><div class="tx"><b>${beer?KINDS[k][0]:"Pivovar"}</b><h2 id="dt">${esc(o.n)}</h2><p class="n">Šance ${ten(x.p)}</p><button class="why" data-how="${esc(b)}">Proč zrovna tolik?</button></div>${glass(x.p,liquid(k),"g")}</div>
 <div class="in">${groups(o.pl).slice(0,8).map(g=>place(g[0]).replace(/<\/div>$/,g.length>1?`<details data-g="${esc(o.id+chainOf({n:g[0].name}))}" ${openG.has(o.id+chainOf({n:g[0].name}))?"open":""}><summary>${many(g.length-1,"další prodejna","další prodejny","dalších prodejen")} ${esc(g[0].name)}</summary>${g.slice(1,9).map(place).join("")}</details></div>`:"</div>")).join("")}
 <button class="sw" role="switch" data-watch="${esc(b)}" aria-checked="${w}">Hlídat pivovar ${esc(b)}<i></i></button>
 ${mate.length?`<h2 class="h">${beer?"Když už tam budeš":"Jejich piva v okolí"}</h2>${mate.map(row).join("")}`:""}</div></div>`}
const find=id=>[...hits,...last.beers,...last.brews].find(o=>o.id===id);
function draw(){if(WATCH)return;const on=!!st.pos;$("intro").hidden=on;$("top").hidden=$("nav").hidden=!on;$("view").hidden=!on;if(!on)return;
 $("where").innerHTML=`${esc(st.name||"Kolem mě")}, do ${st.km} km<span>Změnit</span>`;$("km").innerHTML=[5,10,25,50].map(k=>`<button data-k="${k}" aria-pressed="${k===st.km}">${k} km</button>`).join("");
 T=taste(st.log);last=build({pos:st.pos,radius:st.km,pubs,det,feed,bottles,rep:st.rep,mode:st.mode,now:Date.now()});
 [...$("nav").children].forEach((b,i)=>{b.innerHTML=`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICON[i]}"/></svg>${TABS[i]}`;i===tab?b.setAttribute("aria-current","page"):b.removeAttribute("aria-current")});
 const ch=document.querySelector("#view .chips")?.scrollLeft||0;$("view").innerHTML=query?vSearch():[vBeers,vBrews,vDiary,vWatch][tab]();const c2=document.querySelector("#view .chips");if(c2)c2.scrollLeft=ch;drawProg();
 const o=cur&&find(cur);if(o){const y=$("detail").hidden?0:$("detail").scrollTop;$("detail").innerHTML=vDetail(o);$("detail").hidden=false;$("detail").scrollTop=y;document.body.style.overflow="hidden"}else if(!busy&&!prog||!cur){$("detail").hidden=true;cur=null;document.body.style.overflow=""}}
// Detail a tlačítko Zpět v Androidu. window.back vrací true, když bylo co zavřít.
// Tip z cesty nese i místo ("b…@50.1,14.4"), ať se detail otevře tam, kde vznikl
const openItem=x=>{const[,id,la,lo]=x.match(/^(.*?)(?:@([\d.-]+),([\d.-]+))?$/s);if(la){st.pos=[+la,+lo];st.gps=true;st.name="";st.km=Math.max(5,st.km);$("city2").value="";save()}cur=id;$("detail").hidden=true;draw();$("detail").querySelector(".bk")?.focus({preventScroll:true})};window.openItem=openItem;
window.back=()=>{if(!$("how").hidden){closeHow();return true}if(cur){const id=cur;cur=null;draw();document.querySelector(`[data-open="${CSS.escape(id)}"]`)?.focus({preventScroll:true});return true}if(query){query="";$("q").value="";hits=[];draw();return true}if(tab){tab=0;draw();return true}return false};

// Běh na pozadí: appka otevře stránku s #watch, ta najde tip, předá ho systému a skončí
const WATCH=/^#(watch|here)$/.test(location.hash);
// Jedno upozornění denně a historii odeslaných hlídá nativní část (Watch.java)
async function watch(){try{const h=new Date().getHours();if(!st.push||!st.pos||h<13||h>=21)return;await loadFeed();
  last=build({pos:st.pos,radius:st.km,feed,rep:st.rep,mode:st.mode,now:Date.now()});const o=tipNow(JSON.parse(Android.sent()));if(o)Android.notify(...tipText(o),o.id)}catch(e){}finally{Android.done()}}

// Zastavil ses někde: nejlepší pivo do 3 km, a když žádné konkrétní neznám, pivovar podložený skutečným zdrojem (ne odhadem modelu)
function hereTip(pos,sent){const r=build({pos,radius:HERE_KM,feed,rep:st.rep,mode:st.mode,now:Date.now()}),w=st.watch.map(x=>x.k),t=pickTip(r.beers,{kinds:st.kinds,watch:w,sent,log:st.log,now:Date.now()});if(t)return t;
 const ok=o=>!isBig(o.n)&&o.best.p>=.65&&["pivovar","pivoteka","napoje"].includes(o.best.t)&&o.best.src.some(s=>s!==7)&&!(Date.now()-(sent[o.id]||0)<21*DAY);
 return r.brews.filter(ok).sort((a,b)=>w.includes(key(b.n))-w.includes(key(a.n))||b.rank-a.rank)[0]||null}
const HERE_KM=3;
async function here(){try{const p=JSON.parse(Android.place());if(!p||!st.here)return;await loadFeed();const o=hereTip(p,JSON.parse(Android.sent()));if(o)Android.notify(`Jsi kousek od: ${o.n}`,`${o.best.name}, ${far(o.best.d)}. ${seen(o.best)[0].toUpperCase()+seen(o.best).slice(1)}, šance ${ten(o.best.p)}.`,`${o.id}@${p}`)}catch(e){}finally{Android.done()}}

const cities={Praha:[50.083,14.42],Brno:[49.195,16.607],Ostrava:[49.835,18.29]};[...STORES.map(s=>[s.n.replace(/ - .*| II.*| \d.*$/,""),s.pos]),["Břeclav",[48.76,16.88]]].forEach(([n,p])=>cities[n]??=p);
let qT;$("q").oninput=e=>{clearTimeout(qT);qT=setTimeout(()=>{const v=e.target.value.trim();query=v.length>1?v:"";if(!query)hits=[];draw()},150)};
$("detail").addEventListener("toggle",e=>{const g=e.target.dataset.g;if(g)e.target.open?openG.add(g):openG.delete(g)},true);
const names=Object.keys(cities).sort((a,b)=>a.localeCompare(b,"cs"));$("city2").add(new Option("Vybrat…",""));for(const c of names){$("city").add(new Option(c,c));$("city2").add(new Option(c,c))}$("city2").value=cities[st.name]?st.name:"";
const panel=o=>{$("panel").hidden=!o;$("where").setAttribute("aria-expanded",o)};
// quiet = tiché obnovení při otevření appky: bez hlášek a jen když se člověk opravdu přesunul
window.gps=(p,e,quiet)=>{$("loc").disabled=$("loc2").disabled=false;if(quiet&&(!p||!st.gps||cur||km(p,st.pos)<.5))return;if(!p){say(e);return}st.pos=p;st.gps=true;st.name="";$("city2").value="";save();panel(false);start()};
$("loc").onclick=$("loc2").onclick=()=>{$("loc").disabled=$("loc2").disabled=true;say("Zjišťuji polohu…");Android.locate()};
$("city").onchange=$("city2").onchange=e=>{const c=e.target.value;if(!c)return;st.name=c;st.pos=cities[c];st.gps=false;$("city2").value=c;save();panel(false);start()};
$("hw").onclick=()=>openHow();$("where").onclick=()=>panel($("panel").hidden);$("km").onclick=e=>{const k=e.target.dataset.k;if(k){st.km=+k;save();panel(false);start()}};
$("nav").onclick=e=>{const b=e.target.closest("button");if(b){query="";$("q").value="";hits=[];tab=+b.dataset.tab;shown=30;draw();scrollTo(0,0)}};
// Volá Android při návratu do appky. Kdo si vybral město ručně, tomu ho poloha nepřepíše.
window.resumed=()=>{if(st.gps&&!busy)Android.refresh()};
// Povolení upozornění žádáme až po zapnutí přepínače
window.pushed=(ok,off)=>{st.push=ok;save();say(ok||off?"":"Upozornění jsou v telefonu zakázaná. Povolíš je v Nastavení, Aplikace, Lovec speciálů.");draw()};
window.hereSet=(ok,off)=>{st.here=ok;save();say(ok||off?"":"Bez polohy „Povolit vždy“ a upozornění si nevšimnu, kde jsi. Změníš to v Nastavení, Aplikace, Lovec speciálů, Oprávnění.");draw()};
function tap(e){const b=e.target.closest("button");if(!b)return;const D=b.dataset;
 if(D.back)back();else if(D.how)openHow(D.how==="1"?null:D.how);else if(D.open)openItem(D.open);else if(D.more){shown+=30;draw()}else if(D.sty){sty=+D.sty;shown=30;draw()}else if(D.cat)loadShop(D.cat);else if(D.mode){st.mode=+D.mode;shown=30;save();draw()}
 else if(D.like){const o=find(D.id),i=st.log.findIndex(e=>ascii(e.n)===ascii(o.n)),old=i>=0?st.log.splice(i,1)[0]:null;if(!old||old.like!==+D.like)st.log.push({n:o.n,brew:o.brew,like:+D.like,w:D.w,t:Date.now()});save();draw()}
 else if(D.del){st.log=st.log.filter(e=>e.t!==+D.del);save();draw()}
 else if(b.id==="send")sendReport();
 else if(D.kind){st.kinds=st.kinds.includes(D.kind)?st.kinds.filter(k=>k!==D.kind):[...st.kinds,D.kind];save();draw()}
 else if(D.un){st.watch=st.watch.filter(w=>w.k!==D.un);save();draw()}
 else if(D.watch){const k=key(D.watch);st.watch=st.watch.some(w=>w.k===k)?st.watch.filter(w=>w.k!==k):[...st.watch,{k,n:D.watch}];save();draw()}
 else if(b.id==="push"){if(!APP)say("Upozornění chodí jen z appky v Androidu.");else Android.push(!st.push)}
 else if(b.id==="here"){if(!APP)say("Tohle umí jen appka v Androidu.");else Android.here(!st.here)}
 else if(b.id==="test"){const t=tipNow({})||visible()[0];t?Android.notify(...tipText(t),t.id):Android.notify("Zkouška","Upozornění fungují.","")}
 else if(D.ver)askDiary();
 else if(D.rep){const ok=D.rep==="1",day=new Date().toDateString(),i=st.rep.findIndex(r=>r.s===D.s&&r.b===D.b&&new Date(r.t).toDateString()===day),old=i>=0?st.rep.splice(i,1)[0]:null;if(!old||old.ok!==ok)st.rep.push({s:D.s,b:D.b,ok,w:D.w,p:old?.p??+D.p,t:Date.now()});save();draw()}}
$("view").onclick=$("detail").onclick=tap;$("view").onchange=e=>{if(e.target.id==="ord"){order=+e.target.value;draw()}};
addEventListener("keydown",e=>{if(e.key==="Escape"&&(cur||query||!$("how").hidden))back()});
$("shelf").innerHTML=[[.55,"lager"],[.75,"sour"],[.9,"ipa"],[.7,"dark"],[.5,"strong"]].map(([p,k])=>glass(p,k)).join("");
if(!APP){$("loc").hidden=$("loc2").hidden=true;if(!st.pos){st.pos=cities.Praha;st.name="Praha"}}
if(WATCH)location.hash==="#here"?here():watch();else{const id=APP&&Android.opened?.();if(id)openItem(id);
 // Pivo z upozornění může být až v čerstvých datech, proto se detail otevře znovu po jejich načtení
 if(st.pos)start().then(()=>{if(id&&!cur)openItem(id)});else draw();if(APP&&st.gps&&!id)Android.refresh()}
