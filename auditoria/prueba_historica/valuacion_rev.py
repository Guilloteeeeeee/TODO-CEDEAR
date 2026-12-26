import sys,re
S=sys.argv[1]; sys.argv=['x',S]
src=open(S+'/bt/bt.py').read().split("rows=[]")[0]; exec(src)
import numpy as np
R=[]
for t,o in D.items():
    if t not in P: continue
    A={k:anual(o[k]) for k in('ni','op','eq','as','ocf','capex')}; sh=sorted((e,v,f) for e,v,f in o['sh'] if v)
    if not sh: continue
    M={}
    for e,(ni,fi) in sorted(A['ni'].items()):
        f=d(e); p=px(t,f); z=[x for x in sh if abs((d(x[0])-f).days)<=130]
        if p and z and ni>0: M[int(e[:4])]=(p*min(z,key=lambda x:abs((d(x[0])-f).days))[1]/ni,ni,(A['op'].get(e)or(None,))[0],(A['as'].get(e)or(None,))[0])
    for y in M:
        h=[M[k][0] for k in range(y-5,y) if k in M]
        if len(h)<3 or not 3<M[y][0]<150: continue
        q=np.median(h)/M[y][0]
        if not .2<q<5: continue
        for n in(1,3,5):
            if y+n in M and M[y+n][0]<300: R.append((t,y,n,np.log(q),np.log(M[y+n][0]/M[y][0]),np.log(M[y+n][1]/M[y][1]),(M[y][2] or np.nan)/(M[y][3] or np.nan)))
X=pd.DataFrame(R,columns=['t','y','n','q','dm','de','roa'])
for n in(1,3,5):
    g=X[X.n==n]; b=np.polyfit(g.q,g.dm,1); c=np.polyfit(g.q,g.de,1)
    print(n,'años casos',len(g),'el múltiplo recupera %.0f%% de la distancia (r=%.2f); la ganancia: pendiente %.2f (r=%.2f)'%(100*b[0],g.q.corr(g.dm),c[0],g.q.corr(g.de)))
    k=pd.cut(g.q,[-2,-.35,-.1,.1,.35,2],labels=['muy cara','cara','normal','barata','muy barata']); print((g.groupby(k,observed=True)[['dm','de']].median().apply(np.exp)-1).mul(100).round(0).assign(n=g.groupby(k,observed=True).size()).to_string())
