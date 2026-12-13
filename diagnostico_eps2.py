"""Diagnóstico 2 (12/12/2026): ¿dónde quedó la ganancia por acción en Yahoo? Revisa otras partes de yfinance para KO, JPM, NVS y HSBC.
No cambia ningún archivo de la app. Mandá a Claude el archivo diagnostico_eps2.txt."""
import sys
import yfinance as yf

out = [f"yfinance {yf.__version__} · Python {sys.version.split()[0]}"]
CLAVES = ("eps", "share", "stockholders", "net income")
for t in ("KO", "JPM", "NVS", "HSBC"):
    tk = yf.Ticker(t)
    out.append(f"===== {t}")
    try:
        inf = tk.info or {}
        out.append("info: " + ", ".join(f"{k}={inf.get(k)}" for k in ("trailingEps", "forwardEps", "epsTrailingTwelveMonths", "sharesOutstanding",
                                                                     "impliedSharesOutstanding", "netIncomeToCommon", "financialCurrency", "currency")))
    except Exception as e:  # noqa: BLE001
        out.append(f"info: error {e}")
    for nombre in ("income_stmt", "ttm_income_stmt", "balance_sheet", "quarterly_balance_sheet"):
        try:
            df = getattr(tk, nombre)
            filas = [str(i) for i in df.index] if df is not None else []
            sel = [f for f in filas if any(p in f.lower() for p in CLAVES)]
            out.append(f"{nombre}: {len(filas)} filas; {sel}")
            if sel and nombre in ("income_stmt", "ttm_income_stmt"):
                out.append("   primera columna: " + "; ".join(f"{f}={df.loc[f].iloc[0]}" for f in sel))
        except Exception as e:  # noqa: BLE001
            out.append(f"{nombre}: error {e}")
    for nombre in ("earnings_history", "eps_trend"):
        try:
            df = getattr(tk, nombre)
            out.append(f"{nombre}:\n{df.head(4).to_string() if df is not None and len(df) else 'vacío'}")
        except Exception as e:  # noqa: BLE001
            out.append(f"{nombre}: error {e}")
open("diagnostico_eps2.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
