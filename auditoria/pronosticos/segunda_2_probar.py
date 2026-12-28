"""La segunda opinión (data/adelantado.py) probada con pronósticos REALES: compras de junio de 2022 a 2025. ¿Anticipa que la empresa gane menos? ¿Y el precio?
Un puntaje parecido al de la app (P/E, P/FCF y EV/EBITDA con el mismo peso). Uso: python auditoria/pronosticos/segunda_2_probar.py CARPETA (la de real_2_medir.py, con x4.pkl)."""
import datetime as dt
import math
import os
import sys
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings('ignore')
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)
S = os.path.abspath(sys.argv[1])
os.chdir(RAIZ)
sys.argv = ['x', S]
src = open('auditoria/pronosticos/real_2_medir.py', encoding='utf-8').read()
exec(compile(src[:src.index('print(f"1) ¿EXAGERAN?')], 'real2', 'exec'))      # deja D: una fila por cierre con g = lo que esperaban, en nuestra vara
from control_antes_de_publicar import num  # noqa: E402

EX={}
for app,base in ((True,APP),(False,OTRAS)):
    for t,v in base.items():
        i,q=v.get('inc') or {},v.get('rat') or {}
        for c in q.get('Period Ending') or {}:
            if str(c).startswith('FY'):
                f=fecha(q['Period Ending'][c]); EX[(app,t,f)]={k:num((i.get(r) or {}).get(c)) for k,r in (('eb','EBITDA'),('ebit','EBIT'),('da','D&A For EBITDA'),('fcf','Free Cash Flow'),('rev','Revenue'))}|{'t':tasa(i)}
for k in ('eb','ebit','da','fcf','rev','t'): D[k+'_']=[(EX.get((a,t,f)) or {}).get(k) for a,t,f in zip(D.app,D.t,D.fin)]
for k in ('eb','fcf','rev'): D[k+'1']=D.groupby(['app','t'])[k+'_'].shift(-1)
for c in ('eb_','ebit_','da_','fcf_','rev_','t_','eb1','fcf1','rev1'): D[c]=pd.to_numeric(D[c],errors='coerce')
D['dn']=D.lim*D.g; Z=D[(D.lim>0)&D.g.notna()&seguido]
def mide(nom,real,mods):
    print(nom)
    for k,p in mods.items():
        ok=(real>0)&(p>0)&real.notna()&p.notna(); e=np.log(p/real)[ok].abs(); print(f'   {k:58} n {ok.sum():4} error típico {100*(np.exp(e.median())-1):5.1f}% | dentro de ±10 % {100*(e<.0953).mean():.0f}%')
mide('EBITDA del año siguiente, con el pronóstico real de ganancia',Z.eb1,{'igual que el año anterior':Z.eb_,'+ el cambio de ganancia que esperaban, antes de impuestos':Z.eb_+Z.dn/(1-Z.t_)})
mide('FLUJO LIBRE del año siguiente',Z.fcf1,{'igual que el año anterior':Z.fcf_,'+ el cambio de ganancia que esperaban':Z.fcf_+Z.dn,'crece como la ganancia':Z.fcf_*(1+Z.g)})
# 2) el puntaje compuesto adelantado de cada junio
Y=pd.read_pickle(S+'/x4.pkl'); W=Y[Y.y.between(2022,2025)].copy(); K={(r.app,r.t,r.fin):r for r in D.itertuples()}
def busca(a,t,f):
    f=dt.date.fromisoformat(f); return next((K[(a,t,f+dt.timedelta(days=k))] for k in range(-10,11) if (a,t,f+dt.timedelta(days=k)) in K),None)
H=[busca(a,t,f) for a,t,f in zip(W.app,W.t,W.fin)]
for c in ('g','paso','t_'): W[c]=[getattr(z,c) if z is not None else np.nan for z in H]
sig=lambda r:100/(1+math.exp(-4*(r-1)))
def suele(v,parejo):
    v=[x for x in v]; 
    if len(v)<3 or min(v[0],v[-1])<=0: return parejo
    c=(v[-1]/v[0])**(1/(len(v)-1))-1; return .5*min(max(c,-.10),.40)+.5*parejo
def dos(r):
    h=r.H; u=h[-1]; t=r.t_ if r.t_==r.t_ else .22; g=max(min(r.g,2.0),-.95); dn=u['ni']*g; o,a={},{}
    for k,n in (('pe','ni'),('pf','fcf'),('ev','eb')):
        ad=lambda z:(z['nd'] if k=='ev' else 0); tope=100 if k=='ev' else 500
        x=[(z['cap']+ad(z))/z[n] for z in h if z[n] and z[n]>0 and 0<(z['cap']+ad(z))/z[n]<tope]
        if len(x)<3 or not u[n] or u[n]<=0: continue
        m=(r.cap+ad(u))/u[n]; q=np.median(x)/m
        if not (m>0 and .1<q<10): continue
        o[k]=a[k]=sig(q)
        f=1+g if k=='pe' else min(max(1+dn/(1-t)/u['eb'],.4),2.5) if k=='ev' else min(max(1+dn/u['fcf'],.4),2.5)
        if f>0: a[k]=sig(np.median(x)/(1+suele([z[n] for z in h if z[n]],.10 if k!='ev' else .08))/(m/f))
    return (np.mean(list(o.values())),np.mean(list(a.values()))) if len(o)>=2 else (np.nan,)*2
W['pub'],W['seg']=zip(*[dos(r) for r in W.itertuples()]); W=W[W.pub.notna()]; W['baja']=np.where(W.paso.notna(),W.paso<0,np.nan)
print('compras',len(W),'empresas',W.t.nunique(),'| puntaje de siempre y segunda opinión: correlación',round(W.pub.corr(W.seg,method='spearman'),2))
cien=lambda x,c:100*(1+x.dropna(subset=[c]).groupby('y')[c].mean().mean())
def linea(nom,x): return f"   {nom:46} {len(x):4} compras | 100 → {cien(x,'r1'):.0f} a 1 año, {cien(x,'r3'):.0f} a 3 años | al año siguiente ganó menos {100*x.baja.astype(float).mean():.0f} de cada 100"
for et,c1 in (('BARATA para el puntaje (58 o más)',W.pub>=58),('RAZONABLE (42 a 58)',(W.pub>=42)&(W.pub<58)),('CARA (menos de 42)',W.pub<42)):
    b=W[c1]; print(et); print(linea('todas',b))
    for l,m in (('la segunda dice barata',b.seg>=58),('la segunda dice razonable',(b.seg>=42)&(b.seg<58)),('la segunda dice cara',b.seg<42)): print(linea(l,b[m]))
rng=np.random.default_rng(7); T=W.t.unique()
def boot(cond_a,cond_b,f,n=3000):
    G={t:x for t,x in W.groupby('t')}; r=[]
    for _ in range(n):
        x=pd.concat([G[t] for t in rng.choice(T,len(T))]); r.append(f(x[cond_a(x)])-f(x[cond_b(x)]))
    r=np.array(r); return np.nanmean(r),np.nanpercentile(r,[2.5,97.5]),np.nanmean(r>0)
si=lambda x:(x.pub>=58)&(x.seg>=58); no=lambda x:(x.pub>=58)&(x.seg<58)
print('Barata y no coinciden, menos coinciden (sorteo de empresas, 1.000 vueltas):')
print('   ganó menos, en puntos:',boot(no,si,lambda x:100*x.baja.astype(float).mean(),1000)); print('   100 dólares a 3 años:',boot(no,si,lambda x:cien(x,'r3'),1000)); print('   a 1 año:',boot(no,si,lambda x:cien(x,'r1'),1000))
si=lambda x:(x.pub<42)&(x.seg<42); no=lambda x:(x.pub<42)&(x.seg>=42)
print('Cara y no coinciden, menos coinciden:'); print('   ganó menos, en puntos:',boot(no,si,lambda x:100*x.baja.astype(float).mean(),1000)); print('   100 dólares a 3 años:',boot(no,si,lambda x:cien(x,'r3'),1000)); print('   a 1 año:',boot(no,si,lambda x:cien(x,'r1'),1000))
def ter(X,c): X=X.assign(q=X.groupby('y')[c].transform(lambda v:pd.qcut(v.rank(method='first'),3,labels=False))); return [round(cien(X[X.q==k],r)) for r in ('r1','r3') for k in (2,1,0)]
print('Por tercios (más baratas, medio, más caras; 1 año y 3 años): puntaje',ter(W,'pub'),'segunda opinión',ter(W,'seg'),'promedio de las dos',ter(W.assign(m=(W.pub+W.seg)/2),'m'))

print('Con la regla de la app (10 puntos o más):')
for n,x in (('barata y la segunda no lo confirma',W[(W.pub>=58)&(W.seg<58)&(W.pub-W.seg>=10)]),('las demás baratas',W[(W.pub>=58)&~((W.seg<58)&(W.pub-W.seg>=10))]),
            ('cara y la segunda no',W[(W.pub<42)&(W.seg>=42)&(W.seg-W.pub>=10)]),('las demás caras',W[(W.pub<42)&~((W.seg>=42)&(W.seg-W.pub>=10))])): print(linea(n,x))
no,si=(lambda x:(x.pub>=58)&(x.seg<58)&(x.pub-x.seg>=10)),(lambda x:(x.pub>=58)&~((x.seg<58)&(x.pub-x.seg>=10)))
print('   baratas, no confirmadas menos las demás: ganó menos, en puntos',boot(no,si,lambda x:100*x.baja.astype(float).mean(),1000),'| 100 dólares a 1 año',boot(no,si,lambda x:cien(x,'r1'),1000))
