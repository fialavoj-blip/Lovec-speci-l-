// Čtení veřejné nabídky Beershopu (lahvová piva, počty kusů na prodejnách Praha a Brno)
const CATS=[["IPA a NEIPA","/ipa-neipa"],["Kyseláče","/sour-gose"],["Stouty a portery","/stouty-portery"],["Belgické","/belgicke-styly"],["Sudově zrané","/archivni-barrel-aged"],["Vánoční","/vanocni-piva"]];
const txt=e=>(e.textContent||"").replace(/\s+/g," ").trim();
function parseList(html){const d=new DOMParser().parseFromString(html,"text/html"),m=new Map();
 d.querySelectorAll("script,style,noscript").forEach(e=>e.remove());
 d.querySelectorAll('a[href*="/p/"]').forEach(a=>{const h=(a.getAttribute("href")||"").match(/\/p\/[\w-]+/);if(!h)return;const n=[a.getAttribute("title"),txt(a.querySelector("h2,h3,h4,h5")||a),a.querySelector("img")?.alt].find(x=>x&&x.length>5&&x.length<140&&!/^(skladem|detail|koupit|do košíku)/i.test(x.trim()));
  const o=m.get(h[0])||{url:h[0],n:"",price:""};if(!o.n&&n)o.n=n.trim();
  if(!o.price){let e=a;for(let i=0;i<6&&e;i++,e=e.parentElement){const links=new Set([...e.querySelectorAll('a[href*="/p/"]')].map(x=>(x.getAttribute("href").match(/\/p\/[\w-]+/)||[])[0]));if(links.size>1)break;const k=txt(e).match(/(\d[\d ]*) ?Kč/);if(k){o.price=k[1].trim()+" Kč";break}}}
  m.set(h[0],o)});return[...m.values()].filter(o=>o.n)}
function parseStock(html,city){const d=new DOMParser().parseFromString(html,"text/html");d.querySelectorAll("script,style,noscript").forEach(e=>e.remove());const t=txt(d.body);
 if(!/Prodejna (Praha|Brno)/.test(t))return null;const m=t.match(new RegExp("Prodejna "+city+"\\s*:?\\s*[>]?\\s*(\\d+)(?:\\s*-\\s*\\d+)?\\s*ks"));return m?+m[1]:0}
