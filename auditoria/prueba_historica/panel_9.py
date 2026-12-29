"""28/12/2026 (Guille: «hacelo y pasame»). El aviso de ganancia poco previsible: con qué medida conviene darlo y desde qué número.
Dichev y Tang 2009 (doi 10.1016/j.jacceco.2008.09.005): cuanto más se movió la ganancia en 5 años, menos se puede anticipar la que viene, y los analistas no lo tienen del todo en cuenta. Frankel y Litov 2009 lo confirman
(doi 10.1016/j.jacceco.2008.11.008) y agregan que no anticipa el rendimiento de la acción.
Se elige con 2013-2020 y se controla con 2021-2025, que no participó de la elección. Uso: python auditoria/prueba_historica/panel_9.py CARPETA_CICLO  (después de panel_4.py)"""
import sys,os; sys.dont_write_bytecode=True
C=os.path.abspath(sys.argv[1]); import numpy as np,pandas as pd
A=pd.read_pickle(C+'/con_analistas.pkl'); N=pd.read_pickle(C+'/notas.pkl').rename(columns={'g':'sector'}); L=lambda s:np.where(np.asarray(s,float)>=58,2,np.where(np.asarray(s,float)>=42,1,0))
def med(r):
    H=r.H; z=np.array([h['ni'] for h in H if h.get('ni') is not None],float); o=np.array([h['op'] for h in H if h.get('op') is not None],float); act=r.act or np.nan
    if len(z)<4: return [np.nan]*6
    d=np.abs(np.diff(z)); m=np.mean(np.abs(z)); return [d.mean()/r.cap,z.std(ddof=1)/act,z.std(ddof=1)/m,d.mean()/m,(np.abs(np.diff(o)).mean()/r.cap if len(o)>=4 else np.nan),(np.abs(np.diff(o)).mean()/np.mean(np.abs(o)) if len(o)>=4 and np.mean(np.abs(o))>0 else np.nan)]
NOM=['cambio/bolsa','Dichev-Tang: desvío/activos','desvío/ganancia media','cambio/ganancia media','operativo: cambio/bolsa','operativo: cambio/media']
for D in(A,N): D[NOM]=np.array([med(r) for r in D.itertuples()])
def auc(x,y):
    r=pd.Series(x).rank().values; n1=y.sum(); n0=len(y)-n1; return (r[y].sum()-n1*(n1+1)/2)/(n1*n0)
def tabla(n,d,col):
    d=d[d.v1.notna()&d[col].notna()]; e=np.abs(L(d[col])-L(d.v1))==2; print(f'\n{n}: {len(d)} casos, al revés {100*e.mean():.1f} %')
    for m in NOM:
        q=d[m].notna().values; x=d[m].values[q]; y=e[q]; c=np.quantile(x,[.2,.8]); lo,hi=x<=c[0],x>=c[1]; b=L(d[col])[q]==2; v=L(d.v1)[q]
        print(f'   {m:30} separa {auc(x,y):.3f} | al revés: quinto más estable {100*y[lo].mean():.0f}, menos estable {100*y[hi].mean():.0f} | baratas que lo eran {100*(v[lo&b]==2).mean():.0f} y {100*(v[hi&b]==2).mean():.0f}')
v=N[N.y<=2020]; tabla('ELEGIR 2013-2020, app de hoy',v,'s_app'); tabla('ELEGIR 2013-2020, modelo propio',v,'s_arboles'); tabla('CONTROL 2021-2025, app de hoy',A,'s_app'); tabla('CONTROL 2021-2025, analistas',A,'s_analistas'); 
def corte(n,d,col,m,cs):
    d=d[d.v1.notna()&d[col].notna()&d[m].notna()]; l,t=L(d[col]),L(d.v1); x=d[m].values; print(f'\n{n} · {m}')
    for c in cs:
        a=x>=c; f=lambda s:(100*s.mean(),100*(l==t)[s].mean(),100*(np.abs(l-t)==2)[s].mean(),100*(t[s&(l==2)]==2).mean(),100*(t[s&(l==2)]==0).mean()); p,q=f(a),f(~a); print(f'   desde {c:>5}: con aviso {p[0]:4.0f} % de los casos: acierta {p[1]:.0f}, al revés {p[2]:.0f}, barata y lo era {p[3]:.0f} (cara {p[4]:.0f}) | sin aviso: {q[1]:.0f}, {q[2]:.0f}, {q[3]:.0f} (cara {q[4]:.0f})')
for m,cs in(('cambio/ganancia media',(.2,.3,.4,.5,.6,.75,1.)),('cambio/bolsa',(.01,.015,.02,.025,.03,.04,.06))):
    corte('ELEGIR 2013-2020, app de hoy',v,'s_app',m,cs); corte('CONTROL 2021-2025, analistas',A,'s_analistas',m,cs)
# ---- lo que encontró el revisor (28/12/2026): por etiqueta. Con los analistas, en las «caras» el aviso no agrega nada; el aviso va solo en las demás
print('\nPOR ETIQUETA, con aviso (3 % o más) contra el resto, intervalo por empresa')
def por_etiqueta(n,d,col):
    d=d[d.v1.notna()&d[col].notna()&d['cambio/bolsa'].notna()]; l,t=L(d[col]),L(d.v1); m=d['cambio/bolsa'].values>=.03; u=d.t.unique(); ix=[np.where(d.t.values==k)[0] for k in u]; rng=np.random.default_rng(3); W=[np.concatenate([ix[i] for i in rng.integers(0,len(u),len(u))]) for _ in range(800)]
    print(n)
    for e,nom,f,que in((2,'barata',lambda x:t[x]==0,'era cara'),(2,'barata',lambda x:t[x]==2,'lo era'),(1,'razonable',lambda x:t[x]==1,'lo era'),(0,'cara',lambda x:t[x]==2,'era barata'),(0,'cara',lambda x:t[x]==0,'lo era')):
        g=lambda w:100*(np.mean(f(w[(l[w]==e)&m[w]]))-np.mean(f(w[(l[w]==e)&~m[w]]))); w0=np.arange(len(l)); b=[g(w) for w in W]; a,c=(l==e)&m,(l==e)&~m
        print(f'   dice {nom:9} y {que:10}: {100*f(np.where(a)[0]).mean():3.0f} contra {100*f(np.where(c)[0]).mean():3.0f} de cada 100 | diferencia {g(w0):+.1f} ({np.percentile(b,2.5):+.1f} a {np.percentile(b,97.5):+.1f}) | {a.sum()} casos, {len(set(d.t.values[a]))} empresas')
por_etiqueta('2021-2025, analistas',A,'s_analistas'); por_etiqueta('2013-2025, app de hoy',N,'s_app')
