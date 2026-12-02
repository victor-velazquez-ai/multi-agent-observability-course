.PHONY: check demo-offline capture-otel capture-live-openai verify-captures

check:
	powershell -ExecutionPolicy Bypass -File scripts/check.ps1

demo-offline:
	uv run --frozen python scripts/capture_all.py

capture-otel:
	powershell -ExecutionPolicy Bypass -File scripts/load-secrets.ps1 -Scope vendors -PythonScript scripts/capture_otel.py

capture-live-openai:
	powershell -ExecutionPolicy Bypass -File scripts/load-secrets.ps1 -Scope all -PythonScript scripts/capture_live.py

verify-captures:
	uv run --frozen python scripts/validate_artifacts.py

