import json,os,pickle,datetime as dt,numpy as np,pandas as pd
EV,P=pickle.load(open('precios.pkl','rb')); D=lambda x:dt.date.fromisoformat(x); F={}
def facts(t):
    if t not in F: F[t]=json.load(open(f'sec/{t}.json'))['facts'] if os.path.exists(f'sec/{t}.json') else {}
    return F[t]
def anual(t,tags,pre=('us-gaap','ifrs-full')):
    """{cierre: {presentado: valor}} de ejercicios enteros"""
    o={}
    for p in pre:
        for g in tags:
            for u,v in ((facts(t).get(p) or {}).get(g) or {}).get('units',{}).items():
                if u!='USD': continue
                for x in v:
                    if x.get('start') and 340<=(D(x['end'])-D(x['start'])).days<=380 and x['form'].split('/')[0] in('10-K','20-F','8-K','10-KT'): o.setdefault(x['end'],{}).setdefault(x['filed'],x['val'])
        if o: pass
    return o
NI=['NetIncomeLoss','ProfitLossAttributableToOwnersOfParent']; 
DI=['IncomeLossFromDiscontinuedOperationsNetOfTaxAttributableToReportingEntity','IncomeLossFromDiscontinuedOperationsNetOfTax','ProfitLossFromDiscontinuedOperations','DiscontinuedOperationIncomeLossFromDiscontinuedOperationDuringPhaseOutPeriodNetOfTax']
OP=['OperatingIncomeLoss']
def acc(t,f,tol=130):
    o=[]
    for p,g in(('dei','EntityCommonStockSharesOutstanding'),('us-gaap','CommonStockSharesOutstanding')):
        for u,v in ((facts(t).get(p) or {}).get(g) or {}).get('units',{}).items():
            o+=[(abs((D(x['end'])-f).days),p!='dei',x['end'],x['val']) for x in v if x['val']>1e6 and abs((D(x['end'])-f).days)<=tol]
        if o: break
    if not o:
        for g in('WeightedAverageNumberOfSharesOutstandingBasic','WeightedAverageNumberOfDilutedSharesOutstanding'):
            for u,v in ((facts(t).get('us-gaap') or {}).get(g) or {}).get('units',{}).items(): o+=[(abs((D(x['end'])-f).days),1,x['end'],x['val']) for x in v if x['val']>1e6 and abs((D(x['end'])-f).days)<=tol]
            if o: break
    return min(o)[3] if o else None
def crudo(t,f,fa=None):
    """precio de ese día, sin descuento por splits ni escisiones posteriores"""
    if t not in P: return None
    c,s=P[t]; c=c[[i.date()<=f for i in c.index]]
    if not len(c) or (f-c.index[-1].date()).days>8: return None
    k=float(c.iloc[-1])
    for i,v in s.items():
        if i.date()>c.index[-1].date(): k*=float(v)
    return k
def cap(t,f):
    a,p=acc(t,f),crudo(t,f); return a*p if a and p else None
MANO={'KVUE':1915.5e6*23.0,'CDK':161e6*30.0,'BIVV':108e6*45.0,'ZIMV':26e6*24.0,'BXLT':676e6*31.5}
def corre(ver=False):
    R=[]
    for m,h,f,_ in EV:
        if h=='x' or not facts(m): continue
        d=D(f); V=MANO.get(h) or cap(h,d+dt.timedelta(days=3)); Cd=cap(m,d+dt.timedelta(days=5)); Ca=cap(m,d-dt.timedelta(days=4))
        ni,di,op=anual(m,NI),{},anual(m,OP)
        for g in DI:
            for e,v in anual(m,[g]).items(): di.setdefault(e,{}).update({k:x for k,x in v.items() if k not in di.get(e,{})})
        fines=sorted(ni); antes=[e for e in fines if D(e)<d-dt.timedelta(days=3)][-2:]; desp=[e for e in fines if D(e)>d+dt.timedelta(days=20)][:2]
        if not V or not Cd: print('sin valor',m,h,V,Cd); continue
        def re_(e):      # ejercicio vuelto a presentar: el primer informe anual presentado después de la separación que lo trae
            n=ni[e][max(ni[e])]; w={k:x for k,x in di.get(e,{}).items() if D(k)>d}; return n,(w[min(w)] if w else None)
        for n_,e in enumerate(reversed(antes)):
            n,x=re_(e); c=cap(m,D(e))
            if x is None or c is None: 
                if ver: print('  sin re-presentar',m,h,e,n,x,c and round(c/1e9)); 
                continue
            R.append(dict(m=m,h=h,d=f,e=e,atras=n_,cap=c/1e9,tot=n/1e9,cont=(n-x)/1e9,V=V/1e9,Cd=Cd/1e9,Ca=Ca/1e9 if Ca else None,s=V/(V+Cd),post=[(q,cap(m,D(q)),ni[q][min(ni[q])]-(di.get(q,{}).get(min(ni[q]),0) or 0)) for q in desp]))
    return pd.DataFrame(R)
if __name__=='__main__':
    X=corre(True); pd.set_option('display.width',250); pd.set_option('display.max_rows',200)
    Z=X.copy(); Z['caida']=1-Z.Cd/Z.Ca; Z['pe1']=[a[0][1]/a[0][2] if a and a[0][1] and a[0][2]>0 else None for a in Z.post]; Z['A']=Z.cap/Z.cont; Z['C']=Z.cap/Z.tot
    print(Z.drop(columns=['post','d']).round(2).to_string()); X.to_pickle('casos.pkl')
