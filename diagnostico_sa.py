"""Diagnóstico de Stock Analysis (12/12/2026): por qué no llegó la ganancia por acción de las empresas de afuera.
No cambia ningún archivo de la app. Mandá a Claude diagnostico_sa.txt y diagnostico_sa_TM.html."""
import sys
import requests
from data import stockanalysis as SA

out = [f"Python {sys.version.split()[0]} · requests {requests.__version__}"]
s = requests.Session()
for t in ("TM", "ITUB", "KB", "SAN", "KO"):
    url = f"https://stockanalysis.com/stocks/{t.lower()}/financials/?p=annual"
    try:
        r = s.get(url, headers=SA.HEADERS, timeout=20)
        html = r.text or ""
        out.append(f"===== {t}: HTTP {r.status_code}, {len(html)} caracteres, tiene 'EPS': {'EPS' in html}, tiene 'Financials in': {'Financials in' in html},"
                   f" tablas <table>: {html.count('<table')}, legible: {SA._legible(html)}")
        tabla = SA._parse_page(html, ["EPS", "Earnings Per Share"])
        out.append(f"   filas leídas: {list(tabla)[:30]}")
        out.append(f"   leer_eps: {SA.leer_eps(html)}")
        if t == "TM":
            open("diagnostico_sa_TM.html", "w", encoding="utf-8").write(html)
    except Exception as e:  # noqa: BLE001
        out.append(f"===== {t}: error {type(e).__name__}: {e}")
out.append(f"Por la función de la app (fetch_eps_stockanalysis) TM: {SA.fetch_eps_stockanalysis('TM')}")
out.append(f"ULTIMO_ERROR: {SA.ULTIMO_ERROR}")
open("diagnostico_sa.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
