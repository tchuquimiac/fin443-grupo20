# Datos del proyecto (originales: no se editan a mano)

| Archivo / carpeta | Qué es | Fuente | Cómo se obtuvo |
|---|---|---|---|
| `ipsa_eventos.csv` | Composición del IPSA: lista inicial (24-09-2018) y cada entrada o salida, con su fecha efectiva y la URL de la fuente | Anuncios de S&P Dow Jones Indices, boletín del DCV, prensa (DF, La Tercera, Emol, Chócale) | Reconstruido a mano por el grupo; cada fila tiene su fuente |
| `msci_ipsa_2026_09_01.csv` | Las 31 empresas del MSCI IPSA al 01-09-2026 (control de la reconstrucción) | Bolsa de Santiago, vía Chócale (20-08-2026) | A mano |
| `tickers_yahoo.csv` | Nemo de la Bolsa → ticker(s) candidato(s) de Yahoo Finance | Grupo | A mano |
| `yahoo/acciones/<NEMO>__<TICKER>.csv` | OHLC diario sin ajustar, Adj Close (ajustado por splits y dividendos), Volume, Dividends, Stock Splits | Yahoo Finance | `python codigo/00_descargar_datos.py` (yfinance; fecha, hora y versión en `yahoo/_log_descarga.csv`) |
| `yahoo/indices/CFMITNIPSA.SN.csv` | ETF local que replica el IPSA (referencia de mercado; `^IPSA` y los índices MSCI no tienen datos en Yahoo) | Yahoo Finance | `00_descargar_datos.py` con `SOLO_INDICES = True` (log en `yahoo/_log_descarga_indices.csv`) |
| `bcch/PEM_TPMyTASAS_diaria.xlsx` | Exportación DIARIA del cuadro de tasas del BCCh (27-11-2026). **La columna de la TPM viene vacía** en frecuencia diaria; trae BCP/BCU. Se guarda como registro, no se usa | Banco Central de Chile, BDE | Exportada por Tomás el 27-11 |
| `bcch/PEM_TPMyTASAS_tpm.xlsx` | Segunda exportación del mismo cuadro (27-11-2026, 18:26): **sí trae la TPM diaria** (2.465 días desde 2017; 35 cambios de tasa). Es la que usa el código | Banco Central de Chile, BDE | Exportada por Tomás |

## TPM (Banco Central de Chile)
1. Abrir https://si3.bcentral.cl/Siete/ES/Siete/Cuadro/CAP_BDP/MN_EST_MACRO_IV/PEM_TPMyTASAS/PEM_TPMyTASAS ("Tasas de interés de los instrumentos del Banco Central de Chile").
2. Frecuencia: **Mensual** (en Diaria la columna de la TPM sale vacía: comprobado el 27-11). Rango: desde 2017 hasta 2026.
3. "Exportar a Excel" → **Vertical** y **Todos los años**.
4. Guardar el archivo **sin abrirlo ni editarlo** como `datos/bcch/PEM_TPMyTASAS_mensual.xlsx`. Trae también las tasas BCP/BCU: el código toma solo la fila "Tasa de interés de política monetaria".

## Descarga
- Quién y cuándo: ver `yahoo/_log_descarga.csv` (columna `descargado`) y la bitácora en `MEMORIA_E2.md`.
- La descarga NO es parte de `main.py`: el proyecto se reproduce sin internet a partir de estos archivos.

## Calidad de los datos de Yahoo (auditoría F4, PARTE 2 de `codigo/main.py`)
- **Precios congelados desde ~20-07-2026:** el cierre casi no cambia en ago-oct 2026 (ver `resultados/tablas/qa_calidad_mensual.csv`). Por eso la muestra termina el **30-06-2026** (`config.FIN_MUESTRA`).
- **Adj Close no confiable con dividendos grandes** (p. ej. Colbún, 06-10-2021): el retorno total se reconstruye como (Close + Dividendo) / Close anterior − 1.
- **Latam (LTM) durante el Capítulo 11** (26-05-2020 a 03-11-2022): el aumento de capital no está ajustado en Yahoo (el precio pasa de 12 a 75 y luego a 6). Esos retornos se anulan (`config.PERIODOS_INVALIDOS`). Latam no era miembro del IPSA en ese período.
- **Días sin mercado:** se eliminan los días en que el 90 % o más de las acciones no transó (19-04-2017, día del Censo; 14 a 16-10-2024, precios congelados).
