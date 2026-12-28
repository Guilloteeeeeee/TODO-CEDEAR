# Se corre desde la raíz: python auditoria/pronosticos/justo_1_prueba.py <carpeta de trabajo, con real/ (lo que baja real_1_bajar.py) y fv/ (salidas)>
"""Prueba rehecha sin las tres fallas que marcó la revisión: sin datos del futuro en la vara, sin sacar a las que después perdieron, y con la misma receta que la planilla
(la cuenta de Excel traída a hoy: (precio en un año + dividendo) ÷ 1,09)."""
import sys,os,math,warnings; warnings.filterwarnings('ignore')
S=sys.argv[1]
src=open('auditoria/pronosticos/segunda_2_probar.py',encoding='utf-8').read(); src=src[:src.index("def mide(")]
SS=S; sys.argv=['x',S+'/real']; __file__='auditoria/pronosticos/segunda_2_probar.py'
exec(compile(src,'seg2','exec')); S=SS
Y=pd.read_pickle(S+'/real/x4.pkl'); W=Y[Y.y.between(2022,2025)].copy().reset_index(drop=True); K={(r.app,r.t,r.fin):r for r in D.itertuples()}
def busca(a,t,f):
    f=dt.date.fromisoformat(f); return next((K[(a,t,f+dt.timedelta(days=k))] for k in range(-10,11) if (a,t,f+dt.timedelta(days=k)) in K),None)
H=[busca(a,t,f) for a,t,f in zip(W.app,W.t,W.fin)]
for c in ('esp','d','paso','t_','eb_','eb1','fcf_','fcf1','eps','eps1','n'): W[c]=[getattr(z,c) if z is not None else np.nan for z in H]
ult=D[D.app.notna()].groupby(['app','t']).fin.max().to_dict()
W['futuro']=[ (a,t) in ult and (ult[(a,t)]-dt.date.fromisoformat(f)).days<400 for a,t,f in zip(W.app,W.t,W.fin)]      # la vara se mide en el mismo ejercicio que se pronostica
top=lambda x:min(max(x,1/3),3); sig=lambda r:100/(1+math.exp(-4*(r-1))); R=.09
def cuentas(r,g):
    if not (g==g and r.paso==r.paso) or not (r.eps and r.eps>0): return None
    h=r.H; u=h[-1]; t=r.t_ if r.t_==r.t_ else .22; g=max(min(g,2.0),-.95); dn=u['ni']*g; kk=(r.cap+u['nd'])/r.cap; kk=kk if .2<=kk<=5 else 1; o=[]; dy=min(max((abs(r['div']) if r['div']==r['div'] else 0)/r.cap,0),.12)
    for k,n in (('pe','ni'),('pf','fcf'),('ev','eb')):
        ad=lambda z:(z['nd'] if k=='ev' else 0); tope=100 if k=='ev' else 500
        x=[(z['cap']+ad(z))/z[n] for z in h if z[n] and z[n]>0 and 0<(z['cap']+ad(z))/z[n]<tope]
        if len(x)<3 or not u[n] or u[n]<=0: continue
        m=(r.cap+ad(u))/u[n]; q=np.median(x)/m
        if not (m>0 and .1<q<10): continue
        f=1+g if k=='pe' else min(max(1+dn/(1-t)/u['eb'],.4),2.5) if k=='ev' else min(max(1+dn/u['fcf'],.4),2.5); f=max(f,.05)
        real=1+r.paso if k=='pe' else (r.eb1/r.eb_ if r.eb_ and r.eb_>0 and r.eb1==r.eb1 else np.nan) if k=='ev' else (r.fcf1/r.fcf_ if r.fcf_ and r.fcf_>0 and r.fcf1==r.fcf1 else np.nan)
        if not real==real: continue
        real=min(max(real,.02),4); z=kk if k=='ev' else 1
        pr=lambda w:(1+z*(q*w-1)+dy)/(1+R)                          # precio de hoy con ese crecimiento, contra el precio
        mu=lambda p:1+(p-1)/z                                         # y el mismo resultado dicho en el múltiplo (la escala del puntaje)
        o.append((top(1+z*(q-1)),sig(q),top(pr(f)),sig(mu(pr(f))),top(pr(real)),sig(mu(pr(real)))))
    return np.mean(o,axis=0) if len(o)>=2 else None
lado=lambda s:np.where(s>=58,2,np.where(s>=42,1,0))
def arma(gs,filtro):
    X=W[filtro].copy(); X['g']=gs[filtro]; r=[cuentas(q,q.g) for _,q in X.iterrows()]; ok=[z is not None for z in r]; X=X[ok].copy()
    X[['h','sh','e','se','v','sv']]=[z for z in r if z is not None]; X['ex']=X.r1-X.groupby('y').r1.transform('mean')
    X['sm']=(X.sh+X.se)/2; X['sa']=np.where(X.g<0,X.se,X.sm); return X
def informe(nom,X):
    v=lado(X.sv); print(f"\n=== {nom}: {len(X)} compras, {X.t.nunique()} empresas, por año {X.y.value_counts().sort_index().to_dict()}; de verdad baratas {(v==2).sum()}, razonables {(v==1).sum()}, caras {(v==0).sum()}; perdió plata al año siguiente {(X.paso<=-1).sum()}")
    rng=np.random.default_rng(5); T=X.t.unique(); X['_v']=v
    for n,s in (('historia, como hoy','sh'),('lo que esperan (Excel traído a hoy)','se'),('mitad y mitad','sm'),('baja: todo; suba: mitad','sa')):
        a=lado(X[s]); B,Q=a==2,a==0; X['_x']=(a==v)*1.-(lado(X.sh)==v)*1.; X['_z']=(abs(a-v)==2)*1.-(abs(lado(X.sh)-v)==2)*1.
        G=X.groupby('t')[['_x','_z']].sum().assign(n=X.groupby('t').size()).values; b=[]
        for _ in range(3000): z=G[rng.integers(0,len(G),len(G))].sum(0); b.append((100*z[0]/z[2],100*z[1]/z[2]))
        b=np.array(b); print(f"  {n:38} acierta {100*(a==v).mean():.1f} | al revés {100*(abs(a-v)==2).mean():.1f} | barata {B.sum()}: lo era {100*(v[B]==2).mean():.0f}, era cara {100*(v[B]==0).mean():.0f} | cara {Q.sum()}: lo era {100*(v[Q]==0).mean():.0f}, era barata {100*(v[Q]==2).mean():.0f} | contra la historia {b[:,0].mean():+.1f} ({np.percentile(b[:,0],2.5):+.1f} a {np.percentile(b[:,0],97.5):+.1f}), al revés {b[:,1].mean():+.1f} ({np.percentile(b[:,1],2.5):+.1f} a {np.percentile(b[:,1],97.5):+.1f})")
    print('  por año, historia / lo que esperan / mitad / baja todo-suba mitad:',{int(y):[round(100*(lado(z[s])==z._v).mean()) for s in ('sh','se','sm','sa')] for y,z in X.groupby('y')})
    for n,m in (('esperaban que bajara más de 5 %',X.g<-.05),('entre −5 y +15 %',X.g.between(-.05,.15)),('+15 a +40 %',(X.g>.15)&(X.g<=.4)),('más de +40 %',X.g>.4)):
        z=X[m]; print(f"    {n:32} {len(z):4}: historia {100*(lado(z.sh)==z._v).mean():.0f}, lo que esperan {100*(lado(z.se)==z._v).mean():.0f}, mitad {100*(lado(z.sm)==z._v).mean():.0f} | esperaban {100*z.g.median():+.0f}%, pasó {100*z.paso.median():+.0f}%")
    h,e=lado(X.sh),lado(X.se)
    for n,m in (('cara → barata',(h==0)&(e==2)),('cara → razonable',(h==0)&(e==1)),('cara → cara',(h==0)&(e==0)),('barata → cara',(h==2)&(e==0)),('barata → razonable',(h==2)&(e==1)),('barata → barata',(h==2)&(e==2))):
        z=X[m]; print(f"    {n:20} {len(z):4}: resultó barata {(z._v==2).sum()}, razonable {(z._v==1).sum()}, cara {(z._v==0).sum()} | 100 → {100*(1+z.r1.mean()):.0f}, contra el promedio {100*z.ex.mean():+.1f}, típica {100*z.ex.median():+.1f}")
    def dif(ma,mb,n=3000):
        ga={t:z.ex.dropna().values for t,z in X[ma].groupby('t')}; gb={t:z.ex.dropna().values for t,z in X[mb].groupby('t')}; r=[]
        for _ in range(n):
            k=rng.choice(T,len(T)); a=[ga[t] for t in k if t in ga]; c=[gb[t] for t in k if t in gb]
            if a and c: r.append(np.mean(np.concatenate(a))-np.mean(np.concatenate(c)))
        r=np.array(r)*100; return f"{r.mean():+.1f} ({np.percentile(r,2.5):+.1f} a {np.percentile(r,97.5):+.1f})"
    print('    precio a un año: caras que mejoran contra las que siguen caras',dif((h==0)&(e>0),(h==0)&(e==0)),'| baratas que empeoran contra las que siguen baratas',dif((h==2)&(e<2),(h==2)&(e==2)))
    return X
if __name__=='__main__':
    d=W.d.where(W.d.between(.4,2.5)); g1=((1+W.esp)/d.fillna(1)-1); A=informe('A) sin datos del futuro: compras cuya vara se midió en un ejercicio posterior al pronosticado',arma(g1,W.esp.notna()&~W.futuro))
    B=informe('B) misma vara (hasta 10 % de diferencia), pronóstico en crudo, los 4 años',arma(W.esp,W.esp.notna()&((W.d-1).abs()<=.10)))
    C=informe('C) todas, pronóstico en crudo',arma(W.esp,W.esp.notna()))
    A.drop(columns=['H']).to_pickle(S+'/fv/LA.pkl'); B.drop(columns=['H']).to_pickle(S+'/fv/LB.pkl'); C.drop(columns=['H']).to_pickle(S+'/fv/LC.pkl')
