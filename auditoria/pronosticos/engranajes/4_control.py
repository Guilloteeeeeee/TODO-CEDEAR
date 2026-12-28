# Se corre desde la raíz: python auditoria/pronosticos/engranajes/4_control.py <carpeta de trabajo, con engranajes.json y vuelca.json (lo escribe control.js)>
"""Control independiente: las simulaciones de la página contra el módulo de Python (valuar) y contra el motor de la app (rescorar_fila) con otro precio."""
import json,sys,os,copy
S=sys.argv[1]; sys.path.insert(0,'.')
from data import precio_justo as PJ, valor_ventas as VV
from scoring import engine as EN
C={r['ticker']:r for r in json.load(open('data/cache_datos.json'))['data']}; G=json.load(open(S+'/engranajes.json')); V=json.load(open(S+'/vuelca.json')); ok=mal=0; peor={}
lim=lambda v,a,b:min(max(v,a),b)
def fac(d,g):
    o={}
    for m in d['metodos']:
        k=m['m']
        if k in('per','p_ffo','p_affo','ev_ventas'): o[k]=1+g
        elif k=='ev_ebitda': o[k]=lim(1+(d['lam']*d['gan']*g)/((1-d['tx'])*m['eb'])+m['parte']*(d['gv'] or 0),.4,2.5)
        elif k=='p_fcf': o[k]=lim((m['caja']+d['lam']*d['gan']*g)/m['caja'],.4,2.5)
        elif k=='p_b': o[k]=lim((m['pat']+d['gan']*(1+g))/m['pat']-m['sale'],.7,1.6)
    return o
def fila(t,p):
    r=copy.deepcopy(C[t]); 
    if not p: return r
    px=r['precio_actual']; r['precio_cache']=px; r['precio_actual']=px*(1+p); n=EN.rescorar_fila(r)
    if n is None: return None
    k=1+p; e=r.get('ev_sobre_cap') or 1.0; r['score_total']=n['score_total']; r['detalle']=n['detalle']; r['ev_sobre_cap']=(k+e-1)/k; r['dividend_yield_actual']=(r['dividend_yield_actual'] or 0)/k
    for m,d in (r.get('fair_value_detalle') or {}).items():
        q=n['detalle'][m]; raz=q['actual']/q['mediana'] if m in('dividend_yield','rend_total') else q['mediana']/q['actual']; d['precio']=r['precio_actual']*lim(1+(r['ev_sobre_cap'] if m=='ev_ebitda' else 1)*(raz-1),1/3,3)
    if r.get('por_ventas') is True:
        v=r['ventas_ev']; ec=v['ev_cap']; v['hoy']*=(k+ec-1)/ec; v['ev_cap']=(k+ec-1)/k
    return r
for t,g,p,x,hoy,un,trae,fin,sh,st,sf in V:
    d=G[t]; r=fila(t,p); px=C[t]['precio_actual']*(1+p)
    if r is None: continue
    def ch(a,b,tol,q):
        global ok,mal
        e=abs(a-b) if q.startswith('p') else abs(a/b-1); bien=e<=tol; ok+=bien; mal+=not bien
        if not bien: print('MAL',t,g,p,x,q,round(a,3),round(b,3))
        peor[q]=max(peor.get(q,0),e)
    ch(sh,r['score_total'],.16,'puntos hoy')
    g0=d['gv'] if d['porventas'] else d['ffo'] if d['ffo'] is not None else d['g']
    if g0 is None: continue
    f=fac(d,g0 if g is None else g)
    a=PJ.valuar(r,f,1.0); b=PJ.valuar(r,f,0.0 if d['bajaron'] else x)
    ch(un,a['en_un_anio'],.006,'un año'); ch(trae,a['fair_value'],.006,'traída'); ch(fin,b['fair_value'],.006,'final'); ch(st,a['score'],.16,'puntos traída'); ch(sf,b['score'],.16,'puntos final')
print('OK',ok,'MAL',mal,'| la mayor diferencia:',{k:round(v,4) for k,v in peor.items()})
