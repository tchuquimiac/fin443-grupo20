# Instrucciones para asistentes de IA (Claude, Codex, etc.) que trabajen en este repositorio

Proyecto E2 de FIN443 (Nugget FC): carteras basadas en riesgo vs 1/N en el IPSA, con datos públicos.

## Reglas
1. **Un solo programa:** `codigo/main.py`. Se corre con `python codigo/main.py` (o F5 en Spyder) y regenera todo `resultados/`. No agregues otros scripts al cálculo.
2. **No edites `datos/`:** son los datos originales descargados el 27-11-2026. `codigo/00_descargar_datos.py` los sobrescribe y no se corre.
3. **Parámetros solo en la PARTE 0** de `main.py` (ventana, costos, período, acciones a excluir). Para cambiar un supuesto, cambia un valor ahí y vuelve a correr.
4. **Cada número que se reporte pasa por `cifra(id, descripción, valor, unidad, calc=…, base=…)` o `tabla(…, calc={…})`.**
   - `calc` es la marca de comentario `[C:nombre]` que va al final de la línea que calcula el valor. Si se omite, cuenta la propia línea de la llamada.
   - Toda columna de una tabla necesita su marca.
   - No reportes números calculados fuera del código.
5. **El informe no lleva números escritos a mano.**
   - Edita `informe/plantilla_informe.tex` usando marcadores `<<ID|formato>>` y regenera con `python informe/generar_informe.py`.
   - `resultados/auditoria_informe.txt` debe decir 0 números escritos a mano.
6. **Citas:** solo las 15 de `referencias_E2.csv` y las fuentes de métodos de `informe/fuentes_metodo.csv`. Toda afirmación atribuida a un artículo debe estar en su PDF, con la página anotada en `referencias_E2.csv`.
7. **Después de cualquier cambio de código:**
   - corre `main.py` y confirma 16 validaciones [OK] (V01–V16) en la sección 10 de la consola;
   - corre `python codigo/comparar_corridas.py <cifras_antes.csv> resultados/cifras_informe.csv` para ver qué cifras cambiaron;
   - registra el cambio y el prompt en `bitacora_ia.md`.
