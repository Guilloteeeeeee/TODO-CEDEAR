import json,os,time,requests,yfinance as yf,pandas as pd,pickle
L=json.load(open('/home/claude/screener-cedear/data/sec_company_tickers.json')); CIK={v['ticker']:v['cik_str'] for v in L.values()}
# (madre, separada, fecha, % que era de la madre)
EV=[('MRK','OGN','2021-06-03',1),('JNJ','KVUE','2023-08-23',1),('GE','GEHC','2023-01-04',1),('GE','GEV','2024-04-02',1),('MMM','SOLV','2024-04-01',1),('DHR','VLTO','2023-10-02',1),('IBM','KD','2021-11-04',1),
('EXC','CEG','2022-02-02',1),('LH','FTRE','2023-07-03',1),('XPO','GXO','2021-08-02',1),('XPO','RXO','2022-11-01',1),('FTV','VNT','2020-10-09',1),('BWA','PHIN','2023-07-05',1),('DOV','APY','2018-05-09',1),
('PNR','NVT','2018-05-01',1),('BAX','BXLT','2015-07-01',1),('EBAY','PYPL','2015-07-20',1),('HPQ','HPE','2015-11-02',1),('JCI','ADNT','2016-10-31',1),('DHR','FTV','2016-07-05',1),('XRX','CNDT','2017-01-03',1),
('HWM','AA','2016-11-01',1),('CAG','LW','2016-11-10',1),('VFC','KTB','2019-05-23',1),('MDU','KNF','2023-06-01',1),('MDU','ECG','2024-11-01',1),('WDC','SNDK','2025-02-24',1),('DTE','DTM','2021-07-01',1),
('J','AMTM','2024-09-30',1),('BIIB','BIVV','2017-02-02',1),('TGNA','CARS','2017-06-01',1),('MET','BHF','2017-08-07',1),('BDX','EMBC','2022-04-01',1),('ZBH','ZIMV','2022-03-01',1),('LLY','ELAN','2019-03-11',1),
('HLT','PK','2017-01-04',1),('TNL','WH','2018-06-01',1),('ABT','ABBV','2013-01-02',1),('COP','PSX','2012-05-01',1),('ADP','CDK','2014-10-01',1),('NVS','ALC','2019-04-09',1),('LEN','MRP','2025-02-07',1),('HOLX','x','2020-01-01',1)]
s=requests.Session(); s.headers['User-Agent']='TodoCedears research'
def sec(t):
    p=f'sec/{t}.json'
    if os.path.exists(p): return
    c=CIK.get(t)
    if not c: print('sin CIK',t); return
    r=s.get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json',timeout=60); print(t,r.status_code,len(r.content))
    if r.ok: open(p,'wb').write(r.content)
    time.sleep(.3)
P={}
for t in sorted({x for e in EV for x in e[:2] if x!='x'}):
    sec(t)
    try:
        h=yf.Ticker(t).history(start='2011-06-01',auto_adjust=False,actions=True); P[t]=(h['Close'],h['Stock Splits'][h['Stock Splits']>0]); 
        if h.empty: print('sin precio',t)
    except Exception as e: print(t,'precio',e)
pickle.dump((EV,P),open('precios.pkl','wb'))
