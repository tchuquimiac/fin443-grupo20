# Notas de defensa – Mateo Campos (referencias 5 a 8)

Proyecto: ¿superan fuera de muestra la mínima varianza, la paridad de riesgo y las versiones escaladas por volatilidad (_VM) a 1/N en el IPSA, netas de costos de transacción?

Mis cuatro artículos sostienen dos partes del proyecto:

- **Costos de transacción:** Abdi y Ranaldo (2017) para el spread y DeMiguel et al. (2015) para descontar costos y tratar el error de estimación.
- **Inferencia y escepticismo frente al backtest:** Harvey et al. (2016) para el ajuste de Holm y Hou et al. (2020) para la robustez y la replicabilidad.

Todas las líneas citadas son de `codigo/main.py`. Las cifras llevan su ID de `resultados/cifras_informe.csv`.

---

## 5. Hou, Xue y Zhang (2020), *Replicating anomalies*, RFS 33(5), 2019–2133

- **Qué hace:** replica con un mismo procedimiento toda la literatura de anomalías de finanzas y contabilidad.
- **Datos:** una biblioteca de 447 variables de anomalías en acciones de EE. UU. (versión NBER de 2017).
- **Método:** controla las microcaps con cortes de NYSE y retornos ponderados por valor (PDF p. 3). Según Fama y French (2008), que el artículo cita, en el universo NYSE-Amex-NASDAQ las microcaps son solo el 3 % de la capitalización pero el 60 % de las acciones; los autores las señalan como la razón principal de que su réplica difiera de los estudios originales.
- **Hallazgo (PDF p. 2):**
  - 286 anomalías (64 %) no son significativas al 5 %, entre ellas 95 de las 102 variables de liquidez.
  - Con un umbral de t = 3, las no significativas suben a 380 (85 %).
  - Las 161 que sobreviven suelen tener magnitudes menores que las publicadas.
  - Conclusión de los autores: los mercados son más eficientes de lo que se creía.
- **Uso en el proyecto (informe §2 y §7):** cautela ante resultados de backtest. Por eso:
  1. reportamos las 18 estrategias evaluadas (O04), incluidas las que quiebran, y no solo las que salen bien;
  2. hacemos robustez cambiando un supuesto a la vez (Tabla de robustez, T6);
  3. corremos 16 validaciones automáticas (V01–V16, sección 10 de la consola);
  4. cada cifra del informe se regenera con un solo comando y lleva su ID y su línea de código (`cifras_informe.csv` y `mapa_cifras_informe.csv`; la auditoría da 0 números escritos a mano).
- **Código:**
  - registro de cifras: `cifra` (línea 143) y `tabla` (línea 162);
  - robustez: `robustez` (línea 967), con R1 en la línea 973, R2 en la 979, R4 en la 983 y R3 en la 989;
  - validaciones: PARTE 13 (líneas 1072–1260);
  - comparación entre computadores: `codigo/comparar_corridas.py`.
- **Resultado:** el resultado negativo resiste la robustez.
  - Con bloques de 10 días, 0 estrategias tienen p < 5 % aun sin ajustar (R04).
  - Las que superan a 1/N en Sharpe neto son 2, 4, 2 y 1 en la muestra principal, R1, R2 y R4 (R08–R11). Ninguna es significativa.
  - La ventaja de Tu y Zhou se da vuelta en el subperíodo R2 (−0,704; T6.TZ_M.R2_desde_2022_10).

## 6. Harvey, Liu y Zhu (2016), *… and the cross-section of expected returns*, RFS 29(1), 5–68

- **Qué hace:** propone un marco de pruebas múltiples para fijar qué umbral de significancia exigir a un factor nuevo, cuando cientos de factores ya se probaron con los mismos datos.
- **Datos:** 316 factores publicados (recopilación de los autores), desde las primeras pruebas empíricas de 1967.
- **Hallazgo (PDF p. 2):**
  - Con tanta minería de datos, el criterio usual (t > 2) no tiene sentido; un factor nuevo necesita un estadístico t mayor que 3,0.
  - En la p. 14 (Tabla 3) presentan tres ajustes:
    - Bonferroni: un solo paso; controla la probabilidad de al menos un falso positivo (FWER).
    - Holm: secuencial; controla la FWER.
    - BHY: secuencial; controla la proporción esperada de falsos descubrimientos (FDR), un criterio menos estricto.
- **Uso en el proyecto (informe §2 y §4.6):** comparamos 13 estrategias con 1/N (P02), así que ajustamos los p-valores por Holm (Holm, 1979). Si no se ajusta, con 13 pruebas aumenta la probabilidad de encontrar alguna "significativa" por azar.
- **Código:**
  - función `holm` (línea 905); la fórmula está en la línea 911:
    - se ordenan los p de menor a mayor;
    - el k-ésimo se multiplica por (m − k + 1), con tope en 1;
    - se toma el máximo acumulado, para que los ajustados no bajen.
  - se aplica a los p del bootstrap en `main()` (línea 1444);
  - P01 está en la línea 1451 y P05 en la 1455.
- **Resultado:**
  - El menor p-valor del bootstrap es 0,11 (P03). Multiplicado por 13 supera 1, así que con Holm todos quedan en 1,00 (P05).
  - Hay 0 rechazos al 5 % (P01).
  - Ninguna estrategia es significativa ni siquiera sin ajustar, así que el ajuste no cambia la conclusión: la refuerza.

## 7. DeMiguel, Martín-Utrera y Nogales (2015), *Parameter uncertainty in multiperiod portfolio optimization with transaction costs*, JFQA 50(6), 1443–1471

- **Qué hace:** estudia cuánto pierde un inversionista multiperíodo por el error de estimación cuando hay costos de transacción.
- **Datos:**
  - simulaciones con N = 25 y 50 activos;
  - un conjunto empírico de futuros de commodities: metales de la London Metal Exchange, COMEX y café, cacao y azúcar del New York Board of Trade.
- **Hallazgo (PDF p. 1):**
  - La pérdida esperada es el producto de dos términos: la pérdida de un período sin costos (la de Kan y Zhou, 2007) y un término multiperíodo.
  - Proponen dos carteras de encogimiento: una combina Markowitz con una cartera objetivo y otra encoge la velocidad a la que se transa.
  - Ignorar los costos, el error de estimación o ambos produce grandes pérdidas fuera de muestra.
- **Cómo evalúan:**
  - covarianza encogida de Ledoit y Wolf (2004) (nota 10, PDF p. 15);
  - significancia con bootstrap estacionario de Politis y Romano, 1000 remuestras y bloque b = 5, con el p-valor de Ledoit y Wolf (2008, Remark 2.1) (PDF p. 16).
- **Uso en el proyecto (informe §2 y §4.6):**
  1. todo el análisis principal es neto de costos (T2);
  2. el error de estimación se trata con la covarianza de Ledoit-Wolf (versiones _LW) y con Tu y Zhou, que también es un encogimiento: combina 1/N con Markowitz;
  3. nuestro test usa el mismo largo de bloque (5 días) y el p-valor de Ledoit y Wolf.
  - Diferencia que conviene saber: nosotros usamos bootstrap circular por bloques de largo fijo, con 4999 remuestras y semilla fija; ellos usan bootstrap estacionario con 1000.
- **Código:**
  - `cov_ledoit_wolf` (línea 457); la intensidad de encogimiento está en la línea 467, con un promedio de 0,104 (C03);
  - `pesos_tz` (línea 547); el δ está en la línea 564, con promedio 0,126 y rango 0,033–0,514 (C04);
  - `test_bootstrap` (línea 880); el p-valor está en la línea 902;
  - parámetros en la PARTE 0: `BOOT_BLOQUE` (línea 65), `BOOT_REPS` (línea 66) y `SEMILLA` (línea 67).
- **Resultado:**
  - Los costos pesan distinto según la rotación: 1/N paga 0,31 % al año, la mínima varianza (LW) 1,32 % y Tu y Zhou 18,6 % (T2.*.costo_anual).
  - Tu y Zhou supera a 1/N en Sharpe neto (0,440 contra 0,309), pero deja de hacerlo con un costo de 89 pb por unidad transada, contra 33 pb estimados (T3.TZ_M), y la diferencia no es significativa (p bootstrap 0,75).

## 8. Abdi y Ranaldo (2017), *A simple estimation of bid-ask spreads from daily close, high, and low prices*, RFS 30(12), 4437–4480

- **Qué hace:** estima el spread bid-ask cuando no hay datos de cotizaciones, solo con los precios de cierre, máximo y mínimo de cada día.
- **Intuición:**
  - El punto medio del día se aproxima con η_t = (ln máximo + ln mínimo) / 2.
  - El cierre c_t = ln cierre cae en el bid o en el ask, así que "rebota" alrededor de ese punto medio.
  - La covarianza de ese rebote entre dos días seguidos revela el spread: ŝ² = 4 · E[(c_t − η_t)(c_t − η_{t+1})] (ec. 9, PDF p. 13).
- **Datos:** acciones de EE. UU., contra el spread efectivo de TAQ (alta frecuencia).
- **Hallazgo (PDF p. 2):**
  - entre los estimadores de baja frecuencia, es el de mayor correlación (entre acciones y en el tiempo) con el spread efectivo de TAQ;
  - es el más preciso en acciones poco líquidas.
- **Estimaciones negativas (PDF p. 14):** hay dos correcciones.
  - "Monthly corrected" (ec. 10): si el promedio del mes da negativo, se lleva a cero.
  - "Two-day corrected" (ec. 11): se lleva a cero cada par de días negativo y luego se promedia.
  - Además se descartan los meses con menos de 12 días con transacción (PDF p. 31), y la nota 13 (p. 21) define qué día es aplicable.
- **Uso en el proyecto (informe §2, §3 y §4.5):**
  - el spread de cada acción-mes se estima con la ec. 10 (principal) y con la ec. 11 en la sensibilidad (T5);
  - se usan solo pares de días del mismo mes, con transacción en ambos y al menos 12 pares (`MIN_PARES_SPREAD`, línea 63); si no hay suficientes, se usa la mediana del mes (119 casos, S05);
  - el costo de cada rebalanceo es el medio spread por unidad transada: C_t = Σ (ŝ/2)|Δw| (como en Novy-Marx y Velikov, 2016).
- **Código:**
  - `spreads_mensuales` (línea 726): ec. 10 en la línea 740, ec. 11 en la 742 y el mínimo de pares en la 743;
  - `spread_rebalanceo` (línea 746); el reemplazo por la mediana está en la línea 756;
  - `costos_por_rebalanceo` (línea 759); la fórmula está en la línea 761;
  - el costo se descuenta el primer día del mes en `simular` (línea 677);
  - el caso a mano de la validación V15 está en la línea 1249.
- **Resultado:**
  - spread mediano de una acción-mes: 0,69 % (S01); medio spread: 0,34 % (S02);
  - 31 % de las acciones-mes dan cero (S03); con la versión two-day, el spread mediano es 0,81 % (S04);
  - el 98,5 % de los días-acción sirve para estimar (D09);
  - 1/N neto queda en 0,309 con la ec. 10, 0,304 con la ec. 11 y 0,281 con un costo fijo de 100 pb (T5);
  - V15: con un spread verdadero de 2 %, el estimador da 0,0200.

---

## Preguntas probables

- **¿Por qué estimar el spread y no usar un costo fijo?**
  - Sin Bloomberg no tenemos bid y ask. Abdi y Ranaldo usa datos públicos y da un costo distinto por acción y por mes.
  - Igual mostramos costos fijos de 10, 25, 50 y 100 pb (T5) y el costo de equilibrio, que no depende del estimador.
- **¿Por qué el 31 % de los spreads da cero?**
  - La ec. 10 lleva a cero las estimaciones negativas, que aparecen sobre todo cuando el spread es chico frente al ruido del precio.
  - Esos ceros bajan el costo estimado. Por eso importa que el resultado se mantenga con costos fijos más altos y que el costo de equilibrio no cambie la conclusión.
- **¿Por qué medio spread?** Quien compra paga el ask y quien vende recibe el bid: frente al punto medio, cada unidad transada cuesta medio spread.
- **¿Por qué la versión mensual como principal?** El artículo discute que la mensual tiende a tener menos sesgo y que la two-day se asocia mejor con los datos reales. Usamos la mensual y mostramos la otra en la sensibilidad: 0,309 contra 0,304 en 1/N.
- **¿Por qué Holm y no Bonferroni o BHY?**
  - Holm controla la misma tasa de error que Bonferroni, pero es secuencial y rechaza al menos lo mismo.
  - BHY controla otra tasa (FDR), menos estricta.
  - Aquí da igual: ningún p sin ajustar es menor que 5 %.
- **¿Por qué el bootstrap studentizado y bloques de 5 días?**
  - Ledoit y Wolf (2008) lo recomiendan para muestras finitas.
  - Los bloques conservan la dependencia entre días seguidos; DeMiguel et al. usan el mismo largo.
  - Con bloques de 10 días (R3) tampoco hay ninguna significativa.
- **¿Qué es el costo de equilibrio?**
  - Es el costo plano por unidad transada que iguala el Sharpe neto de una estrategia con el de 1/N; ambas pagan y se toma el primer cruce (función `costo_equilibrio`, línea 778).
  - V12 comprueba que en ese costo los dos Sharpe coinciden.
  - Solo existe para Tu y Zhou: el resto no supera a 1/N ni con costo cero, así que su desventaja no viene de los costos.
- **¿Qué versión leíste?**
  - Hou: NBER Working Paper 23394 (2017). Las cifras de 447, 64 % y 85 % son de esa versión; si preguntan por la publicada, la conclusión es la misma pero las cifras exactas pueden diferir.
  - Harvey: NBER Working Paper 20592 (2014).
  - DeMiguel: Working Paper 13-21 de la U. Carlos III (2013).
  - Abdi y Ranaldo: Working Paper SBF-HSG 2016/04 (versión de abril de 2017).
