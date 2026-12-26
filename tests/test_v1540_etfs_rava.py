"""v1.5.40: los ETFs de la lista de Rava que no tienen CEDEAR (acceso: solo por mesa del broker). Eran 30; el de India (INDA) lo tiene desde el 30/11/2026."""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ok = mal = 0
def chk(c, m):
    global ok, mal
    if c: ok += 1
    else: mal += 1; print("MAL:", m)
NUEVOS = "EIDO EWG EWH EWQ EWT EWU EWW EZA EZU MCHI VWO FXA FXB FXC FXE FXF FXY UUP BNO CPER DBC PALL PPLT UNG BITO BITQ ETHE FBTC GBTC".split()
import data.etfs as E
from ui import etf_iconos, etfs as UE
d = E.cargar(); pt = {e["ticker"]: e for e in d}
chk(len(d) == 101 and len(set(pt)) == 101, f"101 ETFs sin repetir ({len(d)})")
for t in NUEVOS:
    e = pt.get(t)
    chk(e is not None, f"{t} cargado")
    if not e: continue
    chk(e["acceso"] == "Solo por mesa del broker", f"{t}: acceso")
    chk(not e["ratio"], f"{t}: sin ratio (no tiene CEDEAR)")
    nom = e["icono"].replace("svg:", "")
    chk(nom in etf_iconos.ICONOS or nom in ("bitcoin", "ethereum"), f"{t}: icono existe")
    chk(e["categoria"] and e["descripcion"] and e["nombre"] and e["gestor"], f"{t}: campos básicos")
chk(sum(1 for e in d if e["acceso"] == "CEDEAR") == 72, "72 con CEDEAR: los 66 de antes, los 5 de la tanda 4 (QLD, SSO, CQQQ, XSMO, IGPT) e INDA")
chk(all(pt[t]["acceso"] == "CEDEAR" and pt[t]["ratio"] for t in "QLD SSO CQQQ XSMO IGPT INDA".split()) and str(pt["QLD"]["ratio"]).startswith("15") and str(pt["SSO"]["ratio"]).startswith("15"),
    "los 6 nuevos con su ratio (QLD y SSO 15:1, Guille)")
chk({pt[t]["categoria"] for t in "FXA FXB FXC FXE FXF FXY UUP".split()} == {"Monedas"}, "monedas en categoría Monedas")
chk(all(t in UE.SIN_PAISES for t in "FXA UUP BNO CPER DBC PALL PPLT UNG BITO ETHE FBTC GBTC".split()), "sin torta de países donde no hay empresas")
chk(pt["EWG"]["pais"] == "Alemania" and pt["EWT"]["pais"] == "Taiwán", "país único")
print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
