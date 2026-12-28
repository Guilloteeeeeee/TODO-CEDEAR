import sys,os; sys.argv=['x','/home/claude/datos_pruebas/trabajo']; os.chdir('/home/claude/screener-cedear'); sys.path[:0]=['auditoria/pronosticos','.']
import justo_10_medida as M
from justo_10_medida import *
J.PESO.update({g:{k:w for k,w in v.items() if k!='peg'} for g,v in J.PESO.items()}); P=J.PESO
X=M.compras(); X=X[X.g1.notna()].reset_index(drop=True); FR=(0,.25,.5,.75,1.0)
Z=np.array([J.nota(q,P[q.sec],fr=FR) for q in X.assign(esp=X.g1).itertuples()]); D=X.copy(); NC=['app','tal','m0','m25','m50','m75','m100','v','va']; D[['c_'+c for c in NC]]=Z
v=L(D.c_v); ok={c:(L(D['c_'+c])==v)*1. for c in ('app','m0','m25','m50','m75','m100')}
viejo=np.array([(dt.date(int(y),6,30)-f).days>200 for y,f in zip(D.y,D.fin)]); malas=D.t.isin(['BTU','LIN','ATI']).values|((D.t.isin(['T','SPGI','AMD']))&(D.y==2022)).values
lim=np.array([abs(p)>3 for p in D.paso]); T=np.ones(len(D),bool)
for n,m in (('todas',T),('sin las de datos malos',~malas),('sin ejercicios viejos (>200 días)',~viejo),('sin datos malos, ni viejos, ni cuenta limpia rara',~malas&~viejo&~lim)):
    d=ok['m100']-ok['app']; a=[100*d[m&(D.y==y).values].mean() for y in (2022,2023,2024,2025)]; t=np.std(a,ddof=1)/2*3.18
    print(f"{n:52} n {m.sum():4}",{c:round(100*ok[c][m].mean(),1) for c in ok},'| toda − app por año',[round(x,1) for x in a],f'media {np.mean(a):.1f} ± {t:.1f}')
g=lambda c:100*((np.abs(L(D['c_'+c])-v)==2)).mean(); print('dice barata y era cara, o al revés: app',round(g('app'),1),'toda',round(g('m100'),1))
