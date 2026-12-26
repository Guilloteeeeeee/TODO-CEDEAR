import pandas as pd,numpy as np,sys,warnings; warnings.filterwarnings('ignore')
X=pd.read_pickle(sys.argv[1]+'/bt/x2.pkl')
for n in(1,3,5): X[f'd{n}']=X[f'r{n}']-X.groupby('y')[f'r{n}'].transform('median')
def ic(X,c,n):
    v=[g[c].corr(g[f'r{n}'],method='spearman') for y,g in X.dropna(subset=[c,f'r{n}']).groupby('y') if len(g)>30]
    return f'{np.mean(v):+.3f} ({np.mean(np.array(v)>0)*100:.0f}% de {len(v)} años)'
def terc(X,c,n):
    W=X.dropna(subset=[c,f'd{n}']).copy(); W=W[W.groupby('y')[c].transform('size')>=30]; W['q']=W.groupby('y')[c].transform(lambda v:pd.qcut(v.rank(method='first'),3,labels=False))
    m=W.groupby(['y','q'])[f'd{n}'].median().unstack(); an=(1+W[f'r{n}'])**(1/n)-1
    return f'arriba {W[W.q==2][f"d{n}"].median()*100:+.0f} medio {W[W.q==1][f"d{n}"].median()*100:+.0f} abajo {W[W.q==0][f"d{n}"].median()*100:+.0f} | anual {an[W.q==2].median()*100:.1f}% vs {an[W.q==0].median()*100:.1f}% | gana {int((m[2]>m[0]).sum())} de {len(m)} | {len(W)} casos'
# --- a) descuento de flujos simple con lo que se sabía ese día: ganancia normal (promedio de ganancia y flujo libre de los últimos 3 años), crecimiento de los
#        ingresos de los últimos años (tope 0 a 12 %), baja de a poco hasta 3 % en 10 años, tasa 9 %
def dcf(h,cap,r=.09,gf=.03,tope=.12):
    ni=[z[0] for z in h if z[0] is not None][-3:]; fc=[z[1] for z in h if z[1] is not None][-3:]; rv=[z[3] for z in h if z[3]]
    if len(ni)<3 or len(fc)<3 or len(rv)<4: return np.nan
    base=(np.mean(ni)+np.mean(fc))/2; g=(rv[-1]/rv[0])**(1/(len(rv)-1))-1; g=min(max(g,0),tope)
    if base<=0: return np.nan
    v=0; x=base
    for k in range(1,11):
        gk=g+(gf-g)*k/10; x*=1+gk; v+=x/(1+r)**k
    v+=x*(1+gf)/(r-gf)/(1+r)**10
    return v/cap
X['dcf']=[dcf(r.hni,r.cap) for r in X.itertuples()]
# --- b) valor según empresas parecidas: cada año, regresión del precio contra ganancia, flujo, patrimonio, ventas y rentabilidad de las 140 (residuo = barata o cara)
def resid(g):
    z=g[(g.ni>0)&(g.rev>0)&g.as_.notna()&(g.op.notna())].copy()
    if len(z)<40: return pd.Series(dtype=float)
    A=np.column_stack([np.ones(len(z)),np.log(z.ni),np.log(z.rev),np.log(z.as_),(z.op/z.as_).clip(-.2,.5),(z.op/z.rev).clip(-.2,.6)]); b,*_=np.linalg.lstsq(A,np.log(z.cap),rcond=None)
    return pd.Series(A@b-np.log(z.cap),index=z.index)
X['pares']=pd.concat([resid(g) for y,g in X.groupby('y')])
# --- calidad con lo que se sabía: rentabilidad sobre activos, ganancia que se hace caja, estabilidad del margen, poca deuda, crecimiento
def cal(r):
    h=r.hni; mo=[z[2]/z[3] for z in h if z[2] is not None and z[3]]; est=-np.std(mo) if len(mo)>=3 else np.nan
    rv=[z[3] for z in h if z[3]]; cr=(rv[-1]/rv[0])**(1/(len(rv)-1))-1 if len(rv)>=3 else np.nan
    return pd.Series(dict(roa_=r.op/r.as_ if r.op is not None and r.as_ else np.nan,caja=(r.fcf/r.ni if r.fcf is not None and r.ni>0 else np.nan),est=est,deu=-(r.nd/r.op) if r.op and r.op>0 else np.nan,cr=cr))
Q=X.apply(cal,axis=1); 
for c in Q: X[c]=Q[c]
rk=lambda c:X.groupby('y')[c].rank(pct=True)
X['cal']=pd.concat([rk(c) for c in('roa_','caja','est','deu','cr')],axis=1).mean(axis=1,skipna=True); X.loc[X[['roa_','caja','est','deu','cr']].notna().sum(axis=1)<3,'cal']=np.nan
X['dcf_r'],X['par_r'],X['cal_r']=rk('dcf'),rk('pares'),rk('cal'); X['cal_dcf']=(X.dcf_r+X.cal_r)/2; X['cal_par']=(X.par_r+X.cal_r)/2
for c,nom in(('score','barata contra su historia (app de hoy)'),('dcf','valor por flujos ÷ precio'),('pares','valor según pares ÷ precio'),('cal','calidad sola'),('cal_dcf','calidad + valor por flujos'),('cal_par','calidad + valor según pares')):
    print(nom)
    for n in(1,3,5): print('   ',n,'años',ic(X,c,n),'|',terc(X,c,n))
print('\nBUENA/FLOJA x BARATA/CARA (mitades de cada año); valor por flujos')
for vc in('dcf','score'):
    for n in(3,5):
        W=X.dropna(subset=[vc,'cal',f'd{n}']).copy(); W['b']=W.groupby('y')[vc].rank(pct=True)>.5; W['c']=W.groupby('y')['cal'].rank(pct=True)>.5; an=(1+W[f'r{n}'])**(1/n)-1
        for c in(True,False):
            for b in(True,False):
                g=W[(W.c==c)&(W.b==b)]; print(vc,n,'años','buena' if c else 'floja','barata' if b else 'cara',len(g),'casos; mediana rel',round(g[f'd{n}'].median()*100),'pts; anual',round(an[g.index].median()*100,1),'%; pierde plata',round((g[f'r{n}']<0).mean()*100),'%; gana al año mediano en',int((g.groupby('y')[f'd{n}'].median()>0).sum()),'de',g.y.nunique())
X.to_pickle(sys.argv[1]+'/bt/x3.pkl')
