# La lista «Fundamentales Fuertes» y el cuadro calidad x precio, en las de la app (A) y en las que no están (B)
# Uso (desde la carpeta de la app): python auditoria/prueba_historica/otras_4_lista.py CARPETA   (CARPETA = donde se guardan los datos; ver LEEME.md)
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); RAIZ=os.path.abspath(os.getcwd()); os.chdir(sys.argv[1])
from otras_medidas import *
X=cargar(); X.to_pickle('x1.pkl')
for nom,W in (('A = app',X[X.app]),('B = otras',X[~X.app])):
    for c in('cal','score'): print(nom,c,tercios(W,c,5))
for nom,W in (('A = de la app',X[X.app]),('B = no estan en la app',X[~X.app])):
    W=W.dropna(subset=['score']); G=[('LISTA: buena (2/3) + barata',(W.cq>=1/3)&(W.score>=58)),('buena mitad + barata',(W.cq>=.5)&(W.score>=58)),('muy buena (1/3) + barata',(W.cq>=2/3)&(W.score>=58)),('solo barata',W.score>=58),('solo buena (2/3)',W.cq>=1/3),('solo muy buena (1/3)',W.cq>=2/3),
      ('buena (2/3) + razonable',(W.cq>=1/3)&W.score.between(42,58,inclusive='left')),('buena (2/3) + cara',(W.cq>=1/3)&(W.score<42)),('floja (1/3) + barata',(W.cq<1/3)&(W.score>=58)),('floja (1/3) + cara',(W.cq<1/3)&(W.score<42))]
    for n in(1,3,5): print('\n---',nom,n,'años'); tabla(W,G,n)
