import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_export  # noqa: E402
import check_redirects  # noqa: E402


class ExportTest(unittest.TestCase):
    def setUp(self):
        self.counts, self.problems, self.urls = check_export.check(
            check_export.read_items(ROOT / "test/sample-export.xml"))

    def test_counts_skip_the_trash(self):
        self.assertEqual(self.counts["product"], 3)
        self.assertEqual(self.counts["post"], 1)

    def test_problems(self):
        self.assertEqual(self.problems, {
            "Plugin shortcode [acme_table] will not display; re-enter that part": ["Rice cooker"],
            "No price: shoppers will see 'Contact us'": ["Pan"],
            "Product type 'grouped' is not imported": ["Kitchen set"],
            "Address like ?p=123 cannot be redirected; fix links that point to it": ["Old page"],
            "Built with WPBakery: only the text is imported, rebuild the layout": ["Old page"],
            "Variation without its parent product in the file": ["Lost variation"],
            "SKU used more than once": ["RC (Rice cooker 1L, Pan)"],
            "Coupons are not imported; create them again in DeerWP": ["1 coupons"],
            "Orders need the WooCommerce orders file to keep their line items": ["1 orders"],
            "Several languages: one import takes one language": ["en, vi"],
        })

    def test_urls_are_published_addresses(self):
        self.assertEqual(self.urls, [f"https://old.example.com/product/{s}/" for s in ("rice-cooker", "pan", "set")])

    def test_cut_off_file(self):
        with tempfile.NamedTemporaryFile("w", suffix=".xml") as file:
            file.write("<rss><channel><item>")
            file.flush()
            run = subprocess.run([sys.executable, ROOT / "scripts/check_export.py", file.name], capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        self.assertIn("Export it again", run.stderr)


class RedirectTest(unittest.TestCase):
    MOVES = {"/product/pan/": "/pan", "/a": "/b", "/b": "/pan", "/old-sale": "/"}

    @classmethod
    def setUpClass(cls):
        class Site(BaseHTTPRequestHandler):
            def do_GET(self):
                target = cls.MOVES.get(self.path)
                self.send_response(301 if target else 200 if self.path in ("/", "/pan") else 404)
                if target:
                    self.send_header("location", target)
                self.send_header("content-length", "0")
                self.end_headers()

            def log_message(self, *args):
                pass

        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.site = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_visit(self):
        for path, problem in {
            "/product/pan/": None,
            "/": None,
            "/missing": "status 404",
            "/old-sale": "lands on the home page",
            "/a": "2 redirects in a row, ends at /pan",
        }.items():
            with self.subTest(path):
                self.assertEqual(check_redirects.visit(self.site, f"https://old.example.com{path}"), (path, problem))


if __name__ == "__main__":
    unittest.main()
