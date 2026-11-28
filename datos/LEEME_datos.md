# Datos del proyecto (originales: no se editan a mano)

Todos son públicos. Se descargaron una sola vez, el 27-11-2026, y con estos archivos `python codigo/main.py` reproduce todas las cifras **sin internet**. Los parámetros que dicen qué archivo se lee están en la PARTE 0 de `codigo/main.py` (líneas 38 a 52).

## Archivos que lee `codigo/main.py`

| Archivo / carpeta | Qué es | Fuente | Cómo se obtuvo | Parámetro en `main.py` |
|---|---|---|---|---|
| `ipsa_eventos.csv` | Composición del S&P/CLX IPSA, una fila por evento: `fecha_efectiva`, `accion` (INICIAL, ENTRA, SALE o SIN_CAMBIOS), `nemo`, `empresa`, `fuente_tipo`, `fuente` (URL) y `nota` | Anuncios de rebalanceo de S&P Dow Jones Indices, Bolsa de Santiago, DCV y prensa (DF, La Tercera, Emol, Chócale) | Reconstruido por el grupo con apoyo de IA (Claude buscó y leyó las fuentes; Tomás revisó). Cada fila trae su URL | `ARCHIVO_EVENTOS_IPSA` |
| `msci_ipsa_2026_09_01.csv` | Las 31 empresas del MSCI IPSA al 01-09-2026. Solo sirve de control: la cadena reconstruida debe terminar en esta lista (control [OK] en la sección 2 de la consola) | Bolsa de Santiago, vía Chócale (20-08-2026) | Transcrita de la fuente | `ARCHIVO_CONTROL_MSCI` |
| `tickers_yahoo.csv` | Nemo de la Bolsa → ticker(s) candidato(s) de Yahoo Finance (columnas `nemo`, `candidatos_yahoo`, `nota`) | Grupo | Armada por el grupo | `ARCHIVO_TICKERS` |
| `yahoo/acciones/<NEMO>__<TICKER>.csv` | Un archivo por acción (33): Date, Open, High, Low, Close (sin ajustar), Adj Close, Volume, Dividends, Stock Splits, diario desde 2017 | Yahoo Finance (sufijo `.SN`) | `python codigo/00_descargar_datos.py` (yfinance) | `DIR_ACCIONES` |
| `yahoo/indices/CFMITNIPSA.SN.csv` | ETF It Now IPSA, solo como referencia de mercado (`^IPSA` y los índices MSCI no tienen datos en Yahoo) | Yahoo Finance | `00_descargar_datos.py` con `SOLO_INDICES = True` | `ARCHIVO_BENCH` |
| `bcch/PEM_TPMyTASAS_tpm.xlsx` | Cuadro "Tasas de interés de los instrumentos del Banco Central de Chile", diario desde 1997. El código usa solo la columna "1. Tasa de interés de política monetaria" (TPM, % anual) | Banco Central de Chile, Base de Datos Estadísticos (BDE) | Exportado por Tomás el 27-11-2026 | `ARCHIVO_TPM` |

## Archivos que se guardan como registro (el código no los lee)

| Archivo | Para qué está |
|---|---|
| `yahoo/_log_descarga.csv` | Qué se bajó de cada ticker: filas, primera y última fecha, fecha y hora de la descarga, versión de yfinance |
| `yahoo/_log_descarga_indices.csv` | Lo mismo para la descarga de índices |
| `bcch/PEM_TPMyTASAS_diaria.xlsx` | Primera exportación del mismo cuadro del BCCh (desde 2002): la columna de la TPM vino vacía, así que se repitió la exportación (`PEM_TPMyTASAS_tpm.xlsx`). Se conserva como registro |

## Cómo volver a obtener los datos (no es necesario para reproducir las cifras)

**Yahoo Finance.** `python codigo/00_descargar_datos.py` (necesita internet y el paquete `yfinance`). **Sobrescribe `datos/yahoo/`**: como Yahoo revisa sus series, una descarga nueva puede no dar exactamente las mismas cifras. Por eso no es parte del comando principal.

**TPM del Banco Central.**
1. Abrir la BDE del Banco Central: https://si3.bcentral.cl/Siete/ES/Siete/Cuadro/CAP_BDP/MN_EST_MACRO_IV/PEM_TPMyTASAS/PEM_TPMyTASAS ("Tasas de interés de los instrumentos del Banco Central de Chile").
2. Frecuencia **diaria**, todos los años disponibles.
3. "Exportar a Excel" en formato vertical.
4. Comprobar que la columna "1. Tasa de interés de política monetaria" trae valores (en la primera exportación vino vacía).
5. Guardarlo sin editarlo como `datos/bcch/PEM_TPMyTASAS_tpm.xlsx`. El código lee el encabezado de la tercera fila y las dos primeras columnas (fecha y TPM).

## Calidad de los datos de Yahoo (PARTE 2 de `codigo/main.py`, sección 1 de la consola)
- **Precios congelados desde ~20-07-2026.** El cierre casi no cambia entre agosto y octubre de 2026 (`resultados/tablas/qa_calidad_mensual.csv`). Por eso la muestra termina el **30-06-2026** (`FIN_MUESTRA`, PARTE 0).
- **Adj Close no es confiable con dividendos grandes** (por ejemplo, Colbún el 06-10-2021). El retorno total se calcula como (Close + Dividendo) / Close anterior − 1.
- **Latam (LTM) durante el Capítulo 11** (26-05-2020 a 03-11-2022). El aumento de capital no está ajustado en Yahoo: el precio pasa de 12 a 75 y luego a 6. Esos retornos se anulan (`PERIODOS_INVALIDOS`, PARTE 0). Latam no era miembro del IPSA en ese período.
- **Días sin mercado.** Se eliminan los días en que el 90 % o más de las acciones no transó (`UMBRAL_DIA_SIN_MERCADO`): el 19-04-2017 (día del Censo) y del 14 al 16-10-2024 (precios congelados).
- **Acciones sin datos en Yahoo.** De los 36 miembros del período, 3 deslistadas no tienen datos (SM-CHILE B, AESGENER, SECURITY). La cobertura mes a mes está en `resultados/tablas/cobertura_universo.csv`.
