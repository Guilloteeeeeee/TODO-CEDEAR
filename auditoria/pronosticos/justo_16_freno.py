"""28/12/2026. La propuesta de Guille con un freno: ninguna empresa pasa de cara a barata, ni al revés, solo por lo que esperan los analistas (queda en razonable). Uso: desde la raíz, python auditoria/pronosticos/justo_16_freno.py CARPETA_DE_DATOS"""
import sys,os; sys.dont_write_bytecode=True
sys.path[:0]=['auditoria/pronosticos','.']
import justo_10_medida as M
from justo_10_medida import *
J.PESO.update({g:{k:w for k,w in v.items() if k!='peg'} for g,v in J.PESO.items()}); P=J.PESO
X=M.compras(); X=X[X.g1.notna()].reset_index(drop=True)
def notas(X):
    return np.array([J.nota(q,P[q.sec],fr=(0,1.0)) for q in X.itertuples()])
Z=notas(X.assign(esp=X.g1)); D=X.copy(); D[['app','tal','baja','toda','v','va']]=Z
C=np.array([30,42,58,70]); c5=lambda s:np.searchsorted(C,np.asarray(s,float),side='right'); l3=lambda k:np.where(k<2,0,np.where(k==2,1,2))
A,T,V=c5(D.app),c5(D.toda),c5(D.v); v=l3(V)
assert (l3(A)==L(D.app)).all() and (l3(T)==L(D.toda)).all(), 'cortes'
def topes(A,T,g):
    uno=np.clip(T,A-1,A+1)                                   # como mucho una categoría
    nosalta=np.where((l3(A)==0)&(l3(T)==2),2,np.where((l3(A)==2)&(l3(T)==0),2,T))   # nunca de cara a barata ni al revés: queda en razonable
    return {'app':A,'toda':T,'una categoría':uno,'sin saltos':nosalta,'solo la baja':c5(D.baja)}
O=topes(A,T,D.g1.values)
def mide(k,m=None):
    m=np.ones(len(D),bool) if m is None else m
    ok=(l3(k)==v)*1.; d=ok-(l3(A)==v)*1.; a=[100*d[m&(D.y==y).values].mean() for y in (2022,2023,2024,2025)]
    return dict(acierta=round(100*ok[m].mean(),1),exacta5=round(100*(k==V)[m].mean(),1),alreves=round(100*(abs(l3(k)-v)==2)[m].mean(),1),error5=round(abs(k-V)[m].mean(),2),anios=[round(x,1) for x in a],media=round(np.mean(a),1),mas_menos=round(np.std(a,ddof=1)/2*3.18,1),cambia=int((k!=A)[m].sum()))
print('n',len(D),'empresas',D.t.nunique())
for n,k in O.items(): print(f'{n:15}',mide(k))
g=D.g1.values; big=g>=.40
print('--- solo donde esperan +40 % o más, n',big.sum())
for n,k in O.items(): print(f'{n:15}',{a:b for a,b in mide(k,big).items() if a in('acierta','alreves','error5')})
s=(l3(A)==0)&(l3(T)==2); print('saltos cara→barata',s.sum(),'verdad (barata, razonable, cara)',[int((v[s]==j).sum()) for j in(2,1,0)])
s=(l3(A)==2)&(l3(T)==0); print('saltos barata→cara',s.sum(),'verdad',[int((v[s]==j).sum()) for j in(2,1,0)])
# placebo: pronóstico sorteado dentro del año, misma cuenta
rng=np.random.default_rng(1); R={n:[] for n in O}
import collections
for i in range(60):
    e=X.g1.values.copy()
    for y in X.y.unique():
        w=np.where((X.y==y).values)[0]; e[w]=e[rng.permutation(w)]
    z=notas(X.assign(esp=e)); TT=c5(z[:,3])
    for n,k in topes(A,TT,e).items():
        if n!='solo la baja': R[n].append(100*(l3(k)==v).mean())
print('placebo',{n:(round(np.mean(r),1),round(min(r),1),round(max(r),1)) for n,r in R.items() if len(r)})
# sorteando empresas y años a la vez no: bootstrap por empresa, diferencia con la app
t=D.t.values; u=np.unique(t); ix={q:np.where(t==q)[0] for q in u}
for n in ('toda','sin saltos','una categoría'):
    d=(l3(O[n])==v)*1.-(l3(A)==v)*1.; b=[]
    for _ in range(3000): w=np.concatenate([ix[q] for q in rng.choice(u,len(u))]); b.append(100*d[w].mean())
    print(n,'− app',round(100*d.mean(),1),'por empresa',[round(x,1) for x in np.percentile(b,[2.5,97.5])])
print('=== respuesta conocida')
s1=np.array([x if (x:=suma(q.t,q.fin+dt.timedelta(days=364))) is not None else np.nan for q in X.itertuples()]); real=s1/X.S0.values.astype(float)-1; m=np.isfinite(real)
z=notas(X.assign(esp=np.where(m,real,X.g1.values.astype(float)))); K=topes(A,c5(z[:,3]),real)
print(int(m.sum()),{n:round(100*(l3(O[n])==v)[m].mean(),1) for n in O},'| con la verdad',{n:round(100*(l3(K[n])==v)[m].mean(),1) for n in ('toda','sin saltos')})
