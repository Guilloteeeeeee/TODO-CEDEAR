import pandas as pd,numpy as np,sys,warnings; warnings.filterwarnings('ignore')
X=pd.read_pickle(sys.argv[1]+'/bt/x3.pkl')
TEC={'Software maduro','Software de alto crecimiento','Semiconductores','Hardware y servicios TI','Comunicación'}
def res(W,c,n,nom):
    W=W.dropna(subset=[c,f'r{n}']).copy(); W['d']=W[f'r{n}']-W.groupby('y')[f'r{n}'].transform('median'); W=W[W.groupby('y')[c].transform('size')>=15]
    W['q']=W.groupby('y')[c].transform(lambda v:pd.qcut(v.rank(method='first'),3,labels=False)); m=W.groupby(['y','q']).d.median().unstack(); an=(1+W[f'r{n}'])**(1/n)-1
    print(f'{nom:52} {n} años: buena {an[W.q==2].median()*100:.1f}% floja {an[W.q==0].median()*100:.1f}% por año | gana la buena en {int((m[2]>m[0]).sum())} de {len(m)} años | {len(W)} casos')
# calidad medida dentro de su propio sector (para que no sea solo «ganó la tecnología»)
g=X.dropna(subset=['cal']); X['cal_s']=g['cal']-g.groupby('sec')['cal'].transform('median')
for n in(3,5):
    res(X,'cal',n,'calidad, todas'); res(X,'cal_s',n,'calidad contra la mediana de su sector'); res(X[~X.sec.isin(TEC)],'cal',n,'sin tecnología ni comunicación')
    res(X[X.y<=2016],'cal',n,'compras 2012-2016'); res(X[X.y>=2017],'cal',n,'compras 2017 en adelante')
# ¿buena y cara contra su historia vs buena y barata? y la trampa: barata que además es floja
for n in(3,5):
    W=X.dropna(subset=['score','cal',f'r{n}']).copy(); W['b']=W.groupby('y')['score'].rank(pct=True); W['c']=W.groupby('y')['cal'].rank(pct=True); an=(1+W[f'r{n}'])**(1/n)-1
    for nom,m in(('muy buena y barata',(W.c>.67)&(W.b>.67)),('muy buena y cara',(W.c>.67)&(W.b<.33)),('floja y barata',(W.c<.33)&(W.b>.67)),('floja y cara',(W.c<.33)&(W.b<.33))):
        print(n,nom,int(m.sum()),'casos, anual mediano',round(an[m].median()*100,1),'% pierde plata',round((W[m][f'r{n}']<0).mean()*100),'%, le gana al SPY',round((W[m][f'x{n}']>0).mean()*100),'%')
# lo que pasó con la ganancia de las baratas según la calidad
for n in(3,5):
    W=X.dropna(subset=['score','cal',f'ni{n}']).copy(); W=W[W.ni>0]; W['cg']=W[f'ni{n}']/W.ni-1; W['b']=W.groupby('y')['score'].rank(pct=True)>.67; W['c']=W.groupby('y')['cal'].rank(pct=True)
    print(n,'años después, ganancia de las baratas: buenas',round(W[W.b&(W.c>.5)].cg.median()*100),'% flojas',round(W[W.b&(W.c<=.5)].cg.median()*100),'%; bajó la ganancia en',round((W[W.b&(W.c>.5)].cg<0).mean()*100),'% y',round((W[W.b&(W.c<=.5)].cg<0).mean()*100),'%')
