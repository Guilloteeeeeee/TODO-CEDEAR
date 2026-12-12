"""Diagnóstico (08/12/2026): Yahoo dejó de traer la ganancia por acción diluida y las acciones promedio en los estados.
Muestra qué filas trae hoy yfinance para KO y JPM. No cambia ningún archivo. Mandá a Claude el archivo diagnostico_eps.txt."""
import sys
import yfinance as yf

out = [f"yfinance {yf.__version__} · Python {sys.version.split()[0]}"]
for t in ("KO", "JPM"):
    tk = yf.Ticker(t)
    for nombre in ("income_stmt", "quarterly_income_stmt", "ttm_income_stmt"):
        try:
            df = getattr(tk, nombre)
            filas = [str(i) for i in df.index] if df is not None else []
            claves = [f for f in filas if any(p in f.lower() for p in ("eps", "share", "acci"))]
            out.append(f"{t} {nombre}: {len(filas)} filas; con EPS o acciones: {claves}")
        except Exception as e:  # noqa: BLE001
            out.append(f"{t} {nombre}: error {e}")
    try:
        df = tk.get_income_stmt(pretty=False)
        out.append(f"{t} get_income_stmt(pretty=False): {[str(i) for i in df.index if 'EPS' in str(i) or 'Share' in str(i)]}")
    except Exception as e:  # noqa: BLE001
        out.append(f"{t} get_income_stmt: error {e}")
open("diagnostico_eps.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
