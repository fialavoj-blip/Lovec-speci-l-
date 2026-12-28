// Text ke sdílení: má být čitelný i pro toho, kdo appku nemá. Vzdálenosti sem nepatří, z několika by šlo dopočítat, kde člověk stojí.
// Místo i s obcí; u malé obce ještě nejbližší město, protože Obor je v Česku spousta: "Obora (Tábor)"
const shPlace=x=>{const a=x.addr||"",p=x.pos&&!a.includes(",")?nearPlace(x.pos):null,l=p?placeLabel(p).replace(/^((.+?) \d+) \(\2\)$/,"$1"):"",z=x.name+(a?", "+a:"");return!p?z:ascii(z).includes(ascii(p.n))?z+l.slice(p.n.length):`${z}, ${l}`};
const shOdds=x=>sure(x)?"skoro jistě":`šance ${ten(x.p)}`;
const shMap=x=>x.pos?`https://www.google.com/maps/search/?api=1&query=${x.pos.join(",")}`:"";
// Otevírací doba jen když je teď otevřeno: "zavřeno, otevírá zítra" by druhý den lhalo
const shOpen=x=>{const s=openState(x,Date.now());return s?.open&&!s.unsure?s.text==="otevřeno nonstop"?s.text:`dnes ${/^otevřeno/.test(s.text)?s.text:"otevřeno, "+s.text}`:""};
const shEnd=()=>{const d=t=>new Date(t).toLocaleDateString("cs-CZ");return`Posláno z appky Lovec speciálů ${d(Date.now())}, data z ${d(feed.cas*1000)}`};
// Detail: pivo nebo pivovar a nejvýš tři místa s odkazem do mapy
function shDetail(o){const beer=o.id[0]==="b",w=o.own||!beer?varList(o).slice(0,4):[];
 return[o.n,...(w.length?[`Třeba ${w.join(", ")}`]:o.vyber?["Konkrétní pivo appka nezná."]:[]),"",...groups(o.pl).slice(0,3).flatMap(([x,...dalsi])=>[`${shPlace(x)}${dalsi.length?` (a ${many(dalsi.length,"další prodejna","další prodejny","dalších prodejen")})`:""}: ${[shOdds(x),x.stock||x.ks?seen(x):"",beer?price(x):"",shOpen(x)].filter(Boolean).join(", ")}`,shMap(x),""]),shEnd()].join("\n")}
// Seznam nebo výsledek hledání: co je na obrazovce, nejdřív jisté
function shList(l){const doma=o=>o.best.t==="pivovar"&&(o.own||o.id[0]==="w"),row=o=>`• ${doma(o)?"":o.n+": "}${shPlace(o.best)}${o.own?", vlastní pivo":""}${sure(o.best)?"":`, ${shOdds(o.best)}`}${o.id[0]==="b"&&o.best.price?`, ${price(o.best)}`:""}`,J=l.items.filter(o=>sure(o.best)).slice(0,7),M=l.items.filter(o=>!sure(o.best)).slice(0,Math.max(3,8-J.length));
 return[l.title,"",...(J.length?["Skoro jistě",...J.map(row),""]:[]),...(M.length?["Možná",...M.map(row),""]:[]),shEnd()].join("\n")}
// Android otevře výběr aplikací, prohlížeč totéž, když to umí, jinak text zkopíruje. Vrací true, když zkopíroval.
async function shareText(t,title){if(APP&&Android.share){Android.share(t,title);return false}
 if(navigator.share)try{await navigator.share({text:t});return false}catch(e){if(e.name==="AbortError")return false}
 await navigator.clipboard.writeText(t);return true}
