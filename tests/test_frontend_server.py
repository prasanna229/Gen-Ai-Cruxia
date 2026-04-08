import importlib.util
import json
import threading
from pathlib import Path
from urllib.request import Request, urlopen


def _load_frontend_server_module():
    server_path = Path(__file__).resolve().parents[1] / "frontend" / "server.py"
    spec = importlib.util.spec_from_file_location("cruxia_frontend_server", server_path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _load_smoke_script_module():
    script_path = Path(__file__).resolve().parents[1] / "scripts" / "smoke_deploy.py"
    spec = importlib.util.spec_from_file_location("cruxia_smoke_deploy", script_path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_frontend_server_serves_index_and_config(monkeypatch):
    monkeypatch.setenv("CRUXIA_API_BASE", "https://api.example.test")
    module = _load_frontend_server_module()
    server = module.ThreadingHTTPServer(("127.0.0.1", 0), module.FrontendHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        base_url = f"http://127.0.0.1:{server.server_port}"

        with urlopen(f"{base_url}/") as response:
            html = response.read().decode("utf-8")

        with urlopen(f"{base_url}/pomodoro") as response:
            pomodoro_html = response.read().decode("utf-8")

        with urlopen(f"{base_url}/how-it-works") as response:
            how_it_works_html = response.read().decode("utf-8")

        with urlopen(f"{base_url}/harvest-work") as response:
            harvest_alias_html = response.read().decode("utf-8")

        with urlopen(f"{base_url}/config.js") as response:
            config_js = response.read().decode("utf-8")

        assert "Command window" in html
        assert "How it works" in html
        assert "Open Pomodoro" in html
        assert "visual-home-crew.svg" in html
        assert "Three fixed surfaces" not in html
        assert "Move into execution when the work is clear." not in html
        assert "Static figures make the layout feel alive without turning it into a motion demo." not in html
        assert "Pomodoro" in pomodoro_html
        assert "Start Timer" in pomodoro_html
        assert "Add 1 to 5 checklist items and start when ready." in pomodoro_html
        assert "No active checklist yet." in pomodoro_html
        assert "pomodoro-item-input" in pomodoro_html
        assert "visual-focus-companions.svg" in pomodoro_html
        assert "How Cruxia Works" in how_it_works_html
        assert "One command surface, one timer surface." in how_it_works_html
        assert "visual-flow-map.svg" in how_it_works_html
        assert "How Cruxia Works" in harvest_alias_html
        assert "window.__CRUXIA_CONFIG__" in config_js
        assert "https://api.example.test" in config_js
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_frontend_config_payload_is_valid_json(monkeypatch):
    monkeypatch.setenv("CRUXIA_API_BASE", "https://api.example.test")
    module = _load_frontend_server_module()
    server = module.ThreadingHTTPServer(("127.0.0.1", 0), module.FrontendHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        base_url = f"http://127.0.0.1:{server.server_port}"
        with urlopen(f"{base_url}/config.js") as response:
            config_js = response.read().decode("utf-8")

        payload = config_js.split("=", 1)[1].strip().rstrip(";")
        data = json.loads(payload)
        assert data["API_BASE"] == "https://api.example.test"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_frontend_config_payload_is_empty_when_api_base_is_missing(monkeypatch):
    monkeypatch.delenv("CRUXIA_API_BASE", raising=False)
    module = _load_frontend_server_module()
    server = module.ThreadingHTTPServer(("127.0.0.1", 0), module.FrontendHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        base_url = f"http://127.0.0.1:{server.server_port}"
        with urlopen(f"{base_url}/config.js") as response:
            config_js = response.read().decode("utf-8")

        payload = config_js.split("=", 1)[1].strip().rstrip(";")
        data = json.loads(payload)
        assert data["API_BASE"] == ""
        assert "localhost" not in config_js
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_frontend_server_rewrites_head_requests(monkeypatch):
    monkeypatch.setenv("CRUXIA_API_BASE", "https://api.example.test")
    module = _load_frontend_server_module()
    server = module.ThreadingHTTPServer(("127.0.0.1", 0), module.FrontendHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        base_url = f"http://127.0.0.1:{server.server_port}"

        for path in ["/", "/harvest-work", "/how-it-works", "/pomodoro", "/config.js"]:
            request = Request(f"{base_url}{path}", method="HEAD")
            with urlopen(request) as response:
                assert response.status == 200
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_smoke_script_can_parse_frontend_config():
    smoke_script = _load_smoke_script_module()

    data = smoke_script.parse_config_js('window.__CRUXIA_CONFIG__ = {"API_BASE": "https://api.example.test"};')
    assert data["API_BASE"] == "https://api.example.test"
