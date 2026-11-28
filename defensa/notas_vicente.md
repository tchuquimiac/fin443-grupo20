# Notas de defensa – Vicente Parodi (referencias 4 y 13 a 15)

Proyecto: ¿superan fuera de muestra la mínima varianza, la paridad de riesgo y las versiones escaladas por volatilidad (_VM) a 1/N en el IPSA, netas de costos de transacción?

Mis cuatro artículos sostienen dos partes del proyecto:

- **Por qué estudiar Chile:** Harvey (1995), parte del aporte propio.
- **La liquidez del IPSA:**
  - Bekaert et al. (2007): la proporción de retornos cero de la tabla de liquidez;
  - Pástor y Stambaugh (2003): la liquidez como riesgo, que motiva el costo de equilibrio y es una limitación declarada;
  - Amihud (2002): la iliquidez con que se valida el spread estimado (V10).

Todas las líneas citadas son de `codigo/main.py`. Las cifras llevan su ID de `resultados/cifras_informe.csv`.

---

## 4. Harvey (1995), *Predictable risk and returns in emerging markets*, RFS 8(3), 773–816

- **Qué hace:** estudia si los modelos globales de valoración explican los retornos de los mercados emergentes y si esos retornos son predecibles.
- **Datos:** índices de 20 mercados emergentes con datos de la IFC (Banco Mundial), entre ellos Chile; 8 países tienen datos desde 1976.
- **Hallazgo (PDF p. 2):**
  - los emergentes tienen retornos esperados y volatilidad altos;
  - su baja correlación con los desarrollados reduce el riesgo de un inversionista mundial;
  - los modelos que suponen mercados completamente integrados no explican el corte transversal;
  - la información local pesa más que en los desarrollados.
  - Dato de Chile: con el CAPM mundial, su error de valoración es de 29,7 % anual (t = 2,9) en la muestra completa y de 43,9 % (t = 3,9) en 1986–1992 (Tabla 4 del working paper).
- **Uso en el proyecto (informe §1 y §6):**
  - justifica estudiar Chile por separado: es un mercado emergente donde la evidencia de EE. UU. no tiene por qué repetirse;
  - es el primer punto del aporte propio.
- **En el código:** no es una función. Está en la elección del universo: los miembros del IPSA de cada fecha (PARTE 3, `miembros_vigentes`, línea 361) y la tasa libre de riesgo local, la TPM del Banco Central.
- **Resultado relacionado:** en Chile el escalamiento por volatilidad, que en EE. UU. mejora el Sharpe (Moreira y Muir, 2017), empeora las 6 carteras base (O06/O07).

## 13. Bekaert, Harvey y Lundblad (2007), *Liquidity and expected returns: Lessons from emerging markets*, RFS 20(6), 1783–1831

- **Qué hace:** estudia si la liquidez afecta los retornos esperados en los mercados emergentes.
- **Datos:** 19 mercados emergentes (incluye Chile), con retornos diarios por empresa (PDF p. 5).
- **Medida principal (PDF p. 6):**
  - una transformación de la proporción de días con retorno igual a cero, promediada en el mes;
  - un retorno cero indica que no hubo transacción o que el precio no se movió;
  - la ventaja es que solo necesita la serie de retornos diarios.
- **Hallazgo (PDF p. 2):**
  - esta medida predice retornos futuros, y otras como la rotación no;
  - los shocks de liquidez inesperados se mueven con los retornos como lo haría un factor valorado;
  - la liquidez local sigue importando después de la liberalización.
- **Uso en el proyecto (informe §2 y §3):** la proporción de retornos cero es la medida descriptiva de la liquidez del IPSA por año (columna "Ret. cero" de la Tabla 1 del informe, tabla S06).
- **Código:**
  - `liquidez` (línea 806); la proporción de retornos cero está en la línea 813 (días con retorno igual a cero entre los días con retorno);
  - el promedio por año se calcula en `main()` (línea 1373).
- **Resultado:**
  - la proporción va de 1,7 % (2018) a 3,9 % (2019) y es 2,5 % en 2026 (S06.*.prop_retornos_cero_promedio);
  - es baja porque las acciones del IPSA son las más transadas de Chile;
  - en los mismos años, el spread mediano va de 0,50 % a 0,88 % (S06.*.spread_mediano).

## 14. Pástor y Stambaugh (2003), *Liquidity risk and expected stock returns*, JPE 111(3), 642–685

- **Qué hace:** estudia si la liquidez agregada del mercado es una variable de estado valorada en los precios, es decir, un riesgo sistemático.
- **Datos:** acciones de NYSE y AMEX (CRSP), 1966–1999.
- **Medida:**
  - la liquidez de cada acción se mide con datos diarios de retorno y volumen: cuánto se revierte el retorno después de un día con mucho volumen; más reversión significa menos liquidez;
  - la liquidez del mercado es el promedio simple de las acciones.
- **Hallazgo (PDF p. 2, leído con OCR; introducción, pp. 3–4):**
  - las acciones más sensibles a la liquidez agregada (con mayor "beta de liquidez") tienen retornos esperados mayores;
  - la diferencia entre los deciles extremos de betas predichas da un alfa de 7,5 % anual, ajustando por mercado, tamaño, valor y momentum.
- **Uso en el proyecto (informe §2 y §8):**
  - la liquidez es un riesgo, y en un mercado poco líquido como el chileno los costos importan; eso motiva medir el costo de equilibrio de cada estrategia;
  - limitación declarada en la ficha de riesgo: no modelamos el riesgo de liquidez.
- **Código:** no se implementa (es la limitación). Lo más cercano es `costo_equilibrio` (línea 778), que mide cuánto costo aguanta cada estrategia.
- **Resultado:**
  - solo Tu y Zhou tiene costo de equilibrio: 89 pb por unidad transada contra 33 pb estimados (T3.TZ_M);
  - las demás no superan a 1/N ni sin costos.

## 15. Amihud (2002), *Illiquidity and stock returns: Cross-section and time-series effects*, JFM 5(1), 31–56

- **Qué hace:** estudia cómo afecta la iliquidez a los retornos, entre acciones y en el tiempo.
- **Datos:** acciones de NYSE, 1964–1997.
- **Medida ILLIQ (PDF p. 3; ec. 1, p. 7):**
  - el promedio en un año del cociente diario entre el retorno absoluto y el monto transado en dólares;
  - se interpreta como cuánto se mueve el precio por cada dólar transado.
- **Hallazgo (PDF p. 2):**
  - los retornos esperados crecen con la iliquidez esperada;
  - el efecto es mayor en las empresas pequeñas;
  - cuando sube la iliquidez esperada del mercado, sube el retorno en exceso (premio por iliquidez).
- **Uso en el proyecto (informe §2 y §7):**
  - validación V10: si el spread estimado de Abdi y Ranaldo mide bien la liquidez, debe correlacionar positivamente con la iliquidez de Amihud;
  - se calcula por año, como en el artículo.
- **Código:**
  - `liquidez` (línea 806): ILLIQ = |r| / (precio × volumen) × 10⁶, por millón de pesos, solo en días con volumen (línea 812);
  - V10 en `validar_costos_y_test` (líneas 1205–1213): en cada año con al menos 10 acciones se calcula la correlación de Spearman entre acciones (línea 1212) y luego se promedian los años (línea 1213).
- **Resultado:**
  - la correlación promedio es 0,137 en 10 años (V10), positiva como se esperaba ([OK]);
  - se compara entre acciones dentro de cada año y no a lo largo del tiempo porque el volumen de Yahoo cambia de escala: el monto mediano diario es 1.601 MM CLP en 2018, entre 99 y 319 entre 2019 y 2024, y cerca de 2.000 en 2025–2026 (S06.*.monto_mediano_MMCLP_yahoo).

---

## Preguntas probables

- **¿Por qué el aporte propio es Chile?** Harvey (1995): en los emergentes pesa la información local y los modelos globales no explican sus retornos, así que los resultados de EE. UU. no se pueden trasladar sin probarlos.
- **¿Por qué no usar Amihud como costo de transacción?**
  - Amihud mide impacto en precio por monto transado, no un costo en porcentaje por unidad transada.
  - Además el volumen de Yahoo cambia de escala.
  - El costo lo da Abdi y Ranaldo, y Amihud solo sirve para validarlo.
- **¿Qué significa V10 = 0,137?**
  - Las acciones con mayor spread estimado tienden a ser más ilíquidas según Amihud.
  - No es más alta porque miden dimensiones distintas de la liquidez (spread contra impacto en precio) y porque el spread estimado es ruidoso: un 31 % de las acciones-mes da cero (S03).
- **¿Por qué hay tan pocos retornos cero?** El IPSA reúne las acciones más transadas de Chile, que transan y cambian de precio casi todos los días.
- **¿Qué es un beta de liquidez?** La sensibilidad del retorno de una acción a los cambios inesperados en la liquidez de todo el mercado.
- **¿Por qué no modelaron el riesgo de liquidez?**
  - No es la pregunta del proyecto, que compara reglas de cartera netas de costos.
  - Con datos de Yahoo el volumen no es comparable en el tiempo.
  - Está declarado como limitación.
- **¿Qué versión leíste?**
  - Harvey: NBER Working Paper 4621 (1994).
  - Bekaert et al.: NBER Working Paper 11413 (2005).
  - Pástor y Stambaugh: NBER Working Paper 8462 (2001); el resumen se leyó con OCR.
  - Amihud: manuscrito del autor (agosto de 2000).
