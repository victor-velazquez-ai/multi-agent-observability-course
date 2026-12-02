# OBS-INC-001 — congelación previa

El incidente fue diseñado antes de ejecutar una llamada medida. La versión 2
duplica deliberadamente el timeline de MX-2048: una vez dentro de las
instrucciones y otra dentro del contexto. Las versiones 1 y 3 reciben contexto
compacto. Caso, modelo, parámetros y topología permanecen constantes.

`manifest.json` contiene los hashes de las tres versiones y un hash canónico
del propio manifiesto, calculado sin el campo `manifest_sha256`. Cualquier
cambio posterior exige un nuevo incidente; no se sobrescribe esta ronda para
mejorar un resultado.

