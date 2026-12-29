"""28/12/2026 (Guille: «¿antes de publicar, probaste el Sticker Price de Phil Town (Rule #1) en nuestra muestra?»). La regla ORIGINAL, con lo que se sabía cada fin de trimestre, 2013-2020:
crecimiento = el menor entre patrimonio, ganancia, ventas y flujo libre de sus últimos 5 ejercicios (y el pronóstico del año que viene), nunca más de 15 %; ganancia × (1+g)^10 × P/E futuro (el menor entre
2 × g y su P/E mediano), traída a hoy al 15 %. Compra = precio en la mitad o menos. «Maravillosa» = ventas, ganancia, patrimonio y flujo crecieron 10 % o más por año y ROIC de 10 % o más.
Fuentes: ruleoneinvesting.com (ExcelFormulas.pdf y calculadora) y AAII, «Rule #1 Stock Screening». La AAII también usa 5 años en lugar de 10. Uso: python auditoria/prueba_historica/panel_11.py CARPETA_CICLO"""
import sys,os,json,datetime as dt; sys.dont_write_bytecode=True
C=os.path.abspath(sys.argv[1]); import numpy as np,pandas as pd
N=pd.read_pickle(C+'/notas.pkl'); P=pd.read_pickle(C+'/pron.pkl'); PX=json.load(open(C+'/px2.json')); px={t:pd.DataFrame({'a':x['a']},index=[dt.date.fromtimestamp(z+43200).replace(day=1) for z in x['t']]).dropna() for t,x in PX.items()}; px={t:s[~s.index.duplicated(keep='last')].a for t,s in px.items()}
def ret(t,f,n):
    s=px.get(t); a,b=f.replace(day=1),dt.date(f.year+n,f.month,1); return (s[b]/s[a])**(1/n)-1 if s is not None and a in s.index and b in s.index and s[a]>0 else np.nan
NI={(t,f.year,f.month):n for t,f,n in zip(P.t,P.f,P.ni)}
D=N[(N.y>=2013)&(N.y<=2020)].copy().reset_index(drop=True)
def cg(H,k):
    z=[h.get(k) for h in H if h.get(k) is not None and h[k]==h[k]]; return (z[-1]/z[0])**(1/(len(z)-1))-1 if len(z)>=4 and z[0]>0 and z[-1]>0 else np.nan
for k in('ni','rev','eq','fcf'): D['c_'+k]=[cg(H,k) for H in D.H]
def pe(H): h=[z['cap']/z['ni'] for z in H if z.get('ni') and z['ni']>0 and z['cap']/z['ni']<200]; return np.median(h) if len(h)>=3 else np.nan
def roic(H): z=[h['op']*.75/(h['eq']+max(h['nd'],0)) for h in H if h.get('op') is not None and h.get('eq') and h.get('nd') is not None and h['eq']+max(h['nd'],0)>0]; return np.mean(z) if len(z)>=3 else np.nan
D['pe']=[pe(H) for H in D.H]; D['roic']=[roic(H) for H in D.H]; M=pd.DataFrame({'t':P.t,'f':P.f,'pa':P.p_arboles_ni}); D=D.drop(columns=[c for c in('pa',) if c in D]).merge(M,on=['t','f'],how='left'); D['ga']=D.pa/D.ni-1
D['r5']=[ret(t,f,5) for t,f in zip(D.t,D.f)]; D['r10']=[ret(t,f,10) for t,f in zip(D.t,D.f)]; sp=lambda n:{f:ret('SPY',f,n) for f in D.f.unique()}; s5,s10=sp(5),sp(10); D['s5']=D.f.map(s5); D['s10']=D.f.map(s10); D['e5']=D.r5-D.s5
D=D[(D.ni>0)&D.r5.notna()&D.pe.notna()].reset_index(drop=True)
def sticker(g,tasa=.15,n=10,mult=2.): g=np.minimum(g,.15); f=np.minimum(mult*100*g,D.pe); return np.where(g>0,D.ni*(1+g)**n*f/(1+tasa)**n,0.)
cinco=D[['c_ni','c_rev','c_eq','c_fcf']]; gm=cinco.min(axis=1,skipna=False); D['g']=np.minimum(gm,D.ga); D['geq']=np.minimum(D.c_eq,D.ga)
D['S']=np.nan_to_num(sticker(D.g))/D.cap; D['Seq']=np.nan_to_num(sticker(D.geq))/D.cap; D['S9']=np.nan_to_num(np.where(D.geq>0,D.ni*(1+np.minimum(D.geq,.15))**10*np.minimum(200*np.minimum(D.geq,.15),D.pe)/1.09**10,0))/D.cap
D['mar']=(cinco>=.10).all(axis=1)&(D.roic>=.10); print('compras posibles',len(D),'empresas',D.t.nunique(),D.groupby('y').size().to_dict())
u=D.t.unique(); ix={t:np.where(D.t.values==t)[0] for t in u}; rng=np.random.default_rng(1); W=[np.concatenate([ix[t] for t in rng.choice(u,len(u))]) for _ in range(600)]
def fila(n,q):
    q=np.asarray(q,bool); e=D.e5.values
    if not q.any(): print(f'{n:66}     0 compras'); return
    b=[100*e[w][q[w]].mean() for w in W if q[w].any()]; d=D[q]; v=d.v1.notna(); print(f'{n:66} {q.sum():5} compras, {d.t.nunique():3} empresas | 5 años, por año: promedio {100*d.r5.mean():5.1f}, típica {100*d.r5.median():5.1f} | contra el S&P 500: {100*d.e5.mean():+5.1f} ({np.percentile(b,2.5):+.1f} a {np.percentile(b,97.5):+.1f}); le ganó {100*(d.e5>0).mean():3.0f} % | 10 años: {100*d.r10.mean():5.1f} (S&P {100*d.s10[d.r10.notna()].mean():.1f}; {d.r10.notna().sum()})' if q.sum() else '')
print('\nLA REGLA ORIGINAL'); fila('todas',np.ones(len(D),bool)); fila('precio debajo del Sticker Price',D.S>=1); fila('precio en la mitad o menos (la señal de compra)',D.S>=2); fila('maravillosa (las cinco cuentas), sin mirar el precio',D.mar); fila('maravillosa y debajo del Sticker Price',D.mar&(D.S>=1)); fila('maravillosa y a mitad de precio: la regla completa',D.mar&(D.S>=2))
print('\nMÁS FLOJA: el crecimiento sale solo del patrimonio (el que él más mira) y el pronóstico'); fila('debajo del Sticker Price',D.Seq>=1); fila('a mitad de precio',D.Seq>=2); fila('con tasa de 9 % en lugar de 15 %: debajo del Sticker Price',D.S9>=1)
print('\nPARA COMPARAR'); fila('la app de hoy dice barata (58 o más)',D.s_app>=58); fila('con pronóstico (propio, sin analistas) dice barata',D.s_arboles>=58)
print('\nA IGUAL CANTIDAD: el quinto más barato de cada fecha según cada método'); L=lambda s:np.where(s>=58,2,np.where(s>=42,1,0)); ver=L(D.v1)
for n,s in(('Sticker Price original',D.S),('Sticker Price con patrimonio',D.Seq),('app de hoy',D.s_app),('con pronóstico',D.s_arboles),('sorteo',pd.Series(rng.random(len(D))))):
    k=(pd.Series(np.asarray(s)+rng.random(len(D))*1e-9).groupby(D.f).rank(pct=True)>=.8).values; fila(n,k); print(f'{"":10}de esas, eran baratas con la ganancia que vino: {100*(ver[k&D.v1.notna().values]==2).mean():.0f} de cada 100; eran caras: {100*(ver[k&D.v1.notna().values]==0).mean():.0f}')
print('\nCada año, la regla sin el filtro de calidad (debajo del Sticker Price):',{y:(int(((D.y==y)&(D.S>=1)).sum()),round(100*D.e5[(D.y==y)&(D.S>=1)].mean(),1)) for y in range(2013,2021)})
print('Regla completa, qué compró:',D[D.mar&(D.S>=2)].groupby('t').agg(n=('f','size'),r5=('r5','mean')).round(2).to_dict('index'))
print('\nTRES A MANO'); 
for t,f in(('KO',dt.date(2016,12,31)),('AAPL',dt.date(2013,6,30)),('ROST',dt.date(2014,12,31))):
    d=D[(D.t==t)&(D.f==f)]; print(d[['t','f','cap','ni','c_ni','c_rev','c_eq','c_fcf','ga','g','pe','roic','S','Seq','mar','r5','s5']].round(3).to_string(index=False,header=t=='KO') if len(d) else (t,f,'sin dato'))
D.to_pickle(C+'/town.pkl')
print('\n¿POR QUÉ CASI NUNCA DA COMPRA? Con el tope de 15 % y la tasa de 15 % los dos se anulan: Sticker Price = ganancia de hoy × P/E habitual (nunca más de 30 veces) = el Fair Value de la app de hoy. Con menos crecimiento, siempre menos:',{f'{g} %':round(float((1+g/100)**10*min(20,2*g)/1.15**10),1) for g in(5,8,10,12,15)},'veces la ganancia, con un P/E habitual de 20')
print('casos con Sticker Price mayor que cero:',f'{100*(D.S>0).mean():.0f} %')
gx=np.minimum(cinco.max(axis=1),.15); D['Smax']=np.nan_to_num(sticker(gx))/D.cap; gh=np.minimum(D.c_ni+.02,.15); D['Sni']=np.nan_to_num(sticker(gh))/D.cap
print('LA MÁS GENEROSA POSIBLE: el crecimiento MÁS ALTO de los cuatro'); fila('debajo del Sticker Price',D.Smax>=1); fila('a mitad de precio',D.Smax>=2); print('SOLO CON EL CRECIMIENTO DE LA GANANCIA (más 2 puntos por recompras)'); fila('debajo del Sticker Price',D.Sni>=1); fila('a mitad de precio',D.Sni>=2)
