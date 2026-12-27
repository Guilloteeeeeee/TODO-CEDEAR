# Universo de control: las 700 más grandes de EE.UU. a mediados de 2011, elegidas por su tamaño de ese momento (public float del 10-K) y no por la lista de hoy
# Uso (desde la carpeta de la app): python auditoria/prueba_historica/otras_1_universo.py CARPETA   (CARPETA = donde se guardan los datos; ver LEEME.md)
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); RAIZ=os.path.abspath(os.getcwd()); os.chdir(sys.argv[1])
# universo: las más grandes por valor en bolsa en manos del público (public float del 10-K), con lo que se sabía a mediados de 2012
import requests,json,time
H={'User-Agent':'TodoCedears app'}
out={}
for q in ('CY2011Q1I','CY2011Q2I','CY2011Q3I','CY2011Q4I','CY2010Q4I','CY2012Q1I'):
    for k in range(3):
        r=requests.get(f'https://data.sec.gov/api/xbrl/frames/dei/EntityPublicFloat/USD/{q}.json',headers=H,timeout=60)
        if r.status_code==200:
            d=r.json()['data']; print(q,len(d))
            for x in d:
                c=x['cik']; 
                out.setdefault(c,[]).append((x['end'],x['val'],x['entityName'],x.get('accn')))
            break
        print(q,r.status_code); time.sleep(2)
    time.sleep(.3)
F={str(k):v for k,v in out.items()}; print(len(F))
# Universo de control: las más grandes de EE.UU. a mediados de 2011, elegidas por su tamaño de ESE momento (no por la lista de hoy)
T={}
for v in json.load(open(RAIZ+'/data/sec_company_tickers.json')).values(): T.setdefault(str(v['cik_str']),[]).append(v['ticker'])
def frame(tag,per,un='USD'):
    for k in range(4):
        r=requests.get(f'https://data.sec.gov/api/xbrl/frames/us-gaap/{tag}/{un}/{per}.json',headers=H,timeout=90)
        if r.status_code==200: return {str(x['cik']):x['val'] for x in r.json()['data']}
        time.sleep(1.5)
    return {}
eq={}; 
for p in ('CY2010Q4I','CY2011Q4I','CY2011Q2I'):
    for tag in ('StockholdersEquity','StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'):
        for c,v in frame(tag,p).items(): eq.setdefault(c,v)
rev={}
for p in ('CY2011','CY2010'):
    for tag in ('Revenues','SalesRevenueNet','SalesRevenueGoodsNet'):
        for c,v in frame(tag,p).items(): rev[c]=max(rev.get(c,0),v)
print(len(eq),len(rev))
L=[]
for c,vs in F.items():
    z=[x for x in vs if '2010-12-01'<=x[0]<='2011-12-31' and x[1] and x[1]>0]
    if not z: continue
    z.sort(key=lambda x:x[0]); v=z[-1][1]; e=eq.get(c); r=rev.get(c)
    ref=max([abs(q) for q in (e,r) if q] or [0])
    k=1
    while ref and v/k>60*ref and k<1e10: k*=1000          # cifras cargadas con miles o millones de más
    while v/k>600e9: k*=1000
    L.append((c,z[-1][2],v/k,z[-1][0],k,ref))
L.sort(key=lambda x:-x[2])
top=[x for x in L if x[5]>0][:700]
vivos=[(c,n,f,T[c]) for c,n,f,_,_,_ in top if c in T]; muertos=[(c,n,f) for c,n,f,_,_,_ in top if c not in T]
print('700 más grandes; con símbolo hoy',len(vivos),'sin símbolo',len(muertos)); print('la más chica',top[-1][:3])
print([m[1] for m in muertos[:60]])
json.dump({'vivos':vivos,'muertos':muertos},open('universo.json','w'))
