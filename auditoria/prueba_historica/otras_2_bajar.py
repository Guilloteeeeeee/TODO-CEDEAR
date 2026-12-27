# Balances de la SEC (primera presentación), precios mensuales de Yahoo y rubro de cada empresa
# Uso (desde la carpeta de la app): python auditoria/prueba_historica/otras_2_bajar.py CARPETA   (CARPETA = donde se guardan los datos; ver LEEME.md)
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); RAIZ=os.path.abspath(os.getcwd()); os.chdir(sys.argv[1])
import json,requests,time
from concurrent.futures import ThreadPoolExecutor
H={'User-Agent':'TodoCedears app'}
T={v['ticker']:v['cik_str'] for v in json.load(open(RAIZ+'/data/sec_company_tickers.json')).values()}
app=[r['ticker'] for r in json.load(open(RAIZ+'/data/cache_datos.json'))['data'] if r['ticker'] in T]
U=json.load(open('universo.json'))
L={}                                        # símbolo -> CIK
for t in app: L[t]=T[t]
for c,n,f,tk in U['vivos']:
    com=[x for x in tk if '-P' not in x and not (len(x)==5 and x[-1] in 'PQWU')] or tk
    if not any(x in L for x in tk): L[sorted(com,key=len)[0] if tk[0] not in com else tk[0]]=int(c)
print(len(L),'empresas')
W={'ni':['NetIncomeLoss','NetIncomeLossAvailableToCommonStockholdersBasic','ProfitLoss'],
 'ocf':['NetCashProvidedByUsedInOperatingActivities','NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'],
 'capex':['PaymentsToAcquirePropertyPlantAndEquipment','PaymentsToAcquireProductiveAssets','PaymentsToAcquireOtherPropertyPlantAndEquipment','PaymentsForCapitalImprovements'],
 'op':['OperatingIncomeLoss'],'da':['DepreciationDepletionAndAmortization','DepreciationAmortizationAndAccretionNet','DepreciationAndAmortization'],
 'rev':['RevenueFromContractWithCustomerExcludingAssessedTax','Revenues','SalesRevenueNet','SalesRevenueGoodsNet','RevenueFromContractWithCustomerIncludingAssessedTax'],
 'eq':['StockholdersEquity','StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'],'as':['Assets'],
 'cash':['CashAndCashEquivalentsAtCarryingValue','CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents'],'sti':['ShortTermInvestments','MarketableSecuritiesCurrent','AvailableForSaleSecuritiesCurrent'],
 'ltd':['LongTermDebt','LongTermDebtNoncurrent','LongTermDebtAndCapitalLeaseObligations'],'std':['DebtCurrent','LongTermDebtCurrent','ShortTermBorrowings','CommercialPaper'],
 'gp':['GrossProfit'],'cogs':['CostOfGoodsAndServicesSold','CostOfRevenue','CostOfGoodsSold','CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization'],
 'int':['InterestExpense','InterestExpenseDebt'],'tax':['IncomeTaxExpenseBenefit'],
 'pbt':['IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest','IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments'],
 'cont':['IncomeLossFromContinuingOperations','IncomeLossFromContinuingOperationsIncludingPortionAttributableToNoncontrollingInterest'],
 'div':['PaymentsOfDividendsCommonStock','PaymentsOfDividends'],'rec':['PaymentsForRepurchaseOfCommonStock'],'cl':['LiabilitiesCurrent'],'ca':['AssetsCurrent']}
def f(t):
    for k in range(4):
        try:
            r=requests.get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{L[t]:010d}.json',headers=H,timeout=90)
            if r.status_code==200:
                g=r.json()['facts']; u=g.get('us-gaap') or {}; o={}
                for n,cs in W.items():
                    o[n]={x:[(y.get('start'),y['end'],y['val'],y['filed']) for y in (u[x]['units'].get('USD') or []) if y['form'] in('10-K','10-K/A','10-KT','10-K405')] for x in cs if x in u}
                sh=(g.get('dei') or {}).get('EntityCommonStockSharesOutstanding') or {}
                o['sh']=[(y['end'],y['val'],y['filed'],y.get('accn')) for y in (sh.get('units') or {}).get('shares',[])]
                w=u.get('WeightedAverageNumberOfDilutedSharesOutstanding') or {}
                o['wsh']=[(y.get('start'),y['end'],y['val'],y['filed']) for y in (w.get('units') or {}).get('shares',[]) if y['form'].startswith('10-K')]
                so=u.get('CommonStockSharesOutstanding') or {}
                o['cso']=[(y['end'],y['val'],y['filed']) for y in (so.get('units') or {}).get('shares',[]) if y['form'].startswith('10-K')]
                return t,o
            if r.status_code==404: return t,None
        except Exception as e: pass
        time.sleep(2)
    return t,None
t0=time.time()
with ThreadPoolExecutor(5) as ex: D={t:o for t,o in ex.map(f,list(L)) if o and o['ni']}
json.dump(D,open('sec2.json','w')); print('SEC',len(D),round(time.time()-t0),'s')
def g(t):
    for k in range(5):
        try:
            r=requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1199145600&period2=1798761600&interval=1mo&events=split',headers={'User-Agent':'Mozilla/5.0'},timeout=30)
            if r.status_code==200:
                x=r.json()['chart']['result'][0]; i=x['indicators']
                return t,{'t':x['timestamp'],'c':i['quote'][0]['close'],'a':i['adjclose'][0]['adjclose'],'s':[(v['date'],v['numerator']/v['denominator']) for v in ((x.get('events')or{}).get('splits')or{}).values()]}
            if r.status_code==404: return t,None
        except Exception: pass
        time.sleep(2+2*k)
    return t,None
with ThreadPoolExecutor(4) as ex: Q={t:o for t,o in ex.map(g,list(D)+['SPY','RSP']) if o}
json.dump(Q,open('px2.json','w')); print('precios',len(Q),round(time.time()-t0),'s')
json.dump({'app':app,'L':L},open('listas.json','w'))
def rubro(t):
    for k in range(4):
        try:
            r=requests.get(f'https://data.sec.gov/submissions/CIK{L[t]:010d}.json',headers=H,timeout=60)
            if r.status_code==200:
                j=r.json(); return t,{'sic':j.get('sic'),'ds':j.get('sicDescription'),'n':j.get('name')}
        except Exception: pass
        time.sleep(1.5)
    return t,None
with ThreadPoolExecutor(5) as ex: R=dict(ex.map(rubro,list(L)))
json.dump(R,open('sic.json','w')); print(len(R),sum(v is None for v in R.values()))
