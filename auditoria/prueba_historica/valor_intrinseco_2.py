import pandas as pd,numpy as np,sys
X=pd.read_pickle(sys.argv[1]+'/bt/x2.pkl')
for n in(1,3,5): X[f'd{n}']=X[f'r{n}']-X.groupby('y')[f'r{n}'].transform('median')
def ic(X,c,n):
    v=[g[c].corr(g[f'r{n}'],method='spearman') for y,g in X.dropna(subset=[c,f'r{n}']).groupby('y') if len(g)>30]
    return round(np.mean(v),3),f'{np.mean(np.array(v)>0)*100:.0f}% de {len(v)} años'
def terc(X,c,n,nom):
    W=X.dropna(subset=[c,f'd{n}']).copy(); W['q']=W.groupby('y')[c].transform(lambda v:pd.qcut(v.rank(method='first'),3,labels=False))
    m=W.groupby(['y','q'])[f'd{n}'].median().unstack(); an=(1+W[f'r{n}'])**(1/n)-1
    print(f'  {nom} a {n} años: tercio de arriba {W[W.q==2][f"d{n}"].median()*100:+.0f} pts, medio {W[W.q==1][f"d{n}"].median()*100:+.0f}, abajo {W[W.q==0][f"d{n}"].median()*100:+.0f} | anual mediano arriba {an[W.q==2].median()*100:.1f}% abajo {an[W.q==0].median()*100:.1f}% | gana el de arriba en {int((m[2]>m[0]).sum())} de {len(m)} años | casos {len(W)}')
print('1) CON EL DIARIO DEL LUNES: ganancia futura ÷ precio pagado')
for n in(3,5):
    X[f'v{n}']=X[f'ni{n}']/X.cap; print('  correlación',n,'años',ic(X,f'v{n}',n)); terc(X,f'v{n}',n,'ganancia futura/precio')
print('2) la señal de hoy de la app (múltiplo contra su historia)')
for n in(1,3,5): print('  ',n,ic(X,'score',n)); terc(X,'score',n,'barata contra su historia')
