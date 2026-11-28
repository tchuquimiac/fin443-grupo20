# E2 – Nugget FC · ¿Le ganan las carteras basadas en riesgo a 1/N en el IPSA?

Programación en Finanzas (FIN443), Magíster en Finanzas UAI, 2026.

| Integrante | GitHub |
|---|---|
| Tomás Chuquimia | `Tchuquimiac` |
| Nicolás Lama | `nicolama7` |
| Mateo Campos | `Mateocv14` |
| Vicente Parodi | `vicenteparodi` |

---

## Resumen: clonar, instalar y correr

```
git clone https://github.com/tchuquimiac/fin443-grupo20.git
cd fin443-grupo20
pip install -r requirements.txt
python codigo/main.py
```

**El comando del proyecto es una sola línea: `python codigo/main.py`.** Las líneas anteriores solo bajan el repositorio e instalan los paquetes, una vez.

Resultado esperado:
- Tarda entre 30 segundos y 2 minutos (en el PC Windows de Tomás, con Spyder, 104–108 s).
- La consola termina con `627 cifras registradas en resultados/cifras_informe.csv`.
- Muestra 23 controles `[OK]` y ningún `[REVISAR]`.
- Regenera completa la carpeta `resultados/`.
- No necesita internet, rutas propias ni LaTeX.

---

## 1. Pregunta

¿Superan fuera de muestra las carteras de mínima varianza, paridad de riesgo y escaladas por volatilidad (*volatility-managed*) al portafolio 1/N en las acciones del IPSA, una vez descontados los costos de transacción estimados con datos públicos? ¿Y a partir de qué costo deja cada una de superarlo?

- **Respuesta corta: no.** Ninguna de las estrategias comparadas con 1/N (cifra P02) tiene un Sharpe neto significativamente distinto al 5 % con el ajuste de Holm (cifra P01).
- La respuesta completa, con cada cifra y su identificador, está en `informe.pdf`.

**Estrategias** (código que usan las tablas):

| Código | Estrategia |
|---|---|
| `EW` | 1/N |
| `GMV_M`, `GMV_LW` | Mínima varianza sin ventas cortas, con covarianza muestral o de Ledoit-Wolf |
| `GMVU_M`, `GMVU_LW` | Mínima varianza con ventas cortas (robustez) |
| `ERC_M`, `ERC_LW` | Paridad de riesgo |
| `MV_M`, `MV_LW` | Markowitz (media-varianza) |
| `TZ_M` | Tu y Zhou (1/N combinado con Markowitz) |
| `<base>_VM` | Versión escalada por volatilidad de cada una de las 8 bases |
| `ETF_IPSA` | Referencia de mercado (ETF It Now IPSA) |

## 2. Datos

Todos son públicos y ya están descargados en `datos/`. El detalle de cada archivo está en `datos/LEEME_datos.md`.

| Dato | Fuente | Archivo en `datos/` |
|---|---|---|
| Composición histórica del S&P/CLX IPSA (sin sesgo de supervivencia): lista inicial del 24-09-2018 y cada entrada y salida, con la URL de su fuente | Anuncios de S&P Dow Jones Indices, Bolsa de Santiago, DCV y prensa | `ipsa_eventos.csv` |
| Control de la reconstrucción: lista oficial MSCI IPSA al 01-09-2026 | Bolsa de Santiago | `msci_ipsa_2026_09_01.csv` |
| Nemo de la Bolsa → ticker de Yahoo | Grupo | `tickers_yahoo.csv` |
| Precios diarios OHLC, volumen y dividendos de cada acción (33 de los 36 miembros del período; 3 deslistadas no están en Yahoo) | Yahoo Finance (`.SN`) | `yahoo/acciones/` (un CSV por acción) |
| Referencia de mercado: ETF It Now IPSA | Yahoo Finance | `yahoo/indices/CFMITNIPSA.SN.csv` |
| Tasa libre de riesgo: TPM diaria | Banco Central de Chile (BDE) | `bcch/PEM_TPMyTASAS_tpm.xlsx` |

Detalles de la muestra:
- **Frecuencia:** diaria, con rebalanceo mensual.
- **Período fuera de muestra:** 01-10-2018 a 30-06-2026 (cifras O01 y O02).
- **Corte de la muestra:** Yahoo congeló los precios de Santiago desde julio de 2026, y por eso la muestra termina antes.
- **Descarga:** los datos se bajaron una vez, el 27-11-2026, con `codigo/00_descargar_datos.py` (ver la sección 9).

**Cambio respecto de la inscripción:**
- Sin acceso a Bloomberg, los datos pasaron a fuentes públicas.
- El período quedó acotado a la era del S&P/CLX IPSA.
- El spread pasó de observado a estimado (Abdi y Ranaldo, 2017).
- La pregunta y el método no cambiaron.

## 3. Cómo se ejecuta, paso a paso

### 3.1 Requisitos
- **Python 3.10 o superior.** Se probó con 3.10, 3.11, 3.12, 3.13 y 3.14, en Linux y en Windows (ver `requirements.txt`).
- **Internet:** solo para instalar los paquetes. El comando no se conecta a internet.
- **No hace falta:** LaTeX ni ninguna ruta propia.

### 3.2 Obtener el repositorio (una de dos)
- **Con git:** `git clone https://github.com/tchuquimiac/fin443-grupo20.git` y luego `cd fin443-grupo20`.
- **Sin git:** en GitHub, botón verde **Code → Download ZIP**, y descomprimir. La carpeta se llama `fin443-grupo20-main` y funciona igual.

### 3.3 Instalar los paquetes (una vez)
Desde la carpeta del repositorio:
```
pip install -r requirements.txt
```
- **Windows:** si `pip` no se reconoce, usar `py -m pip install -r requirements.txt`.
- **Mac:** usar `pip3`.
- **Anaconda:** casi todos los paquetes ya vienen instalados. Para completar, abrir el *Anaconda Prompt*, ir a la carpeta del repositorio y correr el mismo comando.
- **Spyder:** en la consola de Spyder se puede escribir `%pip install -r "<ruta del repositorio>/requirements.txt"`.
- Opcional: usar un entorno virtual nuevo (`python -m venv .venv`) antes de instalar.

### 3.4 Correr el comando
```
python codigo/main.py
```
- **Windows:** `py codigo\main.py`.
- **Mac/Linux:** `python3 codigo/main.py`.
- **Spyder:** abrir `codigo/main.py` y presionar **F5**.
- **Desde cualquier carpeta:** `python <ruta>/codigo/main.py` también funciona. Todas las rutas se calculan desde la ubicación del archivo (`RAIZ = Path(__file__).resolve().parents[1]`, línea 33 de `main.py`).
- **Archivos:** lee solo `datos/` y escribe solo en `resultados/`.

### 3.5 Qué debería verse
La consola imprime 10 secciones y un resumen. Cada cifra sale con su identificador, su valor y la línea de `codigo/main.py` que la calcula:
```
[S01] Spread efectivo mediano (acción-mes, ec. 10 'monthly corrected'): 0.0069 fracción del precio   ← línea 1366 (a partir de línea 740)
```
- `← línea N`: la línea de `codigo/main.py` que calcula la cifra.
- `(a partir de línea M)`: cuando la línea N solo resume, anualiza o cambia de unidad un resultado, M es la línea de la fórmula de origen.
- **Tablas:** se imprimen con la línea que calcula cada columna.
- **Parámetros:** salen al comienzo como cifras `PAR.<nombre>`, con su línea en la PARTE 0.

Secciones de la consola: 1 datos y calidad · 2 universo · 3 carteras · 4 resultados brutos · 5 spreads y liquidez · 6 resultados netos · 7 costo de equilibrio · 8 test de Sharpe · 9 sensibilidad a costos, 9b robustez y 9c figuras · 10 validación · resumen.

Hay **23 controles `[OK]`**:
- 7 de la reconstrucción del IPSA (sección 2): lista inicial de 30, igualdad con la lista MSCI y conteos de miembros publicados en prensa;
- 16 validaciones V01–V16 (sección 10).

Si falta scikit-learn, V01 se omite: quedan 22 `[OK]` y 626 cifras, y ninguna otra cifra cambia.

### 3.6 Comprobar que se reproducen las cifras del repositorio
```
python codigo/comparar_corridas.py profesor
```
Este comando:
1. corre `main.py`;
2. compara las 627 cifras con las de `resultados/cifras_informe.csv` del repositorio (tolerancia relativa 1e-10);
3. deja `resultados/` como venía;
4. guarda la evidencia en `verificaciones/corrida_profesor.txt` y `verificaciones/comparacion_profesor.txt`.

Debe terminar en `[OK] Las dos corridas producen las mismas cifras.`

Qué cambia según el computador:
- **Mismo computador y mismas versiones:** todos los archivos de `resultados/` salen idénticos byte a byte; solo cambia la línea del tiempo en `log_ejecucion.txt`.
- **Otras versiones de Python o de las librerías:** las tablas y series pueden diferir en el último decimal (redondeo de máquina; en las pruebas, menos de 5×10⁻¹² en valor absoluto) y las figuras en algún píxel. Las cifras son las mismas.
- **Evidencia de las pruebas en otros entornos:** `verificaciones/`, con un índice en `verificaciones/LEEME.md`.

## 4. Qué produce: `resultados/`

`resultados/` es **exactamente** lo que escribe `python codigo/main.py`: si se borra la carpeta completa, el comando la vuelve a generar entera.

| Archivo | Contenido |
|---|---|
| `log_ejecucion.txt` | Copia completa de la consola de la última corrida |
| `cifras_informe.csv` | Las 627 cifras: `id`, `descripcion`, `valor`, `unidad`, `calculado_en` (línea de `main.py` que la calcula) y `a_partir_de` (línea de la fórmula de origen) |
| `tablas/t1_resultados_brutos.csv` | T1: CAGR, volatilidad, Sharpe, máxima caída, rotación y fecha de quiebra, sin costos (18 estrategias y el ETF) |
| `tablas/t2_resultados_netos.csv` | T2: lo mismo, neto de costos de Abdi y Ranaldo, con el costo anual y la diferencia de Sharpe contra 1/N |
| `tablas/t3_costo_equilibrio.csv` | T3: costo de equilibrio c* (pb), costo estimado (pb), multiplicador k* y rotación |
| `tablas/t4_test_sharpe.csv` | T4: diferencia de Sharpe contra 1/N, error estándar y p-valores HAC, bootstrap y Holm |
| `tablas/t5_sensibilidad_costos.csv` | T5: Sharpe neto con otros costos (spread two-day y costos fijos de 10 a 100 pb) |
| `tablas/t6_robustez.csv` | T6: diferencia de Sharpe contra 1/N en R1 (ventana de 504 días), R2 (desde 01-10-2022), R4 (sin apalancamiento) y p-valor con bloques de 10 (R3) |
| `tablas/liquidez_anual.csv` | Por año: spread mediano, proporción de retornos cero y monto diario mediano |
| `tablas/universo_eventos.csv` | Cada fecha de revisión del IPSA: qué acciones entran, cuáles salen y número de miembros |
| `tablas/universo_mensual.csv` | Miembros vigentes en cada cierre de mes |
| `tablas/cobertura_universo.csv` | Por mes: miembros sin datos en Yahoo y su peso en el índice |
| `tablas/diagnostico_rebalanceos.csv` | Por rebalanceo: número de acciones, encogimiento de Ledoit-Wolf, δ de Tu y Zhou, exposición de Markowitz y de las versiones escaladas |
| `tablas/qa_acciones.csv` | Control de calidad de cada acción (fechas, días sin transacción, dividendos, coincidencia con Adj Close) |
| `tablas/qa_calidad_mensual.csv` | Control mensual que muestra los precios congelados de Yahoo desde julio de 2026 |
| `tablas/qa_retornos_extremos.csv` | Retornos diarios extremos que quedan después de la limpieza (verificados uno a uno) |
| `series/retornos_brutos.csv`, `series/retornos_netos.csv` | Retorno diario de cada estrategia, sin y con costos |
| `series/pesos_objetivo.csv` | Peso de cada acción en cada estrategia y cada rebalanceo |
| `series/spreads_mensuales.csv` | Spread estimado de cada acción en cada mes |
| `figuras/F1_riqueza_neta.png` | Riqueza acumulada neta de costos |
| `figuras/F2_sharpe_vs_costo.png` | Sharpe neto según el costo: el cruce con 1/N es el costo de equilibrio |
| `figuras/F3_rotacion_y_costos.png` | Rotación y costo anual por estrategia |
| `figuras/F4_spreads_AR.png` | Spread mensual: mediana y rango intercuartil |
| `figuras/F5_exposicion_vm.png` | Exposición de 1/N escalada en el tiempo |

## 5. Cómo rastrear una cifra del informe hasta el código
1. En `informe.pdf`, cada número va seguido de su identificador en gris, por ejemplo `0,309 [T2.EW.sharpe]`.
2. Ese ID aparece en la consola y en `resultados/cifras_informe.csv`, con la línea de `codigo/main.py` que lo calcula.
3. `informe/mapa_cifras_informe.csv` lista los 433 números y figuras del informe: ID, valor en el CSV, texto impreso, sección y línea de cálculo.
4. `informe/auditoria_informe.txt` comprueba que el informe tiene **0 números escritos a mano**.

## 6. Estructura del repositorio

```
LEEME.md                  este archivo
README.md                 portada de GitHub: apunta a este archivo
requirements.txt          paquetes de Python
informe.pdf               el informe (9 páginas)
bitacora_ia.md            herramientas de IA, prompts y qué verificó el grupo
referencias_E2.csv        las 15 referencias (n, cita_apa, doi, revista, cuartil_wos, resumen, uso, pagina, responsable)
contribuciones.md         qué hizo cada integrante
AGENTS.md                 reglas para asistentes de IA que trabajen en el repositorio
codigo/
  main.py                 EL PROGRAMA: hace todo el cálculo (un solo archivo)
  comparar_corridas.py    auxiliar: compara dos corridas cifra por cifra (sección 3.6)
  00_descargar_datos.py   auxiliar: la descarga original de Yahoo (NO se corre; sección 9)
datos/                    datos originales (no se editan); detalle en datos/LEEME_datos.md
resultados/               lo que genera main.py (sección 4)
informe/                  plantilla del informe, generador y su auditoría (sección 9)
verificaciones/           evidencia de corridas en otros computadores y entornos (índice en verificaciones/LEEME.md)
defensa/                  notas de cada integrante sobre sus artículos
```

### Partes de `codigo/main.py`

| Parte | Líneas | Contenido |
|---|---|---|
| 0 | 29–77 | **Parámetros**: lo único que se cambia (archivos, período, ventana, γ, costos, bootstrap, robustez) |
| 1 | 78–198 | Registro de cifras: cada número se imprime con su ID y la línea que lo calcula |
| 2 | 199–343 | Datos: lectura de Yahoo y del Banco Central, retorno total con dividendos, limpieza y calidad |
| 3 | 344–434 | Universo point-in-time del IPSA (sin sesgo de supervivencia) y sus controles |
| 4 | 435–471 | Ventana de estimación y covarianzas (muestral y Ledoit-Wolf) |
| 5 | 472–568 | Carteras: 1/N, mínima varianza, paridad de riesgo, Markowitz y Tu y Zhou |
| 6 | 569–589 | Escalamiento por volatilidad |
| 7 | 590–688 | Pesos en cada rebalanceo y motor del backtest (deriva, rotación, costos, quiebra) |
| 8 | 689–714 | Métricas: CAGR, volatilidad, Sharpe, máxima caída, rotación |
| 9 | 715–818 | Spreads de Abdi y Ranaldo, costos, costo de equilibrio y liquidez |
| 10 | 819–925 | Test de Sharpe de Ledoit y Wolf (HAC y bootstrap) y ajuste de Holm |
| 11 | 926–996 | Robustez (R1 a R4) |
| 12 | 997–1071 | Figuras |
| 13 | 1072–1260 | Validación (V01–V16) |
| 14 | 1261–1521 | `main()`: corre todo en orden e imprime cada cifra |

## 7. Cambiar un supuesto (modificación en vivo)

1. Guardar una copia de las cifras actuales: copiar `resultados/cifras_informe.csv` como `antes.csv`.
2. Cambiar **un valor en la PARTE 0** de `codigo/main.py` (líneas 40 a 74) y guardar.
3. Correr `python codigo/main.py` (o F5).
4. Ver qué cambió: `python codigo/comparar_corridas.py antes.csv resultados/cifras_informe.csv` lista cada cifra distinta con su valor antes y después.
5. Para volver al original: deshacer el cambio y volver a correr (o, con git, `git checkout codigo/main.py resultados/`).

Ejemplos probados el 28-11-2026 (todos corren sin error y terminan con las 23 `[OK]`):

| Cambio en la PARTE 0 | Línea | Qué prueba |
|---|---|---|
| `VENTANA = 126` (o `504`) | 55 | Otra ventana de estimación |
| `GAMMA = 5.0` | 57 | Otra aversión al riesgo de Markowitz y Tu y Zhou |
| `VM_TOPE = 1.0` | 60 | Escalamiento sin apalancamiento |
| `EXCLUIR_NEMOS = ["SQM-B"]` | 41 | Sacar una acción del universo |
| `FIN_MUESTRA = "2024-12-31"` | 48 | Otro fin del período |
| `INICIO_UNIVERSO = "2019-09-30"` | 40 | Otro inicio del período |
| `COSTOS_FIJOS_PB = [5, 200]` | 64 | Otros costos fijos en la sensibilidad |

Notas:
- Si el cambio deja menos estrategias o fechas, algunas cifras desaparecen o aparecen; `comparar_corridas.py` las lista como "Solo en A" o "Solo en B".
- `informe.pdf` no se regenera solo. Corresponde a los parámetros originales.

## 8. Cumplimiento del instructivo de la E2

| Exigencia | Dónde está |
|---|---|
| `LEEME.md`: pregunta, datos, cómo se ejecuta (una línea) y qué produce | Este archivo: secciones 1, 2, 3 y 4 |
| Carpetas `datos/`, `codigo/` y `resultados/` | En la raíz del repositorio |
| El comando genera las cifras y figuras de `resultados/` en otro computador, sin rutas propias y en menos de 15 minutos | `python codigo/main.py`. Se probó desde un clon nuevo, con `resultados/` borrado y entornos nuevos (Python 3.10 a 3.14, Linux y Windows): entre 30 s y 2 min, con las mismas cifras (`verificaciones/`) |
| `requirements.txt` con los paquetes usados | `requirements.txt` |
| `informe.pdf` (máximo 10 páginas): pregunta, datos, método, resultados, aporte propio, validación y conclusiones | `informe.pdf`, 9 páginas, secciones 1 a 8 |
| `bitacora_ia.md`: herramientas, prompts principales y qué verificó el grupo | `bitacora_ia.md` |
| `referencias_E2.csv` con n, cita_apa, doi, revista, cuartil_wos, resumen, uso, pagina y responsable (al menos 3 por integrante) | `referencias_E2.csv`: 15 artículos; 3 o 4 por integrante. Los DOI se verificaron en Crossref |
| `contribuciones.md`: qué hizo cada integrante | `contribuciones.md` (cada integrante escribió o confirmó su fila con su cuenta) |
| Cada integrante trabaja con su propia cuenta de GitHub | Historial de commits del repositorio |

## 9. Otros archivos (no son parte del comando)

**`codigo/00_descargar_datos.py`: la descarga original.**
- Bajó los datos de Yahoo Finance el 27-11-2026.
- **No hay que correrlo**: necesita internet y el paquete `yfinance`, y **sobrescribe `datos/yahoo/`**.
- Como Yahoo revisa sus series, una descarga nueva podría no dar exactamente las mismas cifras.
- Está en el repositorio para mostrar de dónde salen los datos.

**`codigo/comparar_corridas.py`: compara cifras.**
- Uso 1, `python codigo/comparar_corridas.py <nombre>`: corre `main.py` y lo compara con el repositorio (sección 3.6).
- Uso 2, `python codigo/comparar_corridas.py <A.csv> <B.csv>`: compara dos archivos de cifras cualesquiera (sección 7).

**`informe/`: el informe auditable.**
- **`plantilla_informe.tex`:** el texto del informe, sin números escritos a mano; cada número es un marcador `<<ID|formato>>`.
- **`generar_informe.py`:** reemplaza cada marcador por su valor de `resultados/cifras_informe.csv`. Se corre con `python informe/generar_informe.py`, después de `main.py`. Si un ID no existe, se detiene.
- **Qué escribe el generador:**
  - `informe/informe.tex`, la plantilla con los valores;
  - `informe/mapa_cifras_informe.csv`, `informe/citas_por_seccion.csv` e `informe/auditoria_informe.txt`;
  - `informe.pdf`, solo si hay `xelatex` (TeX Live o MiKTeX).
- **`fuentes_metodo.csv`:** las fuentes de los métodos implementados (Ledoit y Wolf, Tu y Zhou, Holm, etc.), que no cuentan entre las 15 referencias.

**`verificaciones/`: evidencia de replicación.**
- Corridas y comparaciones cifra por cifra en siete entornos (Python 3.10 a 3.14, pandas 2.2 a 3.1, Linux y Windows con Spyder), incluidas las versiones mínimas de `requirements.txt`.
- Todas terminan en `[OK]`. El índice está en `verificaciones/LEEME.md`.

**`defensa/`.** Notas de cada integrante sobre sus artículos y su conexión con el código y las cifras.

**Artículos en PDF.**
- No se suben porque el repositorio es público y los PDF tienen derechos de autor.
- Cada artículo se identifica por su DOI (`referencias_E2.csv`), y la columna `pagina` dice qué versión se leyó (por ejemplo, NBER Working Paper 20439) y en qué páginas se comprobó cada uso.

## 10. Problemas frecuentes

| Mensaje | Solución |
|---|---|
| `ModuleNotFoundError: No module named 'openpyxl'` (u otro paquete) | `pip install -r requirements.txt` (o `%pip install openpyxl` en la consola de Spyder) |
| `python` no se reconoce (Windows) | Usar `py codigo\main.py` y `py -m pip install -r requirements.txt` |
| `FileNotFoundError` en `datos/` | La carpeta `datos/` debe estar junto a `codigo/`, como en el repositorio. No mover `main.py` fuera de `codigo/` |
| La consola dice 626 cifras y `scikit-learn no instalado` | Correcto: solo se omite la validación V01. Con `pip install scikit-learn` vuelven a ser 627 |
| Spyder muestra la salida dos veces | Solo es la consola de Spyder. `resultados/log_ejecucion.txt` tiene la salida una vez. Se puede reiniciar la consola (Ctrl+.) y volver a correr |
| Avisos `DeprecationWarning` o `FutureWarning` de pandas | No afectan los resultados |
