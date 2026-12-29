"""28/12/2026. ¿Conviene pedir más margen solo a las empresas menos previsibles (como Morningstar) o el mismo a todas? A igual cantidad de baratas. Uso: python auditoria/prueba_historica/panel_8.py CARPETA_CICLO
Previsible = cuánto se movió su ganancia de un ejercicio a otro en los últimos 5, contra su valor en bolsa. Se sabe ese día. Terciles de cada fecha."""
import sys,os; sys.dont_write_bytecode=True
C=os.path.abspath(sys.argv[1]); import numpy as np,pandas as pd
sig=lambda r:100/(1+np.exp(-4*(r-1))); A=pd.read_pickle(C+'/con_analistas.pkl'); N=pd.read_pickle(C+'/notas.pkl')
def mov(H,cap): z=[h['ni'] for h in H if h.get('ni') is not None]; return np.mean(np.abs(np.diff(z)))/cap if len(z)>=3 else np.nan
lab=lambda s,m:np.where(s>=sig(1/(1-m)),2,np.where(s<sig(1/(1+m)),0,1)); t0=lambda s:np.where(s>=58,2,np.where(s>=42,1,0))
def bloque(n,d,col):
    d=d[d.v1.notna()&d[col].notna()].copy(); d['mov']=[mov(H,c) for H,c in zip(d.H,d.cap)]; d=d[d.mov.notna()].reset_index(drop=True); d['q']=d.groupby('f').mov.transform(lambda s:pd.qcut(s.rank(method='first'),3,labels=False)); t=t0(d.v1); s=d[col].values; q=d.q.values; print(f'{n}: {len(d)} casos')
    def ver(k,l,m=None):
        m=np.ones(len(d),bool) if m is None else m; b=m&(l==2); c=m&(l==0); print(f'   {k:58} acierta {100*(l==t)[m].mean():.0f} | al revés {100*(abs(l-t)==2)[m].mean():.1f} | barata {100*b.sum()/m.sum():.0f} %: lo era {100*(t[b]==2).mean():.0f}, era cara {100*(t[b]==0).mean():.0f} | cara {100*c.sum()/m.sum():.0f} %: lo era {100*(t[c]==0).mean():.0f}')
    for j,x in enumerate(('más previsibles','del medio','menos previsibles')): ver('con los cortes de hoy · '+x,t0(s),q==j)
    M=np.array([.07,.12,.20])[q]; g=lab(s,M); ver('margen según lo previsible: 7, 12 y 20 %',g); nb=(g==2).sum()
    m=min(np.arange(.05,.30,.0025),key=lambda z:abs((lab(s,z)==2).sum()-nb)); ver(f'el mismo margen a todas, igual cantidad de baratas: {100*m:.1f} %',lab(s,m))
    I=np.array([.20,.12,.07])[q]; ver('al revés (control): más margen a las previsibles',lab(s,I))
bloque('2021-2025, analistas + modelo',A,'s_juntos'); bloque('2021-2025, app de hoy',A,'s_app'); bloque('2013-2025, app de hoy',N,'s_app'); bloque('2013-2025, modelo propio',N,'s_arboles')
