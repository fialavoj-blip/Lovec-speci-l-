// Deterministický odhad: známý seznam > gravitace pivovarů > hlášení z obchodů
const rad=x=>x*Math.PI/180;
const km=(a,b)=>{const h=Math.sin(rad(b[0]-a[0])/2)**2+Math.cos(rad(a[0]))*Math.cos(rad(b[0]))*Math.sin(rad(b[1]-a[1])/2)**2;return 12742*Math.asin(Math.sqrt(h))};
const D=12,LISTED=.93,Q=.6,FRESH=.8;
function solve(w,K){K=Math.min(K,w.length*.95);if(K<=0||!w.length)return w.map(()=>0);let lo=1e-9,hi=1e9;for(let i=0;i<90;i++){const t=Math.sqrt(lo*hi);w.reduce((a,x)=>a+1-Math.exp(-t*x),0)>K?hi=t:lo=t}return w.map(x=>1-Math.exp(-hi*x))}
const grav=(s,b)=>BREW[b]?Math.exp(-km(s.pos,BREW[b])/D)+1e-3:.05;
function carry(s){
 const nat={Zichovec:LISTED};
 if("JOWMBR".includes(s.r))nat["Nachmelená opice"]=LISTED;else if(s.r==="V")nat["Nachmelená opice"]=nat.Muflon=.5;else nat.Muflon=LISTED;
 const list=LIST[s.r].filter(b=>!nat[b]),out={...nat};let left=s.k-Object.values(nat).reduce((a,x)=>a+x,0);
 if(list.length*LISTED>left)solve(list.map(b=>grav(s,b)),left).forEach((p,i)=>out[list[i]]=p);
 else{list.forEach(b=>{out[b]=LISTED;left-=LISTED});const rest=Object.keys(BREW).filter(b=>!(b in out)&&BREW[b]);solve(rest.map(b=>grav(s,b)),left).forEach((p,i)=>out[rest[i]]=p)}
 for(const b in out)out[b]=Math.min(out[b],LISTED);return out}
// hlášení {s:prodejna,b:pivovar,ok,t}: vlastní prodejna váha 1, sousední do 40 km váha .25, poločas 60 dní
function learn(prior,s,b,reports,now,stores){let a=prior*4,n=4;for(const r of reports){if(r.b!==b)continue;let w=.5**((now-r.t)/864e5/60);if(r.s!==s.id){const o=stores.find(x=>x.id===r.s);if(!o||km(o.pos,s.pos)>40)continue;w*=.25}n+=w;if(r.ok)a+=w}return a/n}
const any=ps=>FRESH*(1-ps.reduce((a,p)=>a*(1-p*Q),1));
if(typeof module!=="undefined")module.exports={km,solve,learn,any};
