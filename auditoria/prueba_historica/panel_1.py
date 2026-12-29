"""28/12/2026. Panel trimestral 2011-2025 con lo que se sabía cada fin de trimestre: ganancia, flujo, EBITDA y ventas de 12 meses (SEC, primera presentación), valor en bolsa, historia propia de 5 ejercicios,
precio y materias primas. Uso: python auditoria/prueba_historica/panel_1.py CARPETA_CICLO q.json (bajar_q.py). Deja CARPETA_CICLO/panel.pkl"""
import sys,os,json,datetime as dt,numpy as np,pandas as pd,requests,bisect; sys.dont_write_bytecode=True
sys.path[:0]=['auditoria/pronosticos','.']; C=os.path.abspath(sys.argv[1]); QF=sys.argv[2]; sys.argv=['x','/home/claude/datos_pruebas/trabajo']
from justo_9_revisor import GRUPO,por_sic
D=json.load(open(C+'/sec2.json')); Q=json.load(open(QF)); PXJ=json.load(open(C+'/px2.json')); J=json.load(open(C+'/listas.json')); SIC=json.load(open(C+'/sic.json')); d=dt.date.fromisoformat; APP=set(J['app'])
GV={r['ticker']:r.get('grupo_valuacion') for r in json.load(open('data/cache_datos.json'))['data']}
P={}
for t,x in PXJ.items():
    s=pd.DataFrame({'c':x['c'],'a':x['a']},index=[dt.date.fromtimestamp(z+43200).replace(day=1) for z in x['t']]).dropna(); P[t]=(s[~s.index.duplicated(keep='last')],[(dt.date.fromtimestamp(a),r) for a,r in x['s']])
def fsplit(t,a0,a1):
    k=1.
    for a,r in P[t][1]:
        if a0<a<=a1: k*=r
    return k
def px(t,f,col='c'):
    s=P[t][0]; k=f.replace(day=1)
    if k not in s.index: return None
    return s.at[k,col]*fsplit(t,f,dt.date(2100,1,1)) if col=='c' else s.at[k,col]
def mes(f,n): m=f.year*12+f.month-1+n; return dt.date(m//12,m%12+1,1)
def fin(y,m): return (dt.date(y+(m==12),m%12+1,1)-dt.timedelta(days=1))
def ttm(vs):
    """{cierre: (12 meses, día en que se supo)} de un renglón: ejercicio, o ejercicio + acumulado − acumulado del año anterior"""
    A=[(d(s),d(e),v,d(f)) for s,e,v,f,_ in vs if s]; o={}; an={}; yt={}
    for s,e,v,f in sorted(A,key=lambda z:z[3]):
        n=(e-s).days
        if 350<=n<=380: an.setdefault(e,[]).append((f,v)); o.setdefault(e,(v,f))
        elif 80<=n<=290: yt.setdefault((s,e),[]).append((f,v))
    ult={}
    for (s,e) in yt:
        if e not in ult or s<ult[e]: ult[e]=s
    for e,s in ult.items():
        if e in o: continue
        f,v=yt[s,e][0]
        a=[(abs((x-s).days+1),x) for x in an if abs((x-s).days+1)<=8]; p=[(abs((s-s2).days-364)+abs((e-e2).days-364),(s2,e2)) for (s2,e2) in yt if abs((s-s2).days-364)<=9 and abs((e-e2).days-364)<=9]
        if not a or not p: continue
        va=[y for g,y in an[min(a)[1]] if g<=f]; vp=[y for g,y in yt[min(p)[1]] if g<=f]
        if va and vp: o[e]=(va[-1]+v-vp[-1],f)
    return o
def elige(cs):
    """el primer renglón que tenga dato en cada cierre"""
    o={}
    for vs in cs.values():
        for e,z in ttm(vs).items(): o.setdefault(e,z)
    return o
def saldo(cs):
    o={}
    for vs in cs.values():
        m={}
        for s,e,v,f,_ in vs:
            if not s and (d(e) not in m or d(f)<m[d(e)][1]): m[d(e)]=(v,d(f))
        for e,z in m.items(): o.setdefault(e,z)
    return o
def acciones(t):
    o=D[t]; sh=sorted((d(x[0]),x[1]) for x in o['sh'] if x[1]); wm={}
    for s,e,v,f in o['wsh']:
        if s and 350<=(d(e)-d(s)).days<=380 and v and (d(e) not in wm or d(f)<wm[d(e)][1]): wm[d(e)]=(v,d(f))
    multi=not sh
    def acc(f,ade,p0,act):
        z=[(abs((e-f).days),e,v) for e,v in sh if -ade<=(f-e).days<=400]; w=[(abs((e-f).days),e,v) for e,(v,_) in wm.items() if -ade<=(f-e).days<=460]
        lleva=lambda e,v:v*(fsplit(t,e,f) if e<=f else 1/fsplit(t,f,e)); a=lleva(*min(z)[1:]) if z else None; b=None
        if w: _,e,v=min(w); b=lleva(wm[e][1],v)
        esc=lambda n:next((n*k for k in (1,1e3,1e6,1e-3,1e-6,1e-9) if .01*act<=n*k*p0<=100*act),None) if act else n
        a,b=(esc(a) if a else None),(esc(b) if b else None)
        if a and b: return a if .6<a/b<1.7 else (b if multi or a<b else a)
        return a or b
    return acc
def yah(s):
    r=requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1=1041379200&period2=1798761600&interval=1mo',headers={'User-Agent':'Mozilla/5.0'},timeout=30).json()['chart']['result'][0]
    return pd.Series(r['indicators']['quote'][0]['close'],index=[dt.date.fromtimestamp(z+43200).replace(day=1) for z in r['timestamp']]).dropna()
MP={k:yah(s) for k,s in dict(petroleo='CL=F',gas='NG=F',oro='GC=F',cobre='HG=F',plata='SI=F',sox='^SOX').items()}
def materia(sic,g):
    if g=='Semiconductores': return 'sox'
    if sic in (1040,1041,1044,1090): return 'oro'
    if sic in (1000,1020,1021,3330,3350,3351,3357): return 'cobre'
    if g=='Energía': return 'petroleo'
FECHAS=[fin(y,m) for y in range(2011,2026) for m in (3,6,9,12)]; filas=[]
for t in D:
    s=int((SIC.get(t) or {}).get('sic') or 0)
    if t not in P or t not in Q or (s in (6221,6199) and t not in APP): continue
    g=(GV.get(t) if t in APP and isinstance(GV.get(t),str) else None) or GRUPO.get(t) or por_sic(s); K={k:elige(Q[t][k]) for k in('ni','ocf','capex','op','da','rev','gp','cogs')}; B={k:saldo(Q[t][k]) for k in('eq','as','cash','ltd')}
    ac=acciones(t); ce=sorted(K['ni']); V=lambda k,e:(K[k].get(e) or (None,))[0]
    def cierra(k,e,tol=5):
        z=[(abs((x-e).days),x) for x in B[k] if abs((x-e).days)<=tol]; return B[k][min(z)[1]][0] if z else None
    def ultimo(k,e):
        z=[x for x in B[k] if -5<=(e-x).days<=380]; return B[k][max(z)][0] if z else (None if B[k] else 0)       # si ese trimestre no trae la deuda, la última publicada; si la empresa tiene deuda y no hay dato, sin EV/EBITDA (antes iba cero: lo encontró el revisor en Deere y Chevron)
    def neta(e):
        a,b=ultimo('ltd',e),ultimo('cash',e); return a-b if a is not None and b is not None else np.nan
    def foto(e):
        ni,o,c,op,da,rv=(V(k,e) for k in('ni','ocf','capex','op','da','rev')); gp=V('gp',e); gp=gp if gp is not None else (rv-V('cogs',e) if rv and V('cogs',e) else None)
        return dict(ni=ni,ocf=o,fcf=o-abs(c) if o is not None and c is not None else None,op=op,eb=op+da if op is not None and da is not None else None,rev=rv,gp=gp,eq=cierra('eq',e),act=cierra('as',e),nd=neta(e))
    FO={e:foto(e) for e in ce}
    # años fiscales con el valor en bolsa al cierre, para la mediana propia
    AF={}
    an=set()
    for vs in Q[t]['ni'].values(): an|={d(e) for s0,e,_,_,_ in vs if s0 and 350<=(d(e)-d(s0)).days<=380}
    for e in sorted(an):
        p=px(t,e)
        if e in FO and p: n=ac(e,130,p,FO[e]['act']); AF[e]=dict(FO[e],cap=p*n if n else None,sup=K['ni'][e][1])
    for f in FECHAS:
        L=[e for e in ce if K['ni'][e][1]<=f and (f-e).days<200]
        if not L: continue
        e=L[-1]; u=FO[e]; p=px(t,f); n=ac(f,0,p,u['act']) if p else None
        if not p or not n: continue
        H=[AF[x] for x in sorted(AF) if AF[x]['sup']<=f and AF[x]['cap']][-5:]
        if len(H)<3: continue
        sig=lambda k,años:next((FO[x] for x in ce if abs((x-e).days-365*años)<=20),None)
        f1,f2,f3,a1=sig(0,1),sig(0,2),sig(0,3),sig(0,-1); t0=[x for x in ce if x<e and 80<=(e-x).days<=100]; q0=FO[t0[-1]] if t0 else None
        mp=materia(s,g); r=dict(t=t,f=f,e=e,app=t in APP,g=g,sic=s,cap=p*n,**u,H=[{k:z[k] for k in('ni','fcf','eb','rev','eq','op','ocf','nd','cap')} for z in H],mp=mp)
        for k in('ni','fcf','eb','ocf','rev','op'): r[k+'1'],r[k+'2'],r[k+'3'],r[k+'_a']=[(z or {}).get(k) for z in (f1,f2,f3,a1)]; r[k+'_q']=(q0 or {}).get(k)
        a=lambda m:P[t][0]['a'].get(mes(f,m)); sp=lambda m:P['SPY'][0]['a'].get(mes(f,m)); x0=a(0)
        for nom,m in(('m1',-1),('m12',-12)): r[nom]=x0/a(m)-1 if x0 and a(m) else np.nan
        for nom,m in(('r1',12),('r3',36)): r[nom]=a(m)/x0-1 if x0 and a(m) else np.nan; r['spy'+nom]=sp(m)/sp(0)-1 if sp(m) and sp(0) else np.nan
        if mp:
            z=MP[mp]; w=[z.get(mes(e,-i)) for i in range(12)]; w=[x for x in w if x==x and x]; h=z.get(f.replace(day=1)); r['mpc']=np.log(h/np.mean(w)) if w and h else np.nan      # la materia prima hoy contra su promedio en los 12 meses del balance
        filas.append(r)
X=pd.DataFrame(filas); X.to_pickle(C+'/panel.pkl'); print(len(X),X.t.nunique(),'| con año siguiente',X.ni1.notna().sum(),'| cíclicas',X.g.isin(['Materiales Básicos','Energía','Semiconductores']).sum()); print(X.groupby(X.f.map(lambda z:z.year)).size().to_dict())
z=X[(X.t=='CVX')&X.f.isin([dt.date(2014,9,30),dt.date(2020,6,30)])]; print(z[['t','f','e','cap','ni','ni1','fcf','eb','rev','mpc','m12']].to_string())
