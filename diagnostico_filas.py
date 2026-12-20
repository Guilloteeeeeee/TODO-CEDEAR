"""Diagnóstico (13/12/2026): qué filas de Yahoo llegan hoy para los rótulos que tienen una fila de reemplazo (como «Total Revenue» /
«Operating Revenue» en las ventas). Sirve para ver si Yahoo dejó de mandar otras filas (EBITDA cambió en unas 200 empresas).
No cambia ningún archivo. Mandá a Claude el archivo diagnostico_filas.txt."""
import sys

import yfinance as yf

from data import yahoo_extra as yx

TICKERS = ("ABBV", "AMZN", "ARM", "KO", "PM", "JPM", "NVDA", "XOM")
FUENTES = {"resultados": "income_stmt", "balance": "balance_sheet", "flujo": "cashflow"}
out = [f"yfinance {yf.__version__} · Python {sys.version.split()[0]}"]
for t in TICKERS:
    tk = yf.Ticker(t)
    for grupo, (fuente, filas) in yx.ESTADOS.items():
        try:
            df = getattr(tk, fuente)
        except Exception as e:  # noqa: BLE001
            out.append(f"{t} {fuente}: error {e}")
            continue
        for rot, claves, _tipo in filas:
            if len(claves) < 2:
                continue
            partes = []
            for k in claves:
                if df is not None and k in df.index:
                    v = df.loc[k].iloc[0]
                    try:
                        partes.append(f"{k} = {float(v) / 1e6:,.0f}M")
                    except Exception:  # noqa: BLE001
                        partes.append(f"{k} = {v}")
                else:
                    partes.append(f"{k} = NO VIENE")
            out.append(f"{t} | {rot} | " + " | ".join(partes))
    out.append("")
open("diagnostico_filas.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
