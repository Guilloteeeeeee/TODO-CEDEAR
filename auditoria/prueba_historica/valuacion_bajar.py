import json,requests,time,sys
from concurrent.futures import ThreadPoolExecutor
S=sys.argv[1]; H={'User-Agent':'TodoCedears finanzas.medicos@gmail.com'}
T={v['ticker']:v['cik_str'] for v in json.load(open('data/sec_company_tickers.json')).values()}
R=[r['ticker'] for r in json.load(open('data/cache_datos.json'))['data']]
W={'ni':['NetIncomeLoss','NetIncomeLossAvailableToCommonStockholdersBasic','ProfitLoss'],'ocf':['NetCashProvidedByUsedInOperatingActivities','NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'],'capex':['PaymentsToAcquirePropertyPlantAndEquipment','PaymentsToAcquireProductiveAssets'],'op':['OperatingIncomeLoss'],'da':['DepreciationDepletionAndAmortization','DepreciationAmortizationAndAccretionNet','DepreciationAndAmortization'],'rev':['RevenueFromContractWithCustomerExcludingAssessedTax','Revenues','SalesRevenueNet'],'eq':['StockholdersEquity','StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'],'as':['Assets'],'cash':['CashAndCashEquivalentsAtCarryingValue'],'ltd':['LongTermDebt','LongTermDebtNoncurrent'],'gp':['GrossProfit']}
def f(t):
    for k in range(3):
        try:
            r=requests.get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{T[t]:010d}.json',headers=H,timeout=60)
            if r.status_code==200:
                g=r.json()['facts']; u=g.get('us-gaap') or {}; o={}
                for n,cs in W.items():
                    o[n]={x:[(y.get('start'),y['end'],y['val'],y['filed']) for y in (u[x]['units'].get('USD') or []) if y['form'] in('10-K','10-K/A','10-KT')] for x in cs if x in u}
                sh=(g.get('dei') or {}).get('EntityCommonStockSharesOutstanding') or {}
                o['sh']=[(y['end'],y['val'],y['filed']) for y in (sh.get('units') or {}).get('shares',[])]
                w=u.get('WeightedAverageNumberOfDilutedSharesOutstanding') or {}
                o['wsh']=[(y.get('start'),y['end'],y['val'],y['filed']) for y in (w.get('units') or {}).get('shares',[]) if y['form'].startswith('10-K')]
                return t,o
            if r.status_code==404: return t,None
        except Exception: pass
        time.sleep(2)
    return t,None
with ThreadPoolExecutor(4) as ex: D={t:o for t,o in ex.map(f,[t for t in R if t in T]) if o and o['ni']}
json.dump(D,open(S+'/bt/sec.json','w')); print(len(D))
def g(t):
    for k in range(4):
        try:
            r=requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1199145600&period2=1798761600&interval=1mo&events=split',headers={'User-Agent':'Mozilla/5.0'},timeout=30)
            if r.status_code==200:
                x=r.json()['chart']['result'][0]; i=x['indicators']
                return t,{'t':x['timestamp'],'c':i['quote'][0]['close'],'a':i['adjclose'][0]['adjclose'],'s':[(v['date'],v['numerator']/v['denominator']) for v in ((x.get('events')or{}).get('splits')or{}).values()]}
        except Exception: pass
        time.sleep(2+k)
    return t,None
with ThreadPoolExecutor(5) as ex: Q={t:o for t,o in ex.map(g,list(D)+['SPY']) if o}
json.dump(Q,open(S+'/bt/px.json','w')); print(len(Q))
