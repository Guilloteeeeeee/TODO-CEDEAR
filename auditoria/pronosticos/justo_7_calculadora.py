# Se corre desde la raíz: python auditoria/pronosticos/justo_7_calculadora.py <carpeta de trabajo, con real/ (lo que baja real_1_bajar.py) y fv/ (salidas)>
import json,sys,subprocess,shutil,os,glob
from openpyxl import load_workbook
S=sys.argv[1]; T={x['t']:x for x in json.load(open(S+'/fv/tabla3.json'))}; d=S+'/fv/calc'; shutil.rmtree(d,ignore_errors=True); os.makedirs(d+'/out')
elegidas=['KLAC','AMD','AVGO','MSFT','AAPL','JPM','O','PLD','HON','FDX','DD','IP','UAL','INTC','RBLX','BA','NIO','XPEV','RKLB','NTRA','TSM','PBR','VALE','TRV','GLNG','UBER','CLS','NVDA','KO','BRK-B','HD','BAK','XRX','NATU3','F','SNAP','EQTL3','WDC','MELI','SPCX','V','ADC','WELL','BIOX','MSTR','ZZZZ']
wb=load_workbook(S+'/fv/comparativa3.xlsx')
for t in elegidas: wb['Probá una empresa']['B3']=t; wb.save(f'{d}/{t}.xlsx')
subprocess.run(['soffice','--headless','--convert-to','xlsx','--outdir',d+'/out']+[f'{d}/{t}.xlsx' for t in elegidas],capture_output=True)
mal=0
for t in elegidas:
    k=load_workbook(f'{d}/out/{t}.xlsx',data_only=True)['Probá una empresa']; f=22; x=T.get(t); g=lambda c:k[f'{c}{f}'].value
    err=[c.coordinate for row in k.iter_rows() for c in row if isinstance(c.value,str) and c.value.startswith('#')]
    if err: print(t,'ERRORES',err[:5])
    if not x or x['tipo']=='valor estimado': print(t,'|',k['B4'].value,'|',k['C3'].value,'|',g('F')); continue
    esp=dict(F=x['fv'],G=x.get('un',x['fv']),H=x.get('fv1',x['fv']),I=x.get('fv5',x['fv']),J=x['s'],K=x.get('s5',x['s']))
    dif={c:(round(g(c),3) if isinstance(g(c),(int,float)) else g(c),round(v,3)) for c,v in esp.items() if not isinstance(g(c),(int,float)) or abs(g(c)-v)>max(.006*abs(v),.06)}
    if dif: mal+=1; print(t,'NO CIERRA',dif)
    else: print(t,'ok',round(g('F'),2),round(g('G'),2),round(g('H'),2),round(g('I'),2),round(g('J'),1),round(g('K'),1),k[f'F{f+2}'].value,'|',k[f'I{f+2}'].value)
print('no cierran',mal)
w=load_workbook(S+'/fv/ver3/comparativa3.xlsx',data_only=True)
for ws in w: print(ws.title,ws.max_row,ws.max_column,'errores',[c.coordinate for row in ws.iter_rows() for c in row if isinstance(c.value,str) and c.value.startswith('#')][:5])
