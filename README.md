# Observabilidad para sistemas multi-agente

Repositorio reproducible del curso 06 en español. Instrumenta la mesa de
excepciones de **Meridian Logistics**, una empresa totalmente ficticia, con
OpenTelemetry, Langfuse y LangSmith. El incidente `OBS-INC-001` fue escrito y
congelado antes de medirlo: billing v2 duplica el timeline de MX-2048.

Los datos son sintéticos. Ninguna demo envía correos, publica créditos, opera
un envío ni usa una cuenta AWS.

## Preparación en tres comandos

```powershell
git clone https://github.com/victor-velazquez-ai/multi-agent-observability-course
cd multi-agent-observability-course
uv sync --frozen --python 3.12
```

Las capturas del curso se produjeron con Python 3.12.12 y `uv.lock`. Después
del primer sync usa siempre `uv run --frozen`. En la máquina de producción se
usa exclusivamente `C:\Users\rotci\.local\bin\uv.exe`; eso no es un requisito
para estudiantes.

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

```powershell
uv run --frozen python scripts/capture_all.py
powershell -ExecutionPolicy Bypass -File scripts/check.ps1
```

`scripts/check.ps1` es offline después del sync inicial: valida el lock,
formato, tests, realismo de datos, 17 manifests, redacción e INDEX.

## Cuentas y claves para capturas live

Nunca copies valores a `.env`, al repo ni a la terminal.

- OpenAI: `OPENAI_API_KEY`; modelo medido `gpt-6-luna`, Responses API.
- Langfuse Cloud US: `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` y
  `LANGFUSE_BASE_URL=https://us.cloud.langfuse.com`.
- LangSmith GCP US: `LANGSMITH_API_KEY`, `LANGSMITH_WORKSPACE_ID`,
  `LANGSMITH_AGENT_ID=meridian-exceptions` y
  `LANGSMITH_AGENT_ENVIRONMENT=local`.

La producción local guarda esos valores fuera del repo en
`AI-academy-n-coach/local/`. El loader los expone únicamente al proceso hijo:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/load-secrets.ps1 -Scope all -PythonScript scripts/capture_live.py
```

La captura live se niega a llamar OpenAI hasta que Git demuestre que
`incident/OBS-INC-001/manifest.json` ya pertenece a un commit. Cada request usa
cache por hash, reserva conservadora y hard stop agregado de USD 0.50. El SDK
no hace retries ocultos. Las repeticiones idénticas son cache hit y no gastan.
Un cache hit dura milisegundos, así que no mide latencia: para medirla,
`OBS_OPENAI_CACHE=refresh` ignora el cache una vez, pasa por el mismo ledger y
reemplaza cada entrada. El loader nunca exporta `LANGSMITH_TRACING` ni
`LANGSMITH_OTEL_ENABLED`: el tracer propio de LangChain duplicaría cada llamada
como un span `ChatOpenAI` con tokens y costo repetidos.

Langfuse y LangSmith son opcionales para aprender offline, pero sus lecciones
del video usan exports y screenshots reales. El proceso emite un mismo árbol a
dos exporters OTLP/HTTP; no levanta Collector, Docker ni navegador descargado.

El smoke OTLP no llama a OpenAI:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/load-secrets.ps1 -Scope vendors -PythonScript scripts/capture_otel.py
```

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
partida y `solution.py` permite verificar comportamiento.

```powershell
uv run --frozen pytest exercises/s01
uv run --frozen pytest exercises/s02
uv run --frozen pytest exercises/s03
uv run --frozen pytest exercises/s04
uv run --frozen pytest exercises/s05
uv run --frozen pytest exercises/s06
```

## Evidencia y honestidad

Cada captura contiene comando, stdout/stderr sin editar, `run.json`, artifacts
propios y manifest SHA-256. `run.json` conserva commit/dirty flag, versiones,
hashes de datos, UTC, duración, ledger y valores clave. El espejo editorial se
genera en `video-studio/assets/obs-es/`.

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

## Licencia

Código y datos ficticios bajo MIT. Copyright 2026 Victor Miguel Velazquez
Espitia.

