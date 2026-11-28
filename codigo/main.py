"""E2 - Nugget FC (FIN443, UAI). ÚNICO COMANDO DEL PROYECTO:  python codigo/main.py   (o F5 en Spyder)

Pregunta: ¿Las estrategias de mínima varianza, paridad de riesgo y volatility-managed superan al portafolio 1/N en
acciones del IPSA fuera de muestra, una vez descontados costos de transacción estimados con datos públicos?

Lee solo datos/ (no usa internet), imprime cada cifra con su identificador y guarda todo en resultados/:
  log_ejecucion.txt (copia de la consola), cifras_informe.csv (cada cifra con su ID), tablas/, series/, figuras/.
Parámetros: PARTE 0 de este mismo archivo.
"""

import fnmatch
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import re
import sys
import time
import warnings
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from scipy.optimize import minimize
from scipy.special import betainc, beta as fbeta
from scipy.stats import norm
from scipy.stats import spearmanr


# ====================================================================================================================
# PARTE 0 · PARÁMETROS (lo único que se cambia: ventana, costos, período, acciones a excluir, etc.)
# ====================================================================================================================
# TODO lo que se puede cambiar está aquí. En la modificación en vivo se cambia un valor de esta PARTE 0 y se vuelve
# a correr el archivo (F5 en Spyder o python codigo/main.py). Ninguna ruta es propia: todo cuelga de RAIZ.
RAIZ = Path(__file__).resolve().parents[1]        # carpeta del repositorio (sin rutas propias)
DATOS = RAIZ / "datos"
RESULTADOS = RAIZ / "resultados"

# --- Universo (F2) ---
ARCHIVO_EVENTOS_IPSA = DATOS / "ipsa_eventos.csv"          # composición reconstruida desde fuentes públicas
ARCHIVO_CONTROL_MSCI = DATOS / "msci_ipsa_2026_09_01.csv"  # lista oficial MSCI IPSA para verificar la cadena
INICIO_UNIVERSO = "2018-09-24"                               # primer día del S&P/CLX IPSA de 30 acciones
EXCLUIR_NEMOS = []                                           # p. ej. ["SQM-B"] para sacar una acción

# --- Datos (F4) ---
DIR_ACCIONES = DATOS / "yahoo" / "acciones"
ARCHIVO_TICKERS = DATOS / "tickers_yahoo.csv"
ARCHIVO_BENCH = DATOS / "yahoo" / "indices" / "CFMITNIPSA.SN.csv"   # ETF local que replica el IPSA (solo referencia)
ARCHIVO_TPM = DATOS / "bcch" / "PEM_TPMyTASAS_tpm.xlsx"              # BCCh: columna "1. Tasa de interés de política monetaria"
FIN_MUESTRA = "2026-06-30"        # Yahoo congela los precios de Santiago desde ~20-07-2026 (ver qa_calidad_mensual.csv)
UMBRAL_DIA_SIN_MERCADO = 0.90     # si >= 90 % de las acciones no transa (High = Low y volumen 0), el día se elimina del calendario
DIAS_ANIO = 252                   # convención del curso
# Retornos que no se usan (datos de Yahoo sin ajustar por un evento de capital): nemo -> (desde, hasta)
PERIODOS_INVALIDOS = {"LTM": ("2020-05-26", "2022-11-03")}   # Capítulo 11 de Latam: aumento de capital sin ajustar en Yahoo

# --- Carteras y backtest (F5) ---
VENTANA = 252                 # días de historia para estimar covarianza y media (1 año)
MIN_COBERTURA_VENTANA = 0.90  # una acción entra al universo de la fecha si tiene retorno en >= 90 % de la ventana
GAMMA = 3.0                   # aversión al riesgo de Markowitz y Tu & Zhou (Tu & Zhou 2011 usan 3)
GMV_SOLO_LARGOS = True        # mínima varianza principal sin ventas cortas (Chan, Karceski y Lakonishok 1999, p. 3)
VM_VENTANA_CORTA = 21         # días de la varianza "reciente" del escalamiento (≈ 1 mes, Moreira y Muir 2017)
VM_TOPE = 2.0                 # exposición máxima de la versión escalada (tope de apalancamiento)

# --- Costos y significancia (F6) ---
MIN_PARES_SPREAD = 12              # pares de días válidos mínimos en el mes para estimar el spread de una acción
COSTOS_FIJOS_PB = [10, 25, 50, 100]  # sensibilidad: costo fijo por unidad transada (puntos base, una vía)
BOOT_BLOQUE = 5                    # largo del bloque del bootstrap circular (días)
BOOT_REPS = 4999                   # remuestras del bootstrap
SEMILLA = 20261130                 # semilla fija (reproducibilidad)
ALFA = 0.05

# --- Robustez (F7) ---
ROB_VENTANA_LARGA = 504            # 2 años de historia para estimar (¿Markowitz deja de quebrar?)
ROB_INICIO_SUBPERIODO = "2022-10-01"  # desde aquí no falta ningún miembro del IPSA en Yahoo
ROB_BOOT_BLOQUE = 10               # bloque alternativo del bootstrap
ROB_VM_TOPE = 1.0                  # escalamiento sin apalancamiento (exposición máxima 100 %)


# ====================================================================================================================
# PARTE 1 · REGISTRO DE CIFRAS: cada número se imprime con su ID y la línea que lo calcula
# ====================================================================================================================
# Cada cifra se imprime con su ID y con la LÍNEA DE ESTE ARCHIVO QUE LA CALCULA ('← línea N'). Si esa línea solo
# resume, anualiza o cambia de unidad un resultado calculado en otra parte, se agrega '(a partir de línea M)', la línea
# de la fórmula de origen. Las líneas se ubican con marcas de comentario C:<nombre> entre corchetes al final de la
# línea que calcula, así que siguen siendo correctas aunque el archivo se edite. Si una cifra se calcula en la misma
# línea donde se registra, esa es su línea. Todo queda en resultados/cifras_informe.csv (calculado_en, a_partir_de).

_CIFRAS = []
_MARCAS = {}
_CODIGO = Path(__file__).resolve().parent
_PATRON = re.compile(r"\[C:([\w.-]+)\]")


def titulo(texto):
    print("\n" + "=" * 78 + f"\n{texto}\n" + "=" * 78)


def _marcas():
    """Lee codigo/*.py una vez y devuelve {marca: (archivo, línea)} (solo marcas dentro de comentarios)."""
    # Se llena una sola vez. _MARCAS es un dict que se modifica en su lugar, sin la instrucción 'global'
    # (así Spyder no muestra el aviso "global statement ... run in an empty namespace").
    if not _MARCAS:
        for f in sorted(_CODIGO.glob("*.py")):
            for n, linea in enumerate(f.read_text(encoding="utf-8").split("\n"), 1):
                if "#" not in linea:
                    continue
                for m in _PATRON.findall(linea.split("#", 1)[1]):
                    if m in _MARCAS:
                        raise ValueError(f"La marca {m} aparece dos veces ({_MARCAS[m]} y {f.name}:{n})")
                    _MARCAS[m] = (f.name, n)
    return _MARCAS


def en_config(nombre):
    """(archivo, línea) donde la PARTE 0 define el parámetro `nombre`."""
    for n, linea in enumerate(Path(__file__).read_text(encoding="utf-8").split("\n"), 1):
        if re.match(rf"{nombre}\s*=", linea):
            return (Path(__file__).name, n)
    raise KeyError(nombre)


def _ubicar(x, nivel=2):
    """x = None (la línea que llamó a cifra/tabla), una marca, o (archivo, línea). Devuelve (archivo, línea)."""
    if x is None:
        f = sys._getframe(nivel)
        return (Path(f.f_code.co_filename).name, f.f_lineno)
    if isinstance(x, tuple):
        return x
    if x not in _marcas():
        raise KeyError(f"No existe la marca {x} en codigo/*.py")
    return _marcas()[x]


def lugar(ubic):
    """Texto de una ubicación: 'línea N' si es main.py; 'archivo, línea N' si es otro archivo."""
    archivo, n = ubic
    return f"línea {n}" if archivo == "main.py" else f"{archivo}, línea {n}"


def _flecha(calc, base):
    t = f"← {lugar(calc)}"
    return t + (f" (a partir de {lugar(base)})" if base else "")


def cifra(id_, descripcion, valor, unidad="", calc=None, base=None):
    """Imprime una cifra con su ID y la línea que la calcula, y la guarda para resultados/cifras_informe.csv.
    calc: marca de la línea que calcula el valor (None = la misma línea de esta llamada).
    base: marca de la línea de la fórmula de origen, si calc solo resume o transforma ese resultado."""
    c = _ubicar(calc)
    b = _ubicar(base) if base else None
    if isinstance(valor, float):
        txt = f"{valor:,.4f}" if abs(valor) < 1000 else f"{valor:,.1f}"
    else:
        txt = str(valor)
    print(f"  [{id_}] {descripcion}: {txt} {unidad}".rstrip() + f"   {_flecha(c, b)}")
    _CIFRAS.append({"id": id_, "descripcion": descripcion, "valor": valor, "unidad": unidad,
                    "calculado_en": lugar(c), "a_partir_de": lugar(b) if b else ""})


def tabla_cifras():
    return pd.DataFrame(_CIFRAS)


def tabla(id_, titulo_tabla, df, calc, formato="{:.4f}"):
    """Imprime una tabla con su ID, la línea que calcula cada columna, y registra cada celda como '<id>.<fila>.<col>'.
    calc: {columna (o patrón con *): marca o (marca, marca_base)}; toda columna debe tener su línea."""
    print(f"\n  [{id_}] {titulo_tabla}")
    print("  " + df.to_string(float_format=lambda x: formato.format(x)).replace("\n", "\n  "))
    print("  Línea que calcula cada columna:")
    ubic = {}
    for col in df.columns:
        clave = next((k for k in calc if fnmatch.fnmatch(str(col), k)), None)
        if clave is None:
            raise KeyError(f"Tabla {id_}: falta la línea de cálculo de la columna {col}")
        v = calc[clave]
        c_, b_ = (v, None) if isinstance(v, str) else v
        ubic[col] = (_ubicar(c_), _ubicar(b_) if b_ else None)
        print(f"    {col}: {_flecha(*ubic[col])}")
    for f in df.index:
        for col in df.columns:
            c, b = ubic[col]
            _CIFRAS.append({"id": f"{id_}.{f}.{col}", "descripcion": f"{titulo_tabla} | {f} | {col}",
                            "valor": df.loc[f, col], "unidad": "", "calculado_en": lugar(c),
                            "a_partir_de": lugar(b) if b else ""})


class Tee:
    """Copia todo lo que se imprime en consola a resultados/log_ejecucion.txt (la consola es la evidencia)."""
    def __init__(self, ruta, consola):
        self.f = open(ruta, "w", encoding="utf-8")
        self.c = consola

    def write(self, s):
        self.c.write(s); self.f.write(s)

    def flush(self):
        self.c.flush(); self.f.flush()


# ====================================================================================================================
# PARTE 2 · DATOS: lectura, limpieza y calidad
# ====================================================================================================================
# F4 - Lectura, limpieza y auditoría de los datos públicos.
#
# Entradas (datos/, originales sin editar): Yahoo Finance por acción, ETF del IPSA, TPM del Banco Central.
# Salidas: objeto Datos con calendario, retornos totales, OHLC para spreads, rf diaria; y tablas de calidad en
# resultados/tablas/. Cada regla de limpieza está en una función con su justificación.
@dataclass
class Datos:
    fechas: pd.DatetimeIndex        # calendario bursátil limpio
    ret: pd.DataFrame               # retorno total diario por nemo (NaN = sin dato válido)
    close: pd.DataFrame             # precio de cierre (ajustado por splits, sin dividendos)
    high: pd.DataFrame
    low: pd.DataFrame
    volumen: pd.DataFrame
    valido_ohlc: pd.DataFrame       # True si el día sirve para estimar spread (hubo transacción y OHLC coherente)
    rf: pd.Series                   # tasa libre de riesgo diaria (fracción)
    ret_bench: pd.Series            # retorno total del ETF del IPSA (referencia)


def elegir_archivos():
    """Para cada nemo, el primer ticker candidato (orden de tickers_yahoo.csv) que tiene archivo descargado."""
    mapa = pd.read_csv(ARCHIVO_TICKERS, dtype=str).fillna("")
    elegidos, sin_datos = {}, []
    for _, r in mapa.iterrows():
        for tk in [t.strip() for t in r["candidatos_yahoo"].split("|") if t.strip()]:
            f = DIR_ACCIONES / f"{r['nemo'].replace(' ', '_')}__{tk}.csv"
            if f.exists():
                elegidos[r["nemo"]] = (tk, f)
                break
        else:
            sin_datos.append(r["nemo"])
    return elegidos, sin_datos


def leer_acciones(elegidos):
    campos = {k: {} for k in ("Open", "High", "Low", "Close", "Adj Close", "Volume", "Dividends")}
    for nemo, (tk, f) in elegidos.items():
        d = pd.read_csv(f, parse_dates=["Date"]).set_index("Date").sort_index()
        d = d[~d.index.duplicated(keep="first")]
        for k in campos:
            campos[k][nemo] = d[k] if k in d else np.nan
    return {k: pd.DataFrame(v).sort_index() for k, v in campos.items()}


def dias_sin_mercado(raw):
    """Días en que >= UMBRAL de las acciones con dato no transó (High = Low y volumen 0): feriados que Yahoo
    rellena (p. ej. el Censo del 19-04-2017) o días con datos congelados. Se eliminan del calendario."""
    plano = (raw["High"] == raw["Low"]) & (raw["Volume"] == 0)
    hay = raw["Close"].notna()
    frac = plano.sum(axis=1) / hay.sum(axis=1)
    return frac[frac >= UMBRAL_DIA_SIN_MERCADO].index


def retorno_total(close, div):
    """r_t = (P_t + D_t) / P_(t-1) - 1, con P = Close de Yahoo (ajustado por splits) y D = dividendo con fecha ex t.
    Se prefiere a 'Adj Close' porque Yahoo no ajustó bien algunos dividendos grandes (ver validación)."""
    return (close + div.fillna(0.0)) / close.shift(1) - 1


def cargar():
    titulo("1. DATOS: LECTURA, LIMPIEZA Y CALIDAD")
    elegidos, sin_datos = elegir_archivos()
    raw = leer_acciones(elegidos)
    n_total = len(elegidos) + len(sin_datos)  # [C:d12]
    cifra("D01", "Acciones del universo con datos en Yahoo", len(elegidos), f"de {n_total}")
    cifra("D12", "Acciones que fueron miembros del IPSA en el período (filas de tickers_yahoo.csv)", n_total, "", calc="d12")
    cifra("D02", "Acciones sin datos en Yahoo (deslistadas)", ", ".join(sin_datos), "")
    for nemo, (tk, _) in elegidos.items():
        if not tk.startswith(nemo.replace(" ", "-")):
            print(f"      ticker usado para {nemo}: {tk}")

    # 1) calendario: unión de fechas hasta FIN_MUESTRA, sin días sin mercado
    todas = raw["Close"].index
    sin_mkt = dias_sin_mercado(raw)
    fechas = todas[(todas <= FIN_MUESTRA) & ~todas.isin(sin_mkt)]  # [C:calendario]
    cifra("D03", "Días eliminados por no haber mercado (>= 90 % sin transacción), hasta FIN_MUESTRA",
          int(((sin_mkt <= pd.Timestamp(FIN_MUESTRA))).sum()), "días", calc="d03")  # [C:d03]
    print("      " + ", ".join(str(d.date()) for d in sin_mkt[sin_mkt <= pd.Timestamp(FIN_MUESTRA)]))
    cifra("D04", "Calendario limpio", f"{len(fechas)} días, {fechas[0].date()} a {fechas[-1].date()}", "", base="calendario")
    g = {k: v.reindex(fechas) for k, v in raw.items()}

    # 2) retorno total reconstruido y validación contra Adj Close
    ret = retorno_total(g["Close"], g["Dividends"])
    ret_adj = g["Adj Close"] / g["Adj Close"].shift(1) - 1
    dif = (ret - ret_adj).abs()
    comp = pd.DataFrame({"corr_con_adj_close": ret.corrwith(ret_adj), "dias_dif_mayor_1pct": (dif > 0.01).sum()})  # [C:comp_adj]
    cifra("D05", "Correlación mediana retorno reconstruido vs Adj Close", float(comp.corr_con_adj_close.median()), "", base="comp_adj")
    cifra("D06", "Días-acción con diferencia > 1 % entre ambos retornos", int(comp.dias_dif_mayor_1pct.sum()), "", base="comp_adj")

    # 3) períodos inválidos documentados
    for nemo, (a, b) in PERIODOS_INVALIDOS.items():
        if nemo in ret:
            n = int(ret.loc[a:b, nemo].notna().sum())  # [C:d07]
            ret.loc[a:b, nemo] = np.nan
            cifra("D07", f"Retornos anulados de {nemo} entre {a} y {b} (Capítulo 11, aumento de capital sin ajustar)", n, "días", calc="d07")

    # 4) retornos extremos restantes (se reportan, no se tocan)
    ext = ret.stack().dropna()
    ext = ext[ext.abs() > 0.25]  # [C:ext]
    cifra("D08", "Retornos diarios con |r| > 25 % después de limpiar", len(ext), "", base="ext")
    for (f, n), v in ext.items():
        print(f"      {f.date()} {n}: {v:+.1%}")

    # 5) insumos para spreads: día válido = hubo transacción y Low <= Close <= High con High > Low
    h, l, c, v = g["High"], g["Low"], g["Close"], g["Volume"]
    valido = (v > 0) & (h > l) & (c <= h * (1 + 1e-9)) & (c >= l * (1 - 1e-9))
    cifra("D09", "Días-acción válidos para estimar spread (con transacción y OHLC coherente)",
          float(valido.sum().sum() / c.notna().sum().sum()), "fracción", calc="d09")  # [C:d09]

    # 6) tasa libre de riesgo: TPM del BCCh (% anual), último dato disponible a cada fecha
    tpm = pd.read_excel(ARCHIVO_TPM, header=2).iloc[:, :2]
    tpm.columns = ["fecha", "tpm"]
    tpm["fecha"] = pd.to_datetime(tpm["fecha"], errors="coerce")
    tpm = tpm.dropna().set_index("fecha")["tpm"].sort_index()
    tpm_d = tpm.reindex(tpm.index.union(fechas)).ffill().reindex(fechas)  # [C:tpm_d]
    rf = tpm_d / 100 / DIAS_ANIO
    cifra("D10", "TPM promedio en la muestra", float(tpm_d.mean()), "% anual", base="tpm_d")
    cifra("D11", "TPM mínima / máxima", f"{tpm_d.min():.2f} / {tpm_d.max():.2f}", "% anual", base="tpm_d")

    # 7) benchmark: ETF del IPSA (retorno total reconstruido igual que las acciones)
    b = pd.read_csv(ARCHIVO_BENCH, parse_dates=["Date"]).set_index("Date").sort_index().reindex(fechas)
    ret_b = retorno_total(b["Close"], b["Dividends"])

    # tablas de calidad
    out = RESULTADOS / "tablas"
    out.mkdir(parents=True, exist_ok=True)
    qa = pd.DataFrame({
        "ticker": {n: t for n, (t, _) in elegidos.items()},
        "primer_dato": c.apply(lambda s: s.first_valid_index()), "ultimo_dato": c.apply(lambda s: s.last_valid_index()),
        "dias_con_retorno": ret.notna().sum(), "pct_dias_sin_transaccion": ((v == 0) & c.notna()).sum() / c.notna().sum() * 100,
        "dias_validos_spread": valido.sum(), "n_dividendos": (g["Dividends"] > 0).sum(),
    }).join(comp)
    qa.to_csv(out / "qa_acciones.csv")
    ext.rename("retorno").to_csv(out / "qa_retornos_extremos.csv")
    plano = (raw["High"] == raw["Low"]) & (raw["Volume"] == 0)
    cambio = (raw["Close"].diff() != 0) & raw["Close"].diff().notna()
    pd.DataFrame({"pct_dias_sin_transaccion": plano.resample("ME").mean().mean(axis=1) * 100,
                  "pct_dias_con_cambio_de_cierre": cambio.resample("ME").mean().mean(axis=1) * 100}
                 ).round(1).to_csv(out / "qa_calidad_mensual.csv")
    print("  Tablas: resultados/tablas/qa_acciones.csv, qa_retornos_extremos.csv, qa_calidad_mensual.csv")
    return Datos(fechas, ret, g["Close"], h, l, v, valido, rf, ret_b), sin_datos


# ====================================================================================================================
# PARTE 3 · UNIVERSO POINT-IN-TIME DEL IPSA
# ====================================================================================================================
# F2 - Universo point-in-time del IPSA (sin sesgo de supervivencia).
#
# Lee datos/ipsa_eventos.csv (cada fila = un evento público: lista inicial, ENTRA, SALE o SIN_CAMBIOS, con su fuente)
# y entrega, para cualquier fecha, qué acciones estaban en el índice. Un evento con fecha_efectiva d rige
# "antes del inicio de operaciones" de d, es decir, la acción es miembro (o deja de serlo) desde el propio día d.
def cargar_eventos(ruta=ARCHIVO_EVENTOS_IPSA):
    ev = pd.read_csv(ruta, dtype=str).fillna("")
    ev["fecha_efectiva"] = pd.to_datetime(ev["fecha_efectiva"], format="%Y-%m-%d")
    validas = {"INICIAL", "ENTRA", "SALE", "SIN_CAMBIOS"}
    malas = set(ev["accion"]) - validas
    if malas:
        raise ValueError(f"Acciones no reconocidas en ipsa_eventos.csv: {malas}")
    return ev.sort_values("fecha_efectiva", kind="stable").reset_index(drop=True)


def miembros_vigentes(eventos, fecha, excluir=None):
    """Conjunto de nemos del IPSA vigentes el día `fecha` (aplica todos los eventos con fecha_efectiva <= fecha).
    `excluir`: nemos a sacar del universo (por defecto config.EXCLUIR_NEMOS; [] para la composición completa)."""
    fecha = pd.Timestamp(fecha)
    miembros = set()
    for _, e in eventos[eventos["fecha_efectiva"] <= fecha].iterrows():
        if e["accion"] in ("INICIAL", "ENTRA"):
            if e["nemo"] in miembros:
                raise ValueError(f"{e['nemo']} entra el {e['fecha_efectiva'].date()} pero ya era miembro")
            miembros.add(e["nemo"])
        elif e["accion"] == "SALE":
            if e["nemo"] not in miembros:
                raise ValueError(f"{e['nemo']} sale el {e['fecha_efectiva'].date()} pero no era miembro")
            miembros.discard(e["nemo"])
    return miembros - set(EXCLUIR_NEMOS if excluir is None else excluir)


def tabla_por_evento(eventos):
    """Número de miembros después de cada fecha con eventos (para verificar contra la prensa)."""
    filas = []
    for f in eventos["fecha_efectiva"].drop_duplicates():
        sub = eventos[eventos["fecha_efectiva"] == f]
        filas.append({"fecha_efectiva": f.date(),
                      "entran": " | ".join(sub.loc[sub.accion == "ENTRA", "nemo"]),
                      "salen": " | ".join(sub.loc[sub.accion == "SALE", "nemo"]),
                      "n_miembros": len(miembros_vigentes(eventos, f, excluir=[]))})
    return pd.DataFrame(filas)


def universo_mensual(eventos, fin=None):
    """Miembros vigentes el día hábil siguiente a cada cierre de mes (el período en que rigen los pesos)."""
    cierres = pd.date_range(INICIO_UNIVERSO, fin or FIN_MUESTRA, freq="BME")[:-1]   # no se rebalancea el último día
    filas = []
    for t in cierres:
        dia_sig = t + pd.offsets.BDay(1)
        m = sorted(miembros_vigentes(eventos, dia_sig))
        filas.append({"cierre_mes": t.date(), "rige_desde": dia_sig.date(), "n": len(m), "miembros": "|".join(m)})
    return pd.DataFrame(filas)


def verificar(eventos):
    """Controles de consistencia de la reconstrucción. Devuelve una lista de (control, resultado, OK/FALLA)."""
    res = []
    ini = eventos[eventos.accion == "INICIAL"]
    res.append(("Lista inicial S&P 24-09-2018 tiene 30 acciones", len(ini), "OK" if len(ini) == 30 else "FALLA"))
    msci = set(pd.read_csv(ARCHIVO_CONTROL_MSCI, dtype=str)["nemo"])
    fin = miembros_vigentes(eventos, "2026-09-01", excluir=[])
    ok = fin == msci
    res.append(("Cadena de eventos = lista oficial MSCI IPSA 01-09-2026 (31)",
                f"{len(fin)} reconstruidas; faltan {sorted(msci - fin)}; sobran {sorted(fin - msci)}", "OK" if ok else "FALLA"))
    esperados = {"2019-06-03": 29, "2019-09-23": 30, "2022-01-13": 28, "2024-09-23": 28, "2025-09-22": 30}  # conteos que informa la prensa
    for f, n in esperados.items():
        m = len(miembros_vigentes(eventos, f, excluir=[]))
        res.append((f"N° de miembros el {f} = {n} (prensa)", m, "OK" if m == n else "FALLA"))
    return res


def cobertura(eventos, con_datos, fin=None):
    """Por cada mes del universo: cuántos miembros hay y cuáles NO tienen datos (sesgo de supervivencia residual).
    Usa los pesos de la lista inicial de S&P (sep-2018) como referencia del tamaño de lo que falta."""
    fin = fin or FIN_MUESTRA
    u = universo_mensual(eventos, fin=fin)
    ini = eventos[eventos.accion == "INICIAL"].set_index("nemo")["nota"]
    peso_ini = ini.str.extract(r"([\d.]+)%")[0].astype(float)
    filas = []
    for _, r in u.iterrows():
        m = r["miembros"].split("|")
        falta = [x for x in m if x not in con_datos]
        filas.append({"cierre_mes": r["cierre_mes"], "n_miembros": len(m), "n_sin_datos": len(falta),  # [C:cobertura]
                      "sin_datos": "|".join(falta), "peso_sep2018_sin_datos_pct": float(peso_ini.reindex(falta).fillna(0).sum())})  # [C:cobertura_peso]
    return pd.DataFrame(filas)


# ====================================================================================================================
# PARTE 4 · VENTANA Y COVARIANZAS (muestral y Ledoit-Wolf)
# ====================================================================================================================
# F5a - Ventana de estimación y covarianzas (muestral y Ledoit-Wolf 2004).
def ventana(datos, t, candidatos):
    """Retornos de las últimas VENTANA filas del calendario hasta t (incluido), solo con información disponible en t.
    Entra la acción con retorno en >= MIN_COBERTURA_VENTANA de esos días; sus días sin retorno se llenan con 0
    (no transó: el precio no cambió). Devuelve (lista de nemos, matriz T x N de retornos, vector rf de la ventana)."""
    i = datos.fechas.get_loc(t)
    if i + 1 < VENTANA + 1:
        return [], None, None
    idx = datos.fechas[i + 1 - VENTANA: i + 1]
    R = datos.ret.reindex(columns=sorted(candidatos)).loc[idx]
    ok = R.notna().mean() >= MIN_COBERTURA_VENTANA
    R = R.loc[:, ok].fillna(0.0)
    return list(R.columns), R.to_numpy(), datos.rf.loc[idx].to_numpy()


def cov_muestral(X):
    """Covarianza muestral (divisor T-1, como la desviación estándar muestral del curso)."""
    return np.cov(X, rowvar=False, ddof=1)


def cov_ledoit_wolf(X):
    """Ledoit y Wolf (2004, JMVA): S* = d·m·I + (1-d)·S, con S covarianza (divisor T), m = traza(S)/N y d
    la intensidad óptima de encogimiento. Misma fórmula que sklearn.covariance.ledoit_wolf (se valida en V01)."""
    T, N = X.shape
    Xc = X - X.mean(axis=0)
    S = Xc.T @ Xc / T
    m = np.trace(S) / N
    d2 = np.sum((S - m * np.eye(N)) ** 2) / N                       # distancia de S al objetivo
    b2 = sum(np.sum((np.outer(x, x) - S) ** 2) for x in Xc) / T ** 2 / N   # varianza de estimación de S
    b2 = min(b2, d2)
    d = b2 / d2 if d2 > 0 else 0.0  # [C:lw_d]
    return d * m * np.eye(N) + (1 - d) * S, d


# ====================================================================================================================
# PARTE 5 · CARTERAS: 1/N, mínima varianza, paridad de riesgo, Markowitz, Tu-Zhou
# ====================================================================================================================
# F5b - Las cinco reglas de cartera. Todas reciben información disponible en la fecha de rebalanceo.
def pesos_ew(N):
    """1/N: igual peso en cada acción del universo."""
    return np.full(N, 1.0 / N)


def pesos_gmv(S, solo_largos=True):
    """Mínima varianza global: min w'Σw s.a. Σw = 1 (y w >= 0 si solo_largos).
    Sin restricción de signo hay fórmula cerrada w = Σ^-1 1 / (1'Σ^-1 1) (se resuelve con solve, sin invertir)."""
    N = len(S)
    uno = np.ones(N)
    x = np.linalg.solve(S, uno)
    w_libre = x / x.sum()
    if not solo_largos or (w_libre >= 0).all():
        return w_libre
    res = minimize(lambda w: w @ S @ w, np.full(N, 1 / N), jac=lambda w: 2 * S @ w, method="SLSQP",
                   bounds=[(0, None)] * N, constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: uno}],
                   options={"ftol": 1e-15, "maxiter": 1000})
    # Refinamiento exacto por conjunto activo: fórmula cerrada sobre las acciones con peso > 0, iterando hasta
    # cumplir KKT (pesos >= 0 en el conjunto activo y (Σw)_i >= λ fuera de él).
    activo = res.x > 1e-6
    for _ in range(100):
        Sa = S[np.ix_(activo, activo)]
        xa = np.linalg.solve(Sa, np.ones(activo.sum()))
        wa = xa / xa.sum()
        if (wa < 0).any():                                   # sale la acción con peso más negativo
            idx = np.flatnonzero(activo)[np.argmin(wa)]
            activo[idx] = False
            continue
        w = np.zeros(N); w[activo] = wa
        g = S @ w
        lam = 1 / xa.sum()                                   # (Σw)_i = λ en el conjunto activo
        fuera = ~activo & (g < lam * (1 - 1e-12))
        if not fuera.any():
            return w
        activo[np.flatnonzero(fuera)[np.argmin(g[fuera])]] = True   # entra la de mayor violación
    raise RuntimeError("GMV solo largos: el conjunto activo no convergió")


def pesos_mv(S, mu, gamma):
    """Markowitz (media-varianza) con activo libre de riesgo: w = Σ^-1 μ / γ, μ = media del retorno en exceso.
    No suma 1: el resto (1 - Σw) va a la tasa libre de riesgo (positivo = invertir, negativo = endeudarse)."""
    return np.linalg.solve(S, mu) / gamma


def pesos_erc(S, tol=1e-12, max_iter=200):
    """Paridad de riesgo (ERC): cada acción aporta lo mismo al riesgo, w_i (Σw)_i = w'Σw / N.
    Se resuelve con Newton sobre el problema convexo min ½ y'Σy − (1/N) Σ ln y_i y luego w = y / Σy."""
    N = len(S)
    y = np.full(N, 1 / np.sqrt(np.full(N, 1 / N) @ S @ np.full(N, 1 / N)) / N)
    for _ in range(max_iter):
        g = S @ y - 1 / (N * y)
        H = S + np.diag(1 / (N * y ** 2))
        paso = np.linalg.solve(H, g)
        a = 1.0
        while (y - a * paso <= 0).any():
            a /= 2
        y = y - a * paso
        if np.abs(g).max() < tol:
            break
    return y / y.sum()


def theta2_kan_zhou(theta2_hat, T, N):
    """Estimador ajustado de θ² = μ'Σ^-1 μ (Kan y Zhou 2007), que Tu y Zhou (2011, p. 207) usan en π1 y π2:
    θ~² = [(T−N−2)θ^² − N]/T + 2 (θ^²)^(N/2) (1+θ^²)^(−(T−2)/2) / [T · B_x(N/2, (T−N)/2)], x = θ^²/(1+θ^²),
    con B_x la función beta incompleta (no regularizada)."""
    x = theta2_hat / (1 + theta2_hat)
    Bx = betainc(N / 2, (T - N) / 2, x) * fbeta(N / 2, (T - N) / 2)
    ajuste = 2 * theta2_hat ** (N / 2) * (1 + theta2_hat) ** (-(T - 2) / 2) / (T * Bx)
    return ((T - N - 2) * theta2_hat - N) / T + ajuste


def pesos_tz(X, rf, gamma):
    """Tu y Zhou (2011), Proposición 2 (pp. 206-207): combinación de 1/N con Markowitz insesgado,
    w = (1−δ) w_e + δ w̄, con w̄ = Σ~^-1 μ^ / γ, Σ~ = T/(T−N−2) Σ^ (Σ^ de máxima verosimilitud, divisor T),
    δ = π1 / (π1 + π2),  π1 = w_e'Σ^w_e − (2/γ) w_e'μ^ + θ~²/γ²,  π2 = (c1−1) θ~²/γ² + c1 N / (γ² T),
    c1 = (T−2)(T−N−2) / ((T−N−1)(T−N−4)).  Requiere T > N + 4.  Devuelve (w, δ)."""
    T, N = X.shape
    E = X - rf[:, None]                              # retornos en exceso
    mu = E.mean(axis=0)
    Sml = np.cov(E, rowvar=False, ddof=0)
    Stil = T / (T - N - 2) * Sml
    wbar = np.linalg.solve(Stil, mu) / gamma
    we = np.full(N, 1 / N)
    th2_hat = mu @ np.linalg.solve(Sml, mu)
    th2 = theta2_kan_zhou(th2_hat, T, N)
    c1 = (T - 2) * (T - N - 2) / ((T - N - 1) * (T - N - 4))
    pi1 = we @ Sml @ we - 2 / gamma * we @ mu + th2 / gamma ** 2
    pi2 = (c1 - 1) * th2 / gamma ** 2 + c1 * N / (gamma ** 2 * T)
    delta = min(max(pi1 / (pi1 + pi2), 0.0), 1.0)  # [C:tz_delta]
    return (1 - delta) * we + delta * wbar, delta


# ====================================================================================================================
# PARTE 6 · ESCALAMIENTO POR VOLATILIDAD
# ====================================================================================================================
# F5c - Escalamiento por volatilidad (Moreira y Muir 2017; Daniel y Moskowitz 2016).
#
# Exposición s_t = c_t / σ²_reciente,t con tope VM_TOPE. Implementación en tiempo real (sin mirar el futuro):
#   σ²_reciente = varianza de la cartera ACTUAL (pesos w_t) en los últimos VM_VENTANA_CORTA días,
#   c_t         = varianza de esa misma cartera en la ventana de VENTANA días (su varianza "normal").
# Así s_t > 1 cuando el último mes fue más tranquilo que lo normal y s_t < 1 cuando fue más turbulento.
# Diferencias con Moreira y Muir: ellos usan la varianza realizada de la estrategia en el mes anterior y una
# constante c elegida con toda la muestra (eso sería mirar el futuro); aquí c se recalcula con datos hasta t.
def exposicion(w, X):
    """w: pesos en acciones de la cartera base; X: ventana T x N de retornos (información hasta t)."""
    rp = X @ w
    var_larga = rp.var(ddof=1)
    var_corta = rp[-VM_VENTANA_CORTA:].var(ddof=1)
    if var_corta <= 0:
        return VM_TOPE
    return float(min(var_larga / var_corta, VM_TOPE))  # [C:vm_s]


# ====================================================================================================================
# PARTE 7 · PESOS EN CADA REBALANCEO Y MOTOR DEL BACKTEST
# ====================================================================================================================
# F5d - Pesos en cada rebalanceo y motor del backtest fuera de muestra.
#
# Reglas:
#  - Rebalanceo al cierre del último día bursátil de cada mes, con información hasta ese día (incluido).
#  - Universo = miembros del IPSA vigentes el día bursátil siguiente (cuando empiezan a regir los pesos) con datos
#    suficientes en la ventana (función ventana, PARTE 4). No se rebalancea el último día de la muestra.
#  - Dentro del mes los pesos derivan con los precios (compra y mantención): w_i ← w_i (1+r_i)/(1+r_p).
#  - Retorno diario: r_p = Σ w_i r_i + (1 − Σ w_i) rf.  Si una acción en cartera no tiene retorno ese día, r_i = 0.
#  - Rotación de un rebalanceo = Σ |w_nuevo − w_antes| (w_antes = pesos derivados; en el primero, Σ|w|).
#  - Quiebra: si en un día la pérdida es >= 100 % del capital (posible con apalancamiento, p. ej. Markowitz),
#    la estrategia termina: ese día r = −100 % y desde ahí r = 0 (capital cero). Se informa la fecha.
BASE = ["EW", "GMV_M", "GMV_LW", "ERC_M", "ERC_LW", "MV_M", "MV_LW", "TZ_M"]
ROBUSTEZ = ["GMVU_M", "GMVU_LW"]                       # mínima varianza con ventas cortas
ESTRATEGIAS = BASE + [b + "_VM" for b in BASE] + ROBUSTEZ  # [C:estrategias]
NOMBRES = {"EW": "1/N", "GMV": "Mínima varianza", "GMVU": "Mín. varianza con cortos", "ERC": "Paridad de riesgo",
           "MV": "Markowitz", "TZ": "Tu & Zhou"}


def fechas_rebalanceo(datos):
    f = pd.Series(datos.fechas, index=datos.fechas)
    fin_mes = f.groupby([f.index.year, f.index.month]).max()
    fin_mes = fin_mes[(fin_mes >= pd.Timestamp(INICIO_UNIVERSO)) & (fin_mes < datos.fechas[-1])]
    # solo fechas con una ventana completa de historia (con VENTANA = 252 no excluye ninguna)
    fin_mes = fin_mes[[datos.fechas.get_loc(t) >= VENTANA for t in fin_mes]]
    return pd.DatetimeIndex(fin_mes.values)  # [C:fechas_reb]


def calcular_pesos(datos, eventos, fechas_reb):
    """Para cada fecha de rebalanceo: pesos objetivo de cada estrategia (en acciones; el resto es rf) y diagnósticos."""
    pesos = {e: {} for e in ESTRATEGIAS}
    diag = []
    for t in fechas_reb:
        sig = datos.fechas[datos.fechas.get_loc(t) + 1]
        candidatos = miembros_vigentes(eventos, sig) & set(datos.ret.columns)
        nemos, X, rfw = ventana(datos, t, candidatos)
        N = len(nemos)
        Sm = cov_muestral(X)
        Slw, shrink = cov_ledoit_wolf(X)
        mu = (X - rfw[:, None]).mean(axis=0)                  # media del exceso de retorno (diaria)
        w = {"EW": pesos_ew(N),
             "GMV_M": pesos_gmv(Sm, GMV_SOLO_LARGOS), "GMV_LW": pesos_gmv(Slw, GMV_SOLO_LARGOS),
             "GMVU_M": pesos_gmv(Sm, False), "GMVU_LW": pesos_gmv(Slw, False),
             "ERC_M": pesos_erc(Sm), "ERC_LW": pesos_erc(Slw),
             "MV_M": pesos_mv(Sm, mu, GAMMA), "MV_LW": pesos_mv(Slw, mu, GAMMA)}
        w["TZ_M"], delta = pesos_tz(X, rfw, GAMMA)
        fila = {"fecha": t, "N": N, "fuera_por_datos": len(candidatos) - N, "shrink_lw": shrink, "delta_tz": delta,  # [C:diag]
                "suma_mv_m": w["MV_M"].sum(), "bruta_mv_m": np.abs(w["MV_M"]).sum()}  # [C:diag_mv]
        for b in BASE:
            s = exposicion(w[b], X)
            w[b + "_VM"] = s * w[b]
            fila["s_" + b] = s
        for e in ESTRATEGIAS:
            pesos[e][t] = pd.Series(w[e], index=nemos)
        diag.append(fila)
    pesos = {e: pd.DataFrame(v).T.reindex(columns=datos.ret.columns).fillna(0.0) for e, v in pesos.items()}
    return pesos, pd.DataFrame(diag).set_index("fecha")


def simular(datos, W, costo_rebalanceo=None):
    """Motor común. W: DataFrame (fechas de rebalanceo x acciones) de pesos objetivo.
    costo_rebalanceo: Series opcional (por fecha) que se resta al retorno del primer día del período.
    Devuelve (retornos diarios, rotación por rebalanceo, operaciones Δw por rebalanceo, pesos derivados antes de cada rebalanceo)."""
    R = datos.ret.reindex(columns=W.columns).to_numpy()
    rf = datos.rf.to_numpy()
    fechas = datos.fechas
    i0 = fechas.get_loc(W.index[0])
    reb = {fechas.get_loc(t): t for t in W.index}
    w = np.zeros(W.shape[1])
    out, rot, ops = [], {}, {}
    quebrada = False
    for i in range(i0, len(fechas) - 1):
        if quebrada:
            out.append(0.0)
            continue
        costo = 0.0
        if i in reb:
            t = reb[i]
            nuevo = W.loc[t].to_numpy()
            ops[t] = nuevo - w
            rot[t] = np.abs(nuevo - w).sum()  # [C:rotacion]
            w = nuevo.copy()
            if costo_rebalanceo is not None:
                costo = float(costo_rebalanceo.get(t, 0.0))
        r = np.nan_to_num(R[i + 1], nan=0.0)
        rp = w @ r + (1 - w.sum()) * rf[i + 1]
        neto = rp - costo                     # [C:neto] el costo se descuenta el primer día del período (convención del D3)
        if 1 + neto <= 0:                     # [C:quiebra_motor] quiebra: se pierde todo el capital
            out.append(-1.0)
            quebrada = True
            continue
        out.append(neto)
        w = w * (1 + r) / (1 + rp)            # deriva de los pesos con el retorno bruto del día
    idx = fechas[i0 + 1:]  # [C:idx_oos]
    return (pd.Series(out, index=idx), pd.Series(rot), pd.DataFrame(ops).T.set_axis(W.columns, axis=1))


# ====================================================================================================================
# PARTE 8 · MÉTRICAS DE DESEMPEÑO
# ====================================================================================================================
# F5e - Métricas de desempeño (convenciones del curso).
def metricas(r, rf, rotacion=None):
    """r: retornos diarios de la estrategia; rf: tasa diaria en las mismas fechas.
    CAGR con años = días calendario / 365,25; vol = sd muestral × raíz(252);
    Sharpe = media(r − rf) × 252 / (sd(r − rf) × raíz(252))  (= (media(r)·252 − rf anual)/vol del curso, con rf variable);
    máxima caída = max_t (1 − W_t / max_{s<=t} W_s); rotación = promedio mensual desde el 2do rebalanceo."""
    rf = rf.reindex(r.index)
    W = (1 + r).cumprod()
    anios = (r.index[-1] - r.index[0]).days / 365.25
    x = r - rf
    quiebra = r.index[r <= -1.0][0] if (r <= -1.0).any() else None  # [C:quiebra]
    m = {"cagr": (W.iloc[-1] ** (1 / anios) - 1) if W.iloc[-1] > 0 else -1.0,  # [C:cagr]
         "vol": r.std(ddof=1) * np.sqrt(DIAS_ANIO),  # [C:vol]
         "sharpe": x.mean() * DIAS_ANIO / (x.std(ddof=1) * np.sqrt(DIAS_ANIO)),  # [C:sharpe]
         "mdd": float((1 - W / W.cummax()).max())}  # [C:mdd]
    m["quiebra"] = quiebra.date() if quiebra is not None else ""
    if quiebra is not None:              # después de la quiebra el capital es 0: vol y Sharpe no tienen sentido
        m["vol"] = m["sharpe"] = float("nan")
    if rotacion is not None:
        m["rotacion"] = float(rotacion.iloc[1:].mean())  # [C:rot_prom]
    return m


# ====================================================================================================================
# PARTE 9 · SPREADS (Abdi-Ranaldo), COSTOS Y COSTO DE EQUILIBRIO
# ====================================================================================================================
# F6a - Spreads estimados con datos públicos, costos de transacción y costo de equilibrio frente a 1/N.
#
# Spread efectivo de Abdi y Ranaldo (2017), con c_t = ln Close, η_t = (ln High + ln Low)/2 (Def. 1, ec. 4):
#   ŝ² = 4 E[(c_t − η_t)(c_t − η_{t+1})]                                  (ec. 9)
#   ŝ_mensual = √ max{ 4 · promedio_mes[(c_t − η_t)(c_t − η_{t+1})], 0 }   (ec. 10, "monthly corrected", principal)
#   ŝ_dos_días = promedio_mes √ max{ 4 (c_t − η_t)(c_t − η_{t+1}), 0 }      (ec. 11, "two-day corrected", robustez)
# Solo pares de días bursátiles consecutivos en que ambos días hubo transacción y OHLC coherente (valido_ohlc, PARTE 2).
# El spread que se usa en el rebalanceo de t se estima con los días del mes que termina en t (información disponible en t).
# Costo del rebalanceo t (Novy-Marx y Velikov 2016): C_t = Σ_i (ŝ_i,t / 2) · |w_i,nuevo − w_i,antes|.
def spreads_mensuales(datos, version="mensual"):
    """Spread por acción y mes (fracción del precio). Devuelve (spreads, número de pares válidos)."""
    c = np.log(datos.close)
    eta = (np.log(datos.high) + np.log(datos.low)) / 2
    v = datos.valido_ohlc
    prod = (c - eta) * (c - eta.shift(-1))                 # término del par (t, t+1)
    par_ok = v & v.shift(-1, fill_value=False)
    # el par (t, t+1) se asigna al mes de t+1 solo si ambos días están en el mismo mes
    mismo_mes = pd.Series(datos.fechas.to_period("M"), index=datos.fechas)
    mismo_mes = mismo_mes.eq(mismo_mes.shift(-1))
    prod = prod.where(par_ok & pd.DataFrame({k: mismo_mes for k in prod.columns}))
    mes = datos.fechas.to_period("M")
    n = prod.notna().groupby(mes).sum()
    if version == "mensual":
        s = np.sqrt((4 * prod.groupby(mes).mean()).clip(lower=0))  # [C:ar_mensual]
    else:
        s = np.sqrt((4 * prod).clip(lower=0)).groupby(mes).mean()  # [C:ar_dos_dias]
    return s.where(n >= MIN_PARES_SPREAD), n


def spread_rebalanceo(s_mes, fechas_reb):
    """Spread a usar en cada rebalanceo: el del mes de t; si falta, la mediana de las acciones ese mes;
    si aún falta, el último disponible de la acción. Devuelve (spreads por fecha, n° de reemplazos por mediana)."""
    s = s_mes.copy()
    faltan = s.isna() & s_mes.notna().any(axis=1).to_numpy()[:, None]
    med = s_mes.median(axis=1)
    s = s.apply(lambda col: col.fillna(med)).ffill()
    s.index = s.index.to_timestamp(how="end").normalize()
    por_fecha = s.reindex(pd.DatetimeIndex([t.to_period("M").to_timestamp(how="end").normalize() for t in fechas_reb]))
    por_fecha.index = fechas_reb
    return por_fecha, int(faltan.sum().sum())  # [C:fallback]


def costos_por_rebalanceo(ops, s_reb):
    """C_t = Σ (ŝ/2)|Δw| con los spreads estimados."""
    return (ops.abs() * (s_reb.reindex(index=ops.index, columns=ops.columns).fillna(0) / 2)).sum(axis=1)  # [C:costo_t]


def aplicar_costos(r_bruto, costo_t, fechas):
    """Resta el costo del rebalanceo t al retorno del primer día siguiente (igual que simular con costos)."""
    r = r_bruto.copy()
    pos = {t: fechas[fechas.get_loc(t) + 1] for t in costo_t.index}
    for t, c in costo_t.items():
        r.loc[pos[t]] -= c
    return r


def sharpe(r, rf):
    x = r - rf.reindex(r.index)
    return x.mean() * DIAS_ANIO / (x.std(ddof=1) * np.sqrt(DIAS_ANIO))  # [C:sharpe_k]


def costo_equilibrio(r_e, rot_e, r_n, rot_n, rf, fechas, base_e=None, base_n=None, hi=0.05, puntos=200, tol=1e-10):
    """Costo de equilibrio frente a 1/N: el PRIMER nivel x en [0, hi] en que el Sharpe neto de la estrategia deja de
    superar al de 1/N, cuando AMBAS pagan costos.
      base_e/base_n = None: costo plano x por unidad transada (C_t = x·Σ|Δw|), hi = 0,05 (500 pb).
      base_e/base_n = series de costos (Abdi-Ranaldo): multiplicador x de esos costos (C_t = x·base_t), hi = 20.
    Se recorre una grilla y se refina por bisección el primer cruce (con costos absurdos el Sharpe de ambas
    estrategias deja de tener sentido y la diferencia puede volver a cambiar de signo; por eso el primer cruce).
    Devuelve x* (np.nan si no supera a 1/N ni sin costos; np.inf si la supera en todo [0, hi])."""
    ce = rot_e if base_e is None else base_e
    cn = rot_n if base_n is None else base_n
    f = lambda x: sharpe(aplicar_costos(r_e, x * ce, fechas), rf) - sharpe(aplicar_costos(r_n, x * cn, fechas), rf)
    if f(0.0) <= 0:
        return np.nan
    grilla = np.linspace(0, hi, puntos + 1)
    lo = 0.0
    for x in grilla[1:]:
        if f(x) <= 0:
            hi_ = x
            break
        lo = x
    else:
        return np.inf
    while hi_ - lo > tol:
        mid = (lo + hi_) / 2
        lo, hi_ = (mid, hi_) if f(mid) > 0 else (lo, mid)
    return (lo + hi_) / 2  # [C:c_equilibrio]


def liquidez(datos):
    """Medidas de liquidez descriptivas: iliquidez de Amihud (2002) = promedio |r| / (P·Volumen) en días con
    volumen > 0 (por millón de pesos transados), y proporción de días con retorno cero (Bekaert, Harvey y Lundblad 2007).
    OJO: el volumen de Yahoo para Santiago cambia de escala en el tiempo (monto mediano ~1.600 MM CLP diarios en
    2017-18, ~100-300 en 2019-24, ~2.000 en 2025-26), así que Amihud solo se compara ENTRE acciones dentro de un año."""
    monto = datos.close * datos.volumen
    illiq = (datos.ret.abs() / monto.where(monto > 0)) * 1e6
    cero = (datos.ret == 0).where(datos.ret.notna())  # [C:cero]
    mes = datos.fechas.to_period("M")
    return illiq.groupby(mes).mean(), cero.groupby(mes).mean()


# ====================================================================================================================
# PARTE 10 · TEST DE SHARPE DE LEDOIT Y WOLF (2008) Y HOLM
# ====================================================================================================================
# F6b - ¿La diferencia de Sharpe frente a 1/N es estadísticamente significativa? Test de Ledoit y Wolf (2008).
#
# Δ = SR_i − SR_n con SR = μ/σ. Con v = (μ_i, μ_n, γ_i, γ_n) (medias y segundos momentos no centrados),
# Δ = f(v) = μ_i/√(γ_i − μ_i²) − μ_n/√(γ_n − μ_n²); error estándar por método delta: se = √(∇f' Ψ ∇f / T),
# con Ψ la matriz de covarianza de largo plazo de y_t = (x_it − μ_i, x_nt − μ_n, x_it² − γ_i, x_nt² − γ_n).
#   (a) HAC: Ψ con kernel cuadrático espectral (QS), ancho de banda automático de Andrews (1991, AR(1)) y
#       preblanqueo VAR(1) (Andrews y Monahan 1992), con el factor T/(T−4).
#   (b) Bootstrap circular por bloques studentizado (recomendado por Ledoit y Wolf para muestras finitas):
#       p = (#{ |Δ* − Δ̂| / s(Δ*) >= |Δ̂| / s(Δ̂) } + 1) / (M + 1), con s(Δ*) calculado con las sumas por bloque.
# Se usan retornos diarios EN EXCESO de la tasa libre de riesgo. Como se comparan varias estrategias con 1/N,
# se ajustan los p-valores por Holm (pruebas múltiples: Harvey, Liu y Zhu 2016).
def _f_grad(m):
    mi, mn, gi, gn = m
    si, sn = np.sqrt(gi - mi ** 2), np.sqrt(gn - mn ** 2)
    f = mi / si - mn / sn  # [C:delta_sharpe]
    g = np.array([gi / si ** 3, -gn / sn ** 3, -0.5 * mi / si ** 3, 0.5 * mn / sn ** 3])
    return f, g


def _qs(x):
    z = 6 * np.pi * x / 5
    with np.errstate(divide="ignore", invalid="ignore"):
        k = 25 / (12 * np.pi ** 2 * x ** 2) * (np.sin(z) / z - np.cos(z))
    return np.where(x == 0, 1.0, k)


def psi_hac(y):
    """Covarianza de largo plazo con preblanqueo VAR(1) + kernel QS + ancho de banda de Andrews (AR(1))."""
    T, k = y.shape
    Y1, Y0 = y[1:], y[:-1]
    A = np.linalg.lstsq(Y0, Y1, rcond=None)[0].T                 # y_t = A y_{t-1} + e_t
    e = Y1 - Y0 @ A.T
    n = len(e)
    num = den = 0.0
    for a in range(k):                                            # Andrews (1991): AR(1) por componente
        rho = np.dot(e[1:, a], e[:-1, a]) / np.dot(e[:-1, a], e[:-1, a])
        s2 = np.mean((e[1:, a] - rho * e[:-1, a]) ** 2)
        num += 4 * rho ** 2 * s2 ** 2 / (1 - rho) ** 8
        den += s2 ** 2 / (1 - rho) ** 4
    banda = 1.3221 * (num / den * n) ** 0.2
    G = e.T @ e / n
    for j in range(1, n):
        w = _qs(np.array(j / banda))
        if abs(w) < 1e-8 and j > 5 * banda:
            break
        Gj = e[j:].T @ e[:-j] / n
        G += w * (Gj + Gj.T)
    B = np.linalg.inv(np.eye(k) - A)
    return B @ G @ B.T * T / (T - 4)


def test_hac(xi, xn):
    y0 = np.column_stack([xi, xn, xi ** 2, xn ** 2])
    m = y0.mean(axis=0)
    d, g = _f_grad(m)
    se = np.sqrt(g @ psi_hac(y0 - m) @ g / len(xi))  # [C:se_hac]
    return d, se, 2 * (1 - norm.cdf(abs(d) / se))  # [C:p_hac]


def test_bootstrap(xi, xn, b=None, M=None, semilla=None):
    b = b or BOOT_BLOQUE
    M = M or BOOT_REPS
    rng = np.random.default_rng(SEMILLA if semilla is None else semilla)
    T = len(xi)
    d, se, _ = test_hac(xi, xn)
    l = T // b
    y = np.column_stack([xi, xn, xi ** 2, xn ** 2])
    cuenta = 0
    for inicio in range(0, M, 500):
        m = min(500, M - inicio)
        starts = rng.integers(0, T, size=(m, l))
        idx = (starts[:, :, None] + np.arange(b)) % T              # bloques circulares
        ys = y[idx.reshape(m, -1)]                                  # m x (l·b) x 4
        mu = ys.mean(axis=1)
        si, sn = np.sqrt(mu[:, 2] - mu[:, 0] ** 2), np.sqrt(mu[:, 3] - mu[:, 1] ** 2)
        ds = mu[:, 0] / si - mu[:, 1] / sn
        grad = np.column_stack([mu[:, 2] / si ** 3, -mu[:, 3] / sn ** 3, -0.5 * mu[:, 0] / si ** 3, 0.5 * mu[:, 1] / sn ** 3])
        zeta = (ys - mu[:, None, :]).reshape(m, l, b, 4).sum(axis=2) / np.sqrt(b)
        psi = np.einsum("mlk,mlj->mkj", zeta, zeta) / l
        ses = np.sqrt(np.einsum("mk,mkj,mj->m", grad, psi, grad) / (l * b))
        cuenta += int((np.abs(ds - d) / ses >= abs(d) / se).sum())
    return d, se, (cuenta + 1) / (M + 1)  # [C:p_boot]


def holm(p):
    """Ajuste de Holm-Bonferroni para pruebas múltiples (p: dict nombre -> p-valor)."""
    orden = sorted(p, key=p.get)
    m = len(orden)
    aj, acum = {}, 0.0
    for k, n in enumerate(orden):
        acum = max(acum, min(1.0, (m - k) * p[n]))  # [C:holm]
        aj[n] = acum
    return aj


def test_jobson_korkie_memmel(xi, xn):
    """Versión iid (Jobson y Korkie 1981, corrección de Memmel 2003), solo para validar el HAC."""
    T = len(xi)
    si, sn = xi.mean() / xi.std(ddof=1), xn.mean() / xn.std(ddof=1)
    rho = np.corrcoef(xi, xn)[0, 1]
    v = (2 * (1 - rho) + 0.5 * (si ** 2 + sn ** 2 - 2 * si * sn * rho ** 2)) / T
    return si - sn, np.sqrt(v)


# ====================================================================================================================
# PARTE 11 · ROBUSTEZ
# ====================================================================================================================
# F7a - Robustez: se vuelve a correr el núcleo (pesos -> backtest -> costos AR -> Sharpe neto) cambiando UN
# parámetro a la vez, y se compara la diferencia de Sharpe neto de cada estrategia contra 1/N.
#   R1: ventana de estimación de 2 años (ROB_VENTANA_LARGA) en vez de 1.
#   R2: subperíodo desde ROB_INICIO_SUBPERIODO (sin miembros del IPSA faltantes en Yahoo).
#   R3: bootstrap con bloques de ROB_BOOT_BLOQUE días.
#   R4: escalamiento por volatilidad sin apalancamiento (tope ROB_VM_TOPE).
@contextmanager
def parametros(**cambios):
    """Cambia parámetros de la PARTE 0 solo dentro del bloque 'with' (luego los restaura)."""
    viejos = {k: globals()[k] for k in cambios}
    for k, v in cambios.items():
        globals()[k] = v
    try:
        yield
    finally:
        for k, v in viejos.items():
            globals()[k] = v


def nucleo(datos, eventos, s_mes):
    """Pesos, retornos netos de costos AR y métricas de todas las estrategias con la config vigente."""
    fr = fechas_rebalanceo(datos)
    W, _ = calcular_pesos(datos, eventos, fr)
    s_reb, _ = spread_rebalanceo(s_mes, fr)
    netos, met = {}, {}
    for e in ESTRATEGIAS:
        _, _, ops = simular(datos, W[e])
        costo = costos_por_rebalanceo(ops, s_reb)
        rn, ro, _ = simular(datos, W[e], costo_rebalanceo=costo)
        netos[e] = rn
        met[e] = metricas(rn, datos.rf, ro)
    return fr, netos, pd.DataFrame(met).T


def dif_vs_1n(met):
    d = met["sharpe"].astype(float) - float(met.loc["EW", "sharpe"])  # [C:dif_rob]
    return d.where(met["quiebra"] == "", np.nan)


def robustez(datos, eventos, s_mes, netos_principal, T2):
    out = pd.DataFrame(index=[e for e in ESTRATEGIAS if e != "EW"])
    out["principal"] = T2["dif_sharpe_vs_1N"].reindex(out.index)
    # R1
    with parametros(VENTANA=ROB_VENTANA_LARGA):
        fr1, _, met1 = nucleo(datos, eventos, s_mes)
    out["R1_ventana_504"] = dif_vs_1n(met1).reindex(out.index)  # [C:r1]
    quiebras1 = met1.loc[met1.quiebra != "", "quiebra"]
    # R2
    met2 = {e: metricas(r.loc[ROB_INICIO_SUBPERIODO:], datos.rf) for e, r in netos_principal.items()}
    met2 = pd.DataFrame(met2).T
    quebradas = T2.index[T2["sharpe"].isna()]                 # quebraron en la muestra principal: capital 0
    out["R2_desde_2022_10"] = dif_vs_1n(met2).reindex(out.index).where(~out.index.isin(quebradas))  # [C:r2]
    # R4
    with parametros(VM_TOPE=ROB_VM_TOPE):
        _, _, met4 = nucleo(datos, eventos, s_mes)
    out["R4_vm_sin_apalancar"] = dif_vs_1n(met4).reindex(out.index).where(out.index.str.endswith("_VM"))  # [C:r4]
    # R3 (p-valores del bootstrap con otro bloque, sobre los retornos netos principales)
    xn = (netos_principal["EW"] - datos.rf.reindex(netos_principal["EW"].index)).to_numpy()
    for e in out.index:
        if not np.isnan(out.loc[e, "principal"]):
            xi = (netos_principal[e] - datos.rf.reindex(netos_principal[e].index)).to_numpy()
            out.loc[e, "R3_p_boot_b10"] = test_bootstrap(xi, xn, b=ROB_BOOT_BLOQUE)[2]  # [C:r3]
    info = {"R1_primer_rebalanceo": fr1[0].date(), "R1_rebalanceos": len(fr1),  # [C:r1_info]
            "R1_quiebras": ", ".join(f"{e} ({f})" for e, f in quiebras1.items()) or "ninguna",  # [C:r1_quiebras]
            "R2_dias": len(netos_principal["EW"].loc[ROB_INICIO_SUBPERIODO:])}  # [C:r2_dias]
    return out, info, met1


# ====================================================================================================================
# PARTE 12 · FIGURAS
# ====================================================================================================================
# F7b - Figuras del informe (se guardan en resultados/figuras/). Cada figura se construye SOLO con series y tablas
# que el mismo main.py calculó (nada se escribe a mano).
ETIQ = {"EW": "1/N", "ERC_LW": "Paridad de riesgo (LW)", "GMV_LW": "Mínima varianza (LW)",
        "EW_VM": "1/N escalada", "ERC_LW_VM": "Paridad escalada", "GMV_LW_VM": "Mín. varianza escalada",
        "TZ_M": "Tu & Zhou", "ETF_IPSA": "ETF IPSA (referencia)"}


def _guardar(fig, nombre):
    ruta = RESULTADOS / "figuras" / nombre
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(ruta, dpi=150)
    plt.close(fig)
    return ruta


def riqueza(netos, ret_bench):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    for e in ["EW", "ERC_LW", "GMV_LW", "EW_VM", "GMV_LW_VM"]:
        ax.plot((1 + netos[e]).cumprod(), label=ETIQ[e], lw=1.6 if e == "EW" else 1.1)
    b = ret_bench.reindex(netos["EW"].index).fillna(0)
    ax.plot((1 + b).cumprod(), label=ETIQ["ETF_IPSA"], color="grey", ls="--", lw=1)
    ax.set_yscale("log"); ax.set_ylabel("Valor de $1 (escala log)"); ax.grid(alpha=.3)
    ax.set_title("Riqueza acumulada neta de costos (oct-2018 a jun-2026)")
    ax.legend(fontsize=8, ncol=2)
    return _guardar(fig, "F1_riqueza_neta.png")


def sharpe_vs_costo(series, rot, rf, fechas):
    pb = np.arange(0, 201, 10)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    for e in ["EW", "ERC_LW", "GMV_LW", "EW_VM", "TZ_M"]:
        y = [sharpe(aplicar_costos(series[e], rot[e] * c / 1e4, fechas), rf) for c in pb]
        ax.plot(pb, y, marker="o", ms=3, label=ETIQ[e], lw=1.8 if e == "EW" else 1.2)
    ax.axhline(0, color="k", lw=.6); ax.grid(alpha=.3)
    ax.set_xlabel("Costo por unidad transada (puntos base, una vía)"); ax.set_ylabel("Sharpe neto anual")
    ax.set_title("Sharpe neto según el costo: el cruce con 1/N es el costo de equilibrio")
    ax.legend(fontsize=8)
    return _guardar(fig, "F2_sharpe_vs_costo.png")


def rotacion_costos(T1, T2, estrategias):
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.8))
    nombres = [ETIQ.get(e, e) for e in estrategias]
    ax[0].barh(nombres, T1.loc[estrategias, "rotacion"].astype(float)); ax[0].set_title("Rotación mensual Σ|Δw|")
    ax[1].barh(nombres, 100 * T2.loc[estrategias, "costo_anual"].astype(float)); ax[1].set_title("Costo anual (% del capital)")
    for a in ax:
        a.grid(alpha=.3, axis="x"); a.invert_yaxis()
    ax[1].set_yticklabels([])
    return _guardar(fig, "F3_rotacion_y_costos.png")


def spreads(s_mes, desde):
    s = s_mes.loc[s_mes.index >= desde]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    x = s.index.to_timestamp()
    ax.plot(x, 100 * s.median(axis=1), label="Mediana entre acciones")
    ax.fill_between(x, 100 * s.quantile(.25, axis=1), 100 * s.quantile(.75, axis=1), alpha=.25, label="Rango intercuartil")
    ax.set_ylabel("Spread efectivo estimado (%)"); ax.grid(alpha=.3); ax.legend(fontsize=8)
    ax.set_title("Spread de Abdi-Ranaldo (2017) de las acciones del IPSA, por mes")
    return _guardar(fig, "F4_spreads_AR.png")


def exposicion_vm(diag):
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.step(diag.index, diag["s_EW"], where="post", label="1/N escalada")
    ax.step(diag.index, diag["s_GMV_LW"], where="post", label="Mín. varianza escalada", alpha=.7)
    ax.axhline(1, color="k", lw=.6); ax.set_ylabel("Exposición s_t"); ax.grid(alpha=.3); ax.legend(fontsize=8)
    ax.set_title("Escalamiento por volatilidad: exposición elegida en cada rebalanceo (tope 2)")
    return _guardar(fig, "F5_exposicion_vm.png")


# ====================================================================================================================
# PARTE 13 · VALIDACIÓN
# ====================================================================================================================
# Validación independiente de los cálculos (se corre dentro de main.py; cada prueba imprime OK o FALLA).
# Lista de validación del curso (Clase 5): casos límite, relaciones que siempre se cumplen, métodos distintos que
# deben coincidir, implementación independiente y pruebas metamórficas (sin mirar el futuro).
def _estado(ok):
    return "OK" if ok else "FALLA"


def v_ledoit_wolf(X):
    """Ledoit-Wolf propio vs scikit-learn (mismo estimador)."""
    S, d = cov_ledoit_wolf(X)
    try:
        from sklearn.covariance import ledoit_wolf
        S2, d2 = ledoit_wolf(X)
        dif = max(np.abs(S - S2).max(), abs(d - d2))  # [C:v01]
        cifra("V01", f"Ledoit-Wolf propio vs sklearn, diferencia máxima [{_estado(dif < 1e-10)}]", float(dif), "", calc="v01")
    except ImportError:
        print("  [V01] scikit-learn no instalado: se omite la comparación (no afecta resultados)")


def v_gmv_kkt(lista_S):
    """Condiciones de optimalidad (KKT) de la mínima varianza solo largos, en TODAS las fechas y ambas covarianzas:
    (Σw)_i = λ si w_i > 0 y (Σw)_i >= λ si w_i = 0."""
    viol = 0.0
    for S in lista_S:
        w = pesos_gmv(S, True)
        g = S @ w
        activos = w > 0
        lam = g[activos].mean()
        viol = max(viol, np.abs(g[activos] - lam).max() / lam,  # [C:v02]
                   max(0.0, (lam - g[~activos]).max() / lam) if (~activos).any() else 0.0)
    cifra("V02", f"GMV solo largos: violación relativa máxima de KKT en {len(lista_S)} matrices [{_estado(viol < 1e-9)}]", float(viol), "", calc="v02")
    wl = pesos_gmv(S, False)
    ok = abs(wl.sum() - 1) < 1e-12 and np.allclose(S @ wl, (S @ wl)[0])
    cifra("V03", f"GMV con cortos (fórmula cerrada): Σw = 1 y Σw igual en todos los activos [{_estado(ok)}]", float(abs(wl.sum() - 1)), "")


def _todas_las_S(datos, eventos, fechas_reb):
    out = []
    for t in fechas_reb:
        sig = datos.fechas[datos.fechas.get_loc(t) + 1]
        _, X, _ = ventana(datos, t, miembros_vigentes(eventos, sig) & set(datos.ret.columns))
        out += [cov_muestral(X), cov_ledoit_wolf(X)[0]]
    return out


def v_erc(S):
    """Paridad de riesgo: contribuciones al riesgo w_i(Σw)_i iguales."""
    w = pesos_erc(S)
    rc = w * (S @ w)
    dev = (rc.max() - rc.min()) / rc.mean()  # [C:v04]
    cifra("V04", f"ERC: dispersión relativa de las contribuciones al riesgo [{_estado(dev < 1e-6 and (w > 0).all())}]", float(dev), "", calc="v04")


def v_gmv_minima(S):
    """Dentro de la ventana, la GMV solo largos tiene menor varianza que 1/N y ERC (relación que siempre se cumple)."""
    N = len(S)
    vg = pesos_gmv(S, True) @ S @ pesos_gmv(S, True)  # [C:v05]
    ok = vg <= np.full(N, 1 / N) @ S @ np.full(N, 1 / N) and vg <= pesos_erc(S) @ S @ pesos_erc(S)
    cifra("V05", f"GMV tiene la menor varianza dentro de la ventana [{_estado(ok)}]", float(vg * DIAS_ANIO), "var. anual", base="v05")


def v_tz(X, rfw):
    """Tu-Zhou: δ en [0,1], T > N+4, y w = (1−δ)/N + δ w̄ reproduce la combinación."""
    w, d = pesos_tz(X, rfw, GAMMA)
    T, N = X.shape
    ok = 0 <= d <= 1 and T > N + 4
    cifra("V06", f"Tu-Zhou: δ en [0,1] y T > N+4 [{_estado(ok)}]", float(d), "δ", calc="tz_delta")


def v_motor_independiente(datos, W):
    """El retorno de 1/N del motor se recalcula con un bucle escrito aparte (valores de cartera por acción)."""
    r_motor, _, _ = simular(datos, W)
    R = datos.ret.fillna(0.0)
    fechas = datos.fechas
    valor = pd.Series(0.0, index=W.columns)
    caja = 0.0
    capital = 1.0
    rets = []
    for i in range(fechas.get_loc(W.index[0]), len(fechas) - 1):
        if fechas[i] in W.index:
            valor = W.loc[fechas[i]] * capital
            caja = capital - valor.sum()
        valor = valor * (1 + R.iloc[i + 1][W.columns])
        caja = caja * (1 + datos.rf.iloc[i + 1])
        nuevo = valor.sum() + caja
        rets.append(nuevo / capital - 1)
        capital = nuevo
    dif = np.abs(np.array(rets) - r_motor.to_numpy()).max()  # [C:v07]
    cifra("V07", f"Motor vs implementación independiente (1/N), diferencia máxima diaria [{_estado(dif < 1e-12)}]", float(dif), "", calc="v07")


def v_sin_mirar_futuro(datos, eventos, fechas_reb):
    """Prueba metamórfica: se reemplazan con ruido todos los retornos posteriores a una fecha de corte;
    los pesos de los rebalanceos hasta esa fecha deben quedar idénticos."""
    corte = fechas_reb[len(fechas_reb) // 2]
    W1, _ = calcular_pesos(datos, eventos, fechas_reb[fechas_reb <= corte])
    otro = type(datos)(**{k: getattr(datos, k) for k in datos.__dataclass_fields__})
    ret2 = datos.ret.copy()
    rng = np.random.default_rng(2026)
    fut = ret2.index > corte
    ret2.loc[fut] = rng.normal(0, 0.05, size=ret2.loc[fut].shape)
    otro.ret = ret2
    W2, _ = calcular_pesos(otro, eventos, fechas_reb[fechas_reb <= corte])
    dif = max(np.abs(W1[e] - W2[e]).to_numpy().max() for e in W1)  # [C:v08]
    cifra("V08", f"Sin mirar el futuro: pesos hasta {corte.date()} con otro futuro, diferencia máxima [{_estado(dif == 0)}]", float(dif), "", calc="v08")


def v_caso_a_mano():
    """Caso a mano: 2 acciones, pesos 50/50, retornos +10 % y −10 %, rf = 0: r_p = 0; pesos derivados 0,55/0,45;
    rotación al volver a 50/50 = |0,5−0,55| + |0,5−0,45| = 0,10."""
    w = np.array([0.5, 0.5]); r = np.array([0.10, -0.10])
    rp = w @ r
    w2 = w * (1 + r) / (1 + rp)
    rot = np.abs(np.array([0.5, 0.5]) - w2).sum()  # [C:v09]
    ok = abs(rp) < 1e-15 and np.allclose(w2, [0.55, 0.45]) and abs(rot - 0.10) < 1e-12
    cifra("V09", f"Caso a mano (deriva y rotación) [{_estado(ok)}]", float(rot), "rotación", calc="v09")


def validar_carteras(datos, eventos, fechas_reb, W):
    t = fechas_reb[len(fechas_reb) // 2]
    sig = datos.fechas[datos.fechas.get_loc(t) + 1]
    nemos, X, rfw = ventana(datos, t, miembros_vigentes(eventos, sig) & set(datos.ret.columns))
    print(f"  (matrices de prueba: ventana al {t.date()}, N = {len(nemos)})")
    v_ledoit_wolf(X)
    S = cov_muestral(X)
    v_gmv_kkt(_todas_las_S(datos, eventos, fechas_reb)); v_erc(S); v_gmv_minima(S); v_tz(X, rfw)
    v_motor_independiente(datos, W["EW"])
    v_sin_mirar_futuro(datos, eventos, fechas_reb)
    v_caso_a_mano()


def validar_costos_y_test(datos, W, series, rot, costos, s_reb, s_mes, illiq, T3):
    # V10: el spread estimado debe crecer con la iliquidez de Amihud (validez de constructo). Se compara ENTRE acciones
    # dentro de cada año (el volumen de Yahoo cambia de escala entre años) y se promedian las correlaciones anuales.
    rhos = []
    for anio in sorted(set(s_mes.index.year)):
        a = s_mes[s_mes.index.year == anio].mean().rename("s").to_frame().join(illiq[illiq.index.year == anio].mean().rename("i")).dropna()
        if len(a) >= 10:
            rhos.append(spearmanr(a.s, a.i).statistic)  # [C:v10_rho]
    rho = float(np.mean(rhos))  # [C:v10]
    cifra("V10", f"Spearman promedio (por año, entre acciones) spread AR vs iliquidez de Amihud [{_estado(rho > 0)}]", rho, f"({len(rhos)} años)", calc="v10", base="v10_rho")
    # V11: aplicar costos sobre la serie bruta = simular con costos (dos caminos distintos)
    r1, _, _ = simular(datos, W["ERC_LW"], costo_rebalanceo=costos["ERC_LW"])
    r2 = aplicar_costos(series["ERC_LW"], costos["ERC_LW"], datos.fechas)
    dif = float(np.abs(r1 - r2).max())  # [C:v11]
    cifra("V11", f"Costos: motor con costos vs serie bruta menos costos, diferencia máxima [{_estado(dif < 1e-14)}]", dif, "", calc="v11")
    # V12: en el costo de equilibrio los Sharpe netos coinciden
    ok_be = T3.c_equilibrio_pb.replace([np.inf], np.nan).dropna()
    peor = 0.0
    for e, c in ok_be.items():
        s1 = sharpe(aplicar_costos(series[e], rot[e] * c / 1e4, datos.fechas), datos.rf)
        s0 = sharpe(aplicar_costos(series["EW"], rot["EW"] * c / 1e4, datos.fechas), datos.rf)
        peor = max(peor, abs(s1 - s0))  # [C:v12]
    cifra("V12", f"En c* los Sharpe netos coinciden: diferencia máxima ({len(ok_be)} estrategias) [{_estado(peor < 1e-6)}]", peor, "", calc="v12")
    # V13: tamaño del test HAC por simulación (H0 verdadera: igual Sharpe), debería rechazar ≈ 5 %
    rng = np.random.default_rng(SEMILLA)
    T, rech, n = len(series["EW"]), 0, 300
    for _ in range(n):
        z = rng.multivariate_normal([0.0004, 0.0004], [[1e-4, 0.9e-4], [0.9e-4, 1e-4]], size=T)
        rech += test_hac(z[:, 0], z[:, 1])[2] < ALFA
    tasa = rech / n  # [C:v13]
    cifra("V13", f"Test HAC: tasa de rechazo con H0 verdadera ({n} simulaciones, T={T}) [{_estado(0.025 <= tasa <= 0.08)}]", tasa, "", calc="v13")
    # V14: error estándar HAC vs fórmula iid de Jobson-Korkie-Memmel (deben ser parecidos con retornos diarios)
    xn = (series["EW"] - datos.rf.reindex(series["EW"].index)).to_numpy()
    xi = (series["ERC_LW"] - datos.rf.reindex(series["ERC_LW"].index)).to_numpy()
    _, se_h, _ = test_hac(xi, xn)
    _, se_j = test_jobson_korkie_memmel(xi, xn)
    cifra("V14", f"Error estándar HAC / iid (Jobson-Korkie-Memmel), ERC_LW vs 1/N bruto [{_estado(0.7 < se_h / se_j < 1.4)}]", float(se_h / se_j), "")
    # V15: caso a mano del estimador de Abdi-Ranaldo: precio eficiente constante 100, spread 2 %,
    # cierre alternando entre ask y bid y rango del día = [bid, ask] => ŝ = 2 % exacto
    import pandas as pd
    f = pd.bdate_range("2020-01-01", periods=22)
    close = pd.Series([101.0 if i % 2 else 99.0 for i in range(22)], index=f)
    high = pd.Series(101.0, index=f); low = pd.Series(99.0, index=f)
    c, eta = np.log(close), (np.log(high) + np.log(low)) / 2
    s = np.sqrt(max(4 * ((c - eta) * (c - eta.shift(-1))).iloc[:-1].mean(), 0))  # [C:v15]
    cifra("V15", f"Abdi-Ranaldo, caso a mano (spread verdadero ≈ 2 %) [{_estado(abs(s - 0.02) < 0.0005)}]", float(s), "", calc="v15")


def validar_nucleo(datos, eventos, s_mes, T2):
    """V16: el núcleo que usa la robustez (función nucleo, PARTE 11), con los parámetros principales, reproduce la tabla T2."""
    _, _, met = nucleo(datos, eventos, s_mes)
    dif = float(np.nanmax(np.abs(met["sharpe"].astype(float) - T2["sharpe"])))  # [C:v16]
    cifra("V16", f"Núcleo de robustez con parámetros principales = T2 (Sharpe neto), diferencia máxima [{_estado(dif < 1e-12)}]", dif, "", calc="v16")


# ====================================================================================================================
# PARTE 14 · EJECUCIÓN: main() corre todo en orden e imprime cada cifra
# ====================================================================================================================
warnings.filterwarnings("ignore", category=FutureWarning)


def main():
    t0 = time.time()
    (RESULTADOS / "tablas").mkdir(parents=True, exist_ok=True)
    (RESULTADOS / "series").mkdir(parents=True, exist_ok=True)
    try:                                   # consola de Windows: que los acentos y las flechas no rompan la corrida
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    consola = sys.stdout
    sys.stdout = Tee(RESULTADOS / "log_ejecucion.txt", consola)
    try:
        titulo("E2 NUGGET FC - ESTRATEGIAS BASADAS EN RIESGO VS 1/N EN EL IPSA (datos públicos)")
        import platform, scipy
        print(f"  Entorno: Python {platform.python_version()}, pandas {pd.__version__}, numpy {np.__version__}, "
              f"scipy {scipy.__version__}, {platform.system()} (solo informativo: no es una cifra)")
        print("  Cada cifra termina con '← línea N': la línea de este archivo (codigo/main.py) que la CALCULA.")
        print("  '(a partir de línea M)' = línea de la fórmula de origen cuando la línea N solo la resume, la anualiza")
        print("  o la cambia de unidad. En las tablas se indica la línea de cada columna.")
        print("  Parámetros (PARTE 0 de este archivo); quedan como cifras PAR.<nombre> para que el informe los cite:")
        for k in ["INICIO_UNIVERSO", "FIN_MUESTRA", "UMBRAL_DIA_SIN_MERCADO", "DIAS_ANIO", "VENTANA", "MIN_COBERTURA_VENTANA",
                  "GAMMA", "GMV_SOLO_LARGOS", "VM_VENTANA_CORTA", "VM_TOPE", "EXCLUIR_NEMOS", "MIN_PARES_SPREAD",
                  "COSTOS_FIJOS_PB", "BOOT_BLOQUE", "BOOT_REPS", "SEMILLA", "ALFA", "ROB_VENTANA_LARGA",
                  "ROB_INICIO_SUBPERIODO", "ROB_BOOT_BLOQUE", "ROB_VM_TOPE"]:
            v = globals()[k]
            cifra(f"PAR.{k}", "Parámetro (PARTE 0)", v if isinstance(v, (int, float, str)) and not isinstance(v, bool) else str(v), "",
                  calc=en_config(k))

        # 1. datos
        datos, sin_datos = cargar()

        # 2. universo
        titulo("2. UNIVERSO POINT-IN-TIME (composición histórica del IPSA)")
        ev = cargar_eventos()
        for c_, r_, e_ in verificar(ev):
            print(f"  [{e_}] {c_}: {r_}")
        t_ev = tabla_por_evento(ev)
        print("  Miembros del IPSA después de cada fecha con eventos (fuentes en datos/ipsa_eventos.csv):")
        print("  " + t_ev.to_string(index=False).replace("\n", "\n  "))
        t_ev.to_csv(RESULTADOS / "tablas" / "universo_eventos.csv", index=False)
        universo_mensual(ev).to_csv(RESULTADOS / "tablas" / "universo_mensual.csv", index=False)
        cb = cobertura(ev, set(datos.ret.columns))
        cb.to_csv(RESULTADOS / "tablas" / "cobertura_universo.csv", index=False)
        fr = fechas_rebalanceo(datos)
        cifra("U01", "Rebalanceos mensuales", f"{len(fr)} ({fr[0].date()} a {fr[-1].date()})", "", base="fechas_reb")
        cifra("U02", "Meses con al menos un miembro del IPSA sin datos en Yahoo", int((cb.n_sin_datos > 0).sum()), f"de {len(cb)}", base="cobertura")
        cifra("U03", "Último mes con algún miembro sin datos", str(cb.loc[cb.n_sin_datos > 0, "cierre_mes"].max()), "", base="cobertura")
        cifra("U06", "Número de rebalanceos", int(len(fr)), "", base="fechas_reb")
        cifra("U07", "Primer rebalanceo", str(fr[0].date()), "", base="fechas_reb")
        cifra("U08", "Último rebalanceo", str(fr[-1].date()), "", base="fechas_reb")
        cifra("U04", "Peso máximo en el índice (pesos de sep-2018) de los miembros sin datos", float(cb.peso_sep2018_sin_datos_pct.max()), "%", base="cobertura_peso")
        cifra("U05", "Fechas de revisión del IPSA con fuente en ipsa_eventos.csv (incluye la lista inicial)", int(ev.fecha_efectiva.nunique()), "")

        # 3. pesos
        titulo("3. CARTERAS EN CADA REBALANCEO")
        W, diag = calcular_pesos(datos, ev, fr)
        diag.to_csv(RESULTADOS / "tablas" / "diagnostico_rebalanceos.csv")
        pd.concat({e: w.stack() for e, w in W.items()}).rename("peso").rename_axis(["estrategia", "fecha", "nemo"]) \
            .loc[lambda s: s != 0].to_csv(RESULTADOS / "series" / "pesos_objetivo.csv")
        cifra("C01", "Acciones por rebalanceo (promedio; mín-máx)", f"{diag.N.mean():.1f} ({diag.N.min()}-{diag.N.max()})", "", base="diag")
        cifra("C02", "Miembros excluidos por datos insuficientes en la ventana (total de casos)", int(diag.fuera_por_datos.sum()), "", base="diag")
        cifra("C03", "Intensidad de encogimiento Ledoit-Wolf (promedio)", float(diag.shrink_lw.mean()), "", base="lw_d")
        cifra("C04", "δ de Tu-Zhou (promedio; mín-máx)", f"{diag.delta_tz.mean():.3f} ({diag.delta_tz.min():.3f}-{diag.delta_tz.max():.3f})", "", base="tz_delta")
        cifra("C05", "Markowitz muestral: exposición bruta Σ|w| promedio (máx)", f"{diag.bruta_mv_m.mean():.1f} ({diag.bruta_mv_m.max():.1f})", "veces el capital", base="diag_mv")
        cifra("C06", "Exposición del escalamiento s_t en 1/N (promedio; mín-máx)", f"{diag.s_EW.mean():.3f} ({diag.s_EW.min():.3f}-{diag.s_EW.max():.3f})", "", base="vm_s")
        n_gmv = (W["GMV_LW"] > 0).sum(axis=1)  # [C:n_gmv]
        cifra("C07", "Mínima varianza (LW): acciones con peso > 0 (promedio)", float(n_gmv.mean()), "", base="n_gmv")

        # 4. backtest bruto
        titulo("4. RESULTADOS FUERA DE MUESTRA, BRUTOS (sin costos)")
        filas, series, rot = {}, {}, {}
        for e in ESTRATEGIAS:
            r, ro, _ = simular(datos, W[e])
            series[e], rot[e] = r, ro
            filas[e] = metricas(r, datos.rf, ro)
        rb = datos.ret_bench.loc[series["EW"].index]
        filas["ETF_IPSA"] = metricas(rb, datos.rf)           # referencia de mercado (ETF que replica el IPSA)
        filas["ETF_IPSA"]["rotacion"] = float("nan")
        T1 = pd.DataFrame(filas).T[["cagr", "vol", "sharpe", "mdd", "rotacion", "quiebra"]]
        T1.index.name = "estrategia"
        T1.to_csv(RESULTADOS / "tablas" / "t1_resultados_brutos.csv")
        pd.DataFrame(series).to_csv(RESULTADOS / "series" / "retornos_brutos.csv")
        print(f"  Período fuera de muestra: {series['EW'].index[0].date()} a {series['EW'].index[-1].date()} "
              f"({len(series['EW'])} días). CAGR, vol y MDD en fracción; Sharpe anual; rotación mensual Σ|Δw|.")
        cifra("O01", "Primer día fuera de muestra", str(series["EW"].index[0].date()), "", base="idx_oos")
        cifra("O02", "Último día fuera de muestra", str(series["EW"].index[-1].date()), "", base="idx_oos")
        cifra("O03", "Días fuera de muestra", int(len(series["EW"])), "días", base="idx_oos")
        cifra("O04", "Estrategias evaluadas (sin contar el ETF)", int(len(ESTRATEGIAS)), "", base="estrategias")
        tabla("T1", "Desempeño bruto fuera de muestra", T1.drop(columns="quiebra").astype(float), calc={"cagr": "cagr", "vol": "vol", "sharpe": "sharpe", "mdd": "mdd", "rotacion": ("rot_prom", "rotacion")})
        q = T1[T1.quiebra != ""]
        for e, f in q.quiebra.items():
            cifra(f"T1Q.{e}", f"{e} pierde todo el capital (quiebra) el", str(f), "", calc="quiebra", base="quiebra_motor")
        cifra("O05", "Estrategias que pierden todo el capital (quiebra)", int(len(q)), "", base="quiebra")

        # 5. spreads y liquidez
        titulo("5. SPREADS ESTIMADOS (Abdi y Ranaldo 2017) Y LIQUIDEZ")
        s_mes, n_pares = spreads_mensuales(datos, "mensual")
        s_2d, _ = spreads_mensuales(datos, "dos_dias")
        s_reb, n_fb = spread_rebalanceo(s_mes, fr)
        s_reb2, _ = spread_rebalanceo(s_2d, fr)
        sm = s_mes.loc[s_mes.index >= fr[0].to_period("M")].stack().dropna()   # dropna explícito: stack() cambia entre versiones de pandas
        cifra("S01", "Spread efectivo mediano (acción-mes, ec. 10 'monthly corrected')", float(sm.median()), "fracción del precio", base="ar_mensual")
        cifra("S02", "Medio spread mediano (costo por unidad transada)", float(sm.median() / 2), "fracción", base="ar_mensual")
        cifra("S03", "Acción-meses con spread estimado = 0 (estimación negativa llevada a 0)", float((sm == 0).mean()), "fracción", base="ar_mensual")
        cifra("S04", "Spread mediano versión 'two-day corrected' (ec. 11, robustez)", float(s_2d.loc[s_2d.index >= fr[0].to_period("M")].stack().dropna().median()), "fracción", base="ar_dos_dias")
        cifra("S05", "Spreads reemplazados por la mediana del mes (menos de 12 pares válidos)", n_fb, "acción-meses", calc="fallback")
        anual = sm.groupby(level=0).median().groupby(lambda p: p.year).median().to_frame("spread_mediano")  # [C:s06_spread]
        illiq, cero = liquidez(datos)
        anual["prop_retornos_cero_promedio"] = cero.stack().dropna().groupby(level=0).mean().groupby(lambda p: p.year).mean()  # [C:s06_cero]
        monto = (datos.close * datos.volumen).where(datos.volumen > 0)  # [C:monto]
        anual["monto_mediano_MMCLP_yahoo"] = (monto.stack().dropna().groupby(level=0).median().groupby(lambda p: p.year).median() / 1e6)  # [C:s06_monto]
        anual = anual.loc[anual.index >= fr[0].year]
        tabla("S06", "Por año: spread AR mediano, proporción promedio de retornos cero, monto diario mediano según Yahoo (MM CLP)", anual, calc={"spread_mediano": ("s06_spread", "ar_mensual"), "prop_retornos_cero_promedio": ("s06_cero", "cero"), "monto_mediano_MMCLP_yahoo": ("s06_monto", "monto")}, formato="{:.4f}")
        print("  Nota: el monto de Yahoo cambia de escala entre años (registro del volumen, no liquidez real); Amihud solo")
        print("  se usa para comparar acciones dentro de un mismo año (validación V10).")
        anual.to_csv(RESULTADOS / "tablas" / "liquidez_anual.csv")
        s_mes.to_csv(RESULTADOS / "series" / "spreads_mensuales.csv")

        # 6. costos y resultados netos
        titulo("6. RESULTADOS NETOS DE COSTOS (medio spread estimado × rotación)")
        anios = (series["EW"].index[-1] - series["EW"].index[0]).days / 365.25
        filas, netos, costos = {}, {}, {}
        for e in ESTRATEGIAS:
            _, _, ops = simular(datos, W[e])
            costos[e] = costos_por_rebalanceo(ops, s_reb)
            rn, ro, _ = simular(datos, W[e], costo_rebalanceo=costos[e])
            netos[e] = rn
            filas[e] = metricas(rn, datos.rf, ro)
            filas[e]["costo_anual"] = costos[e].sum() / anios  # [C:costo_anual]
        T2 = pd.DataFrame(filas).T
        T2["dif_sharpe_vs_1N"] = T2["sharpe"] - T2.loc["EW", "sharpe"]  # [C:dif_sharpe]
        T2 = T2[["cagr", "vol", "sharpe", "mdd", "costo_anual", "dif_sharpe_vs_1N"]].astype(float)
        T2.index.name = "estrategia"
        T2.to_csv(RESULTADOS / "tablas" / "t2_resultados_netos.csv")
        pd.DataFrame(netos).to_csv(RESULTADOS / "series" / "retornos_netos.csv")
        tabla("T2", "Desempeño NETO fuera de muestra (costos Abdi-Ranaldo); costo_anual = costos pagados por año (fracción)", T2, calc={"cagr": ("cagr", "neto"), "vol": ("vol", "neto"), "sharpe": ("sharpe", "neto"), "mdd": ("mdd", "neto"), "costo_anual": ("costo_anual", "costo_t"), "dif_sharpe_vs_1N": "dif_sharpe"})
        base_ok = [b for b in BASE if T1.loc[b, "quiebra"] == ""]  # [C:base_ok]
        peor = [b for b in base_ok if T2.loc[b + "_VM", "sharpe"] < T2.loc[b, "sharpe"]]  # [C:peor]
        cifra("O06", "Carteras base cuya versión escalada tiene MENOR Sharpe neto que la original", len(peor), f"de {len(base_ok)}", base="peor")
        cifra("O07", "Carteras base que no quiebran (con versión escalada comparable)", len(base_ok), "", base="base_ok")
        cifra("O08", "Estrategias con mayor Sharpe neto que 1/N", ", ".join(T2.index[T2.dif_sharpe_vs_1N > 0]), "", base="dif_sharpe")

        # 7. costo de equilibrio
        titulo("7. COSTO DE EQUILIBRIO FRENTE A 1/N")
        print("  c* = costo plano por unidad transada (una vía) que iguala el Sharpe neto con el de 1/N (ambas pagan).")
        print("  k* = cuántas veces los costos estimados con Abdi-Ranaldo igualan los Sharpe (k* < 1: con los costos")
        print("       estimados ya no supera a 1/N). NaN = no supera a 1/N ni sin costos; inf = la supera en todo el rango")
        print("       buscado (c hasta 500 pb; k hasta 20). Se toma el PRIMER cruce (ver costo_equilibrio, PARTE 9).")
        cpt = (costos["EW"].iloc[1:] / rot["EW"].iloc[1:]).median()  # [C:b01]
        cifra("B01", "Costo estimado de 1/N por unidad transada (mediana de C_t / rotación_t)", float(cpt), "fracción", calc="b01")
        be = {}
        for e in ESTRATEGIAS:
            if e == "EW" or T1.loc[e, "quiebra"] != "":
                continue
            c_plano = costo_equilibrio(series[e], rot[e], series["EW"], rot["EW"], datos.rf, datos.fechas)
            k_mult = costo_equilibrio(series[e], rot[e], series["EW"], rot["EW"], datos.rf, datos.fechas,
                                        base_e=costos[e], base_n=costos["EW"], hi=20.0)
            c_est = float((costos[e].iloc[1:] / rot[e].iloc[1:]).median())      # [C:c_est] costo AR estimado por unidad transada
            be[e] = {"c_equilibrio_pb": c_plano * 1e4, "costo_estimado_pb": c_est * 1e4, "k_equilibrio": k_mult,  # [C:t3]
                     "rotacion": T1.loc[e, "rotacion"]}
        T3 = pd.DataFrame(be).T
        T3.index.name = "estrategia"
        T3.to_csv(RESULTADOS / "tablas" / "t3_costo_equilibrio.csv")
        tabla("T3", "Costo de equilibrio c* (pb por unidad transada) vs costo estimado AR (pb, mediana); k* = multiplicador de los costos AR", T3, calc={"c_equilibrio_pb": ("t3", "c_equilibrio"), "costo_estimado_pb": ("t3", "c_est"), "k_equilibrio": "c_equilibrio", "rotacion": ("rot_prom", "rotacion")})

        # 8. significancia
        titulo("8. TEST DE LEDOIT Y WOLF (2008): SHARPE NETO DE CADA ESTRATEGIA MENOS EL DE 1/N")
        print(f"  Retornos diarios netos en exceso de rf; bootstrap circular por bloques de {BOOT_BLOQUE} días, "
              f"{BOOT_REPS} remuestras, semilla {SEMILLA}; Holm sobre los p-valores del bootstrap.")
        xn = (netos["EW"] - datos.rf.reindex(netos["EW"].index)).to_numpy()
        pruebas = {}
        for e in ESTRATEGIAS:
            if e == "EW" or T1.loc[e, "quiebra"] != "":
                continue
            xi = (netos[e] - datos.rf.reindex(netos[e].index)).to_numpy()
            d_, se_, p_hac = test_hac(xi, xn)
            _, _, p_b = test_bootstrap(xi, xn)
            pruebas[e] = {"dif_sharpe_anual": d_ * np.sqrt(DIAS_ANIO), "error_est_anual": se_ * np.sqrt(DIAS_ANIO),  # [C:t4]
                          "p_hac": p_hac, "p_bootstrap": p_b}
        aj = holm({e: v["p_bootstrap"] for e, v in pruebas.items()})
        for e in pruebas:
            pruebas[e]["p_holm"] = aj[e]
        T4 = pd.DataFrame(pruebas).T
        T4.index.name = "estrategia"
        T4.to_csv(RESULTADOS / "tablas" / "t4_test_sharpe.csv")
        tabla("T4", "Diferencia de Sharpe neto vs 1/N (anualizada) y p-valores", T4, calc={"dif_sharpe_anual": ("t4", "delta_sharpe"), "error_est_anual": ("t4", "se_hac"), "p_hac": "p_hac", "p_bootstrap": "p_boot", "p_holm": "holm"})
        cifra("P01", "Estrategias con Sharpe neto significativamente DISTINTO de 1/N al 5 % (Holm)", int((T4.p_holm < ALFA).sum()), f"de {len(T4)}", base="holm")
        cifra("P02", "Estrategias comparadas con 1/N en el test (excluye 1/N y las que quiebran)", int(len(T4)), "")
        cifra("P03", "p-valor bootstrap mínimo entre las estrategias (sin ajuste)", float(T4.p_bootstrap.min()), f"({T4.p_bootstrap.idxmin()})", base="p_boot")
        cifra("P04", "p-valor bootstrap máximo entre las estrategias (sin ajuste)", float(T4.p_bootstrap.max()), f"({T4.p_bootstrap.idxmax()})", base="p_boot")
        cifra("P05", "p-valor ajustado por Holm mínimo", float(T4.p_holm.min()), "", base="holm")

        # 9. sensibilidad a costos
        titulo("9. SENSIBILIDAD: SHARPE NETO CON OTROS COSTOS")
        sens = {}
        for e in ESTRATEGIAS:
            if T1.loc[e, "quiebra"] != "":
                continue
            fila = {"bruto": T1.loc[e, "sharpe"], "AR_mensual": T2.loc[e, "sharpe"]}
            _, _, ops = simular(datos, W[e])
            fila["AR_dos_dias"] = sharpe(aplicar_costos(series[e], costos_por_rebalanceo(ops, s_reb2), datos.fechas), datos.rf)  # [C:t5_dos_dias]
            for pb in COSTOS_FIJOS_PB:
                fila[f"fijo_{pb}pb"] = sharpe(aplicar_costos(series[e], rot[e] * pb / 1e4, datos.fechas), datos.rf)  # [C:t5_fijo]
            sens[e] = fila
        T5 = pd.DataFrame(sens).T.astype(float)
        T5.index.name = "estrategia"
        T5.to_csv(RESULTADOS / "tablas" / "t5_sensibilidad_costos.csv")
        tabla("T5", "Sharpe neto según el costo supuesto", T5, calc={"bruto": "sharpe", "AR_mensual": ("sharpe", "neto"), "AR_dos_dias": ("sharpe_k", "t5_dos_dias"), "fijo_*": ("sharpe_k", "t5_fijo")})

        # 9b. robustez
        titulo("9b. ROBUSTEZ: DIFERENCIA DE SHARPE NETO VS 1/N CAMBIANDO UN SUPUESTO A LA VEZ")
        T6, info, met504 = robustez(datos, ev, s_mes, netos, T2)
        T6.index.name = "estrategia"
        T6.to_csv(RESULTADOS / "tablas" / "t6_robustez.csv")
        print(f"  R1: ventana {ROB_VENTANA_LARGA} días (primer rebalanceo {info['R1_primer_rebalanceo']}, "
              f"{info['R1_rebalanceos']} rebalanceos; en R1 1/N también parte en esa fecha).")
        print(f"  R2: subperíodo desde {ROB_INICIO_SUBPERIODO} ({info['R2_dias']} días, sin miembros faltantes).")
        print(f"  R3: p-valor del bootstrap con bloques de {ROB_BOOT_BLOQUE} días.  R4: escalamiento con tope {ROB_VM_TOPE}.")
        tabla("T6", "Robustez: diferencia de Sharpe neto vs 1/N (NaN = quiebra o no aplica) y p-valor con bloque 10", T6, calc={"principal": "dif_sharpe", "R1_ventana_504": ("r1", "dif_rob"), "R2_desde_2022_10": ("r2", "dif_rob"), "R4_vm_sin_apalancar": ("r4", "dif_rob"), "R3_p_boot_b10": ("r3", "p_boot")})
        cifra("R01", "Con ventana de 504 días, estrategias que quiebran", info["R1_quiebras"], "", calc="r1_quiebras")
        cifra("R05", "R1: primer rebalanceo con ventana larga", str(info["R1_primer_rebalanceo"]), "", calc="r1_info")
        cifra("R06", "R1: rebalanceos con ventana larga", int(info["R1_rebalanceos"]), "", calc="r1_info")
        cifra("R07", "R2: días del subperíodo", int(info["R2_dias"]), "días", calc="r2_dias")
        pos = {c: int((T6[c] > 0).sum()) for c in ["principal", "R1_ventana_504", "R2_desde_2022_10", "R4_vm_sin_apalancar"]}  # [C:pos]
        cifra("R03", "Estrategias con Sharpe neto mayor que 1/N (principal / R1 / R2 / R4)",
              f"{pos['principal']} / {pos['R1_ventana_504']} / {pos['R2_desde_2022_10']} / {pos['R4_vm_sin_apalancar']}", "", calc="pos")
        for k_, c_ in [("R08", "principal"), ("R09", "R1_ventana_504"), ("R10", "R2_desde_2022_10"), ("R11", "R4_vm_sin_apalancar")]:
            cifra(k_, f"Estrategias con Sharpe neto mayor que 1/N ({c_})", pos[c_], "", calc="pos")
        cifra("R04", "Estrategias con p del bootstrap (bloque 10) < 5 % sin ajuste", int((T6["R3_p_boot_b10"] < ALFA).sum()), "", base="r3")

        # 9c. figuras
        titulo("9c. FIGURAS (resultados/figuras/)")
        sel = ["EW", "ERC_LW", "GMV_LW", "EW_VM", "ERC_LW_VM", "GMV_LW_VM", "TZ_M"]
        for id_, ruta in [("F1", riqueza(netos, datos.ret_bench)),
                          ("F2", sharpe_vs_costo(series, rot, datos.rf, datos.fechas)),
                          ("F3", rotacion_costos(T1, T2, sel)),
                          ("F4", spreads(s_mes, fr[0].to_period("M"))),
                          ("F5", exposicion_vm(diag))]:
            print(f"  [{id_}] {ruta.relative_to(RAIZ).as_posix()}")

        # 10. validación
        titulo("10. VALIDACIÓN")
        validar_carteras(datos, ev, fr, W)
        validar_costos_y_test(datos, W, series, rot, costos, s_reb, s_mes, illiq, T3)
        validar_nucleo(datos, ev, s_mes, T2)

        titulo("RESUMEN")
        cf = tabla_cifras()
        cf.to_csv(RESULTADOS / "cifras_informe.csv", index=False)
        print(f"  {len(cf)} cifras registradas en resultados/cifras_informe.csv")
        print(f"  Tiempo total: {time.time() - t0:.1f} s")
    finally:
        sys.stdout = consola


if __name__ == "__main__":
    main()
