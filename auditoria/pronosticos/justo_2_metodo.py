# Se corre desde la raíz: python auditoria/pronosticos/justo_2_metodo.py <carpeta de trabajo, con real/ (lo que baja real_1_bajar.py) y fv/ (salidas)>
"""La misma prueba limpia, con la mezcla hecha método por método (de los mismos números salen el puntaje y el Fair Value) y con distintos «lo que se le pide por año»."""
import sys,re
S=sys.argv[1]; src=open('auditoria/pronosticos/justo_1_prueba.py',encoding='utf-8').read(); src=src[:src.index("if __name__=='__main__'")]
exec(compile(src,'limpia','exec'))
def cuentas3(r,g,R=.09,parte=.5):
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
        mu=lambda w:1+((1+z*(q*w-1)+dy)/(1+R)-1)/z                 # el resultado dicho en el múltiplo
        e,v=mu(f),mu(real); usa=e if e<q else q+parte*(e-q)         # la baja entera, la mitad de la suba
        fmed=1+(f-1)*parte if f>1 else f; crec=mu(fmed)            # otra manera: la mitad de lo que crece, y después se trae a hoy
        o.append((top(1+z*(q-1)),sig(q),top(1+z*(e-1)),sig(e),top(1+z*(v-1)),sig(v),top(1+z*(usa-1)),sig(usa),sig(crec),1+z*(q-1)))
    return np.mean(o,axis=0) if len(o)>=2 else None
def arma3(gs,filtro,**k):
    X=W[filtro].copy(); X['g']=gs[filtro]; r=[cuentas3(q,q.g,**k) for _,q in X.iterrows()]; ok=[z is not None for z in r]; X=X[ok].copy()
    X[['h','sh','e','se','v','sv','x','sx','sc','h0']]=[z for z in r if z is not None]; X['ex']=X.r1-X.groupby('y').r1.transform('mean'); X['sfin']=np.where(X.se<X.sh,X.se,(X.sh+X.se)/2); return X
d=W.d.where(W.d.between(.4,2.5)); g1=((1+W.esp)/d.fillna(1)-1)
cortes=(('A sin datos del futuro',g1,W.esp.notna()&~W.futuro),('B misma vara',W.esp,W.esp.notna()&((W.d-1).abs()<=.10)),('C en crudo',W.esp,W.esp.notna()))
def ic(X,s,n=3000):
    rng=np.random.default_rng(5); v=lado(X.sv); T=X.t.unique(); a=lado(s); Z=X.assign(x=(a==v)*1.-(lado(X.sh)==v)*1.); G=Z.groupby('t')[['x']].sum().assign(n=Z.groupby('t').size()).values
    b=np.array([ (lambda q:100*q[0]/q[1])(G[rng.integers(0,len(G),len(G))].sum(0)) for _ in range(n)]); return f"{b.mean():+.1f} ({np.percentile(b,2.5):+.1f} a {np.percentile(b,97.5):+.1f})"
if __name__=='__main__':
    for nom,g,f in cortes:
        for R in (.08,.09,.10):
            X=arma3(g,f,R=R); v=lado(X.sv); print('\n',nom,len(X),'le pide',R)
            for n,s in (('historia',X.sh),('lo que esperan',X.se),('mezcla al final',X.sfin),('mezcla método por método',X.sx),('la mitad de lo que crece, traída a hoy',X.sc)):
                a=lado(s); print(f"   {n:40} acierta {100*(a==v).mean():.1f} al revés {100*(abs(a-v)==2).mean():.1f} | barata {(a==2).sum()}: {100*(v[a==2]==2).mean():.0f} | cara {(a==0).sum()}: {100*(v[a==0]==0).mean():.0f} | {ic(X,s)}")
            if R==.09: X.drop(columns=['H']).to_pickle(f"{S}/fv/M{nom[0]}.pkl")
