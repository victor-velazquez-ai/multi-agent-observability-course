# Observabilidad para sistemas multi-agente

Repositorio reproducible del curso 06 en español. Instrumenta la mesa de
excepciones de **Meridian Logistics**, una empresa totalmente ficticia, con
OpenTelemetry, Langfuse y LangSmith. El incidente `OBS-INC-001` fue escrito y
congelado antes de medirlo: billing v2 duplica el timeline de MX-2048.

Los datos son sintéticos. Ninguna demo envía correos, publica créditos, opera
un envío ni usa una cuenta AWS.

## Preparación

Funciona igual en Windows, macOS y Linux. Solo necesitas Git y
[uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
git clone https://github.com/victor-velazquez-ai/multi-agent-observability-course
cd multi-agent-observability-course
uv sync --frozen --python 3.12.12
```

`pyproject.toml` exige Python 3.12.12, la versión con la que se produjeron las
capturas. Si no lo tienes, uv lo descarga en el primer `uv sync`. Después usa
siempre `uv run --frozen`.

Las claves solo hacen falta para las capturas live. Si las vas a usar, copia la
plantilla, que contiene solo nombres de variables. Git ignora `.env`:

```bash
cp .env.example .env              # Windows PowerShell: Copy-Item .env.example .env
```

## Qué funciona sin claves y qué cuesta

| Paso | Comando | Necesita | Costo |
|---|---|---|---|
| Check completo | `uv run --frozen python scripts/check.py` | nada | 0 |
| Tests offline | `uv run --frozen pytest -m "not live and not heavy"` | nada | 0 |
| Ejercicios | `uv run --frozen pytest exercises/s01` (… `s06`) | nada | 0 |
| Las 17 demos | `uv run --frozen python scripts/capture_all.py` | nada | 0 |
| Validar capturas | `uv run --frozen python scripts/validate_artifacts.py` | nada | 0 |
| Smoke OTLP dual | `make capture-otel` | Langfuse + LangSmith | 0 en OpenAI |
| Captura live | `make capture-live-openai` | OpenAI (+ Langfuse/LangSmith opcionales) | ≈ USD 0.0006 |

Lo offline reproduce el curso con las capturas comprometidas en `artifacts/`.
Lee `artifacts/replay/live-runs.json`, la medición real de OpenAI, y no llama a
ninguna API. La captura live de v1, v2 y v3 hizo 9 llamadas reales a
`gpt-6-luna` por USD 0.00056. El ledger comprometido
(`artifacts/ledger/openai-ledger.json`) suma 14 llamadas y USD 0.00091. Es una
estimación por tarifa pública, no una factura. Langfuse y LangSmith usan
cuentas propias: el curso cabe en sus planes gratuitos.

`make` es opcional. Cada target del `Makefile` es una línea `uv run --frozen …`
que puedes copiar tal cual. En Windows, `scripts/check.ps1`,
`scripts/verify-captures.ps1` y `scripts/load-secrets.ps1` hacen lo mismo
desde PowerShell.

## Qué se adaptó del curso 02

La mesa Meridian deriva de
[`langgraph-agents-course`](https://github.com/victor-velazquez-ai/langgraph-agents-course).
Se conservan MX-2048, supervisor, especialistas de tracking, billing y
communication, contexto mínimo por especialista y revisión humana antes de un
crédito de USD 1,850. Aquí se eliminan servidor, memoria extensa y rutas que no
aportan al diagnóstico. Los datos operativos se ampliaron en inglés y toda la
instrumentación es nueva. El detalle está en `docs/copied-vs-simplified.md`.

## Modo offline por defecto

Cada demo funciona sin cuenta ni clave. Usa replay determinista, marca sus
métricas como `narratable_metrics=false` y escribe un paquete completo en
`artifacts/captures/<lesson-id>/`. Cuando existe
`artifacts/replay/live-runs.json`, las mismas demos consumen la medición real de
OpenAI y marcan `narratable_metrics=true`.

```bash
uv run --frozen python scripts/capture_all.py
uv run --frozen python scripts/check.py
```

Las demos reescriben `artifacts/captures/` en tu clon. `git restore artifacts`
vuelve a las capturas publicadas.

`scripts/check.py` funciona sin red después del sync inicial. Comprueba el lock,
pasa Ruff y los tests, y luego corre los ejercicios contra `solution.py`.
También revisa el realismo de los datos y los 17 manifests con su redacción.
No escribe fuera del repositorio.

## Cuentas y claves para capturas live

No pegues claves en el código, en un commit ni en la terminal. Ponlas en `.env`,
que Git ignora, o en variables de entorno del proceso.

- OpenAI: `OPENAI_API_KEY`; modelo medido `gpt-6-luna`, Responses API.
- Langfuse Cloud US: `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` y
  `LANGFUSE_BASE_URL=https://us.cloud.langfuse.com`.
- LangSmith GCP US: `LANGSMITH_API_KEY`, `LANGSMITH_WORKSPACE_ID`,
  `LANGSMITH_AGENT_ID=meridian-exceptions` y
  `LANGSMITH_AGENT_ENVIRONMENT=local`.

`scripts/with_secrets.py` lee primero el entorno y después `.env`. Pasa los
valores solo al proceso hijo y nunca los imprime; solo muestra los nombres
cargados.

```bash
uv run --frozen python scripts/with_secrets.py --scope all scripts/capture_live.py
```

En Windows, `scripts/load-secrets.ps1 -Scope all -PythonScript scripts/capture_live.py`
hace lo mismo.

La captura live se niega a llamar OpenAI hasta que Git demuestre que
`incident/OBS-INC-001/manifest.json` ya pertenece a un commit. Cada request usa
cache por hash, reserva conservadora y hard stop agregado de USD 0.50. El SDK
no hace retries ocultos. Las repeticiones idénticas son cache hit y no gastan.
Un cache hit dura milisegundos, así que no mide latencia: para medirla,
`OBS_OPENAI_CACHE=refresh` ignora el cache una vez, pasa por el mismo ledger y
reemplaza cada entrada. El loader elimina `LANGSMITH_TRACING` y
`LANGSMITH_OTEL_ENABLED` aunque estén definidas: el tracer propio de LangChain
duplicaría cada llamada como un span `ChatOpenAI` con tokens y costo repetidos.
No definas `LANGSMITH_PROJECT`, que choca con el agent addressing.

Langfuse y LangSmith son opcionales para aprender offline, pero sus lecciones
del video usan exports y screenshots reales. El proceso emite un mismo árbol a
dos exporters OTLP/HTTP; no levanta Collector, Docker ni navegador descargado.

El smoke OTLP no llama a OpenAI:

```bash
uv run --frozen python scripts/with_secrets.py --scope vendors scripts/capture_otel.py
```

Las dos capturas live reescriben las capturas, los exports de vendor y el ledger
de tu clon con tus propias trazas.

## Demos

Añade `--capture-dir artifacts/captures/<id>` si deseas otra ubicación. El
comando mostrado es exactamente el que queda en `command.txt`.

| Lección | Comando |
|---|---|
| `obs-1-1` | `uv run --frozen python -m obs_course.demos.obs_1_1 --capture-dir artifacts/captures/obs-1-1` |
| `obs-1-2` | `uv run --frozen python -m obs_course.demos.obs_1_2 --capture-dir artifacts/captures/obs-1-2` |
| `obs-2-1` | `uv run --frozen python -m obs_course.demos.obs_2_1 --capture-dir artifacts/captures/obs-2-1` |
| `obs-2-2` | `uv run --frozen python -m obs_course.demos.obs_2_2 --capture-dir artifacts/captures/obs-2-2` |
| `obs-2-3` | `uv run --frozen python -m obs_course.demos.obs_2_3 --capture-dir artifacts/captures/obs-2-3` |
| `obs-3-1` | `uv run --frozen python -m obs_course.demos.obs_3_1 --capture-dir artifacts/captures/obs-3-1` |
| `obs-3-2` | `uv run --frozen python -m obs_course.demos.obs_3_2 --capture-dir artifacts/captures/obs-3-2` |
| `obs-3-3` | `uv run --frozen python -m obs_course.demos.obs_3_3 --capture-dir artifacts/captures/obs-3-3` |
| `obs-3-4` | `uv run --frozen python -m obs_course.demos.obs_3_4 --capture-dir artifacts/captures/obs-3-4` |
| `obs-3-5` | `uv run --frozen python -m obs_course.demos.obs_3_5 --capture-dir artifacts/captures/obs-3-5` |
| `obs-4-1` | `uv run --frozen python -m obs_course.demos.obs_4_1 --capture-dir artifacts/captures/obs-4-1` |
| `obs-4-2` | `uv run --frozen python -m obs_course.demos.obs_4_2 --capture-dir artifacts/captures/obs-4-2` |
| `obs-5-1` | `uv run --frozen python -m obs_course.demos.obs_5_1 --capture-dir artifacts/captures/obs-5-1` |
| `obs-5-2` | `uv run --frozen python -m obs_course.demos.obs_5_2 --capture-dir artifacts/captures/obs-5-2` |
| `obs-5-3` | `uv run --frozen python -m obs_course.demos.obs_5_3 --capture-dir artifacts/captures/obs-5-3` |
| `obs-6-1` | `uv run --frozen python -m obs_course.demos.obs_6_1 --capture-dir artifacts/captures/obs-6-1` |
| `obs-6-2` | `uv run --frozen python -m obs_course.demos.obs_6_2 --capture-dir artifacts/captures/obs-6-2` |

## Ejercicios

Hay un laboratorio determinista por sección. `exercise.py` es el punto de
partida y `solution.py` es la referencia. Cada `test_solution.py` prueba tu
`exercise.py`. Mientras siga lanzando `NotImplementedError`, el test aparece
como SKIPPED con un aviso; si tu implementación es incorrecta, falla.

```bash
uv run --frozen pytest exercises/s01
uv run --frozen pytest exercises/s02
uv run --frozen pytest exercises/s03
uv run --frozen pytest exercises/s04
uv run --frozen pytest exercises/s05
uv run --frozen pytest exercises/s06
```

Para correr los mismos tests contra la referencia, define `EXERCISE_IMPL=solution`:
`EXERCISE_IMPL=solution uv run --frozen pytest exercises` en bash, o
`$env:EXERCISE_IMPL="solution"; uv run --frozen pytest exercises` en PowerShell.
`scripts/check.py` corre ambos modos.

En `exercises/s06/test_solution.py`, la línea 4 importa `solution.py` porque
esas ocho líneas aparecen en el video. El final del archivo vuelve a asignar
`validate_candidate` según `EXERCISE_IMPL`, igual que en las demás secciones.

## Evidencia y honestidad

Cada captura contiene comando, stdout/stderr sin editar, `run.json`, artifacts
propios y manifest SHA-256. `run.json` conserva commit/dirty flag, versiones,
hashes de datos, UTC, duración, ledger y valores clave.

- Tokens provienen de `AIMessage.usage_metadata`; si faltan, la captura falla.
- Solo generaciones poseen tokens y costo; agent/tool agregan hojas únicas.
- El costo es estimación por tarifa pública versionada, no una factura.
- El scrubber corre antes de crear atributos exportables.
- Un screenshot de vendor solo vale junto al JSON del mismo trace ID.
- `obs-6-1` es un diagrama rotulado **NO EJECUTADO**; no hubo cuenta AWS.
- `obs-6-2` produce `needs_review`, nunca un ejemplo gold automático.

## Cambios durante demos

- Sin cambios de versión respecto al plan.
- La revalidación oficial fijó el snapshot GenAI en
  `c95bb3b48e3113aaa168bd999983abd03bfddcbf`.
- Para OTLP directo de LangSmith se usa el endpoint por señal
  `/otel/v1/traces` y ambos headers `Langsmith-Agent-Id` y
  `Langsmith-Agent-Environment`, con su capitalización oficial.
- Langfuse v5 ingiere el score Boolean como número `0` o `1`; el export de la
  API v3 lo devuelve como Boolean.
- En `langsmith==0.16.5`, `Client.sessions` y `Client.runs` usan los recursos
  asíncronos nuevos; la exportación hace `await` sobre `resolve`, `query` y
  `retrieve`, sin recurrir a los helpers deprecados.
- El smoke reveló que LangSmith deriva por defecto el trace de la raíz desde
  un ID de span de 64 bits. Para preservar el mismo ID OTel de 128 bits en los
  dos backends, cada span recibe `langsmith.trace.id` como UUID canónico.

## Variables opcionales de producción

Un clon nuevo no necesita ninguna de estas variables. Sin ellas, nada se escribe
fuera del repositorio.

| Variable | Efecto |
|---|---|
| `COURSE_STUDIO_ASSETS` | Carpeta del estudio de video. Cada captura se copia ahí y `build_index.py` escribe su `INDEX.md`; `validate_artifacts.py` lo exige solo si está definida. |
| `COURSE_SECRETS_DIR` | Carpeta con `openai-clave.txt`, `langfuse.txt` y `langsmith.txt`. Se lee después del entorno y antes de `.env`. |
| `COURSE_UV` / `COURSE_PYTHON` | Otro binario de uv y un intérprete fijo, con descargas de Python desactivadas, para los `.ps1` y el `Makefile`. |
| `COURSE_HEAVY_LOCK` | Candado compartido entre repos de una máquina. También espera 4,000 MB libres; sin la variable, el candado vive en `.cache/`. |
| `COURSE_EDGE_PROFILE` / `COURSE_EDGE` | Perfil de Edge con sesión en Langfuse y LangSmith, y ruta de Edge, para `scripts/ui_screenshots.py`. Esa herramienta es solo del autor. |

## Licencia

Código y datos ficticios bajo MIT. Copyright 2026 Victor Miguel Velazquez
Espitia.

