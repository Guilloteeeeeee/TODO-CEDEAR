# Arma los casos (empresa, año) con lo que se sabía el 30 de junio de cada año
# Uso (desde la carpeta de la app): python auditoria/prueba_historica/otras_3_casos.py CARPETA   (CARPETA = donde se guardan los datos; ver LEEME.md)
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); RAIZ=os.path.abspath(os.getcwd()); os.chdir(sys.argv[1])
# Arma los casos (empresa, año): compra a fin de junio con los balances ya presentados ese día (primera presentación de cada cifra)
import json,datetime as dt,math,numpy as np,pandas as pd,collections
D=json.load(open('sec2.json'));Q=json.load(open('px2.json'));J=json.load(open('listas.json'));SIC=json.load(open('sic.json')); d=dt.date.fromisoformat
APP=set(J['app'])
GV={r['ticker']:r.get('grupo_valuacion') for r in json.load(open(RAIZ+'/data/cache_datos.json'))['data']}
def anual(o):
    out={}
    for vs in (o or {}).values():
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
def mes(y,m): y+=(m-1)//12; return dt.date(y,(m-1)%12+1,1)
def fsplit(t,desde,hasta):
    k=1.
    for a,r in P[t][1]:
        if desde<a<=hasta: k*=r
    return k
def px(t,f,col='c'):
    s=P[t][0]; k=f.replace(day=1)
    if k not in s.index: return None
    v=s.at[k,col]
    return v*fsplit(t,f,dt.date(2100,1,1)) if col=='c' else v
sig=lambda r:100/(1+math.exp(-4*(r-1)))
rows=[]; motivos=collections.Counter()
for t,o in D.items():
    if int((SIC.get(t) or {}).get('sic') or 0) in (6221,6199) and t not in APP: motivos['no es una empresa (oro, plata)']+=1; continue
    if t not in P: motivos['sin precio']+=1; continue
    A={k:anual(o.get(k)) for k in('ni','ocf','capex','op','da','rev','eq','as','cash','sti','ltd','std','gp','cogs','int','tax','pbt','cont','div','rec','cl','ca')}
    sh=sorted((x[0],x[1]) for x in o['sh'] if x[1]); 
    wm={}
    for s,e,v,f in o['wsh']:
        if s and 350<=(d(e)-d(s)).days<=380 and v and (e not in wm or f<wm[e][1]): wm[e]=(v,f)
    multi=not sh
    def acc(f,ade,p0,act):
        """acciones a la fecha f, llevadas por splits a la base de f"""
        z=[(abs((d(e)-f).days),d(e),v) for e,v in sh if -ade<=(f-d(e)).days<=400]; w=[(abs((d(e)-f).days),d(e),v) for e,(v,_) in wm.items() if -ade<=(f-d(e)).days<=460]
        def lleva(e,v): return v*(fsplit(t,e,f) if e<=f else 1/fsplit(t,f,e))
        a=lleva(*min(z)[1:]) if z else None; b=None
        if w:                                                   # las acciones promedio ya vienen con los splits anteriores a la fecha en que se presentó el informe
            _,e,v=min(w); b=lleva(d(wm[e.isoformat()][1]),v)
        esc=lambda n:next((n*k for k in (1,1e3,1e6,1e-3,1e-6,1e-9) if .01*act<=n*k*p0<=100*act),None) if act else n      # hay informes con las acciones en miles o en millones
        a,b=(esc(a) if a else None),(esc(b) if b else None)
        if a and b: return a if .6<a/b<1.7 else (b if multi or a<b else a)
        return a or b
    M={}
    for e,(ni,fi) in A['ni'].items():
        f=d(e); p=px(t,f); s=acc(f,130,p,(A['as'].get(e) or (None,))[0]) if p else None
        if not p or not s: continue
        g=lambda k:(A[k].get(e) or (None,))[0]
        fcf=g('ocf')-abs(g('capex')) if g('ocf') is not None and g('capex') is not None else None
        eb=g('op')+g('da') if g('op') is not None and g('da') is not None else None
        gp=g('gp') if g('gp') is not None else (g('rev')-g('cogs') if g('rev') and g('cogs') else None)
        deu=(g('ltd') or 0)+(g('std') or 0 if g('std') and (g('ltd') is None or g('std')<g('ltd')) else 0)
        caja=(g('cash') or 0)+(g('sti') or 0)
        M[e]=dict(cap=p*s,ni=ni,fcf=fcf,eb=eb,nd=(g('ltd') or 0)-(g('cash') or 0),nd2=deu-caja,f=fi,op=g('op'),as_=g('as'),rev=g('rev'),eq=g('eq'),gp=gp,deu=deu,caja=caja,int_=g('int'),tax=g('tax'),pbt=g('pbt'),cont=g('cont'),div=g('div'),rec=g('rec'),cl=g('cl'),ca=g('ca'),fin=e)
    for y in range(2012,2026):
        f=dt.date(y,6,30); L=sorted(e for e in M if d(M[e]['f'])<=f and (f-d(e)).days<460)
        if not L: motivos['sin balance al día']+=1; continue
        u=M[L[-1]]; p=px(t,f); s=acc(f,0,p,u['as_']) if p else None
        if not p or not s: motivos['sin precio o acciones']+=1; continue
        cap=p*s; H=[M[e] for e in sorted(M) if e<=L[-1] and d(M[e]['f'])<=f][-5:]
        sc={}
        for k,num in(('pe','ni'),('pf','fcf'),('ev','eb')):
            add=lambda z:(z['nd'] if k=='ev' else 0)
            h=[(z['cap']+add(z))/z[num] for z in H if z[num] and z[num]>0 and 0<(z['cap']+add(z))/z[num]<(100 if k=='ev' else 500)]
            if len(h)>=3 and u[num] and u[num]>0:
                a=(cap+add(u))/u[num]; q=float(np.median(h))/a
                if a>0 and .1<q<10: sc[k]=sig(q)
        w={'t':t,'y':y,'app':t in APP,'sec':GV.get(t),'sic':int((SIC.get(t) or {}).get('sic') or 0),'cap':cap,'score':np.mean(list(sc.values())) if len(sc)>=2 else np.nan,'nm':len(sc),'fin':L[-1],
           **{k:u[k] for k in('ni','fcf','eb','nd','nd2','op','as_','rev','eq','gp','deu','caja','div','rec','cl','ca')},'H':[{k:z[k] for k in('ni','fcf','op','rev','eq','as_','gp','nd','nd2','deu','caja','cap','fin','eb')} for z in H]}
        a0=px(t,f,'a')
        for n,mm in((1,12),(3,36),(5,60)):
            z=mes(f.year,f.month+mm); a1=P[t][0]['a'].get(z); b0,b1=P['SPY'][0]['a'].get(f.replace(day=1)),P['SPY'][0]['a'].get(z); e0,e1=P['RSP'][0]['a'].get(f.replace(day=1)),P['RSP'][0]['a'].get(z)
            w[f'r{n}']=a1/a0-1 if a1 and a0 else np.nan; w[f'spy{n}']=b1/b0-1 if b1 and b0 else np.nan; w[f'rsp{n}']=e1/e0-1 if e1 and e0 else np.nan
        rows.append(w)
X=pd.DataFrame(rows); X.to_pickle('x.pkl')
print(motivos); print(len(X),X.t.nunique(),'app',X[X.app].t.nunique(),'otras',X[~X.app].t.nunique()); print(X.groupby(['app','y']).size().unstack(0).to_string())
print('con puntaje',X.score.notna().sum())
