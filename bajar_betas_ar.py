"""
v1.5.92: baja de Yahoo Finance el beta de las acciones argentinas que tienen ADR en Nueva York (PAMP -> PAM, YPFD -> YPF, TGSU2 -> TGS...), para que
«Evalúa tu Portfolio» pueda calcular el beta de esas posiciones. Se guarda en data/betas_ar.json. NO cambia nada más.

El beta de Yahoo es el del ADR en dólares contra el S&P 500 (5 años, mensual). Las acciones argentinas SIN ADR (ALUA, ECOG, COME...) no tienen un beta
comparable (cotizan solo en pesos) y quedan afuera del cálculo, como hasta ahora.

Uso (desde la carpeta del proyecto):
    python bajar_betas_ar.py
"""
import datetime
import json
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RUTA = os.path.join(AQUI, "data", "betas_ar.json")

# Ticker local de BYMA -> ADR en Nueva York (misma empresa)
ADR = {"GGAL": "GGAL", "BMA": "BMA", "BBAR": "BBAR", "SUPV": "SUPV", "YPFD": "YPF", "TGSU2": "TGS", "PAMP": "PAM", "CEPU": "CEPU", "EDN": "EDN",
       "LOMA": "LOMA", "TECO2": "TEO", "IRSA": "IRS", "CRES": "CRESY", "BYMA": None, "TGNO4": None, "TRAN": None, "ALUA": None, "TXAR": None}
PAUSA_S = 2.0


def main():
    import yfinance as yf
    datos = {}
    fecha = datetime.datetime.now().strftime("%d/%m/%Y")
    for local, adr in ADR.items():
        if not adr:
            continue
        try:
            info = yf.Ticker(adr).info or {}
            b = info.get("beta")
            if isinstance(b, (int, float)):
                datos[local] = {"adr": adr, "beta": round(float(b), 3)}
                print(f"  {local} ({adr}): beta {b:.2f}")
            else:
                print(f"  {local} ({adr}): Yahoo no informa beta")
        except Exception as ex:  # noqa: BLE001
            print(f"  {local} ({adr}): no se pudo bajar ({ex})")
        time.sleep(PAUSA_S)
    with open(RUTA, "w", encoding="utf-8") as f:
        json.dump({"fecha": fecha, "fuente": "Yahoo Finance (beta del ADR, 5 años mensual contra el S&P 500)", "datos": datos}, f, ensure_ascii=False, indent=1)
    print(f"Listo: {len(datos)} betas en data/betas_ar.json. Pasame ese archivo.")


if __name__ == "__main__":
    main()
