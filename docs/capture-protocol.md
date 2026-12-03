# Protocolo de captura

Cada módulo `obs_course.demos.obs_X_Y` escribe `command.txt`, `stdout.txt`,
`stderr.txt`, `run.json`, artifacts propios y `manifest.json`. Solo si
`COURSE_STUDIO_ASSETS` está definida, el paquete se copia además en
`<COURSE_STUDIO_ASSETS>/<lesson-id>/` (espejo editorial del estudio de video).

Una UI de vendor solo se acepta con un PNG real de Edge y un JSON exportado
para el mismo trace ID. El replay local se etiqueta como propio y nunca imita
la interfaz de Langfuse o LangSmith.

