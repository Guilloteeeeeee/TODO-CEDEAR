# Se corre desde la raíz: python auditoria/pronosticos/justo_9_revisor.py <carpeta de trabajo, con real/ (lo que baja real_1_bajar.py) y fv/MC.pkl (salida de justo_2_metodo.py)>
"""La misma prueba, hecha por un segundo par de ojos con código propio y desde los datos crudos, con los pesos de cada sector. Deja <carpeta>/aciertos.json, que es lo que muestra la página «Engranajes de la valuación».
«Acierta» = dice barata, razonable o cara igual que la misma cuenta hecha con lo que la empresa ganó de verdad."""
import sys,os; sys.dont_write_bytecode=True
import json,re,math,datetime as dt,numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore')
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1,os.getcwd())
import justo_9_crudos as RH
from config.sectors import SECTOR_CONFIG
S=os.path.abspath(sys.argv[1])+'/'
CL={'per':'pe','p_fcf':'pf','ev_ebitda':'ev','p_b':'pb','dividend_yield':'dy','peg':'peg'}
PESO={g:{CL[m]:w for m,w in v['metrics'].items() if m in CL} for g,v in SECTOR_CONFIG.items()}
GR={'Materiales Básicos':'CLF VMC FMC APD CE EMN PPG LYB CF OI ATR ATI BALL CCK RS','Energía':'BTU DVN EOG EQT MUR SD HP OII MPC VLO NOV OIS PAA EPD ET KMI WMB OKE',
 'Consumo Discrecional':'DHI NVR PVH RL VFC SGI NWL TPR WHR ALV BWA GNTX LEA PII FOSL MAT HAS EXPE LKQ GPC AZO CMG DRI YUM MAR MGM TNL HRB GHC','Minoristas':'LULU LOW KSS M KMX GAP WSM BBY DKS SIG BBWI',
 'Consumo Básico':'CAG CPB HRL SJM GIS INGR ADM BF-B KDP TAP MNST CHD CLX EL EPC DG DLTR KR',
 'Industrial':'FLR J KBR PWR CTAS OC SWK MAS PH BWXT CMI AGCO DOV SPXC PNR ITW FLS IEX TKR DCI NDSN EMR HUBB OSK TXT TDG GD LHX NOC TT AME ROK CSX NSC UPS JBHT LUV CHRW EXPD RSG WM GWW FAST HRI MAN RHI',
 'Salud':'IDXX A BIO ILMN MTD BAX BDX BSX RMD SYK EW ZBH XRAY COO HSIC COR MCK MD HCA UHS DGX LH DVA','Hardware y servicios TI':'NTAP STX FFIV FLEX JBL APH TRMB ARW AVT TEL CTSH IT LDOS PAYX',
 'Semiconductores':'MCHP ON','Telecomunicaciones':'LUMN','Comunicación':'SIRI OMC','Utilities':'MDU','Pagos y datos':'MCO FDS VRSK FIS GPN MSCI WU','SOFT':'ADSK GEN INTU TDC AKAM ROP'}
GRUPO={t:g for g,v in GR.items() for t in v.split()}
def por_sic(s):
    """segundo criterio, mecanico por codigo, para ver si el resultado depende del reparto"""
    r=[(1000,1099,'Materiales Básicos'),(1200,1399,'Energía'),(1400,1499,'Materiales Básicos'),(1500,1599,'Consumo Discrecional'),(1600,1799,'Industrial'),(2000,2199,'Consumo Básico'),(2200,2399,'Consumo Discrecional'),(2400,2499,'Industrial'),(2500,2599,'Consumo Discrecional'),
       (2600,2699,'Materiales Básicos'),(2700,2799,'Comunicación'),(2830,2836,'Salud'),(2840,2844,'Consumo Básico'),(2800,2899,'Materiales Básicos'),(2900,2999,'Energía'),(3000,3199,'Consumo Discrecional'),(3200,3399,'Materiales Básicos'),(3411,3411,'Materiales Básicos'),(3533,3533,'Energía'),(3570,3579,'Hardware y servicios TI'),
       (3400,3629,'Industrial'),(3630,3659,'Consumo Discrecional'),(3674,3674,'Semiconductores'),(3660,3699,'Hardware y servicios TI'),(3710,3719,'Consumo Discrecional'),(3750,3799,'Consumo Discrecional'),(3700,3799,'Industrial'),(3826,3826,'Salud'),(3840,3859,'Salud'),(3870,3999,'Consumo Discrecional'),(3800,3839,'Industrial'),
       (4610,4619,'Energía'),(4922,4922,'Energía'),(4700,4729,'Consumo Discrecional'),(4950,4959,'Industrial'),(4000,4799,'Industrial'),(4812,4822,'Telecomunicaciones'),(4830,4899,'Comunicación'),(4900,4999,'Utilities'),(5045,5045,'Hardware y servicios TI'),(5047,5047,'Salud'),(5065,5065,'Hardware y servicios TI'),(5122,5122,'Salud'),(5140,5149,'Consumo Básico'),(5051,5051,'Materiales Básicos'),
       (5000,5199,'Industrial'),(5812,5812,'Consumo Discrecional'),(5200,5999,'Minoristas'),(7000,7299,'Consumo Discrecional'),(7310,7319,'Comunicación'),(7320,7329,'Pagos y datos'),(7370,7372,'SOFT'),(7373,7379,'Hardware y servicios TI'),(7389,7389,'Pagos y datos'),(7300,7399,'Industrial'),(7800,7899,'Comunicación'),(7900,7999,'Consumo Discrecional'),(8000,8099,'Salud'),(8200,8299,'Consumo Discrecional'),(8700,8799,'Industrial')]
    return next((g for a,b,g in r if a<=s<=b),'Industrial')
num=RH.num
def anios_sa(app,t):
    """{fin del ejercicio: {pb, cap, dps, peg}} de Stock Analysis"""
    v=RH.sa[app].get(t) or {}; i,q=v.get('inc') or {},v.get('rat') or {}; o={}
    fi={c:RH.fecha(x) for c,x in (q.get('Period Ending') or {}).items() if str(c).startswith('FY')}
    for c,f in fi.items():
        G=lambda n:num((q.get(n) or {}).get(c)); pb,cap=G('PB Ratio'),G('Market Capitalization'); o[f]=dict(eq=cap/pb if pb and cap else None,cap=cap,peg=G('PEG Ratio'),dps=num((i.get('Dividend Per Share') or {}).get(c)))
    return o
def cerca(d,f,n=10):
    f=dt.date.fromisoformat(f) if isinstance(f,str) else f; return next((d[z] for z in d if abs((z-f).days)<=n),None)
def base():
    B=RH.base(); Y=pd.read_pickle(S+'real/x4.pkl'); C=pd.read_pickle(S+'fv/MC.pkl')[['t','y','d','sh','sx','sv']]
    div={(t,f):(d,r) for t,f,d,r in zip(Y.t,Y.fin,Y['div'],Y.rec)}; H={(t,y):(h,c,s,p) for t,y,h,c,s,p in zip(Y.t,Y.y,Y.H,Y.cap,Y.sic,Y['div'])}
    X=C.rename(columns=dict(sh='c_sh',sx='c_sx',sv='c_sv')).merge(B,on=['t','y'],how='left'); assert len(X)==1075 and X.M.notna().all(); F=[]
    for r in X.itertuples():
        h,cap,sic,dv=H[r.t,r.y]; u=h[-1]; M={m['k']:dict(m) for m in r.M if m['real'] is not None}; ni=u['ni']; k=cap
        dy=min(max((abs(dv) if dv==dv else 0)/cap,0),.12); a0=anios_sa(r.app,r.t); f0=dt.date.fromisoformat(r.fin); s0=cerca(a0,f0); s1=cerca(a0,f0.replace(year=f0.year+1,day=min(f0.day,28)),12)
        # P/Book
        x=[z['cap']/z['eq'] for z in h if z.get('eq') and z['eq']>0 and .3<=z['cap']/z['eq']<=200]
        if len(x)>=3 and u.get('eq') and u['eq']>0 and .3<=cap/u['eq']<=200:
            q=np.median(x)/(cap/u['eq']); d_,rc=div.get((r.t,r.fin),(np.nan,np.nan)); sale=(abs(d_) if d_==d_ else 0)+(abs(rc) if rc==rc else 0)
            if .1<q<10: M['pb']=dict(k='pb',q=q,z=1,ni=ni,b=u['eq'],sale=sale,sa1=(s1['eq']/s0['eq'] if s0 and s1 and s0['eq'] and s1['eq'] and s0['eq']>0 else None))
        # dividendo: rendimiento de hoy / el habitual (lo pagado cada ejercicio / valor en bolsa a ese cierre)
        x=[abs(div[r.t,z['fin']][0])/z['cap'] for z in h if (r.t,z['fin']) in div and div[r.t,z['fin']][0]==div[r.t,z['fin']][0]]; x=[z for z in x if z>.0005]
        if len(x)>=3 and dv==dv and abs(dv)/cap>.0005:
            q=(abs(dv)/cap)/np.median(x)
            if .1<q<10: M['dy']=dict(k='dy',q=q,z=1,sa1=(s1['dps']/s0['dps'] if s0 and s1 and s0['dps'] and s1['dps'] else None))
        # PEG de Stock Analysis (solo para la variante)
        x=[a0[f]['peg'] for f in sorted(a0) if f<=f0+dt.timedelta(days=10) and a0[f]['peg'] and a0[f]['peg']>0]
        if s0 and s0['peg'] and s0['peg']>0 and s0['cap'] and len(x)>=3:
            q=np.median(x)/(s0['peg']*cap/1e6/s0['cap'])
            if .1<q<10: M['peg']=dict(k='peg',q=q,z=1)
        pos=sum(1 for z in h if z['ni']>0); g1=GRUPO.get(r.t) if not r.app else r.sec; g2=por_sic(sic) if not r.app else r.sec; pe=cap/ni if ni>0 else None; soft='Software maduro' if pe and pe<40 and pos>=3 else 'Software de alto crecimiento'
        F.append(dict(t=r.t,y=r.y,app=r.app,sec=soft if g1=='SOFT' else g1,sec2=soft if g2=='SOFT' else g2,esp=r.esp,d=r.d,paso=r.paso,r1=r.r1,dy=dy,M=M,c_sh=r.c_sh,c_sx=r.c_sx,c_sv=r.c_sv))
    return pd.DataFrame(F)
sig=lambda r:100/(1+np.exp(-4*(r-1)))
def f_de(m,g):
    k=m['k']
    if k=='pb': return min(max(1+m['ni']*(1+g)/m['b']-m['sale']/m['b'],.7),1.6)
    if k in ('dy','peg'): return None
    return RH.f_de(m,g)
def real_de(m,paso,modo='formula'):
    k=m['k']
    if k=='pb': return (min(max(m['sa1'],.2),4) if modo=='sa' and m.get('sa1') else min(max(1+m['ni']*(1+max(paso,-5))/m['b']-m['sale']/m['b'],.3),2.5))
    if k=='dy': return min(max(m['sa1'],.02),4) if modo=='sa' and m.get('sa1') else None
    if k=='peg': return None
    return min(max(m['real0'],.02),4)
FR=(0,.25,.5,.75,1)
def nota(r,w,R=.09,verdad='formula',pb_fijo=False,fr=FR):
    """puntaje ponderado de: historia, tal cual, la baja entera + fraccion X de la suba, verdad, verdad sin traer a hoy"""
    g=max(min(r.esp,2.0),-.95); W=0; A=np.zeros(4+len(fr))
    for k,m in r.M.items():
        p=w.get(k)
        if not p: continue
        q,z=m['q'],m['z']; mu=lambda x:1+((1+z*(q*x-1)+r.dy)/(1+R)-1)/z; f=f_de(m,g); re_=real_de(m,r.paso,verdad)
        if k=='pb' and pb_fijo: f=re_=None
        if f is None: tal=q; us=[q]*len(fr); 
        else: e=mu(f); tal=q*f; us=[e if e<q else q+x*(e-q) for x in fr]
        v,va=(q,q) if re_ is None else (mu(re_),q*re_)
        A+=p*np.array([sig(q),sig(tal)]+[sig(x) for x in us]+[sig(v),sig(va)]); W+=p
    return A/W if W else None
COL=['sh','tal']+['x%d'%int(100*x) for x in FR]+['sv','sva']
IG={'pe':1,'pf':1,'ev':1}
def corre(X,pesos,**k):
    Z=[nota(r,(IG if pesos=='iguales' else {**PESO[getattr(r,pesos)]} if not k.get('_peg') else PESO[getattr(r,pesos)]),**{a:b for a,b in k.items() if a!='_peg'}) if True else None for r in X.itertuples()]
    ok=[z is not None for z in Z]; D=X[ok].reset_index(drop=True).copy(); D[COL]=np.array([z for z in Z if z is not None]); return D
L=lambda s:np.where(np.asarray(s,float)>=58,2,np.where(np.asarray(s,float)>=42,1,0))
def marg(D,d,n=6000,seed=11,q=(2.5,97.5)):
    rng=np.random.default_rng(seed); G=pd.DataFrame(dict(t=D.t.values,d=d)).groupby('t').d.agg(['sum','size']).values; I=rng.integers(0,len(G),(n,len(G))); s=G[I]; b=100*s[:,:,0].sum(1)/s[:,:,1].sum(1); return 100*np.mean(d),*np.percentile(b,q)
def tabla(D,nom,v='sv'):
    t=L(D[v]); h=(L(D.sh)==t)*1.; o=[f'{nom} (n {len(D)}): app {100*h.mean():.1f}']
    for c in COL[1:-2]: a=(L(D[c])==t)*1.; o.append('%s %.1f (%+.1f; %+.1f a %+.1f)'%(c,100*a.mean(),*marg(D,a-h)))
    return ' | '.join(o)

if __name__=='__main__':
    X=base(); PESO.update({g:{k:w for k,w in v.items() if k!='peg'} for g,v in PESO.items()}); D=corre(X,'sec')      # el PEG no se puede adelantar: su peso se reparte
    print(tabla(corre(X,'iguales'),'los tres múltiplos con el mismo peso')); print(tabla(D,'el peso de cada sector'))
    print(tabla(corre(X,'sec2'),'el peso de cada sector, con el sector que sale del código de la SEC')); print(tabla(corre(X,'sec',pb_fijo=True),'sin adelantar el P/Book'))
    v,h=L(D.sv),L(D.sh); g=D.esp.values; gr=np.where(g<-.05,0,np.where(g<=.15,1,np.where(g<=.40,2,3))); C=dict(app='sh',x0='x0',x25='x25',x50='x50',x100='x100')
    def cuenta(m): z=D[m]; return dict(n=int(m.sum()),emp=int(z.t.nunique()),**{k:int((L(z[c])==v[m]).sum()) for k,c in C.items()},v=[int((v[m]==j).sum()) for j in (2,1,0)],esp=int(round(100*z.esp.median())),paso=int(round(100*z.paso.median())),r1=int(round(100*(1+z.r1.mean()))))
    T=np.ones(len(D),bool); va=L(D.sva); sube=(h==0)&(g>.15); o=dict(total=cuenta(T),casillas={f'{a}{k}':cuenta((h==a)&(gr==k)) for a in range(3) for k in range(4)},esp={str(k):cuenta(gr==k) for k in range(4)},lado={str(a):cuenta(h==a) for a in range(3)},
        sector={s:cuenta((D.sec==s).values) for s in sorted(D.sec.unique())},tal=dict(tal=int((L(D.tal)==va).sum()),app=int((h==va).sum())))
    dif=lambda c,m=T:[round(float(x),1) for x in marg(D[m],((L(D[c])==v)*1.-(h==v)*1.)[m])]
    o['marg']={c:dif(c) for c in ('x0','x25','x50','x100')}; o['marg_baja']={c:dif(c,gr==0) for c in ('x25','x100')}; o['caras_suben']=cuenta(sube)
    o['rescate']={c:[int(((h==0)&(L(D[c])>0)).sum()),int(((h==0)&(L(D[c])>0)&(v>0)).sum())] for c in ('x25','x50','x100')}
    json.dump(o,open(S+'aciertos.json','w'),ensure_ascii=False)
    for a,n in ((0,'cara'),(1,'razonable'),(2,'barata')):
        for k,m in enumerate(('menos de −5 %','−5 a +15 %','+15 a +40 %','más de +40 %')): c=o['casillas'][f'{a}{k}']; print(f"  {n:9} · esperaban {m:14} {c['n']:4}: app {100*c['app']/c['n']:.0f}, toda la suba {100*c['x100']/c['n']:.0f}, un cuarto {100*c['x25']/c['n']:.0f}, la mitad {100*c['x50']/c['n']:.0f} | de verdad baratas, razonables, caras {c['v']}")
