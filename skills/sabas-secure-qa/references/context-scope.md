# Alcance y límites de security_context.py

El script solo lee el repositorio y emite metadatos. No ejecuta el código,
no demuestra vulnerabilidades y no sustituye a pruebas ni escáneres.

Las señales de control se comparan por fichero y capa. Una coincidencia
en ambos lados indica modificación y una coincidencia solo en el lado
anterior indica retirada. Ambas requieren revisar el control efectivo.
El informe identifica la categoría, el fichero y el tipo de cambio, sin
copiar líneas eliminadas.

El ámbito incluye JavaScript de módulos, C/C++, Arduino y entradas de
compilación como `CMakeLists.txt`, `Makefile` y `meson.build`. Se revisa
el código de `build/` y `dist/` cuando aparece en el diff de Git, y se
excluyen sus salidas locales no versionadas y las dependencias vendorizadas.

```bash
python scripts/security_context.py --repo /ruta/del/proyecto
python scripts/security_context.py --repo /ruta/del/proyecto --base SHA_COMPLETO_APROBADO
```

- Sin `--base`: compara HEAD, índice y árbol de trabajo e incluye archivos
  nuevos no ignorados. No audita lo que ya estaba en HEAD.
- Con `--base`: compara el árbol de la revisión aprobada con el índice y
  revisa también los cambios del árbol de trabajo. Incluye cambios
  commiteados desde la base elegida. Para un PR usa la base de comparación
  acordada (normalmente el ancestro común); el script no hace fetch.
- `CHANGES`: hay cambios en ese ámbito. `NO_CHANGES`: no se observan
  cambios allí; no se asigna nivel ni huella y no es una auditoría limpia
  del repositorio.
- `NOT_VERIFIED`: Git no pudo establecer el ámbito. La salida no incluye
  una huella utilizable; R3 es una recomendación conservadora de revisión,
  no un hallazgo. No simules resultados si falta la base o Git no funciona.

La huella incluye el ámbito. Una huella de `--base` no acredita el alcance
por defecto ni a la inversa. Conserva evidencias de las pruebas por separado.
Las señales de entradas PHP y acceso SQL indican qué revisar; la inspección
de texto acotada no comprueba flujo de datos, autorización o escape real.

Las [pruebas de alcance](../../../tests/test_context_scope_cases.py) del
repositorio cubren los casos con datos ficticios. El modo `--observe`
permite contrastar revisiones del clasificador usando los mismos casos.
