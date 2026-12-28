# Se corre desde la raíz: python auditoria/pronosticos/justo_3_resumen.py <carpeta de trabajo, con real/ (lo que baja real_1_bajar.py) y fv/ (salidas)>
import pandas as pd,numpy as np,sys,json; S=sys.argv[1]; lado=lambda s:np.where(s>=58,2,np.where(s>=42,1,0)); OUT={}
def boot(X,col,n=4000,seed=5):
    rng=np.random.default_rng(seed); G=X.groupby('t')[[col]].sum().assign(n=X.groupby('t').size()).values
    b=np.array([(lambda q:100*q[0]/q[1])(G[rng.integers(0,len(G),len(G))].sum(0)) for _ in range(n)]); return b.mean(),np.percentile(b,2.5),np.percentile(b,97.5)
def dif(X,ma,mb,n=4000,seed=5):
    rng=np.random.default_rng(seed); T=X.t.unique(); ga={t:z.ex.dropna().values for t,z in X[ma].groupby('t')}; gb={t:z.ex.dropna().values for t,z in X[mb].groupby('t')}; r=[]
    for _ in range(n):
        k=rng.choice(T,len(T)); a=[ga[t] for t in k if t in ga]; c=[gb[t] for t in k if t in gb]
        if a and c: r.append(np.mean(np.concatenate(a))-np.mean(np.concatenate(c)))
    r=np.array(r)*100; return round(r.mean(),1),round(np.percentile(r,2.5),1),round(np.percentile(r,97.5),1)
for nom,f in (('A sin datos del futuro','MA'),('B misma vara','MB'),('C en crudo','MC')):
    X=pd.read_pickle(f'{S}/fv/{f}.pkl'); v=lado(X.sv); X['_v']=v; h,e,u=lado(X.sh),lado(X.se),lado(X.sx); o=OUT[nom]=dict(n=len(X),empresas=int(X.t.nunique()),verdad=[int((v==k).sum()) for k in (2,1,0)],anios={int(k):int(z) for k,z in X.y.value_counts().sort_index().items()})
    print('\n==',nom,o)
    for n,a in (('historia',h),('todo lo que esperan',e),('propuesta',u)):
        X['_x']=(a==v)*1.-(h==v)*1.; i=boot(X,'_x'); o[n]=dict(acierta=round(100*(a==v).mean(),1),reves=round(100*(abs(a-v)==2).mean(),1),baratas=int((a==2).sum()),lo_eran=round(100*(v[a==2]==2).mean()),caras=int((a==0).sum()),lo_eran_c=round(100*(v[a==0]==0).mean()),ic=[round(z,1) for z in i]); print('  ',n,o[n],'por año',[round(100*(a==v)[(X.y==y).values].mean()) for y in sorted(X.y.unique())])
    for n,m in (('esperaban que bajara más de 5 %',X.g<-.05),('entre −5 y +15 %',X.g.between(-.05,.15)),('+15 a +40 %',(X.g>.15)&(X.g<=.4)),('más de +40 %',X.g>.4)):
        z=X[m]; q=[round(100*(lado(z[s])==z._v).mean()) for s in ('sh','se','sx')]; o[n]=[len(z)]+q+[round(100*z.g.median()),round(100*z.paso.median())]; print('    ',n,o[n])
    for n,m in (('cara → barata',(h==0)&(u==2)),('cara → razonable',(h==0)&(u==1)),('cara → cara',(h==0)&(u==0)),('barata → cara',(h==2)&(u==0)),('barata → razonable',(h==2)&(u==1)),('barata → barata',(h==2)&(u==2)),('razonable → barata',(h==1)&(u==2)),('razonable → cara',(h==1)&(u==0))):
        z=X[m]; o['p '+n]=[len(z),int((z._v==2).sum()),int((z._v==1).sum()),int((z._v==0).sum())]+([round(100*(1+z.r1.mean())),round(100*z.ex.mean(),1)] if len(z) else []); print('     propuesta',n,o['p '+n])
    for n,m in (('cara → barata',(h==0)&(e==2)),('cara → razonable',(h==0)&(e==1)),('cara → cara',(h==0)&(e==0)),('barata → cara',(h==2)&(e==0)),('barata → razonable',(h==2)&(e==1))):
        z=X[m]; o['t '+n]=[len(z),int((z._v==2).sum()),int((z._v==1).sum()),int((z._v==0).sum())]+([round(100*(1+z.r1.mean())),round(100*z.ex.mean(),1)] if len(z) else []); print('     todo     ',n,o['t '+n])
    o['precio caras que mejoran − siguen caras (propuesta)']=dif(X,(h==0)&(u>0),(h==0)&(u==0)); o['precio baratas que empeoran − siguen baratas (propuesta)']=dif(X,(h==2)&(u<2),(h==2)&(u==2)) if ((h==2)&(u<2)).sum()>5 else None
    o['precio caras que mejoran − siguen caras (todo)']=dif(X,(h==0)&(e>0),(h==0)&(e==0)); o['precio baratas que empeoran − siguen baratas (todo)']=dif(X,(h==2)&(e<2),(h==2)&(e==2))
    # ¿el precio separa algo? baratas contra caras
    for n,a in (('historia',h),('todo lo que esperan',e),('propuesta',u)): o['precio baratas − caras '+n]=dif(X,a==2,a==0)
    for k in o:
        if k.startswith('precio'): print('    ',k,o[k])
json.dump(OUT,open(S+'/fv/resumen.json','w'),ensure_ascii=False,default=float)
