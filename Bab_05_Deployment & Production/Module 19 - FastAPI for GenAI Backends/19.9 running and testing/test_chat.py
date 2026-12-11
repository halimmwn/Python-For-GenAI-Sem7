# tests/test_chat.py
import importlib.util
from pathlib import Path
from fastapi.testclient import TestClient

MOD19_DIR = Path(__file__).resolve().parent.parent

def _load_module(rel_path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, MOD19_DIR / rel_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def create_test_app():
    main_mod = _load_module("19.3 core application/main.py", "mod19_main")
    chat_mod = _load_module("19.5 chat endpoint with streaming/chat.py", "mod19_chat")
    rag_mod = _load_module("19.6 rag endpoint/rag.py", "mod19_rag")
    health_mod = _load_module("19.8 health and metrics endpoints/health.py", "mod19_health")

    app = main_mod.app
    app.include_router(chat_mod.router, prefix="/v1", tags=["chat"])
    app.include_router(rag_mod.router, prefix="/v1", tags=["rag"])
    app.include_router(health_mod.router, tags=["ops"])
    return app

app = create_test_app()

def test_health():
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] in ("ok", "degraded")

def test_chat_missing_auth():
    with TestClient(app) as client:
        response = client.post("/v1/chat", json={"messages": [{"role": "user", "content": "hi"}]})
        assert response.status_code in (401, 403)  # missing X-API-Key header

def test_chat_invalid_model():
    with TestClient(app) as client:
        response = client.post(
            "/v1/chat",
            headers={"X-API-Key": "dev-key-123"},
            json={"messages": [{"role": "user", "content": "hi"}], "model": "gpt-9000"},
        )
        assert response.status_code == 422  # pydantic validation error

if __name__ == "__main__":
    import pytest, sys
    sys.exit(pytest.main([__file__, "-v"]))
