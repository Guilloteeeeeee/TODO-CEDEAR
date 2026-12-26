import pandas as pd,numpy as np,sys
X=pd.read_pickle(sys.argv[1]+'/bt/x.pkl')
for n in(1,3,5): X[f'd{n}']=X[f'r{n}']-X.groupby('y')[f'r{n}'].transform('median')
rk=lambda c:X.groupby('y')[c].rank(pct=True)
rs=lambda c:X.groupby(['y','sec'])[c].rank(pct=True)
X['calidad']=pd.concat([rk('roa'),rk('fcfni')],axis=1).mean(axis=1)
X['abs']=pd.concat([rs('ey'),rs('fy')],axis=1).mean(axis=1)
X['prop']=rk('score'); X['mix']=X[['prop','calidad']].mean(axis=1); X['mix3']=X[['prop','abs','calidad']].mean(axis=1); X['cal_abs']=X[['abs','calidad']].mean(axis=1); X['mom_']=rk('mom')
def ic(c,n):
    v=[g[c].corr(g[f'r{n}'],method='spearman') for y,g in X.dropna(subset=[c,f'r{n}']).groupby('y') if len(g)>30]
    return np.mean(v),np.mean(np.array(v)>0),len(v)
print('IC medio (años positivos)'); 
for c in('score','s_pe','s_pf','s_ev','ey','fy','abs','roa','calidad','mix','cal_abs','mix3','mom_'): print(f'{c:8}',*[('%+.3f (%.0f%% de %d)'%(ic(c,n)[0],100*ic(c,n)[1],ic(c,n)[2])) for n in(1,3,5)])
X['cat']=pd.cut(X.score,[-1,30,42,58,70,101],labels=['Sig.Sobre','Mod.Sobre','Razonable','Mod.Infra','Sig.Infra'])
for n in(1,3,5):
    g=X.dropna(subset=[f'd{n}']).groupby('cat',observed=True)[f'd{n}']; print('\n',n,'años: retorno menos la mediana de ese año'); print(pd.DataFrame({'casos':g.size(),'mediana':(g.median()*100).round(1),'media':(g.mean()*100).round(1),'le gana a la mediana %':(g.apply(lambda v:(v>0).mean())*100).round(0)}).to_string())
Z=X.dropna(subset=['calidad','d3']); Z=Z.assign(q=pd.cut(Z.calidad,[0,.34,.67,1.01],labels=['baja','media','alta']))
Z=Z.assign(z=np.where(Z.score>=58,'barata',np.where(Z.score<42,'cara','razonable')))
for n in(1,3,5): print('\n',n,'años, barata/cara x calidad: mediana relativa % y casos'); W=Z.dropna(subset=[f'd{n}']); print((W.pivot_table(index='z',columns='q',values=f'd{n}',aggfunc='median',observed=True)*100).round(1).to_string()); print(W.pivot_table(index='z',columns='q',values=f'd{n}',aggfunc='size',observed=True).to_string())
print('=====TRAMPA')
X['z']=np.where(X.score>=58,'barata',np.where(X.score<42,'cara','razonable'))
X['tr']=np.where(X.op3.isna(),None,np.where(X.op3>0,'creció','cayó'))
X['cq']=np.where((X.calidad>=.5)&(X.op3>0),'buena',np.where(X.calidad.isna()|X.op3.isna(),None,'floja'))
def ts(v):
    m=v.groupby(level=0).median(); return m.median(), (m>0).mean(), len(m)
for c in('tr','cq'):
    for n in(1,3,5):
        W=X.dropna(subset=[f'd{n}',c]); T=[]
        for (z,q),g in W.groupby(['z',c]):
            a,b,k=ts(g.set_index('y')[f'd{n}']); T.append((z,q,len(g),round(100*g[f'd{n}'].median(),1),f'{100*b:.0f}% de {k} años',round(100*(g[f'd{n}']<-.3).mean())))
        print(n,'años'); print(pd.DataFrame(T,columns=['valuación',c,'casos','mediana rel %','años que gana','% que pierde >30 pts']).to_string(index=False))
