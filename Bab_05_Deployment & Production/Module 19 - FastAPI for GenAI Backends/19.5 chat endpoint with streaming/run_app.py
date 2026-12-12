import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


core = load_module("core_main", HERE.parent / "19.3 core application" / "main.py")
chat = load_module("chat_router", HERE / "chat.py")

app = core.app
app.include_router(chat.router, prefix="/v1", tags=["chat"])
