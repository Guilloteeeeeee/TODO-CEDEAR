"""28/12/2026. Controles de panel_4 (aparato calibrado): sorteo del pronóstico entre empresas de la misma fecha y sector, tres empresas a mano y promedio simple contra otros pesos. Uso: python auditoria/prueba_historica/panel_7.py CARPETA_CICLO"""
import sys,os,io,contextlib; sys.dont_write_bytecode=True
sys.path[:0]=['auditoria/pronosticos','auditoria/prueba_historica','.']; C=os.path.abspath(sys.argv[1]); import numpy as np,pandas as pd,datetime as dt
with contextlib.redirect_stdout(io.StringIO()): import panel_4 as P
from panel_3 import L
X=pd.read_pickle(C+'/con_analistas.pkl'); X=X[X.v1.notna()].reset_index(drop=True); t=L(X.v1); gm=(X.p_arboles_ni/X.ni-1).clip(-.95,2); ac=lambda s:100*(L(s)==t).mean(); rng=np.random.default_rng(4)
print('app',round(ac(X.s_app),1),{f'{int(100*w)} % analistas':round(ac(P.nota(X,P.cambio(X,w*X.g+(1-w)*gm))),1) for w in(0,.25,.5,.67,.75,1)})
for n,g in(('analistas',X.g),('juntos',(X.g+gm)/2)):
    for cl in(['f'],['f','sector']): R=[ac(P.nota(X,P.cambio(X,g.groupby([X[c] for c in cl]).transform(lambda s:rng.permutation(s.values))))) for _ in range(30)]; print('sorteado dentro de',cl,n,round(np.mean(R),1),round(min(R),1),round(max(R),1))
for q,f in(('CVX',dt.date(2022,6,30)),('MU',dt.date(2023,6,30)),('PG',dt.date(2024,6,30))):
    r=X[(X.t==q)&(X.f==f)]; print(r[['t','f','e','cap','ni','ni1','fcf','eb','g','p_arboles_ni','med_ni','med_fcf','med_eb','s_app','s_analistas','s_juntos','v1']].round(3).to_dict('records'))
