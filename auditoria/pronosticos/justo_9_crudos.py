"""Lo que lee justo_9_revisor.py: la prueba rearmada desde los datos crudos (Stock Analysis + SEC de x4.pkl), con código propio del segundo revisor."""
import json,re,datetime as dt,numpy as np,pandas as pd,sys,os
R=os.getcwd()+'/'; S=os.path.abspath(sys.argv[1])+'/real/'
sa={True:json.load(open(R+'control_publicacion/sa.json')),False:json.load(open(S+'sa_otras.json'))}
es={True:json.load(open(R+'data/estimaciones_analistas.json'))['datos'],False:json.load(open(S+'est_otras.json'))}
cache={r['ticker']:r for r in json.load(open(R+'data/cache_datos.json'))['data']}
MES=dict(zip('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(),range(1,13)))
def num(x):
    if x is None: return None
    s=str(x).strip().replace(',','')
    m=1
    if s.endswith('%'): s=s[:-1]; m=.01
    try: return float(s)*m
    except ValueError: return None
def fecha(x):
    m=re.search(r'([A-Z][a-z]{2}) (\d{1,2}), (\d{4})',str(x or '')); return dt.date(int(m[3]),MES[m[1]],int(m[2])) if m else None
_S={}
def serie(app,t):
    if (app,t) in _S: return _S[app,t]
    v=sa[app].get(t) or {}; i,q=v.get('inc') or {},v.get('rat') or {}; o=None
    if q.get('Forward PE') and v.get('mon_inc') in ('USD','',None) and not (app and ((cache.get(t) or {}).get('moneda_estados') or 'USD')!='USD'):
        p,x=i.get('Pretax Income') or {},i.get('Income Tax Expense') or {}
        ts=[num(x.get(c))/num(a) for c,a in p.items() if num(a) and num(a)>0 and num(x.get(c)) is not None and 0<=num(x[c])/num(a)<=0.85]
        k=float(np.median(ts)) if len(ts)>=2 else .21
        G=lambda n,c: num((i.get(n) or {}).get(c))
        o=[]
        for c in q.get('Period Ending') or {}:
            if str(c).startswith('FY'):
                n=G('Net Income to Common',c) if i.get('Net Income to Common') else G('Net Income',c); e=G('EBT Excluding Unusual Items',c)
                l=e*(1-k)+(G('Minority Interest in Earnings',c) or 0)-(G('Preferred Dividends & Other Adjustments',c) or 0) if e is not None else n
                o.append(dict(fin=fecha(q['Period Ending'][c]),fpe=num(q['Forward PE'].get(c)),pe=num((q.get('PE Ratio') or {}).get(c)),ni=n,sh=G('Shares Outstanding (Diluted)',c),lim=l,eb=G('EBITDA',c),fcf=G('Free Cash Flow',c),k=k))
        o=sorted([z for z in o if z['fin']],key=lambda z:z['fin'])
    _S[app,t]=o; return o
def suele(v,p):
    v=list(v)
    if len(v)<3 or min(v[0],v[-1])<=0: return p
    c=(v[-1]/v[0])**(1/(len(v)-1))-1; return .5*min(max(c,-.10),.40)+.5*p
sig=lambda r:100/(1+np.exp(-4*(r-1)))
top=lambda x:min(max(x,1/3),3)
def base():
    """una fila por compra con lo necesario por metodo; sin filtrar por la vara"""
    Y=pd.read_pickle(S+'x4.pkl'); W=Y[Y.y.between(2022,2025)]; F=[]
    for r in W.itertuples():
        s=serie(r.app,r.t); fin=dt.date.fromisoformat(r.fin); z=dict(t=r.t,y=r.y,app=r.app,sec=r.sec,fin=r.fin,r1=r.r1,r3=r.r3,motivo=None)
        if not s: z['motivo']='sin P/E adelantado en Stock Analysis'; F.append(z); continue
        j=[i for i,f in enumerate(s) if abs((f['fin']-fin).days)<=10]
        if not j: z['motivo']='sin ese ejercicio'; F.append(z); continue
        a=s[j[0]]; b=s[j[0]+1] if j[0]+1<len(s) else None; u_=s[-1]
        eps=a['lim']/a['sh'] if a['lim'] is not None and a['sh'] else None
        fw=(a['ni']/a['sh'])*a['pe']/a['fpe'] if a['ni'] and a['ni']>0 and a['sh'] and a['pe'] and a['fpe'] else None
        eu=u_['lim']/u_['sh'] if u_['lim'] is not None and u_['sh'] else None
        S_=(es[r.app].get(r.t) or {}).get('anterior'); d_=S_/eu if S_ and eu and S_>0 and eu>0 else None
        z.update(eps=eps,esp=fw/eps-1 if fw and eps else None,esp_sa=a['pe']/a['fpe']-1 if a['pe'] and a['fpe'] else None,d_=d_,eps1=b['lim']/b['sh'] if b and b['lim'] is not None and b['sh'] else None,
                 fuga=j[0]+1==len(s)-1,eu=eu)
        z['paso']=z['eps1']/eps-1 if z['eps1'] is not None and eps else None
        z['g']=(1+z['esp'])/d_-1 if z['esp'] is not None and d_ and .4<=d_<=2.5 else None
        h=r.H; u=h[-1]; t_=a['k']; kk=(r.cap+u['nd'])/r.cap; kk=kk if .2<=kk<=5 else 1; M=[]
        for k,n in (('pe','ni'),('pf','fcf'),('ev','eb')):
            ad=lambda q:(q['nd'] if k=='ev' else 0); tope=100 if k=='ev' else 500
            x=[(q['cap']+ad(q))/q[n] for q in h if q[n] and q[n]>0 and 0<(q['cap']+ad(q))/q[n]<tope]
            if len(x)<3 or not u[n] or u[n]<=0: continue
            m=(r.cap+ad(u))/u[n]; q=np.median(x)/m
            if not (m>0 and .1<q<10): continue
            real=None
            if k=='pe': real=1+z['paso'] if z['paso'] is not None else None
            else:
                e0,e1=(a['eb'],b['eb'] if b else None) if k=='ev' else (a['fcf'],b['fcf'] if b else None)
                real=e1/e0 if e0 and e0>0 and e1 is not None else None
            M.append(dict(k=k,q=q,s=suele([q_[n] for q_ in h if q_[n]],.10 if k!='ev' else .08),z=kk if k=='ev' else 1,real=min(max(real,.05),4) if real is not None else None,real0=real,ni=u['ni'],b=u[n],t=t_))
        z['M']=M; F.append(z)
    return pd.DataFrame(F)
def f_de(m,g):
    g=max(min(g,2.0),-.95); dn=m['ni']*g
    f=1+g if m['k']=='pe' else min(max(1+dn/(1-m['t'])/m['b'],.4),2.5) if m['k']=='ev' else min(max(1+dn/m['b'],.4),2.5)
    return max(f,.05)
def puntajes(M,g,desc=1.09,pide_real=True):
    o=[]
    for m in M:
        if pide_real and m['real'] is None: continue
        f=f_de(m,g) if g is not None and g==g else np.nan; q,s,z=m['q'],m['s'],m['z']; re=m['real'] if m['real'] is not None else np.nan
        o.append((sig(q),sig(q*f/(1+s)),sig(q*re/(1+s)),sig(q*f),sig(q*f/desc),sig(q*re),sig(q*re/desc),top(1+z*(q-1)),top(1+z*(q*f/(1+s)-1)),top(1+z*(q*re/(1+s)-1))))
    return np.mean(o,axis=0) if len(o)>=2 else None
COL=['sh','sb','sv','sA','sC','svA','svC','h','B','V']
