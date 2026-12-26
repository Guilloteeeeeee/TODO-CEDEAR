import json,sys,os
sys.path.insert(0,'.')
import calibrar_dividendo as C
from data import historico as H, paquetes_yahoo
def todo():
    cache={r['ticker']:r for r in json.load(open('data/cache_datos.json'))['data']}
    P=paquetes_yahoo.cargar()[0]
    estim=json.load(open('data/estimaciones_analistas.json'))['datos']
    pagan=[t for t,x in cache.items() if (x.get('annual_dividend') or 0)>0]
    return cache,P,C.calcular_todo(pagan,cache,P,H.leer('estados.json',{}),H.leer('splits.json',{}),H.leer('dividendos.json',{}),H.leer('precios_mensuales.json',{}),estim)
if __name__=='__main__':
    c,P,r=todo(); json.dump({t:{k:v for k,v in x.items() if k in('v4','historial','fuente_historial','anios_estados')} for t,x in r.items()},open(sys.argv[1]+'/dv/v4.json','w'),default=str)
    s=json.load(open('data/score_dividendo.json'))['datos']
    dif=[(t,s.get(t,{}).get('score'),x['v4'].get('score')) for t,x in r.items() if s.get(t,{}).get('score')!=x['v4'].get('score')]; print(len(r),'distintos a lo publicado',dif); print('en json y no pagan',[t for t in s if t not in r])
    print(json.dumps(r['KO']['v4'],ensure_ascii=False)[:3000])
