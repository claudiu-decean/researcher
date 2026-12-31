"""lit_search.py against a local fake arXiv / Semantic Scholar server (no network)."""
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from helpers import LIT

ATOM = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry><id>http://arxiv.org/abs/2411.00640v2</id><published>2024-11-01T00:00:00Z</published>
    <title>Adding Error Bars to Evals</title><summary>Statistics for evals.</summary>
    <author><name>Evan Miller</name></author></entry>
  <entry><id>http://arxiv.org/abs/2207.07048v1</id><published>2022-07-14T00:00:00Z</published>
    <title>Leakage and the Reproducibility Crisis in ML-based Science</title><summary>Leakage.</summary>
    <author><name>Sayash Kapoor</name></author><arxiv:doi>10.1016/j.patter.2023.100804</arxiv:doi></entry>
</feed>"""
S2_SEARCH = {"data": [
    {"paperId": "abc", "title": "Adding error bars to evals", "year": 2024, "citationCount": 50,
     "externalIds": {"ArXiv": "2411.00640"}, "authors": [{"name": "Evan Miller"}], "venue": "arXiv"},
    {"paperId": "def", "title": "Deep Reinforcement Learning that Matters", "year": 2018, "citationCount": 2000,
     "externalIds": {"ArXiv": "1709.06560"}, "authors": [{"name": "Peter Henderson"}], "venue": "AAAI"}]}
S2_REFS = {"data": [{"citedPaper": {"paperId": "ghi", "title": "Accounting for Variance in ML Benchmarks",
                                    "year": 2021, "citationCount": 300, "externalIds": {"ArXiv": "2103.03098"}}}]}


class Handler(BaseHTTPRequestHandler):
    seen = []

    def do_GET(self):  # noqa: N802
        Handler.seen.append((self.path, self.headers.get("User-Agent")))
        url = urlparse(self.path)
        if url.path.startswith("/arxiv"):
            body, ctype = ATOM.encode(), "application/atom+xml"
        elif url.path.endswith("/paper/search"):
            assert parse_qs(url.query)["query"] == ["error bars evals"]
            body, ctype = json.dumps(S2_SEARCH).encode(), "application/json"
        elif "/references" in url.path:
            body, ctype = json.dumps(S2_REFS).encode(), "application/json"
        else:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class LitSearchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name) / "literature" / "refs.json"

    def tearDown(self):
        self.tmp.cleanup()

    def run_lit(self, *args):
        res = subprocess.run([sys.executable, str(LIT), *args, "--out", str(self.out),
                              "--arxiv-url", self.base + "/arxiv", "--s2-url", self.base + "/s2"],
                             capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)
        return res.stdout

    def test_search_merges_sources_and_dedupes(self):
        out = json.loads(self.run_lit("search", "error bars evals", "--json"))
        self.assertEqual(out["found"], 4)
        self.assertEqual(out["new"], 3)  # the Miller paper appears in both sources
        papers = json.loads(self.out.read_text())["papers"]
        miller = next(p for p in papers if p.get("arxiv") == "2411.00640")
        self.assertEqual(miller["cites"], 50)  # filled in from Semantic Scholar
        self.assertEqual(miller["found_by"], ["search:error bars evals"])
        kapoor = next(p for p in papers if p.get("arxiv") == "2207.07048")
        self.assertEqual(kapoor["doi"], "10.1016/j.patter.2023.100804")
        self.assertTrue(all(ua.startswith("researcher-lit-search") for _, ua in Handler.seen))

    def test_snowball_adds_references_and_tags_them(self):
        self.run_lit("search", "error bars evals", "--source", "s2")
        text = self.run_lit("snowball", "arXiv:2411.00640", "--direction", "references")
        self.assertIn("1 new", text)
        papers = json.loads(self.out.read_text())["papers"]
        self.assertEqual(papers[-1]["found_by"], ["snowball:references:arXiv:2411.00640"])
        listing = json.loads(self.run_lit("list", "--sort", "cites", "--json"))
        self.assertEqual(listing["papers"][0]["cites"], 2000)

    def test_dry_run_prints_urls_and_writes_nothing(self):
        before = len(Handler.seen)
        text = self.run_lit("search", "error bars evals", "--dry-run")
        self.assertIn("search_query=all%3Aerror", text)
        self.assertIn("/s2/paper/search?", text)
        self.assertFalse(self.out.exists())
        self.assertEqual(len(Handler.seen), before)


if __name__ == "__main__":
    unittest.main()
