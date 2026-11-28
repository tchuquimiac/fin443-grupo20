# Verificaciones: el comando reproduce las cifras en otros computadores y entornos

Cada comparación la hizo `codigo/comparar_corridas.py`.
- **Qué compara:** las 627 cifras de `resultados/cifras_informe.csv` del repositorio contra las de otra corrida de `python codigo/main.py`, una por una.
- **Criterio:** textos exactos; números con tolerancia relativa 1e-10, porque entre versiones de numpy y pandas puede cambiar el último dígito binario.
- **Resultado:** todas terminan en `[OK] Las dos corridas producen las mismas cifras.`

| Entorno | Sistema | Python | pandas | numpy | Archivos |
|---|---|---|---|---|---|
| Referencia: la corrida de `resultados/` | Linux | 3.13.18 | 3.0.5 | 2.5.3 | `resultados/log_ejecucion.txt` |
| Computador de Tomás (27-11) | Linux | 3.10.12 | 2.3.3 | 2.2.6 | `comparacion_entorno_claude_vs_pc_tomas.txt` |
| Clon limpio con entorno nuevo (27-11) | Linux | 3.13.18 | 3.1.1 | 2.5.5 | `comparacion_clon_limpio_venv_nuevo.txt`, `corrida_clon_limpio.txt` |
| PC de Tomás con Spyder, ZIP de GitHub (28-11) | Windows | 3.12.11 | 3.0.0 | 2.4.2 | `comparacion_pc_tomas_windows_spyder.txt`, `corrida_pc_tomas_windows_spyder.txt` |
| Clon nuevo, `resultados/` borrado, entorno nuevo (28-11) | Linux | 3.10.20 | 2.3.3 | 2.2.6 | `comparacion_entorno_nuevo_py310.txt`, `corrida_entorno_nuevo_py310.txt` |
| Igual, con las versiones mínimas de `requirements.txt` (28-11) | Linux | 3.11.15 | 2.2.0 | 1.26.4 | `comparacion_entorno_nuevo_py311_versiones_minimas.txt`, `corrida_entorno_nuevo_py311_versiones_minimas.txt` |
| Igual, con la última versión de Python (28-11) | Linux | 3.14.6 | 3.1.1 | 2.5.5 | `comparacion_entorno_nuevo_py314.txt`, `corrida_entorno_nuevo_py314.txt` |

Notas:
- En el PC Windows no estaba instalado scikit-learn. Por eso esa corrida tiene 626 cifras: falta solo la validación V01, que usa ese paquete, y las otras 626 coinciden.
- Para agregar una verificación en otro computador: `python codigo/comparar_corridas.py <nombre>`. Deja aquí `corrida_<nombre>.txt` y `comparacion_<nombre>.txt`, y no cambia `resultados/`.
