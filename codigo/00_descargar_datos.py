"""00 - Descarga de datos públicos (Yahoo Finance) para la E2 - Nugget FC (FIN443).

SE CORRE UNA SOLA VEZ, en un computador con internet. NO es parte de `python codigo/main.py`. OJO: sobrescribe
datos/yahoo/; los datos del repositorio son los que se descargaron el 27-11-2026 y con ellos se reproducen las cifras.
main.py solo lee lo que este script dejó en datos/ (así el proyecto corre sin internet en otro computador).

Qué hace
  1. Lee datos/tickers_yahoo.csv (nemo de la Bolsa -> uno o más tickers candidatos de Yahoo).
  2. Para cada candidato baja el historial diario 2017-01-02 a 2026-11-26 SIN ajustar
     (Open, High, Low, Close, Adj Close, Volume, Dividends, Stock Splits) y lo guarda tal cual en
     datos/yahoo/acciones/<NEMO>__<TICKER>.csv. Baja TODOS los candidatos con datos (no elige: eso
     se decide y se documenta en la PARTE 2 de main.py).
  3. Baja los índices (^IPSA y alternativas) a datos/yahoo/indices/.
  4. Escribe datos/yahoo/_log_descarga.csv (qué se bajó, cuántas filas, desde/hasta, fecha y hora,
     versión de yfinance) e imprime un resumen.

Cómo correrlo (Spyder o terminal, desde cualquier carpeta):
  - Una vez: en la consola de Spyder escribir  !pip install --upgrade yfinance
  - Abrir este archivo en Spyder y apretar F5 (o: python codigo/00_descargar_datos.py)
  - Demora ~3-6 minutos (hay pausas entre tickers para que Yahoo no bloquee).
"""
import sys
import time
import datetime as dt
from pathlib import Path

import pandas as pd
import yfinance as yf

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "datos"
DIR_ACC = DATOS / "yahoo" / "acciones"
DIR_IDX = DATOS / "yahoo" / "indices"
INICIO = "2017-01-02"
FIN_EXCLUSIVO = "2026-11-27"          # Yahoo excluye la fecha final: así entra el 26-11-2026
PAUSA_S = 1.5                         # pausa entre descargas
INTENTOS = 4
INDICES = ["^IPSA", "IPSA.SN", "^SPIPSA", "SP-IPSA.SN", "SPCLXIPSA.SN", "MXIPSAGC.SN", "MXIPSAPC.SN",
           "CFMITNIPSA.SN", "CFIETFIPSA.SN"]   # índices y ETF locales que replican el IPSA (alternativas)
SOLO_INDICES = False  # True: baja SOLO los índices (se usó así en la segunda descarga, para no sobrescribir las acciones)
COLUMNAS = ["Open", "High", "Low", "Close", "Adj Close", "Volume", "Dividends", "Stock Splits"]


def bajar(ticker):
    """Devuelve un DataFrame diario sin ajustar (o vacío si Yahoo no tiene datos). Reintenta si Yahoo limita."""
    for intento in range(1, INTENTOS + 1):
        try:
            df = yf.download(ticker, start=INICIO, end=FIN_EXCLUSIVO, interval="1d",
                             auto_adjust=False, actions=True, progress=False, threads=False)
            if isinstance(df.columns, pd.MultiIndex):          # yfinance nuevo: columnas (campo, ticker)
                df.columns = df.columns.get_level_values(0)
            if df.empty:                                       # 2do intento: todo el historial disponible
                df = yf.download(ticker, period="max", interval="1d", auto_adjust=False, actions=True,
                                 progress=False, threads=False)
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)
                if df.empty:
                    return df
                df.index = pd.to_datetime(df.index)
                if df.index.tz is not None:
                    df.index = df.index.tz_localize(None)
                df = df[(df.index >= INICIO) & (df.index < FIN_EXCLUSIVO)]
                if df.empty:
                    return df
            if "Adj Close" not in df.columns:                  # algunas versiones no lo traen en download
                h = yf.Ticker(ticker).history(start=INICIO, end=FIN_EXCLUSIVO, auto_adjust=False, actions=True)
                if "Adj Close" in h.columns:
                    h.index = pd.to_datetime(h.index).tz_localize(None)
                    df["Adj Close"] = h["Adj Close"].reindex(df.index)
            for c in ("Dividends", "Stock Splits"):
                if c not in df.columns:
                    df[c] = 0.0
            df.index = pd.to_datetime(df.index)
            if df.index.tz is not None:
                df.index = df.index.tz_localize(None)
            df.index = df.index.normalize()
            df.index.name = "Date"
            return df[[c for c in COLUMNAS if c in df.columns]]
        except Exception as e:                                  # p. ej. YFRateLimitError / Too Many Requests
            espera = 20 * intento
            print(f"    {ticker}: intento {intento}/{INTENTOS} falló ({type(e).__name__}: {str(e)[:80]}). Espero {espera} s")
            time.sleep(espera)
    return pd.DataFrame()


def registrar(log, tipo, nemo, ticker, df, archivo):
    fila = {"tipo": tipo, "nemo": nemo, "ticker_yahoo": ticker, "archivo": archivo,
            "filas": len(df), "desde": "", "hasta": "", "tiene_adj_close": False,
            "n_dividendos": 0, "n_splits": 0, "pct_volumen_cero": ""}
    if len(df):
        fila.update(desde=df.index.min().date(), hasta=df.index.max().date(),
                    tiene_adj_close="Adj Close" in df.columns,
                    n_dividendos=int((df.get("Dividends", 0) > 0).sum()),
                    n_splits=int((df.get("Stock Splits", 0) > 0).sum()),
                    pct_volumen_cero=round(100 * float((df["Volume"] == 0).mean()), 1) if "Volume" in df else "")
    log.append(fila)
    estado = f"{fila['filas']:>5} filas  {fila['desde']} a {fila['hasta']}" if len(df) else "SIN DATOS"
    print(f"  {nemo:<12} {ticker:<16} {estado}")


def main():
    DIR_ACC.mkdir(parents=True, exist_ok=True)
    DIR_IDX.mkdir(parents=True, exist_ok=True)
    mapa = pd.read_csv(DATOS / "tickers_yahoo.csv", dtype=str).fillna("")
    log = []
    ahora = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    print("=" * 78)
    print(f"DESCARGA YAHOO FINANCE  {INICIO} a {FIN_EXCLUSIVO} (exclusivo)  | yfinance {yf.__version__} | {ahora}")
    print("=" * 78)
    print("Acciones (nemo, ticker candidato, resultado):" if not SOLO_INDICES else "Acciones: se omiten (SOLO_INDICES = True)")
    for _, r in ([] if SOLO_INDICES else mapa.iterrows()):
        for tk in [t.strip() for t in r["candidatos_yahoo"].split("|") if t.strip()]:
            df = bajar(tk)
            archivo = f"{r['nemo'].replace(' ', '_')}__{tk}.csv"
            if len(df):
                df.to_csv(DIR_ACC / archivo)
            registrar(log, "accion", r["nemo"], tk, df, archivo if len(df) else "")
            time.sleep(PAUSA_S)
    print("\nÍndices:")
    for tk in INDICES:
        df = bajar(tk)
        archivo = tk.replace("^", "IDX_") + ".csv"
        if len(df):
            df.to_csv(DIR_IDX / archivo)
        registrar(log, "indice", tk, tk, df, archivo if len(df) else "")
        time.sleep(PAUSA_S)

    lg = pd.DataFrame(log)
    lg["descargado"] = ahora
    lg["yfinance"] = yf.__version__
    lg["python"] = sys.version.split()[0]
    nombre_log = "_log_descarga_indices.csv" if SOLO_INDICES else "_log_descarga.csv"
    lg.to_csv(DATOS / "yahoo" / nombre_log, index=False)

    print("\n" + "=" * 78)
    if not SOLO_INDICES:
        con = lg[lg.tipo == "accion"].groupby("nemo")["filas"].max()
        print(f"RESUMEN: {int((con > 0).sum())} de {len(con)} acciones con datos")
        sin = sorted(con[con == 0].index)
        print("Acciones SIN datos en Yahoo:", ", ".join(sin) if sin else "ninguna")
    print(f"Índices con datos: {int((lg[lg.tipo == 'indice'].filas > 0).sum())} de {len(INDICES)}")
    print(f"Log: datos/yahoo/{nombre_log}  |  Archivos: datos/yahoo/acciones/ y datos/yahoo/indices/")
    print("Listo. Avísale a Claude para auditar (F4).")


if __name__ == "__main__":
    main()
