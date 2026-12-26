// Hlas appky je věcný. Nadhled jen tam, kde je legrační sama situace a kde si appka dělá legraci ze sebe:
// spletla se, nic nenašla, nebo ji člověk předběhl. Nejdřív informace, pak nejvýš jedna krátká věta. Nikdy u čísel, míst,
// cen, chyb, upozornění a silného piva, nikdy na účet uživatele, obsluhy nebo pivovaru. Raději míň: hláška, která
// napodruhé otravuje, sem nepatří.
const TXT={
 nemeli:["Zapsáno. Regál jedna, já nula.","Zapsáno. Omlouvám se tvým nohám."],
 nalez:["O tom jsem nevěděl. Nikomu to neříkej."],
 poust:["Buď je tu pivní poušť, nebo jsem slepý já."],
 nikde:["Buď překlep, nebo legenda."]};
const T=k=>{const l=TXT[k]||[""];return l[Math.floor(Date.now()/864e5)%l.length]},TT=k=>T(k)?" "+T(k):"";
