import json,sys,datetime as dt,math
import numpy as np, pandas as pd
S=sys.argv[1]; D=json.load(open(S+'/bt/sec.json'));Q=json.load(open(S+'/bt/px.json')); d=dt.date.fromisoformat
SEC={r['ticker']:r.get('grupo_valuacion') for r in json.load(open('data/cache_datos.json'))['data']}
def anual(o):
    """{fin FY: (valor primera presentación, filed)} de la primera etiqueta con dato, por año"""
    out={}
    for vs in o.values():
        m={}
        for s,e,v,f in vs:
            if s and not 350<=(d(e)-d(s)).days<=380: continue
            if e not in m or f<m[e][1]: m[e]=(v,f)
        for e,z in m.items(): out.setdefault(e,z)
    return out
P={}
for t,x in Q.items():
    s=pd.DataFrame({'c':x['c'],'a':x['a']},index=[dt.date.fromtimestamp(z+43200).replace(day=1) for z in x['t']]).dropna(); s=s[~s.index.duplicated(keep='last')]
    P[t]=(s,[(dt.date.fromtimestamp(a),r) for a,r in x['s']])
def mes(y,m): 
    y+= (m-1)//12; return dt.date(y,(m-1)%12+1,1)
def px(t,f,col='c'):
    s=P[t][0]; k=f.replace(day=1)
    if k not in s.index: return None
    v=s.at[k,col]
    if col=='c':
        for a,r in P[t][1]:
            if a>f: v*=r
    return v
sig=lambda r: 100/(1+math.exp(-4*(r-1)))
rows=[]
for t,o in D.items():
    if t not in P: continue
    A={k:anual(o[k]) for k in('ni','ocf','capex','op','da','rev','eq','as','cash','ltd','gp')}
    sh=sorted((e,v,f) for e,v,f in o['sh'] if v)
    if not sh: continue
    def acc(f,ade=130):
        z=[x for x in sh if d(x[0])<=f+dt.timedelta(ade)]; 
        z=[x for x in z if abs((d(x[0])-f).days)<=400]
        return min(z,key=lambda x:abs((d(x[0])-f).days))[1] if z else None
    M={}
    for e,(ni,fi) in A['ni'].items():
        f=d(e); p=px(t,f); s=acc(f)
        if not p or not s: continue
        g=lambda k:(A[k].get(e) or (None,))[0]
        fcf=g('ocf')-abs(g('capex')) if g('ocf') is not None and g('capex') is not None else None
        eb=g('op')+g('da') if g('op') is not None and g('da') is not None else None
        M[e]=dict(cap=p*s,ni=ni,fcf=fcf,eb=eb,nd=(g('ltd') or 0)-(g('cash') or 0),f=fi,op=g('op'),as_=g('as'),rev=g('rev'),eq=g('eq'),gp=g('gp'))
    for y in range(2012,2026):
        f=dt.date(y,6,30); L=sorted(e for e in M if d(M[e]['f'])<=f and (f-d(e)).days<460)
        if not L: continue
        u=M[L[-1]]; p=px(t,f); s=acc(f,0)
        if not p or not s: continue
        cap=p*s; H=[M[e] for e in sorted(M) if e<=L[-1] and d(M[e]['f'])<=f][-5:]
        sc={}; r={}
        for k,num in(('pe','ni'),('pf','fcf'),('ev','eb')):
            add=lambda z:(z['nd'] if k=='ev' else 0)
            h=[(z['cap']+add(z))/z[num] for z in H if z[num] and z[num]>0 and 0<(z['cap']+add(z))/z[num]<(100 if k=='ev' else 500)]
            if len(h)>=3 and u[num] and u[num]>0:
                a=(cap+add(u))/u[num]; q=float(np.median(h))/a
                if a>0 and .1<q<10: sc[k]=sig(q); r[k]=q
        if len(sc)<2: continue
        w={'t':t,'y':y,'sec':SEC[t],'score':np.mean(list(sc.values())),'n':len(sc),**{'s_'+k:v for k,v in sc.items()}}
        w['ey']=u['ni']/cap; w['fy']=u['fcf']/cap if u['fcf'] is not None else np.nan
        w['roa']=u['op']/u['as_'] if u['op'] is not None and u['as_'] else np.nan
        ops=[z['op'] for z in H if z['op'] is not None]; w['op3']=(ops[-1]/ops[-4]-1) if len(ops)>=4 and ops[-4]>0 else np.nan
        w['fcfni']=u['fcf']/u['ni'] if u['fcf'] is not None and u['ni']>0 else np.nan
        a0=px(t,f,'a'); 
        for n,mm in((1,12),(3,36),(5,60)):
            z=mes(f.year,f.month+mm); a1=P[t][0]['a'].get(z); b0,b1=P['SPY'][0]['a'].get(f.replace(day=1)),P['SPY'][0]['a'].get(z)
            w[f'r{n}']=a1/a0-1 if a1 and a0 else np.nan; w[f'x{n}']=(a1/a0)/(b1/b0)-1 if a1 and a0 and b1 else np.nan
        m0=P[t][0]['a'].get(mes(f.year-1,f.month)); w['mom']=a0/m0-1 if m0 else np.nan
        rows.append(w)
X=pd.DataFrame(rows); X.to_pickle(S+'/bt/x.pkl'); print(len(X),X.t.nunique(),X.groupby('y').size().to_dict())
