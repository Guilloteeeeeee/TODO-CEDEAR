"""v1.5.123: generar_cache usaba el dato anterior para TODAS las empresas (miraba "precio" y la bajada guarda "precio_actual").
El cache quedó congelado con los datos del 05-08/11/2026 aunque se corriera generar_cache.bat (corrida del 13/12/2026)."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ok = mal = 0
def chk(c, m):
    global ok, mal
    if c: ok += 1
    else: mal += 1; print("MAL:", m)
import data.fetcher as F
orig = F.fetch_ticker_data

# 1) Lo que de verdad devuelve fetch_ticker_data: "precio_actual" (no "precio")
def real(t, m=None):
    if t == "COLGADA":
        time.sleep(3)
    if t == "SIN":
        return {"ticker": t, "precio_actual": None, "error": "Sin datos en Yahoo Finance"}
    return {"ticker": t, "precio_actual": 10.0, "per_actual": 15.0}
F.fetch_ticker_data, F.REQUEST_DELAY = real, 0
viejo = {t: {"ticker": t, "precio_actual": 99.0, "per_actual": 99.0, "fecha_dato": "2026-11-05"} for t in ("KO", "SIN", "COLGADA")}
avisos = []
df, info = F.fetch_all_tickers_seguro(["KO", "SIN", "COLGADA"], tope_seg=1, respaldo=viejo, avisar=avisos.append)
fila = {r["ticker"]: r for r in df.to_dict("records")}
chk(fila["KO"]["precio_actual"] == 10.0 and fila["KO"]["per_actual"] == 15.0, "una empresa bajada hoy se queda con el dato NUEVO (antes volvía el de noviembre)")
chk(not isinstance(fila["KO"].get("fecha_dato"), str), "la empresa nueva no hereda la fecha del dato anterior (generar_cache le pone la de hoy)")
chk(fila["SIN"]["precio_actual"] == 99.0 and fila["COLGADA"]["precio_actual"] == 99.0, "sin precio o colgada: sigue usando su dato anterior")
chk(sorted(info["respaldo"]) == ["COLGADA", "SIN"], "solo las que fallaron figuran con dato anterior")
chk(any("KO" in a and " ok " in a for a in avisos), "en la ventana dice «ok» (antes decía «sin precio» en todas)")
chk(F._tiene_precio({"precio": 9.0}) and not F._tiene_precio(None) and not F._tiene_precio({"precio_actual": None}), "_tiene_precio acepta los dos nombres")
# 24/12/2026: Yahoo contesta una versión incompleta (Eni perdió la regla del negocio que sigue): se pide de nuevo
veces = []
F.fetch_ticker_data = lambda t, m=None: (veces.append(t), {"ticker": t, "precio_actual": 10.0, "per_continuas": len(veces) > 1, "ev_ebitda_familia": "oficial"})[1]
df2, _ = F.fetch_all_tickers_seguro(["E"], respaldo={"E": {"ticker": "E", "precio_actual": 9.0, "per_continuas": True, "ev_ebitda_familia": "oficial"}}, avisar=lambda *a: None)
chk(len(veces) == 2 and bool(df2.iloc[0]["per_continuas"]), f"Eni: la respuesta distinta se pide de nuevo ({len(veces)} veces)")
F.fetch_ticker_data = orig
print(f"OK {ok} MAL {mal}")
sys.exit(1 if mal else 0)
