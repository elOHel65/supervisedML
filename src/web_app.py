"""Serve a small local browser interface for the saved URL classifier."""

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import joblib

from check_url import DEFAULT_MODEL, validate_url
from model_signals import supporting_patterns


WEB_DIR = Path(__file__).resolve().parents[1] / "web"
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}
MAX_BODY = 8192
NOTE = "This is a URL-text prediction, not proof that a website is safe."


class AppHandler(BaseHTTPRequestHandler):
    def send_bytes(self, status, content, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(content)

    def send_json(self, status, value):
        self.send_bytes(status, json.dumps(value).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self):
        if self.path == "/api/health":
            return self.send_json(200, {"status": "ready"})
        item = STATIC_FILES.get(self.path)
        if item is None:
            return self.send_json(404, {"error": "Not found"})
        filename, content_type = item
        self.send_bytes(200, (WEB_DIR / filename).read_bytes(), content_type)

    def do_POST(self):
        if self.path != "/api/predict":
            return self.send_json(404, {"error": "Not found"})
        if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
            return self.send_json(415, {"error": "Send JSON to check a URL"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self.send_json(400, {"error": "Invalid request length"})
        if length < 1 or length > MAX_BODY:
            return self.send_json(413, {"error": "URL is too long or missing"})
        try:
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict) or not isinstance(data.get("url"), str):
                raise ValueError("Enter a URL")
            url = validate_url(data["url"].strip())
            if len(url) > 4096:
                raise ValueError("URL is too long")
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            return self.send_json(400, {"error": str(exc) if isinstance(exc, ValueError) else "Invalid JSON"})
        label = self.server.model.predict([url])[0]
        self.send_json(200, {
            "prediction": "phishing" if label == "0" else "legitimate",
            "note": NOTE,
            "patterns": self.server.explain(url, label),
        })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not args.model.is_file():
        parser.error(f"Model not found at {args.model}. Train it with src/train_model.py first.")
    if not 1 <= args.port <= 65535:
        parser.error("Port must be between 1 and 65535")
    # Only load a model file created by this project; joblib can execute code when loaded.
    model = joblib.load(args.model)
    with ThreadingHTTPServer(("127.0.0.1", args.port), AppHandler) as server:
        server.model = model
        server.explain = lambda url, label: supporting_patterns(model, url, label)
        print(f"Open http://127.0.0.1:{args.port} in your browser. Press Ctrl+C to stop.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()
