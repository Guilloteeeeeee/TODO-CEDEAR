"""28/12/2026. Analistas, modelo propio (sin analistas) y los dos juntos, cada fin de trimestre, con la misma vara: los 12 meses que siguen al último trimestre publicado.
Uso: python auditoria/prueba_historica/panel_4.py CARPETA_CICLO   (después de panel_3.py)
  analistas = su cambio esperado, medido en su cuenta, aplicado a la nuestra (la propuesta de Guille) · juntos = promedio de los dos pronósticos (Azevedo y otros 2020; Clemen 1989: promediar pronósticos)"""
import sys,os; sys.dont_write_bytecode=True
sys.path[:0]=['auditoria/pronosticos','auditoria/prueba_historica','.']; C=os.path.abspath(sys.argv[1]); sys.argv=['x','/home/claude/datos_pruebas/trabajo']
import justo_10_medida as M
sys.argv=['x',C]
import numpy as np,pandas as pd,datetime as dt
import panel_3 as P3
from panel_3 import L,sig,BASE
X=P3.X.rename(columns={'g':'sector'}).copy(); g=[]
for t,f,e in zip(X.t,X.f,X.e):
    if t not in M.SA or t not in M.YH: g.append(np.nan); continue
    s=M.suma(t,e); f1,p1=M.en(t,f,10); g.append(p1/s-1 if s and s>0 and p1 else np.nan)
X['g']=g; X['g']=X.g.clip(-.95,2.); print('con analistas',X.g.notna().sum(),X[X.g.notna()].t.nunique(),X[X.g.notna()].groupby('y').size().to_dict(),'mediana de lo esperado',round(X.g.median(),3)); X=X[X.g.notna()&(X.ni>0)].reset_index(drop=True)
def nota(X,D):
    """la cuenta de panel_3 para cualquier recorte: D = {renglón: lo que va abajo}"""
    s=np.zeros(len(X)); w=np.zeros(len(X)); falta=np.zeros(len(X),bool)
    for k in BASE:
        n=X.cap+(X.nd if k=='eb' else 0); md=X['med_'+k]; u=(md.notna()&(X[k]>0)&(n>0)&(md/(n/X[k])).between(.1,10)).values; pk=P3.PK[k]
        p=np.array([(P3.PESO.get(a) if sum((P3.PESO.get(a) or {}).get(q,0) for q in('pe','pf','ev')) else {'pe':.45,'pf':.25,'ev':.3}).get(pk,0) for a in X.sector]); r=(md*D[k]/n).clip(.05,10); falta|=u&r.isna().values; s+=np.where(u,p*sig(r.fillna(1)),0); w+=np.where(u,p,0)
    o=s/np.where(w>0,w,np.nan); o[falta]=np.nan; return o
def cambio(X,g,t=.21):
    """la ganancia cambia g; el flujo y el EBITDA, en la misma plata (el EBITDA, antes de impuestos)"""
    dn=X.ni*g; return dict(ni=X.ni+dn,fcf=X.fcf+dn,eb=X.eb+dn/(1-t))
gm=(X.p_arboles_ni/X.ni-1).clip(-.95,2); gl=(X.p_lineal_ni/X.ni-1).clip(-.95,2)
X['s_analistas']=nota(X,cambio(X,X.g)); X['s_modelo']=X.s_arboles; X['s_mod_g']=nota(X,cambio(X,gm)); X['s_juntos']=nota(X,cambio(X,(X.g+gm)/2)); X['s_an23']=nota(X,cambio(X,(2*X.g+gm)/3)); X['s_mitad']=nota(X,cambio(X,X.g/2))
MN=['app','analistas','mitad','modelo','mod_g','juntos','an23']
from sklearn.utils import check_random_state
def tab(d,n,v='v1'):
    d=d[d[v].notna()&d[['s_'+m for m in MN]].notna().all(axis=1)].copy(); t=L(d[v]); a=(L(d.s_app)==t)*1.; ys=[y for y in sorted(d.y.unique()) if (d.y==y).sum()>=30]; u=d.t.unique(); ix=[np.where(d.t.values==q)[0] for q in u]; rng=np.random.default_rng(5); print(f'{n} · {v} · n {len(d)}, {len(u)} empresas · años {ys}')
    B=[np.concatenate([ix[i] for i in rng.integers(0,len(u),len(u))]) for _ in range(1000)]
    for m in MN:
        l=L(d['s_'+m]); x=(l==t)*1.; b=np.percentile([100*(x-a)[w].mean() for w in B],[2.5,97.5]); dif=[100*(x-a)[(d.y==y).values].mean() for y in ys]; pl=np.mean([(d.assign(l=l).groupby(['f','sector']).l.transform(lambda s:rng.permutation(s.values)).values==t).mean() for _ in range(15)])
        print(f"   {m:10} {100*x.mean():.1f} (azar {100*pl:.1f}; al revés {100*(abs(l-t)==2).mean():.1f}; baratas que eran baratas {100*(t[l==2]==2).mean():.0f} de 100, eran caras {100*(t[l==2]==0).mean():.0f})"+('' if m=='app' else f" contra app {100*(x-a).mean():+.1f} [{b[0]:+.1f}; {b[1]:+.1f}] por año {[round(q,1) for q in dif]}"))
if __name__=='__main__':
    e=lambda p:100*(abs(p-X.ni1)/X.cap)
    for n,q in(('todas',X.ni1.notna()),('cíclicas',X.cic&X.ni1.notna()),('resto',~X.cic&X.ni1.notna())): print('error a 12 meses, % del valor en bolsa ·',n,int(q.sum()),{k:round(float(e(v)[q].median()),2) for k,v in dict(app=X.ni,analistas=X.ni*(1+X.g),modelo=X.p_arboles_ni,juntos=X.ni*(1+(X.g+gm)/2)).items()})
    tab(X,'TODAS'); tab(X[X.cic],'CÍCLICAS'); tab(X[~X.cic],'RESTO'); tab(X[X['T'].dt.month==6],'SOLO 30 DE JUNIO'); tab(X,'TODAS','v3')
    c=X.ni1/X.ni-1; tab(X[c<-.1],'la ganancia CAYÓ más de 10 %'); tab(X[(c<-.1)&(X.g>=-.05)],'cayó y los analistas NO la esperaban')
    print('\nrespuesta conocida (la ganancia que de verdad vino, con la cuenta de «cambio»):'); q=X[X.v1.notna()&X.ni1.notna()].copy(); s=nota(q,cambio(q,(q.ni1/q.ni-1).clip(-.95,2))); ok=~np.isnan(s); print('  acierta',round(100*(L(s[ok])==L(q.v1[ok])).mean(),1))
    for h,a in (('r1',1),('r3',3)):
        d=X[X[h].notna()&X[['s_'+m for m in MN]].notna().all(axis=1)].copy(); d['x']=((1+d[h])**(1/a)-1)*100; d['x']-=d.groupby('f').x.transform('median'); o=[]
        for m in MN: l=L(d['s_'+m]); z=[d.x[(l==2)&(d.y==y).values].mean()-d.x[(l==0)&(d.y==y).values].mean() for y in sorted(d.y.unique()) if ((l==2)&(d.y==y).values).sum()>8 and ((l==0)&(d.y==y).values).sum()>8]; o.append(f'{m} {np.mean(z):+.1f} {[round(w,1) for w in z]}')
        print(f'baratas − caras a {a} año(s), por año: '+' · '.join(o))
    X.to_pickle(C+'/con_analistas.pkl')
