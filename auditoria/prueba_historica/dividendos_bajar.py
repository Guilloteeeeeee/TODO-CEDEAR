import json,requests,time,sys
from concurrent.futures import ThreadPoolExecutor
S=sys.argv[1]; H={'User-Agent':'TodoCedears finanzas.medicos@gmail.com'}
T={v['ticker']:v['cik_str'] for v in json.load(open('data/sec_company_tickers.json')).values()}
R=list(json.load(open('data/score_dividendo.json'))['datos'])
W={'div':['PaymentsOfDividendsCommonStock','PaymentsOfDividends','PaymentsOfOrdinaryDividends','DividendsCommonStockCash'],'ni':['NetIncomeLoss','ProfitLoss'],'ocf':['NetCashProvidedByUsedInOperatingActivities','NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'],'capex':['PaymentsToAcquirePropertyPlantAndEquipment','PaymentsToAcquireProductiveAssets'],'op':['OperatingIncomeLoss'],'int':['InterestExpense','InterestExpenseNonoperating','InterestExpenseDebt','InterestPaidNet','InterestPaid'],'da':['DepreciationDepletionAndAmortization','DepreciationAmortizationAndAccretionNet','DepreciationAndAmortization'],'rev':['RevenueFromContractWithCustomerExcludingAssessedTax','Revenues','SalesRevenueNet']}
def f(t):
    for k in range(3):
        try:
            r=requests.get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{T[t]:010d}.json',headers=H,timeout=60)
            if r.status_code==200:
                u=r.json()['facts'].get('us-gaap') or {}
                o={n:{x:[(y.get('start'),y['end'],y['val'],y['filed']) for y in (u[x]['units'].get('USD') or []) if y['end']>='2015'] for x in cs if x in u} for n,cs in W.items()}
                o['dps']={x:[(y.get('start'),y['end'],y['val'],y['filed']) for y in (u[x]['units'].get('USD/shares') or [])] for x in('CommonStockDividendsPerShareDeclared','CommonStockDividendsPerShareCashPaid') if x in u}
                return t,o
            if r.status_code==404: return t,None
        except Exception: pass
        time.sleep(2)
    return t,None
with ThreadPoolExecutor(4) as ex: D={t:o for t,o in ex.map(f,[t for t in R if t in T]) if o}
json.dump(D,open(S+'/dv/sec.json','w')); print(len(D),sum(1 for o in D.values() if o['div']),sum(1 for o in D.values() if o['dps']))
