"""28/12/2026. ¿Qué etiqueta acierta más sin analistas? Misma cuenta que la app (P/E, P/flujo libre y EV/EBITDA contra la mediana propia de 5 ejercicios, pesos de cada sector); solo cambia qué ganancia va abajo.
La verdad: la misma cuenta con lo que ganó de verdad en los 12 meses siguientes (v1) y con el promedio de los 3 años siguientes (v3).  Uso: python auditoria/prueba_historica/panel_3.py CARPETA_CICLO"""
import sys,os; sys.dont_write_bytecode=True
sys.path[:0]=['auditoria/pronosticos','.']; C=os.path.abspath(sys.argv[1]); sys.argv=['x','/home/claude/datos_pruebas/trabajo']
import numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore')
from justo_9_revisor import PESO
sig=lambda r:100/(1+np.exp(-4*(r-1))); L=lambda s:np.where(np.asarray(s,float)>=58,2,np.where(np.asarray(s,float)>=42,1,0)); BASE=('ni','fcf','eb'); PK=dict(ni='pe',fcf='pf',eb='ev')
X=pd.read_pickle(C+'/pron.pkl'); X=X[X.y>=2013].reset_index(drop=True); MAN=['app','vuelta','precio','lineal','arboles']
def med(H,k):
    ev=k=='eb'; h=[(z['cap']+(z['nd'] if ev else 0))/z[k] for z in H if z.get(k) and z[k]>0 and 0<(z['cap']+(z['nd'] if ev else 0))/z[k]<(100 if ev else 500)]; return np.median(h) if len(h)>=3 else np.nan
for k in BASE: X['med_'+k]=[med(H,k) for H in X.H]
W=np.array([[ (PESO.get(g) or {'pe':.45,'pf':.25,'ev':.3}).get(PK[k],0) for k in BASE] for g in X.g]); z0=W.sum(1)==0; W[z0]=[.45,.25,.3]
num={k:X.cap+(X.nd if k=='eb' else 0) for k in BASE}; U=np.column_stack([X['med_'+k].notna()&(X[k]>0)&(num[k]>0)&(X['med_'+k]/(num[k]/X[k])).between(.1,10) for k in BASE])   # los múltiplos que la app puede usar hoy
def nota(D): # D: k -> serie con la ganancia/flujo/EBITDA que va abajo
    s=0.; w=0.; falta=np.zeros(len(X),bool)
    for i,k in enumerate(BASE):
        r=(X['med_'+k]*D[k]/num[k]).clip(.05,10); u=U[:,i]; falta|=u&r.isna().values; s=s+np.where(u,W[:,i]*sig(r.fillna(1)),0); w=w+np.where(u,W[:,i],0)
    o=s/np.where(w>0,w,np.nan); o[falta]=np.nan; return o
X['s_app']=nota({k:X[k] for k in BASE})
for m in MAN[1:]: X['s_'+m]=nota({k:X[f'p_{m}_{k}'] for k in BASE})
X['v1']=nota({k:X[k+'1'] for k in BASE}); X['v3']=nota({k:(X[k+'1']+X[k+'2']+X[k+'3'])/3 for k in BASE})
X=X[(U.sum(1)>=2)].reset_index(drop=True); X.to_pickle(C+'/notas.pkl')
def err(t): return t
def tab(d,n,v='v1',maneras=MAN):
    d=d[d[v].notna()&d[['s_'+m for m in maneras]].notna().all(axis=1)]; t=L(d[v]); a=(L(d.s_app)==t)*1.; ys=sorted(d.y.unique()); o=[]
    for m in maneras:
        l=L(d['s_'+m]); x=(l==t)*1.; dif=[100*(x-a)[(d.y==y).values].mean() for y in ys if (d.y==y).sum()>=30]; h=2.2*np.std(dif,ddof=1)/len(dif)**.5 if len(dif)>2 else np.nan
        rng=np.random.default_rng(3); pl=np.mean([ (d.assign(l=l).groupby(['y','g']).l.transform(lambda s:rng.permutation(s.values)).values==t).mean() for _ in range(20)])
        o.append(f"{m} {100*x.mean():.1f} (azar {100*pl:.1f}; al revés {100*(abs(l-t)==2).mean():.1f}"+('' if m=='app' else f"; contra app por año {np.mean(dif):+.1f} ± {h:.1f}, gana {sum(q>0 for q in dif)}/{len(dif)}")+')')
    print(f'{n} · {v} · n {len(d)}, {d.t.nunique()} empresas\n   '+'\n   '.join(o))
if __name__=='__main__':
    for v in('v1','v3'):
        tab(X,'TODAS',v); tab(X[X.cic],'CÍCLICAS',v); tab(X[~X.cic],'RESTO',v)
    print('\nlos dos golpes, por separado (v1)'); tab(X[X.cic&X['T'].between('2014-06-01','2015-12-31')],'cíclicas, caída del petróleo'); tab(X[X['T'].between('2019-03-01','2020-01-01')],'todas, antes de la pandemia'); tab(X[X.cic&X['T'].between('2019-03-01','2020-01-01')],'cíclicas, antes de la pandemia')
    # rendimiento contra la compra típica del mismo grupo y fecha
    for n,s in (('TODAS',X),('CÍCLICAS',X[X.cic]),('RESTO',X[~X.cic])):
        for h,a in (('r1',1),('r3',3)):
            d=s[s[h].notna()&s[['s_'+m for m in MAN]].notna().all(axis=1)].copy(); d['x']=((1+d[h])**(1/a)-1)*100; d['x']-=d.groupby('f').x.transform('median'); o=[]
            for m in MAN+['v1']:
                e=d[d['s_'+m if m!='v1' else m].notna()]; l=L(e['s_'+m if m!='v1' else m]); z=[e.x[(l==2)&(e.y==y).values].mean()-e.x[(l==0)&(e.y==y).values].mean() for y in sorted(e.y.unique()) if ((l==2)&(e.y==y).values).sum()>=8 and ((l==0)&(e.y==y).values).sum()>=8]
                o.append(f"{'sabiendo la ganancia' if m=='v1' else m} {np.mean(z):+.1f} ± {2.2*np.std(z,ddof=1)/len(z)**.5:.1f} ({sum(q>0 for q in z)}/{len(z)})")
            print(f'baratas − caras, puntos por año a {a} año(s) · {n}: '+' · '.join(o))
