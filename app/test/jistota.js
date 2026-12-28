// Verze 9.0: skoro jisté a možné tipy, novinky, piva z webu pivovaru, svátky a pivo, které appka nezná
const {chromium}=require('playwright'),a=require('assert'),O=process.argv[2];(async()=>{const b=await chromium.launch(),err=[];
const T=new Date(2026,10,18,15,0).getTime(),den=Math.floor(T/864e5);
const F={v:1,cas:T/1000-7200,test:{jiste:[1081,.99,3]},piv:[['raven','Raven',null,''],['lobec','Lobeč',null,''],['clock','Clock',null,''],['maly','Malý',null,''],['vesna','Vesna',null,''],['slaby','Slabý',null,'']],mista:[
 {i:'s',n:'Pivotéka Sklad',t:'pivoteka',p:[50.04,14.37],a:'Ulice 1',w:'',o:'Mo-Su 10:00-22:00',b:[[0,96,[1]]],x:[['Raven 13° Gose',0,90,96,0,.5,den-1],['Raven 15° IPA',0,90,89],['Raven 12° Ležák',0,90,53]]},
 {i:'r',n:'Albert',t:'retez',p:[50.031,14.37],a:'',w:'',o:'Mo-Su 07:00-21:00',b:[[2,70,[4,13]],[4,45,[13]],[5,20,[13]]],x:[['Clock 11° Hektor',2,30,70]]},
 {i:'p-lobec',n:'Pivovar Lobeč',t:'pivovar',p:[50.05,14.37],a:'',w:'',o:'Mo-Su 11:00-22:00',b:[[1,92,[6]]],x:[],y:[['Lobeč 12° Irish Dry Stout',1,0,70],['Lobeč 13° Premium Lager',1,0,45]],h:30},
 {i:'p-maly',n:'Malý pivovar',t:'pivovar',p:[50.02,14.37],a:'',w:'',b:[[3,92,[6]]],x:[],h:30},
 {i:'d',n:'Daleko',t:'pivoteka',p:[50.3,14.37],a:'',w:'',b:[],x:[['Raven 16° Christmas IPA',0,99,97,6]]}]};
const page=async(t,st={})=>{const c=await b.newContext({viewport:{width:360,height:900}}),p=await c.newPage();p.on('pageerror',e=>err.push(e.message));await p.clock.setFixedTime(new Date(t));await p.addInitScript(([st])=>{if(!localStorage.lovec)localStorage.lovec=JSON.stringify({pos:[50.03,14.37],name:'Praha',km:5,rep:[],asked:true,...st})},[st]);await p.goto('file://'+__dirname+'/../www/index.html');await p.evaluate(F=>{feed=F;draw()},F);return p};
let p=await page(T);const V=()=>p.innerText('#view');let t=await V();
const jis=t.indexOf('Skoro jistě\n'),moz=t.indexOf('\nMožná\n');a(moz>0);const top=t.slice(0,moz),dole=t.slice(moz);
a.match(top,/Raven 13° Gose/);a.match(top,/Lobeč: vlastní pivo/);a.match(top,/99 % z 1.081/);
for(const x of[/Clock 11° Hektor/,/Raven 15° IPA/,/Raven 12° Ležák/,/Malý: vlastní pivo/]){a.match(dole,x);a.doesNotMatch(top,x)}
a.match(dole,/otevírací dobu neznám/);a.match(t,/12° Irish Dry Stout/,'piva u pivovaru');a.doesNotMatch(t,/Lobeč 12° Irish/,'samostatně až ve filtru');
a.match(t,/včerejška|nové/);await p.click('[data-sty="-1"]');t=await V();a.match(t,/Raven 13° Gose/);a.doesNotMatch(t,/Hektor/);
await p.click('[data-sty="3"]');t=await V();a.match(t,/Lobeč 12° Irish Dry Stout/,'filtr najde pivo z webu pivovaru');a.doesNotMatch(t,/Skoro jistě\n/);await p.click('[data-sty="0"]');
// regionální lednice v supermarketu: pivovar je v seznamu piv, i když konkrétní pivo neznáme; slabý odhad ani pivovar se známým pivem tam nepatří
t=await V();a.match(t.slice(t.indexOf('\nMožná\n')),/Vesna: regionální výběr\s+Které pivo zrovna mají, nevím/);a.doesNotMatch(t,/(Slabý|Clock): regionální/);
await p.click('.li:has-text("Vesna: regionální")');a.match(await p.getAttribute('a[href*="untappd"]','href'),/q=Vesna$/);await p.click('[data-want]');a.deepEqual(await p.evaluate(()=>st.want.map(w=>[w.n,w.b])),[['Vesna',true]],'připomíná se pivovar');a.equal(await p.getAttribute('[data-want]','aria-checked'),'true');await p.click('[data-want]');a.equal(await p.evaluate(()=>st.want.length),0);await p.evaluate(()=>back());
await p.click('[data-sty="2"]');a.doesNotMatch(await V(),/regionální výběr/);await p.click('[data-sty="0"]');
// upozornění jen z jistých
a.equal(await p.evaluate(()=>pickTip(last.beers,{kinds:['lager','ipa','other','sour'],watch:[],wants:[],sent:{},now:Date.now(),feed})?.best.p>=.895),true);
a.equal(await p.evaluate(()=>pickTip(last.beers.filter(o=>/Hektor|15°/.test(o.n)),{kinds:['lager','ipa'],now:Date.now(),feed})),null);
if(O)await p.screenshot({path:O+'/j1.png'});
// pivo, které appka nezná
await p.click('[data-add]');a.equal(await p.evaluate(()=>document.activeElement.id),'addN');await p.click('#addOk');a.match(await p.innerText('#addE'),/Napiš/);await p.fill('#addN','Obora 12° IPA');await p.click('#addOk');a.match(await p.innerText('#addE'),/Vyber/);await p.click('[data-addto="r"]');if(O)await p.screenshot({path:O+'/j2.png'});await p.click('#addOk');a(await p.isHidden('#detail'));
t=await V();a.match(t.slice(0,t.indexOf('\nMožná\n')),/Obora 12° IPA/,'vlastní nález je jistý');a.match(await p.evaluate(()=>report()),/NOVÉ \| Obora 12° IPA \| Albert/);
await p.click('[data-add]');a.equal(await p.evaluate(()=>back()),true);a(await p.isHidden('#detail'));
// nic jistého v okolí: nejbližší jistota
p=await page(T,{pos:[50.2,14.37],name:'Pole'});t=await p.innerText('#view');a.match(t,/Do 5 km nemám nic jistého/);a.match(t,/Raven 16° Christmas IPA/);await p.click('.li');a.match(await p.innerText('#detail'),/Daleko/);
// svátek
p=await page(new Date(2026,11,26,15).getTime());t=await p.innerText('#view');a.match(t,/Dnes je svátek/);a.equal(await p.evaluate(()=>[openState({t:'pivoteka',o:'Mo-Su 10:00-22:00; PH off'},Date.now()).open,openState({t:'pivoteka',o:'Mo-Su 10:00-22:00'},Date.now()).unsure,!!openState({t:'hospoda',o:'Mo-Su 10:00-22:00; PH 10:00-20:00'},Date.now()).unsure,openState({t:'retez',o:'Mo-Su 10:00-22:00'},Date.now()).open]+''),'false,true,false,false');
a(!await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth));a.deepEqual(err,[]);console.log('jistota OK');await b.close()})().catch(e=>{console.log(e.message.slice(0,900));process.exit(1)});
