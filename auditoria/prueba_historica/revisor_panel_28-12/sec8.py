"""Rehace con los balances de la SEC los 12 meses de 8 empresas, SOLO con lo presentado hasta cada fecha, y compara con el CSV."""
import sys;sys.path.insert(0,'/home/claude/revision_ciega6')
from base import *
import datetime as dt
D=json.load(open('/home/claude/revision_ciega6/balances_sec_8_empresas.json')); d=dt.date.fromisoformat
def doce(vs,fin,hasta):
    """12 meses que cierran en fin con lo presentado hasta la fecha; usa la primera versión presentada. (valor, última presentación usada)"""
    A=[(d(s),d(e),v,d(f)) for s,e,v,f,_ in vs if s and d(f)<=hasta]
    a=[z for z in A if z[1]==fin and 350<=(z[1]-z[0]).days<=380]
    if a: z=min(a,key=lambda z:z[3]); return z[2],z[3]
    ac=[z for z in A if z[1]==fin and 80<=(z[1]-z[0]).days<=290]
    if not ac: return None
    ini=min(z[0] for z in ac); y=min((z for z in ac if z[0]==ini),key=lambda z:z[3])
    an=[z for z in A if 350<=(z[1]-z[0]).days<=380 and abs((z[1]-ini).days+1)<=8]
    pr=[z for z in A if abs((ini-z[0]).days-364)<=9 and abs((fin-z[1]).days-364)<=9]
    if not an or not pr: return None
    # última versión conocida del año y del acumulado del año anterior
    a=max(an,key=lambda z:z[3]); p=max(pr,key=lambda z:z[3]); return a[2]+y[2]-p[2],max(y[3],y[3])
def primero(cs,fin,hasta):
    for n,vs in cs.items():
        r=doce(vs,fin,hasta)
        if r: return r[0],r[1],n
    return None,None,None
if __name__=='__main__':
    L=lee('largo_2013_2025.csv'); X=L[L.ticker.isin(D)].copy(); fut=dt.date(2100,1,1); R=[]
    for i,x in X.iterrows():
        q=D[x.ticker]; e=x.ultimo_trimestre.date(); f=x.fecha.date(); o=dict(t=x.ticker,f=f,e=e)
        for h,H in(('hoy',f),('todo',fut)):
            v={k:primero(q[k],e,H) for k in('ni','ocf','capex','op','da')}
            o['ni_'+h]=v['ni'][0]; o['fcf_'+h]=v['ocf'][0]-abs(v['capex'][0]) if v['ocf'][0] is not None and v['capex'][0] is not None else np.nan
            o['eb_'+h]=v['op'][0]+v['da'][0] if v['op'][0] is not None and v['da'][0] is not None else np.nan
        # hay un trimestre más nuevo ya presentado?
        ult=[d(z[1]) for vs in q['ni'].values() for z in vs if z[0] and d(z[3])<=f]; o['mas_nuevo']=max(ult)>e if ult else None
        o.update(csv_ni=x[G],csv_fcf=x[FL],csv_eb=x[EB]); R.append(o)
    R=pd.DataFrame(R); dif=lambda a,b:(abs(a.astype(float)-b.astype(float))>.01*abs(b.astype(float)))
    for k in('ni','fcf','eb'):
        c=R['csv_'+k]; h=R[k+'_hoy'].astype(float); t=R[k+'_todo'].astype(float); con=c.notna()
        print(k,'filas con dato',con.sum(),'| coincide (1%) con lo presentado hasta ese día',int((con&h.notna()&~dif(h,c)).sum()),'| distinto',int((con&h.notna()&dif(h,c)).sum()),'| ese día no había dato y el CSV lo tiene',int((con&h.isna()).sum()))
        z=R[con&(h.isna()|dif(h,c))]; print(z.groupby('t').size().to_dict()); print(z[['t','f','e','csv_'+k,k+'_hoy',k+'_todo']].head(12).to_string())
    print('había un trimestre más nuevo publicado y no se usó',R.mas_nuevo.sum(),R[R.mas_nuevo==True].groupby('t').size().to_dict())
