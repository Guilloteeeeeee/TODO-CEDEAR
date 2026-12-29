"""28/12/2026 (Guille: «¿qué pasaría si al crecimiento estimado lo extrapolamos hasta 5 años vista, tamizado con el CAGR real de los últimos años?»). PRELIMINAR.
Precio objetivo = ganancia proyectada a 5 años × P/E mediano propio, traído a hoy al 9 %. Compras de fin de trimestre 2013-2020, con la ganancia que tuvieron de verdad 5 años después (hasta fines de 2025).
El primer año va de dos formas: con la ganancia que tuvieron DE VERDAD (analistas perfectos: el techo de lo que puede dar la idea) y con el pronóstico propio de panel_2 (lo que se podía saber).
Uso: python auditoria/prueba_historica/panel_10.py CARPETA_CICLO"""
import sys,os,json,datetime as dt; sys.dont_write_bytecode=True
C=os.path.abspath(sys.argv[1]); import numpy as np,pandas as pd
P=pd.read_pickle(C+'/pron.pkl'); PX=json.load(open(C+'/px2.json')); K=.09; ANIOS=5
px={t:pd.DataFrame({'c':x['c'],'a':x['a']},index=[dt.date.fromtimestamp(z+43200).replace(day=1) for z in x['t']]).dropna() for t,x in PX.items()}; px={t:s[~s.index.duplicated(keep='last')] for t,s in px.items()}
P['k']=[(t,f.year,f.month) for t,f in zip(P.t,P.f)]; NI=dict(zip(P.k,P.ni)); CAP=dict(zip(P.k,P.cap))
P['n5']=[NI.get((t,y+5,m),np.nan) for t,y,m in P.k]
def ret(t,f):
    s=px[t]; a,b=f.replace(day=1),dt.date(f.year+5,f.month,1); return (s.at[b,'a']/s.at[a,'a'])**.2-1 if a in s.index and b in s.index and s.at[a,'a']>0 else np.nan
D=P[(P.y>=2013)&P.n5.notna()&(P.ni>0)].copy(); D['ret']=[ret(t,f) for t,f in zip(D.t,D.f)]
def med(r): h=[z['cap']/z['ni'] for z in r.H if z.get('ni') and z['ni']>0 and z['cap']/z['ni']<200]; return np.median(h) if len(h)>=3 else np.nan
def cagr(r):
    z=[h['ni'] for h in r.H if h.get('ni') is not None]; return (z[-1]/z[0])**(1/(len(z)-1))-1 if len(z)>=4 and z[0]>0 and z[-1]>0 else np.nan
D['pe']=[med(r) for r in D.itertuples()]; D['h']=[cagr(r) for r in D.itertuples()]; D=D[D.pe.notna()&D.h.notna()&D.ret.notna()].reset_index(drop=True); D['g1']=D.ni1/D.ni-1; D['gm']=D.p_arboles_ni/D.ni-1; D=D[D.g1.notna()].reset_index(drop=True)
print('casos',len(D),'empresas',D.t.nunique(),D.groupby('y').size().to_dict())
real=np.sign(D.n5/D.ni)*np.abs(D.n5/D.ni)**.2-1; print('lo que creció de verdad la ganancia por año, 5 años: mediana',round(100*real.median(),1),'| lo que venía creciendo',round(100*D.h.median(),1))
G=float((D.n5/D.ni).clip(.01).median()**.2-1); cap=lambda g:np.clip(g,-.15,.20)
def metodos(g1,n):
    e1=1+np.clip(g1,-.9,2); h=cap(D.h); g=cap(g1); return {'sin crecer (app de hoy)':np.ones(len(D)),f'todas lo mismo, {100*G:.0f} % por año':np.full(len(D),(1+G)**5),
     f'solo el año que viene{n}':e1.values,f'tu idea A: el año que viene{n}, repetido 5 años':((1+g)**5).values,'tu idea B: el CAGR de su historia, 5 años':((1+h)**5).values,
     f'tu idea C: promedio de los dos{n}':((1+(g+h)/2)**5).values,f'el menor de los dos, tope 15 % (Phil Town){n}':((1+np.minimum(np.minimum(g,h),.15))**5).values,
     f'el año que viene{n} y después {100*G:.0f} %':(e1*(1+G)**4).values}
R5=(D.n5/D.ni).values; sig=lambda r:100/(1+np.exp(-4*(np.clip(r,.05,10)-1))); L=lambda s:np.where(s>=58,2,np.where(s>=42,1,0)); pe0=(D.cap/D.ni).values
def mide(nom,m,anios):
    d=(1+K)**anios if anios else 1; val=m*D.ni.values*D.pe.values/d; q=val/D.cap.values; ver=R5*D.ni.values*D.pe.values/(1+K)**5/D.cap.values
    err=np.abs(m-R5)/np.maximum(np.abs(R5),.05); l,t=L(sig(q)),L(sig(np.maximum(ver,.05)))
    fe=pd.DataFrame({'q':q,'r':D.ret,'f':D.f}); ran=fe.groupby('f').q.rank(pct=True); a=D.ret[ran>=.8]; b=D.ret[ran<=.2]; ic=fe.groupby('f').apply(lambda z:z.q.corr(z.r,'spearman'),include_groups=False).mean()
    print(f'{nom:62} cerca (±30 %) {100*(err<=.3).mean():4.0f} | orden de lo que creció {pd.Series(m).corr(pd.Series(R5),"spearman"):+.2f} | acierta {100*(l==t).mean():4.1f} al revés {100*(np.abs(l-t)==2).mean():4.1f} | dice barata {100*(l==2).mean():3.0f} % y lo era {100*(t[l==2]==2).mean():3.0f} | 5 años: quinto más barato {100*a.median():5.1f} % por año, más caro {100*b.median():5.1f} | orden {ic:+.2f}')
    return l,t,q
for n,g1 in((' (real)',D.g1),(' (pronóstico propio)',D.gm)):
    print('\nPRIMER AÑO'+n)
    for k,m in metodos(g1,n).items(): mide(k,m,0 if 'app de hoy' in k else 1 if k.startswith('solo') else 5)
print(); mide('RESPUESTA CONOCIDA: la ganancia que tuvo a 5 años',R5,5)
D['h3']=pd.qcut(D.h,5,labels=False); print('\nQuintos por lo que venía creciendo → lo que creció después (mediana por año):',[(round(100*D.h[D.h3==i].median()),round(100*real[D.h3==i].median())) for i in range(5)])
D['g3']=pd.qcut(D.g1.rank(method='first'),5,labels=False); r4=np.sign(D.n5/D.ni1)*np.abs(D.n5/D.ni1)**.25-1; print('Quintos por lo que creció el año 1 → lo que creció por año del 2 al 5:',[(round(100*D.g1[D.g3==i].median()),round(100*r4[(D.g3==i)&(D.ni1>0)].median())) for i in range(5)])
D.to_pickle(C+'/a5.pkl')
# ---- ¿sirve en las empresas estables? (ahí es donde uno usa un Excel así)
zz=[np.array([h['ni'] for h in H if h.get('ni') is not None],float) for H in D.H]; D['vai']=[np.abs(np.diff(z)).mean()/c for z,c in zip(zz,D.cap)]; D['sube']=[np.mean(np.diff(z)>0) for z in zz]; D['tv']=D.groupby('f').vai.transform(lambda s:pd.qcut(s,3,labels=False)); D['reg']=(D.sube==1)&(D.h>.03)
g,h=cap(D.gm),cap(D.h); V={'app':np.ones(len(D)),'solo':1+np.clip(D.gm,-.9,2).values,'A':((1+g)**5).values,'B':((1+h)**5).values,'C':((1+(g+h)/2)**5).values,'año+6':((1+np.clip(D.gm,-.9,2))*(1+G)**4).values,'PT':((1+np.minimum(np.minimum(g,h),.15))**5).values}
AN={'app':0,'solo':1}; tv=R5*D.ni.values*D.pe.values/(1+K)**5/D.cap.values; T=L(sig(np.maximum(tv,.05))); LB={k:L(sig(m*D.ni.values*D.pe.values/(1+K)**AN.get(k,5)/D.cap.values)) for k,m in V.items()}
for n,q in(('más estables (tercio)',D.tv==0),('del medio',D.tv==1),('más inestables',D.tv==2),('subieron TODOS los años',D.reg)):
    q=q.values; print(f'\n{n}: {q.sum()} casos, {D.t[q].nunique()} empresas · venían creciendo {100*D.h[q].median():.0f} %, crecieron después {100*real[q].median():.0f} % por año · orden historia→futuro {D.h[q].corr(real[q],"spearman"):+.2f}')
    for k,m in V.items(): print(f'   {k:6} cerca {100*(np.abs(m-R5)/np.maximum(np.abs(R5),.05)<=.3)[q].mean():.0f} | acierta {100*(LB[k]==T)[q].mean():.0f} al revés {100*(np.abs(LB[k]-T)==2)[q].mean():.0f} | barata {100*(LB[k]==2)[q].mean():.0f} % y lo era {100*(T[q&(LB[k]==2)]==2).mean():.0f} | rindieron las baratas {100*D.ret[q&(LB[k]==2)].median():.1f} las caras {100*D.ret[q&(LB[k]==0)].median():.1f} todas {100*D.ret[q].median():.1f}')
rng=np.random.default_rng(1); u=D.t.unique(); ix=[np.where(D.t.values==t)[0] for t in u]; rv={k:np.abs(LB[k]-T)==2 for k in V}; o={k:[] for k in V}; rr={k:[] for k in V}
qq={k:(pd.DataFrame({'q':m*D.pe.values/pe0,'f':D.f}).groupby('f').q.rank(pct=True)).values for k,m in V.items()}; r=D.ret.values
for _ in range(1000):
    w=np.concatenate([ix[i] for i in rng.integers(0,len(u),len(u))])
    for k in V: o[k].append(100*(rv[k][w].mean()-rv['solo'][w].mean())); rr[k].append(100*(np.median(r[w][qq[k][w]>=.8])-np.median(r[w][qq[k][w]<=.2])))
print('\nErrores graves, contra usar solo el año que viene (intervalo por empresa):'); [print(f'   {k:6} {np.mean(o[k]):+.1f} ({np.percentile(o[k],2.5):+.1f} a {np.percentile(o[k],97.5):+.1f}) | baratas menos caras, por año: {np.mean(rr[k]):+.1f} ({np.percentile(rr[k],2.5):+.1f} a {np.percentile(rr[k],97.5):+.1f})') for k in V]
# ---- con pronósticos REALES de los analistas (2021-2022) y la ganancia de 3 años después
A=pd.read_pickle(C+'/con_analistas.pkl'); A=A[A.ni3.notna()&(A.ni>0)].copy(); A['pe']=[med(r) for r in A.itertuples()]; A['h']=[cagr(r) for r in A.itertuples()]; A=A[A.pe.notna()&A.h.notna()]; print('\nANALISTAS REALES, a 3 años:',len(A),'casos',A.t.nunique(),'empresas',A.groupby('y').size().to_dict())
g,h,R3=cap(A.g),cap(A.h),(A.ni3/A.ni).values; ver=L(sig(np.maximum(R3*A.pe*A.ni/A.cap/(1+K)**3,.05)))
for k,(m,n) in {'app':(np.ones(len(A)),0),'solo el año que viene':(1+A.g,1),'A: repetido 3 años':((1+g)**3,3),'B: CAGR de su historia':((1+h)**3,3),'C: promedio de los dos':((1+(g+h)/2)**3,3),'el año que viene y después 6 %':((1+A.g)*(1+G)**2,3)}.items():
    m=np.asarray(m); l=L(sig(m*A.pe*A.ni/A.cap/(1+K)**n)); print(f'   {k:32} cerca {100*(np.abs(m-R3)/np.maximum(np.abs(R3),.05)<=.3).mean():.0f} | orden {pd.Series(m).corr(pd.Series(R3),"spearman"):+.2f} | acierta {100*(l==ver).mean():.0f} al revés {100*(np.abs(l-ver)==2).mean():.0f} | barata {100*(l==2).mean():.0f} % y lo era {100*(ver[l==2]==2).mean():.0f}')
