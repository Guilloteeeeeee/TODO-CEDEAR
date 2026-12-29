"""28/12/2026. El Sticker Price de Phil Town, hoy, en las 348 de la app: con sus datos guardados (ganancia limpia, P/E habitual, pronóstico de los analistas). Uso: python auditoria/prueba_historica/town_hoy.py"""
import json,os,sys; sys.path.insert(0,'.'); sys.dont_write_bytecode=True; import numpy as np,pandas as pd
from data import limpieza as L,paquetes_yahoo as PY
C=json.load(open('data/cache_datos.json'))['data']; D=L.leer()['datos']; Q=PY.cargar()[0]; A=json.load(open('data/adelantos.json'))['datos']; o=[]
def cg(z): z=[v for v in z if v is not None and v==v]; return (z[-1]/z[0])**(1/(len(z)-1))-1 if len(z)>=4 and z[0]>0 and z[-1]>0 else np.nan
def fila(e,parte,n):
    r=(e or {}).get(parte) or {}; f={x[0]:x[1] for x in r.get('filas') or []}.get(n) or []; return [v for a,v in sorted(((a,v) for a,v in zip(r.get('anios') or [],f) if not isinstance(a,str)))][-5:]
for r in C:
    t=r['ticker']; e=(Q.get(t) or {}).get('estados') or {}; g=L._las_del_pe(D.get(t),t not in L.NO_LIMPIAR); ni=[g[k] for k in sorted(k for k in g if k!='hoy')[-5:]] or fila(e,'resultados','Resultado neto')
    b,m=r.get('per_actual'),r.get('per_mediana'); 
    if not(b and m and b>0 and m>0): continue
    nom=[x for x in ('balance','flujo') if x in e]; cr=dict(ni=cg(ni),rev=cg(fila(e,'resultados','Ingresos totales') or fila(e,'resultados','Ingresos')),eq=cg(fila(e,'balance','Patrimonio neto') or fila(e,'balance','Patrimonio')),fcf=cg(fila(e,'flujo','Flujo de efectivo libre') or fila(e,'flujo','Flujo libre'))); an=(A.get(t) or {}).get('g')
    o.append(dict(t=t,nombre=r['nombre'],pe=b,med=m,an=an,s=r['score_total'],cat=r['categoria'],**cr))
d=pd.DataFrame(o); print('con P/E de hoy y habitual:',len(d),'| huecos por cuenta:',d[['ni','rev','eq','fcf','an']].isna().sum().to_dict())
def st(g): g=np.minimum(g,.15); return np.where(g>0,(1+g)**10*np.minimum(200*g,d.med)/1.15**10/d.pe,0.)
h=d[['ni','rev','eq','fcf']]; g0=np.minimum(h.min(axis=1,skipna=False),d.an); g1=np.minimum(d['eq'],d.an); g2=np.minimum(h.max(axis=1),.15)
for n,g in(('original',g0),('patrimonio y analistas',g1),('la más generosa',g2)):
    s=pd.Series(np.nan_to_num(st(g))); d['S_'+n]=s; print(f'{n}: debajo del Sticker Price {(s>=1).sum()} → {d.t[s>=1].tolist()[:45]} | a mitad {(s>=2).sum()} → {d.t[s>=2].tolist()}')
for t in('KO','MSFT','GOOGL','V'): print(d[d.t==t].round(2).to_dict('records'))
G=json.load(open('auditoria/pronosticos/gurufocus/gf_150_2026-12-27.json')); print(str(G)[:200])
lado=lambda s:np.where(s>=58,2,np.where(s>=42,1,0)); sc=lambda r:100/(1+np.exp(-4*(np.clip(r,.05,10)-1))); print('Etiquetas de hoy: app nueva',np.bincount(lado(d.s),minlength=3).tolist(),'| Sticker Price original (cara, razonable, barata)',np.bincount(lado(sc(d['S_original'])),minlength=3).tolist(),'| la más generosa',np.bincount(lado(sc(d['S_la más generosa'])),minlength=3).tolist()); d.to_pickle('/tmp/town_hoy.pkl')
d['gf']=[(G.get(t) or {}).get('gf') and G[t]['gf']/G[t]['precio'] for t in d.t]; q=d.gf.notna().values; gl=lado(sc(d.gf[q].astype(float))); print('\nCONTRA GURUFOCUS,',q.sum(),'empresas con las tres cuentas (su valor ÷ precio, con los mismos cortes):',np.bincount(gl,minlength=3).tolist())
for n,s in(('app nueva',d.s),('Sticker Price original',sc(d['S_original'])),('patrimonio y analistas',sc(d['S_patrimonio y analistas'])),('la más generosa',sc(d['S_la más generosa']))):
    l=lado(np.asarray(s,float)[q]); print(f'   {n:26} mismo lado {100*(l==gl).mean():.0f} % | uno barata y otro cara {100*(np.abs(l-gl)==2).mean():.0f} %')
