// Las mismas cuentas que data/precio_justo.py. g = cuánto cambiaría la ganancia (0,10 = +10 %); p = cuánto cambia el precio de la acción; x = qué parte de la suba cuenta.
const PIDE=1.09, entre=(v,a,b)=>Math.min(Math.max(v,a),b), puntos=q=>100/(1+Math.exp(-4*(q-1)));
const DEUDA={ev_ebitda:1,ev_ventas:1}, RINDE={dividend_yield:1,rend_total:1};
function crece(e,m,g){
  if(g==null) return null;
  if(['per','p_ffo','p_affo','ev_ventas'].includes(m.m)) return 1+g;
  const d=e.lam*e.gan*g;
  if(m.m==='ev_ebitda') return entre(1+d/(1-e.tx)/m.eb+m.parte*(e.gv||0),.4,2.5);
  if(m.m==='p_fcf') return entre(1+d/m.caja,.4,2.5);
  if(m.m==='p_b') return entre(1+e.gan*(1+g)/m.pat-m.sale,.7,1.6);
  return null;
}
function cuenta(e,g,p,x){
  const P=1+(p||0), px=e.px*P, dy=e.dy/P, corta=e.bajaron?0:x, S={px,hoy:0,un:0,trae:0,fin:0,sh:0,su:0,st:0,sf:0,w:0,m:[]};
  for(const m of e.metodos){
    const esc=e.porventas?e.ventas_ev.ev_cap:e.esc, con=DEUDA[m.m], k=con?(esc+P-1)/P:1;
    const act=RINDE[m.m]?m.actual/P:con?m.actual*(P+esc-1)/esc:m.actual*P, q=RINDE[m.m]?act/m.mediana:m.mediana/act;
    const f=crece(e,m,g), precio=z=>px*entre(1+k*(z-1),1/3,3), una=f==null?q:q*f;
    const trae=f==null?q:1+((1+k*(una-1)+dy)/PIDE-1)/k, fin=f==null?q:trae<q?trae:q+corta*(trae-q);
    const o={m,act,q,f,k,w:m.peso,hoy:precio(q),un:precio(una),trae:precio(trae),fin:precio(fin),sh:puntos(q),su:puntos(una),st:puntos(trae),sf:puntos(fin)};
    if(e.porventas){ // las que se valoran por ventas llevan el tope de un escalón
      const lo=1+Math.log(30/70)/4, hi=1+Math.log(69.9/30.1)/4, pv=z=>px*(1+k*(entre(z,lo,hi)-1)), s=z=>entre(puntos(z),30,69.9);
      Object.assign(o,{sinTope:px*(1+k*(una-1)),hoy:pv(q),un:pv(una),trae:pv(trae),fin:pv(fin),sh:s(q),su:s(una),st:s(trae),sf:s(fin)});
    }
    S.m.push(o); S.w+=m.peso; for(const c of ['hoy','un','trae','fin','sh','su','st','sf']) S[c]+=o[c]*m.peso;
  }
  for(const c of ['hoy','un','trae','fin','sh','su','st','sf']) S[c]/=S.w;
  for(const c of ['sh','su','st','sf']) S[c]=Math.round(S[c]*10)/10; // la app redondea el puntaje a un decimal antes de elegir el color
  return S;
}
const lado=s=>s>=58?2:s>=42?1:0, tramo=g=>g<-.05?0:g<=.15?1:g<=.40?2:3;
if(typeof module!=='undefined') module.exports={cuenta,crece,lado,tramo,puntos};
