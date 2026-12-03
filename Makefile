# Usa `uv` del PATH; COURSE_UV permite otro binario. Funciona en Windows, macOS y Linux.
UV ?= $(or $(COURSE_UV),uv)
# COURSE_PYTHON fija el intérprete y desactiva las descargas de Python de uv.
ifdef COURSE_PYTHON
export UV_PYTHON := $(COURSE_PYTHON)
export UV_PYTHON_DOWNLOADS := never
endif

.PHONY: check demo-offline capture-otel capture-live-openai verify-captures

# Offline, sin claves.
check:
	$(UV) run --frozen python scripts/check.py

# Offline, sin claves. Reescribe artifacts/captures/ en tu clon (git restore artifacts lo revierte).
demo-offline:
	$(UV) run --frozen python scripts/capture_all.py

# Requiere cuentas de Langfuse y LangSmith (.env o entorno). No llama a OpenAI.
capture-otel:
	$(UV) run --frozen python scripts/with_secrets.py --scope vendors scripts/capture_otel.py

# Requiere OPENAI_API_KEY (+ Langfuse/LangSmith opcionales). Gasta tokens; tope USD 0.50.
capture-live-openai:
	$(UV) run --frozen python scripts/with_secrets.py --scope all scripts/capture_live.py

# Offline, sin claves.
verify-captures:
	$(UV) run --frozen python scripts/validate_artifacts.py
