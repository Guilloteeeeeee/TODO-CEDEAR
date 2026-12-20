"""Diagnóstico (13/12/2026): qué filas de ventas trae hoy yfinance.
La página de Yahoo muestra bien las ventas (PM 40.650 millones en 2025), pero la bajada trajo otro número
(PM 93.859). Sospecha: no viene «Total Revenue» y la app usa «Operating Revenue».
No cambia ningún archivo. Mandá a Claude el archivo diagnostico_ventas.txt."""
import sys
import yfinance as yf

TICKERS = ("PM", "NIO", "V", "DAL", "NVO", "KO", "MO")
out = [f"yfinance {yf.__version__} · Python {sys.version.split()[0]}"]


def filas_ventas(df):
    if df is None or getattr(df, "empty", True):
        return "vacío"
    res = []
    for i in df.index:
        if "revenue" in str(i).lower() or "sales" in str(i).lower():
            vals = []
            for c in list(df.columns)[:3]:
                v = df.loc[i, c]
                try:
                    vals.append(f"{str(c)[:10]}={float(v) / 1e6:,.0f}M")
                except Exception:  # noqa: BLE001
                    vals.append(f"{str(c)[:10]}={v}")
            res.append(f"{i}: {', '.join(vals)}")
    return " | ".join(res) or "ninguna fila de ventas"


for t in TICKERS:
    tk = yf.Ticker(t)
    for nombre in ("income_stmt", "ttm_income_stmt", "quarterly_income_stmt"):
        try:
            out.append(f"{t} {nombre}: {filas_ventas(getattr(tk, nombre))}")
        except Exception as e:  # noqa: BLE001
            out.append(f"{t} {nombre}: error {e}")
    try:
        out.append(f"{t} get_income_stmt(pretty=False): {filas_ventas(tk.get_income_stmt(pretty=False))}")
    except Exception as e:  # noqa: BLE001
        out.append(f"{t} get_income_stmt: error {e}")
    try:
        info = tk.info or {}
        out.append(f"{t} info totalRevenue: {info.get('totalRevenue')}")
    except Exception as e:  # noqa: BLE001
        out.append(f"{t} info: error {e}")
    out.append("")

open("diagnostico_ventas.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
