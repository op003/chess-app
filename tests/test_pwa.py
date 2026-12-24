"""v1.22: PWA offline stack — /sw.js root route, manifest, icons served."""
import unittest

from fastapi.testclient import TestClient

from app.server import app


class PwaOfflineTest(unittest.TestCase):
    """The site must be installable and playable with no internet."""

    def test_service_worker_at_root_scope(self):
        client = TestClient(app)
        r = client.get("/sw.js")
        self.assertEqual(r.status_code, 200)
        self.assertIn("javascript", r.headers["content-type"])
        # scope must cover the whole site, not just /static/
        self.assertEqual(r.headers.get("service-worker-allowed"), "/")
        self.assertIn("gm-v1.22", r.text)
        self.assertIn("caches.match('/static/index.html')", r.text)

    def test_manifest_served(self):
        client = TestClient(app)
        r = client.get("/static/manifest.webmanifest")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["start_url"], "/")
        self.assertEqual(data["display"], "standalone")
        self.assertTrue(any(ic["sizes"] == "512x512" for ic in data["icons"]))

    def test_icons_served(self):
        client = TestClient(app)
        for name in ("icon-192.png", "icon-512.png"):
            r = client.get(f"/static/icons/{name}")
            self.assertEqual(r.status_code, 200)
            self.assertTrue(r.headers["content-type"].startswith("image/"))
            self.assertGreater(len(r.content), 1000)

    def test_offline_engine_served(self):
        client = TestClient(app)
        r = client.get("/static/js/offline_engine.js")
        self.assertEqual(r.status_code, 200)
        self.assertIn("window.offlineEngine", r.text)
        # active legends must not be filtered out of the offline roster
        self.assertIn("['alien_gambit', 'rosen_trap', 'morphy']", r.text)
        self.assertIn('id: "kasparov"', r.text)
        self.assertIn('id: "tal"', r.text)


if __name__ == "__main__":
    unittest.main()
