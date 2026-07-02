.PHONY: setup setup-audio-ai dev dev-api dev-web test

setup:
	cd apps/api && uv sync
	cd apps/web && pnpm install

setup-audio-ai:
	cd apps/api && uv sync --extra audio-ai

dev:
	$(MAKE) -j2 dev-api dev-web

dev-api:
	cd apps/api && uv run uvicorn riffmaster.main:app --reload --port 8000

dev-web:
	cd apps/web && pnpm dev

test:
	cd apps/api && uv run pytest -q
