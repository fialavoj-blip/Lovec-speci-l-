// "Jak to vím?": čtyři obrazy nad skutečnými daty ze sběrače. Mapa Česka není nakreslená, tvoří ji sama místa.
const TC={retez:"#8c7468",hospoda:"#f58fab",pivovar:"#ffb84d",pivoteka:"#fbf3ea",napoje:"#d7c2b2"},TL={pivovar:"pivovary",pivoteka:"pivotéky",hospoda:"hospody",napoje:"nápoje",retez:"supermarkety"};
const CALM=matchMedia("(prefers-reduced-motion:reduce)");
let hRaf=0,hSel=null,hOn={web:true,model:true};
const cz=n=>String(n).replace(/\B(?=(\d{3})+$)/g," ");
function closeHow(){cancelAnimationFrame(hRaf);$("how").hidden=true;if(!cur)document.body.style.overflow="";$("hw").focus({preventScroll:true})}
function openHow(brewery){const t=feed.test||{},cnt=feed.mista.reduce((a,m)=>(a[m.t]=(a[m.t]||0)+1,a),{}),beers=feed.mista.reduce((a,m)=>a+(m.t==="retez"?0:m.x.length),0);
 const reach={};feed.mista.forEach(m=>m.b.forEach(([i,p])=>reach[i]=(reach[i]||0)+p));
 const want=brewery?feed.piv.findIndex(p=>key(p[1])===key(brewery)):-1,fav=["matuska","mazak","clock","permon","kocour","sibeeria","zichovec"].map(k=>feed.piv.findIndex(p=>p[0]===k)).filter(i=>i>=0&&feed.piv[i][2]);
 const pick=[...new Set([...(want>=0?[want]:[]),...st.watch.map(w=>feed.piv.findIndex(p=>key(p[1])===w.k)).filter(i=>i>=0),...fav])].slice(0,9);hSel=pick[0];
 const reg=(t.regal||[]).slice().sort((a,b)=>b.mesto.localeCompare(a.mesto)),c=t.cesta,h=feed.hist;
 $("how").innerHTML=`<div><button class="bk" data-back="1"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>Zpět</button>
 <h2 id="ht">Kam pivo doteče</h2><p class="cap" id="cap" aria-live="polite"></p><div class="map"><canvas id="cv" role="img" aria-label="Mapa Česka složená z ${cz(feed.mista.length)} míst, zvýrazněná místa mají šanci na vybraný pivovar"></canvas></div>
 <div class="chips" role="group" aria-label="Vyber pivovar">${pick.map(i=>`<button data-b="${i}">${esc(feed.piv[i][1])}</button>`).join("")}<button data-b="-1">Všechna místa</button></div><div class="key" id="key"></div>
 <h3>Posbírám stopy</h3><p>Spojuju ${cz(cnt.pivoteka+cnt.napoje)} obchodů s pivem, ${cz(cnt.retez)} supermarketů, ${cz(cnt.pivovar)} pivovarů a ${cz(cnt.hospoda)} hospod. Čtu weby obchodů a pivovarů, letáky, otevřenou mapu a u dvou prodejen přímo počty kusů na regálu. Teď znám ${cz(beers)} konkrétních piv na konkrétním místě.</p>
 <h3>Složím je do jedné sklenice</h3><p>Každá stopa má jinou váhu. Stačí, aby platila jedna, a pivo tam je. Zkus si je zapínat.</p><div class="mix"><div class="ev" id="ev"></div><div id="mix"></div></div>
 <h3>Kde nic nevím, odhaduju</h3><p>Učím se z ${t.obchodu||32} obchodů, jejichž nabídku znám. Tři věci rozhodují: jak rozšířená značka je, jestli ji vedou obchody v okolí a jak daleko je pivovar.</p>
 ${reg[0]?`<h3>Zkouška proti skutečnému regálu</h3><p>Schoval jsem si všechno o prodejně Beershopu (${reg[0].mesto}) a tipoval jen podle polohy. Pak jsem se podíval, co tam opravdu stojí.</p><div class="duel"><p><span>Moje tipy</span><span>${reg[0].tipy.filter(x=>x[2]).length} z 10</span></p><div class="gl">${reg[0].tipy.map(x=>glass(x[2]?.85:null,"ipa")).join("")}</div></div><ul class="tips">${reg[0].tipy.map(([n,p,y])=>`<li><span>${esc(n)}</span><span class="z">tip ${ten(p)}</span><span class="${y?"y":"z"}">${y?"stálo tam":"nebylo"}</span></li>`).join("")}</ul><p class="s" style="margin-top:12px">${reg[1]?`${reg[1].mesto}: ${reg[1].tipy.filter(x=>x[2]).length} z 10. `:""}Náhodný výběr by trefil ${reg[0].nahoda<1?"méně než jeden":Math.round(reg[0].nahoda)}.</p>`:""}
 ${t.denni?.regal?`<h3>Vydrží to do druhého dne?</h3><p>Každý den si ověřuju včerejší tipy. Naposledy jsem čekal, že z ${cz(t.denni.regal[0])} piv na regálu Beershopu jich zůstane ${Math.round(t.denni.regal[1]*100)} %. Zůstalo ${Math.round(t.denni.regal[2]*100)} %.${t.denni.sklad?` U piv vedených jako skladem v ostatních obchodech jsem čekal ${Math.round(t.denni.sklad[1]*100)} % a bylo to ${Math.round(t.denni.sklad[2]*100)} %.`:""}</p>`:""}
 ${c?`<h3>Oproti nejbližší pivotéce</h3><p>Chceš pivo od konkrétního pivovaru a máš jeden pokus. Přepočet na ${cz(c.situaci)} situací v místech, kde nabídku obchodů znám.</p><div class="duel">${[["Kam pošlu já",c.podle_appky,"ipa"],["Nejbližší pivotéka z mapy",c.nejblizsi_pivoteka,"lager"]].map(([n,v,k])=>`<p><span>${n}</span><span>${Math.round(v)} z 10</span></p><div class="gl">${Array.from({length:10},(_,i)=>glass(i<Math.round(v)?.85:null,k)).join("")}</div>`).join("")}</div>`:""}
 ${t.dosah_retezce?`<h3>Supermarket bere pivo z okolí</h3><p>Podle regionálních seznamů Kauflandu se místní pivovar dostane do ${Math.round(t.dosah_retezce[0]*100)} % prodejen do 20 km, ale jen do ${Math.round(t.dosah_retezce[3]*100)} % prodejen vzdálených 60 až 80 km. U Albertu se navíc dívám, jestli prodejna výběr minipivovarů vůbec má.</p>`:""}
 <h3>Co neumím</h3><p>Kde nabídku obchodu neznám, nepoznám, který z nich je lepší: tam ti radím stejně dobře jako mapa. V supermarketech nevidím na regál, takže tam je šance jen odhad. Nejvíc mi pomůže, když po cestě klepneš na Měli nebo Neměli.</p>
 <p class="s" style="margin-top:24px">Data aktualizovaná ${updated()}. Místa © přispěvatelé OpenStreetMap, ODbL.</p></div>`;
 $("how").hidden=false;$("how").scrollTop=0;document.body.style.overflow="hidden";drawMix();selMap(want<0&&!brewery?-1:hSel);$("how").querySelector(".bk").focus({preventScroll:true})}

const EV=[["regal","Kusy na regálu",.95],["sklad","Skladem v e-shopu",.9],["web","Na webu obchodu",.73],["letak","V letáku",.7],["odb","Ve stálém sortimentu řetězce",.5],["model","Můj odhad",.4]];
function drawMix(){const web=feed.test?.cesta?.podle_appky/10||.7;EV[2][2]=web;const p=Math.min(.97,1-EV.reduce((a,[k,,q])=>a*(hOn[k]?1-q:1),1));
 $("ev").innerHTML=EV.map(([k,n,q])=>`<button data-ev="${k}" aria-pressed="${!!hOn[k]}"><span>${n}</span><span>${ten(q)}</span></button>`).join("");$("mix").innerHTML=glass(p>.01?p:null,"ipa")+`<p>${p>.01?ten(p):"nevím"}</p>`}

// Projekce: Česko vyplní plátno, zeměpisná délka zkrácená kosinem 49,8°
function selMap(sel){hSel=sel;cancelAnimationFrame(hRaf);document.querySelectorAll("#how [data-b]").forEach(b=>b.setAttribute("aria-pressed",+b.dataset.b===sel));
 const cv=$("cv"),x=cv.getContext("2d"),r=Math.min(2,devicePixelRatio||1),W=cv.clientWidth,H=cv.clientHeight;cv.width=W*r;cv.height=H*r;x.scale(r,r);
 const k=Math.cos(49.8*Math.PI/180),sc=Math.min((W-28)/((18.87-12.09)*k),(H-24)/(51.06-48.55)),ox=(W-(18.87-12.09)*k*sc)/2,oy=(H-(51.06-48.55)*sc)/2,X=q=>ox+(q[1]-12.09)*k*sc,Y=q=>oy+(51.06-q[0])*sc;
 const brew=sel>=0?feed.piv[sel]:null,src=brew?.[2]||st.pos,pt=feed.mista.map(m=>{const b=brew&&m.b.find(b=>b[0]===sel);return{x:X(m.p),y:Y(m.p),p:b?b[1]/100:0,c:TC[m.t],d:km(src,m.p),t:m.t}}).sort((a,b)=>a.p-b.p),hit=pt.filter(q=>q.p>=.1);
 $("key").innerHTML=brew?`<span><i style="background:#ffb84d"></i>čím větší, tím vyšší šance</span><span><i style="background:#5b463c"></i>ostatní místa</span>`:Object.entries(TL).map(([t,n])=>`<span><i style="background:${TC[t]}"></i>${n}</span>`).join("");
 $("cap").innerHTML=brew?`<b>${esc(brew[1])}</b> čekám na ${cz(hit.length)} ${hit.length===1?"místě":"místech"}, skoro jistě na ${cz(hit.filter(q=>q.p>=.75).length)}.`:`Každá tečka je skutečné místo, kde se dá koupit nebo vypít pivo. Vyber pivovar a uvidíš, kam se dostane.`;
 const t0=performance.now(),far=Math.max(...pt.map(q=>q.d)),T=CALM.matches?0:1500;
 const frame=now=>{const e=T?Math.min(1,Math.max(0,(now-t0)/T)):1,R=(1-(1-e)**2)*far*1.05;x.clearRect(0,0,W,H);
  for(const q of pt){const on=q.d<=R,f=T?Math.min(1,Math.max(0,(R-q.d)/60)):1;if(brew&&!q.p||!on){x.globalAlpha=brew?.9:.35;x.fillStyle="#5b463c";x.fillRect(q.x-.9,q.y-.9,1.8,1.8)}else if(!brew){x.globalAlpha=q.t==="retez"?.75:1;x.fillStyle=q.c;x.beginPath();x.arc(q.x,q.y,(q.t==="retez"?1.3:2.1)*(1+.8*(1-f)),0,7);x.fill()}
   else{x.globalAlpha=.18+.7*q.p;x.fillStyle="#ffb84d";x.beginPath();x.arc(q.x,q.y,(1.4+5*q.p*q.p)*(.4+.6*f),0,7);x.fill()}}
  x.globalAlpha=1;if(e<1){x.strokeStyle="#ffb84d";x.globalAlpha=(1-e)*.8;x.lineWidth=2;x.beginPath();x.arc(X(src),Y(src),R/111*sc,0,7);x.stroke();x.globalAlpha=1}
  x.font="700 13px Archivo,sans-serif";x.textAlign="center";const lab=(n,q,c)=>{x.lineWidth=4;x.strokeStyle="#1a100c";x.lineJoin="round";const tx=Math.min(W-6-x.measureText(n).width/2,Math.max(6+x.measureText(n).width/2,X(q)));x.strokeText(n,tx,Y(q)-11);x.fillStyle=c;x.fillText(n,tx,Y(q)-11)};
  for(const[n,q]of[["Praha",[50.083,14.42]],["Brno",[49.195,16.607]],["Ostrava",[49.835,18.29]],["Plzeň",[49.747,13.378]]])if(!brew?.[2]||km(q,brew[2])>45)lab(n,q,"#fbf3ea");
  if(brew?.[2]){x.fillStyle="#fbf3ea";x.strokeStyle="#1a100c";x.lineWidth=2;x.beginPath();x.arc(X(src),Y(src),6,0,7);x.fill();x.stroke();lab(brew[1],src,"#ffb84d")}
  if(e<1&&!$("how").hidden)hRaf=requestAnimationFrame(frame)};frame(t0)}
$("how").onclick=e=>{const b=e.target.closest("button");if(!b)return;const D=b.dataset;if(D.back)closeHow();else if(D.b!=null)selMap(+D.b);else if(D.ev){hOn[D.ev]=!hOn[D.ev];drawMix();document.querySelector(`#how [data-ev="${D.ev}"]`).focus()}};
{let w=0;const ro=new ResizeObserver(()=>{const n=$("how").clientWidth;if(!$("how").hidden&&w&&n!==w)selMap(hSel);w=n});ro.observe($("how"))}
