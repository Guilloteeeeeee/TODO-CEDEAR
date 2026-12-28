# Se corre desde la raíz: python auditoria/pronosticos/engranajes/1_numeros.py <carpeta de trabajo, con lugar para engranajes.json>
"""Los engranajes reales de las empresas de ejemplo: años de cada mediana, pesos, analistas, mediciones y los números que hacen falta para rehacer las cuentas en la página."""
import json,sys,os,statistics as st,math
S=sys.argv[1]; sys.path.insert(0,'.')
src=open('tests/test_precio_justo.py',encoding='utf-8').read(); src=src[:src.index('# ----------------------------------------------------------------------------------------------------------- 1)')]; __file__='tests/test_precio_justo.py'
exec(compile(src,'t','exec'))
from ui import ficha as FI
from config.sectors import SECTOR_CONFIG
MA=json.load(open('data/multiplos_anuales.json'))['datos']
LISTA='KLAC LIN C MA BABA GOOGL VZ CAT MSFT SHOP AAPL HAL O PFE TGT TRV NEE NKE INTC GPRK RBLX'.split() if len(sys.argv)<3 else sys.argv[2].split()
NOM={'per':'P/E','ev_ebitda':'EV/EBITDA','p_fcf':'P/FCF','p_b':'P/Book','peg':'PEG','dividend_yield':'Rendimiento por dividendo','rend_total':'Rendimiento total','p_ffo':'P/FFO','p_affo':'P/AFFO','ev_ventas':'EV/Ventas'}
n_=lambda v:PJ._n(v)
OUT={}
for t in LISTA:
    r=C[t]; e=emp(t); px=r['precio_actual']; g=e.ganancia(cruda=True); c={m:q[0] for m,q in e.crecimientos(cruda=True).items()}; ventas=r.get('por_ventas') is True
    b=bool(e.lo_bajaron()) and not ventas; anu=FI.anuales_coherentes(r,{m:dict(v) for m,v in (MA.get(t) or {}).items()})
    ef=e.e; d=dict(t=t,nombre=r['nombre'],grupo=r.get('grupo_valuacion') or r['sector'],px=px,fv=r['fair_value'],s=r['score_total'],n=e.n,bajaron=b,dy=PJ._dividendo(r,px),esc=PJ._k(r),porventas=ventas,metodos=[],
        pesos_grupo=SECTOR_CONFIG[r.get('grupo_valuacion') or r['sector']]['metrics'],sin_div=bool(r.get('sin_dividendo_seguridad')),
        est=dict(contable=ef.get('contable'),ajustado=ef.get('ajustado'),cierre=ef.get('cierre'),h90=ef.get('hace_90'),proximo=ef.get('proximo'),bajo=ef.get('bajo'),alto=ef.get('alto'),ventas=ef.get('ventas'),moneda=ef.get('moneda'),desde=str(e.desde)),
        med=e.tres_mediciones(),g=g,gv=e.ventas(),ffo=e.ffo,ganaria=e.lo_que_ganaria(),fx=e.fx,rel=e.rel)
    cap=n_(r.get('market_cap')); gan,dg=e.en_dolares(True); da_=e.del_negocio(True) if g is not None else None; d['pe']=e.pe(); d['eps_pe']=px/e.pe() if e.pe() else None
    if gan and g is not None:
        tx=n_(e.ultimo('resultados','Tasa de impuesto')) or 0; tx=min(max(tx/100 if tx>1 else tx,0),.35) or .21; d.update(gan=gan,tx=tx,lam=(da_/(gan*g) if g and da_ is not None else 1.0),da=da_,dg=dg)
    for m,q in (r.get('detalle') or {}).items():
        if ventas or q.get('estado')!='ok' or q.get('score') is None:
            if not ventas: d.setdefault('afuera',[]).append((m,q.get('motivo'))); continue
            if not ventas: continue
        a,md=q['actual'],q['mediana']; w=(r.get('fair_value_detalle') or {}).get(m,{}).get('peso') if not ventas else 1.0
        ys={int(k):v for k,v in (anu.get(m) or {}).items() if v is not None}; ult=sorted(ys)[-5:]; med=st.median([ys[k] for k in ult]) if ult else None
        x=dict(m=m,nom=NOM[m],peso=w,actual=a,mediana=md,score=q.get('score'),fuente=q.get('fuente'),ref=q.get('referencia'),anios={k:round(ys[k],4) for k in ult},med_rehecha=med,ok=bool(med and abs(med/md-1)<.012),f=c.get(m))
        if m=='ev_ebitda' and gan:
            eb=cap*(n_(r.get('ev_sobre_cap')) or 1)/a; da,et=e.ultimo('flujo','Depreciación y amortización'),e.ultimo('resultados','EBITDA'); x.update(eb=eb,parte=min(max(da/et,0),1) if da and et and et>0 else 0)
        if m=='p_fcf' and gan: x.update(caja=cap/a)
        if m=='p_b' and gan:
            pat=e.ultimo('balance','Patrimonio neto'); sale=abs(e.ultimo('flujo','Dividendos pagados') or 0)+abs(e.ultimo('flujo','Recompra de acciones') or 0); x.update(pat=cap/a,sale=(sale/pat if pat else None))
        d['metodos'].append(x)
    if ventas: d['ventas_ev']=r['ventas_ev']
    # lo que da el módulo de la app (sin aprobar), para controlar la página
    if c and (g is not None or ventas or e.ffo is not None): d['ref']={str(p):[PJ.valuar(r,c,0.0 if (b and p<1) else p)[k] for k in ('score','fair_value')] for p in (0.0,.25,.5,.75,1.0)}; d['un']=PJ.valuar(r,c,1.0)['en_un_anio']
    OUT[t]=d
json.dump(OUT,open(S+'/engranajes.json','w'),ensure_ascii=False,indent=0)
for t,d in OUT.items():
    print(f"\n{t} {d['nombre']} | {d['grupo']} | px {d['px']} fv {d['fv']} s {d['s']} | n {d['n']} baj {d['bajaron']} | g {d['g']} gv {d['gv']} ffo {d['ffo']} lam {d.get('lam')} | med {d['med']} | dy {d['dy']:.4f} esc {d['esc']}")
    for x in d['metodos']: print(f"    {x['nom']:20} peso {x['peso']} hoy {x['actual']} habitual {x['mediana']} (rehecha {x['med_rehecha']} {'OK' if x['ok'] else '<<<<<'}; {x['ref']}, {x['fuente']}) años {x['anios']} f {x['f']}")
    if d.get('afuera'): print('    afuera',d['afuera'],'sin dividendo por seguridad',d['sin_div'])
