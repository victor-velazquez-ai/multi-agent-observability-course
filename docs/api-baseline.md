# Línea base de APIs

Verificada el 2-dic-2026 contra documentación oficial. OpenTelemetry tracing
es estable; las convenciones GenAI permanecen en Development. El snapshot
procede de `open-telemetry/semantic-conventions-genai` en el commit
`c95bb3b48e3113aaa168bd999983abd03bfddcbf`, consultado el 2-dic-2026.

- Langfuse Python SDK 5.3.0 e ingesta OTLP v4.
- LangSmith 0.16.5, agent ID/environment y `runs.query()`.
- OpenTelemetry Python 1.45.3 con OTLP/HTTP directo.
- LangGraph 1.2.25 y LangChain 1.5.2.
- Responses API, `gpt-6-luna`, reasoning `none`, retries ocultos cero.

