"""Diagnóstico 3 (12/12/2026): en qué moneda y por qué unidad (acción o ADR) da Yahoo la ganancia por acción de 12 meses (trailingEps)
de las empresas que presentan sus estados en otra moneda. No cambia ningún archivo de la app. Mandá a Claude el archivo diagnostico_eps3.txt."""
import sys
import yfinance as yf

out = [f"yfinance {yf.__version__} · Python {sys.version.split()[0]}"]
for t in ("TM", "TSM", "ITUB", "KB", "UL", "BABA", "SAN", "NGG", "SONY", "HDB"):
    try:
        inf = yf.Ticker(t).info or {}
        out.append(f"{t}: " + ", ".join(f"{k}={inf.get(k)}" for k in ("trailingEps", "epsTrailingTwelveMonths", "financialCurrency", "currency",
                                                                       "netIncomeToCommon", "sharesOutstanding", "impliedSharesOutstanding",
                                                                       "currentPrice", "trailingPE")))
    except Exception as e:  # noqa: BLE001
        out.append(f"{t}: error {e}")
open("diagnostico_eps3.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
