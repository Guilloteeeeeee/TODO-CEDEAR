# Se corre desde la raíz: python auditoria/pronosticos/justo_11_recortes.py <carpeta de trabajo, la misma de justo_10_medida.py>
"""¿Se cumple lo que esperan los analistas? ¿Y si en 90 días lo bajaron más de 10 %? Con todos los trimestres (unos 3.000 pronósticos de 319 empresas, 2022 a agosto de 2024): lo que esperaban para los 12 meses que siguen
al último trimestre informado contra lo que pasó, las dos cosas en la cuenta de ellos."""
import sys,os; sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1,os.getcwd())
import justo_10_medida as V
import numpy as np,pandas as pd,datetime as dt
F=[]
for t in sorted(V.SA):
    q=V.trimestres(t)
    for i in range(1,len(q)):
        f,e=q[i]; a=q[i-1]
        if not 70<(f-a[0]).days<120: continue
        s0=V.suma(t,f-dt.timedelta(days=91)); s1=V.suma(t,f+dt.timedelta(days=274))      # informados ese día: hasta el trimestre anterior; los 12 meses que siguen: del que cierra ese día al tercero siguiente
        F.append((t,f,e/a[1]-1,e/s0-1 if s0 and s0>0 else np.nan,s1/s0-1 if s0 and s0>0 and s1 is not None else np.nan,s1/e-1 if s1 is not None and e>0 else np.nan))
Z=pd.DataFrame(F,columns=['t','f','c','g','real','err'])
def ic(d,q,n=1500,seed=4):
    rng=np.random.default_rng(seed); G=[x.dropna().values for _,x in d.groupby('t')[q]]; o=[np.median(np.concatenate([G[i] for i in rng.integers(0,len(G),len(G))])) for _ in range(n)]; return np.percentile(o,[2.5,97.5])
z=Z[Z.g.notna()&Z.real.notna()]; print(len(z),'pronósticos',z.t.nunique(),'empresas',z.f.min(),z.f.max(),'error típico',round(100*z.err.abs().median(),1),'sesgo',round(100*z.err.median(),1))
for a,b,n in ((-9,-.15,'menos de −15'),(-.15,-.05,'−15 a −5'),(-.05,.05,'−5 a +5'),(.05,.15,'+5 a +15'),(.15,.40,'+15 a +40'),(.40,99,'más de +40')):
    q=z[(z.g>a)&(z.g<=b)]; r=ic(q,'real'); print(f'  {n:14} n {len(q):4} ({q.t.nunique()} emp.) esperaban {100*q.g.median():+.0f} pasó {100*q.real.median():+.0f} ({100*r[0]:+.0f} a {100*r[1]:+.0f}); se cumplió la mitad o más en {100*((q.real/q.g)>=.5).mean():.0f}; terminó ganando menos {100*(q.real<0).mean():.0f}')
print('recortes'); w=Z[Z.c.notna()&Z.err.notna()]
for a,b,n in ((-9,-.10,'lo bajaron más de 10 %'),(-.10,-.02,'de 2 a 10 %'),(-.02,.02,'igual'),(.02,.10,'lo subieron 2 a 10 %'),(.10,9,'lo subieron más de 10 %')):
    q=w[(w.c>a)&(w.c<=b)]; r=ic(q,'err'); u=q[q.g>.09]; print(f'  {n:24} n {len(q):4} real contra lo esperado {100*q.err.median():+.0f} % ({100*r[0]:+.0f} a {100*r[1]:+.0f}); más de 10 % abajo en {100*(q.err<-.10).mean():.0f} de 100 | con suba esperada >9 %: n {len(u)} esperaban {100*u.g.median():+.0f} pasó {100*u.real.median():+.0f}')
