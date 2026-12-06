"""Exercise the local demo over HTTP without loading the large trained model."""

import http.client
import json
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from web_app import AppHandler


class FakeModel:
    def predict(self, urls):
        return ["0" if urls[0].startswith("http://") else "1"]


class WebAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), AppHandler)
        cls.server.model = FakeModel()
        cls.server.explain = lambda url, label: ["www", "org"] if label == "1" else ["http"]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, method, path, payload=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port)
        try:
            headers = {"Content-Type": "application/json"} if payload is not None else {}
            connection.request(method, path, body=json.dumps(payload) if payload is not None else None, headers=headers)
            response = connection.getresponse()
            return response.status, response.read(), response.getheader("Content-Type")
        finally:
            connection.close()

    def test_page_and_styles_are_served(self):
        status, body, content_type = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"Phishing URL Detector", body)
        self.assertIn("text/html", content_type)
        self.assertEqual(self.request("GET", "/app.js")[0], 200)

    def test_prediction_and_invalid_input(self):
        status, body, _ = self.request("POST", "/api/predict", {"url": "https://www.wikipedia.org/"})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["prediction"], "legitimate")
        self.assertEqual(json.loads(body)["patterns"], ["www", "org"])
        status, body, _ = self.request("POST", "/api/predict", {"url": "just a domain"})
        self.assertEqual(status, 400)
        self.assertIn("http", json.loads(body)["error"])

    def test_unknown_endpoint_does_not_serve_files(self):
        self.assertEqual(self.request("GET", "/../src/check_url.py")[0], 404)


if __name__ == "__main__":
    unittest.main()
