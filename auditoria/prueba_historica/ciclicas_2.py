"""28/12/2026. Lo mismo que ciclicas_1.py con un ciclo más largo (hasta 10 ejercicios, mínimo 8: compras de 2017 en adelante) y tres controles: placebo, respuesta conocida y tres compras a mano.
Uso: python auditoria/prueba_historica/ciclicas_2.py CARPETA (después de ciclicas_1.py)"""
import sys,os; sys.dont_write_bytecode=True; sys.path[:0]=['auditoria/prueba_historica']; CARP=os.path.abspath(sys.argv[1])
import ciclicas_1 as K; from ciclicas_1 import *
X=K.X.copy(); T={}
for t,H in zip(X.t,X.H):
    for z in H: T.setdefault(t,{}).setdefault(z['fin'],z)
def largo(r): s=T[r.t]; return [s[f] for f in sorted(s) if f<=r.H[-1]['fin']][-10:]
X['H5']=X.H; X['H']=[largo(r) for r in X.itertuples()]; X=X[[len(h)>=8 for h in X.H]].reset_index(drop=True)
def arma(X,col):
    Y=X.copy(); Y['H']=Y[col]; return [punt(r) for r in Y.itertuples()]
A,B=arma(X,'H5'),arma(X,'H'); ok=[a is not None and b is not None for a,b in zip(A,B)]
D=X[ok].reset_index(drop=True); a=pd.DataFrame([p for p,o in zip(A,ok) if o]); b=pd.DataFrame([p for p,o in zip(B,ok) if o])
D['hoy']=a.hoy                                                       # la app: 5 años
for m in ('ventas','libros','normal'): D[m]=b[m].values              # los libros: hasta 10
D['mitad']=(D.hoy+D.ventas)/2; D['pico']=b.pico; D['freno']=np.where((D.pico>=2)&(D.hoy>57.9),57.9,D.hoy)
Q=K.D.set_index(['t','y'])
for c in ('f3','camb','pem','verdad'): D[c]=[Q[c].get((t,y),np.nan) for t,y in zip(D.t,D.y)]
Z=D[D.cic]; K.resumen(Z,'CÍCLICAS CON HASTA 10 AÑOS'); K.rinde(Z,'hasta 10 años')
print('\nCONTROLES (todas las compras cíclicas de 2012 en adelante, 5 años)')
E=K.D[K.D.cic&K.D.verdad.notna()].copy(); v=L(E.verdad); rng=np.random.default_rng(3)
for m in ('hoy','ventas','libros'):
    r=[]
    for _ in range(300):
        s=E[m].values.copy()
        for y in E.y.unique(): i=np.where(E.y.values==y)[0]; s[i]=s[rng.permutation(i)]
        r.append(100*(L(s)==v).mean())
    print(f'  placebo {m}: verdadero {100*(L(E[m])==v).mean():.1f} | sorteado entre empresas del mismo año {np.mean(r):.1f} (de {np.percentile(r,2.5):.1f} a {np.percentile(r,97.5):.1f})')
R=K.D[~K.D.amp&K.D.verdad.notna()]; v2=L(R.verdad); r=[]
for _ in range(100):
    s=R.hoy.values.copy()
    for y in R.y.unique(): i=np.where(R.y.values==y)[0]; s[i]=s[rng.permutation(i)]
    r.append(100*(L(s)==v2).mean())
print(f'  placebo hoy, el resto de las empresas: verdadero {100*(L(R.hoy)==v2).mean():.1f} | sorteado {np.mean(r):.1f} (de {np.percentile(r,2.5):.1f} a {np.percentile(r,97.5):.1f})')
k=[sig(min(max(p/(c/n),.02),10)) if n==n and n>0 else 2. for n,p,c in zip([K.N.get((t,y+1),np.nan) for t,y in zip(E.t,E.y)],E.pem,E.cap)]; print(f'  respuesta conocida (con la ganancia verdadera del año siguiente): {100*(L(k)==v).mean():.1f}')
e=E[E.r3.notna()]; x=((1+e.r3)**(1/3)-1)*100; x=x-x.groupby(e.y).transform('median'); q=L(e.verdad); print(f'  si se supiera la ganancia de los 3 años siguientes: baratas {x[q==2].median():+.1f}, caras {x[q==0].median():+.1f} puntos por año')
print('\nTRES COMPRAS A MANO')
for t,y in (('FCX',2021),('NEM',2020),('CVX',2014)):
    q=K.D[(K.D.t==t)&(K.D.y==y)]
    if len(q): r=q.iloc[0]; print(t,y,'bolsa',round(r.cap/1e9,1),'ganancia',round(r.ni/1e9,2),'ventas',round(r.rev/1e9,1),'| años',[(z['fin'][:4],round(z['cap']/1e9,1),round(z['ni']/1e9,2),round(z['rev']/1e9,1)) for z in r.H],'| ganancia media 3 años después',round(r.f3/1e9,2),'|',{m:round(r[m]) for m in MAN if r[m]==r[m]},'verdad',round(r.verdad))
