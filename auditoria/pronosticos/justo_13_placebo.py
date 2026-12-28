# Se corre desde la raíz: python auditoria/pronosticos/justo_13_placebo.py <carpeta de trabajo> (la misma de justo_10_medida.py)
"""Dos controles del aparato de medir (Guille, 27/12/2026: «¿cómo hacemos para que cosas tan groseras no vuelvan a pasar?»):
  placebo: se le da a cada empresa el pronóstico de OTRA, sorteado dentro del mismo año. Si la mejora es de verdad, tiene que desaparecer;
  respuesta conocida: en lugar de lo que esperaban, lo que en su cuenta ganaron de verdad. Tiene que acertar más que con el pronóstico."""
import sys,os; sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import justo_10_medida as M
from justo_10_medida import *
J.PESO.update({g:{k:w for k,w in v.items() if k!='peg'} for g,v in J.PESO.items()}); P=J.PESO
X=M.compras(); X=X[X.g1.notna()].reset_index(drop=True)
def corre(g):
    Z=np.array([J.nota(q,P[q.sec],fr=(1.0,)) for q in X.assign(esp=g).itertuples()]); return Z[:,0],Z[:,2],Z[:,3]      # app, toda, verdad
sh,t,v=corre(X.g1.values.astype(float)); v=L(v); base=100*(L(sh)==v).mean(); print('compras',len(X),'| app',round(base,1),'| con su pronóstico',round(100*(L(t)==v).mean(),1))
rng=np.random.default_rng(7); r=[]
for _ in range(200):
    g=X.g1.values.astype(float).copy()
    for y in X.y.unique():
        i=np.where(X.y.values==y)[0]; g[i]=g[rng.permutation(i)]
    r.append(100*(L(corre(g)[1])==v).mean())
print('placebo, 200 sorteos: media',round(np.mean(r),1),'entre',round(min(r),1),'y',round(max(r),1),'| sorteos que igualan al pronóstico verdadero',sum(x>=100*(L(t)==v).mean() for x in r))
s1=np.array([x if (x:=suma(q.t,q.fin+dt.timedelta(days=364))) is not None else np.nan for q in X.itertuples()]); real=s1/X.S0.values.astype(float)-1; m=np.isfinite(real)
g=np.where(m,real,X.g1.values.astype(float)); w=L(corre(g)[1]); print('respuesta conocida, en',int(m.sum()),': app',round(100*(L(sh)==v)[m].mean(),1),'| pronóstico',round(100*(L(t)==v)[m].mean(),1),'| lo que ganaron de verdad',round(100*(w==v)[m].mean(),1))
for a,b in (((2022,2023),'2022 y 2023'),((2024,2025),'2024 y 2025')):
    k=X.y.isin(a).values; print(b,int(k.sum()),'app',round(100*(L(sh)==v)[k].mean(),1),'suya',round(100*(L(t)==v)[k].mean(),1))
