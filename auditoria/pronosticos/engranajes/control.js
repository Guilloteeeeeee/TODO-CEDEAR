// node auditoria/pronosticos/engranajes/control.js <carpeta absoluta, con datos.json e index.html>
const path=require('path'),C=path.resolve(process.argv[2]),M=require('./motor.js'),D=require(C+'/datos.json'),{chromium}=require('playwright');
// 1) el motor de la página contra los números que da el módulo de Python
{let ok=0,mal=0; const ch=(c,t)=>{c?ok++:(mal++,console.log('MAL',t))};
for(const e of D.empresas){
  const g=e.porventas?e.gv:e.ffo!=null?e.ffo:e.g;
  for(const m of e.metodos){ const f=M.crece(e,m,g); if(m.f!=null) ch(Math.abs(f-m.f)<2e-6,[e.t,m.m,f,m.f]); else if(!['peg','dividend_yield','rend_total'].includes(m.m)&&g!=null) ch(false,[e.t,m.m,'sin f']); }
  let r=M.cuenta(e,g,0,1); ch(Math.abs(r.hoy/e.fv-1)<.004,[e.t,'fv hoy',r.hoy,e.fv]); ch(Math.abs(r.sh-e.s)<.12,[e.t,'puntos hoy',r.sh,e.s]);
  if(e.ref){ ch(Math.abs(r.un/e.un-1)<.004,[e.t,'un año',r.un,e.un]); for(const [x,[s,fv]] of Object.entries(e.ref)){ r=M.cuenta(e,g,0,+x); const S=+x===1&&!e.bajaron?r.st:r.sf,V=+x===1&&!e.bajaron?r.trae:r.fin; if(+x===1&&e.bajaron) continue; ch(Math.abs(S-s)<.12,[e.t,x,'puntos',S,s]); ch(Math.abs(V/fv-1)<.004,[e.t,x,'precio',V,fv]); } if(e.bajaron){ r=M.cuenta(e,g,0,1); ch(Math.abs(r.st-e.ref['1.0'][0])<.12,[e.t,'toda',r.st,e.ref['1.0'][0]]) } }
  // el precio justo no cambia si cambia el precio de la acción (salvo los topes)
  for(const p of [-.2,.2]){ const a=M.cuenta(e,g,0,.25),b=M.cuenta(e,g,p,.25); if(!a.m.some(z=>[z.hoy/a.px,z.un/a.px,z.hoy/b.px,z.un/b.px].some(v=>v<=1/3+1e-9||v>=3-1e-9))&&!e.porventas) for(const c of ['hoy','un','trae','fin']) ch(Math.abs(a[c]/b[c]-1)<1e-9,[e.t,p,c,a[c],b[c]]); }
}
console.log('motor contra data/precio_justo.py: OK',ok,'MAL',mal);}
// 2) simulaciones, para compararlas con Python en 4_control.py
{const O=[];
for(const e of D.empresas) for(const g of [null,-.4,-.2,0,.1,.25,.5,1]) for(const p of [-.3,0,.15]) for(const x of [0,.25,.5,.75,1]){ const g0=e.porventas?e.gv:e.ffo!=null?e.ffo:e.g; if(g0==null&&g!=null) continue; const r=M.cuenta(e,g==null?g0:g,p,x); O.push([e.t,g,p,x,r.hoy,r.un,r.trae,r.fin,r.sh,r.st,r.sf]) }
require('fs').writeFileSync(C+'/vuelca.json',JSON.stringify(O)); console.log('simulaciones para 4_control.py:',O.length);}
// 3) recorre las empresas y las perillas en un celular: errores, textos rotos y desborde  4) lee cada cuenta escrita y la hace
(async()=>{await (async()=>{const b=await chromium.launch();const c=await b.newContext({viewport:{width:390,height:844}});const p=await c.newPage();const er=[];p.on('pageerror',e=>er.push(e.message));await p.goto('file://'+C+'/index.html');await p.waitForTimeout(500);let n=0,mal=0;const f=(x,d)=>x.toLocaleString('es-AR',{minimumFractionDigits:d,maximumFractionDigits:d});
const mira=async q=>{const o=await p.evaluate(()=>({t:document.body.innerText,sw:document.documentElement.scrollWidth,pl:[...document.querySelectorAll('#tres .plata')].map(x=>x.childNodes[0].textContent)}));n++;const roto=/NaN|undefined|null|Infinity|\[object/.exec(o.t);if(roto||o.sw>390){mal++;console.log('MAL',q,roto&&roto[0],o.sw)}return o.pl};
for(const e of D.empresas){await p.selectOption('#empresa',e.t);const g=e.porventas?e.gv:e.ffo!=null?e.ffo:e.g;let pl=await mira(e.t),r=M.cuenta(e,g,0,.25);const q=[r.hoy,r.fin,r.un,M.cuenta(e,g,0,1).fin].map(v=>f(v,v>=1000?0:2));if(JSON.stringify(q)!==JSON.stringify(pl)){mal++;console.log('MAL tarjetas',e.t,q,pl)}
 if(g!=null) for(const v of [-60,-20,0,35,120]){await p.$eval('#esperan',(x,v)=>{x.value=v;x.dispatchEvent(new Event('input',{bubbles:true}))},v);await mira(e.t+' g'+v)}
 for(const v of [-40,40]){await p.$eval('#precio',(x,v)=>{x.value=v;x.dispatchEvent(new Event('input',{bubbles:true}))},v);await mira(e.t+' p'+v)} for(const x of ['0','0.5','0.75','0.25']){await p.click(`#parte [data-x="${x}"]`);await mira(e.t+' x'+x)} }
console.log('pantallas',n,'mal',mal,'errores',er);await b.close()})();
await (async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file://'+C+'/index.html');await p.waitForTimeout(400);let ok=0,mal=0;const n=s=>+s.replace(/\./g,'').replace(',','.');
for(const e of D.empresas) for(const x of ['0.25','0.5','0.75']){await p.selectOption('#empresa',e.t);await p.click(`#parte [data-x="${x}"]`);const L=await p.$$eval('#p3 li',l=>l.map(q=>q.children[1].innerText));for(const l of L.slice(1)){const i=l.indexOf(' = ');if(i<0)continue;let a=l.slice(0,i),v=n(/[\d.,]+/.exec(l.slice(i+3))[0].replace(/[.,]$/,''));a=a.replace(/tres cuartos de /,'0,75 × ').replace(/un cuarto de /,'0,25 × ').replace(/la mitad de /,'0,5 × ').replace(/[\d.,]+/g,s=>n(s)).replace(/×/g,'*').replace(/÷/g,'/').replace(/−/g,'-');const r=eval(a);if(Math.abs(r/v-1)<.0012)ok++;else{mal++;console.log('MAL',e.t,x,l,r)}}}
console.log('cuentas escritas OK',ok,'MAL',mal);await b.close()})()})();
