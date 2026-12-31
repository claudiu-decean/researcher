#!/usr/bin/env python3
"""Search arXiv and Semantic Scholar, snowball citations, and keep a deduplicated refs.json.

  search "QUERY" [--source arxiv,s2] [--limit 20] [--year 2023-] [--out refs.json]
  snowball PAPER_ID [--direction references|citations|both] [--limit 30] [--out refs.json]
  list [--out refs.json] [--top 30] [--sort cites|year]

PAPER_ID is a Semantic Scholar id or a prefixed id: arXiv:2411.00640, DOI:10.xxx, CorpusId:123.
Results merge into --out (default ./refs.json): entries are deduplicated by arXiv id, DOI, or
normalised title, and every entry remembers which queries found it (`found_by`), so the search is
auditable. Prints a compact table (or --json). --dry-run prints the request URLs and writes nothing.

Only the query text and a generic User-Agent are sent. Set S2_API_KEY for higher Semantic Scholar
rate limits. --arxiv-url and --s2-url override the endpoints (tests). Stdlib only, Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

ARXIV = "https://export.arxiv.org/api/query"
S2 = "https://api.semanticscholar.org/graph/v1"
UA = "researcher-lit-search/1.0"
S2_FIELDS = "title,year,authors,venue,citationCount,externalIds,url,abstract,openAccessPdf"
ATOM = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


def http_get(url: str, headers: "dict | None" = None, retries: int = 3) -> bytes:
    req = urllib.request.Request(url, headers=dict({"User-Agent": UA}, **(headers or {})))
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < retries:
                time.sleep(float(os.environ.get("LIT_BACKOFF", "2")) * (attempt + 1))
                continue
            raise SystemExit(f"error: HTTP {e.code} from {url.split('?')[0]}")
        except urllib.error.URLError as e:
            raise SystemExit(f"error: cannot reach {url.split('?')[0]}: {e.reason}")
    raise SystemExit("error: retries exhausted")


def norm_title(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def arxiv_query_url(base: str, query: str, limit: int) -> str:
    terms = " AND ".join(f"all:{w}" for w in re.findall(r'"[^"]+"|\S+', query))
    return base + "?" + urllib.parse.urlencode({"search_query": terms, "start": 0, "max_results": limit,
                                                 "sortBy": "relevance"})


def parse_arxiv(xml_bytes: bytes) -> list:
    root = ET.fromstring(xml_bytes)
    out = []
    for e in root.findall("a:entry", ATOM):
        raw_id = (e.findtext("a:id", "", ATOM) or "").rsplit("/abs/", 1)[-1]
        aid = re.sub(r"v\d+$", "", raw_id)
        doi = e.findtext("arxiv:doi", None, ATOM)
        out.append({
            "title": " ".join((e.findtext("a:title", "", ATOM) or "").split()),
            "year": int((e.findtext("a:published", "0000", ATOM) or "0000")[:4]) or None,
            "authors": [a.findtext("a:name", "", ATOM) for a in e.findall("a:author", ATOM)][:6],
            "venue": "arXiv", "arxiv": aid or None, "doi": doi, "cites": None,
            "url": f"https://arxiv.org/abs/{aid}" if aid else None,
            "abstract": " ".join((e.findtext("a:summary", "", ATOM) or "").split())[:1200],
        })
    return out


def from_s2(p: dict) -> dict:
    ext = p.get("externalIds") or {}
    return {
        "title": p.get("title") or "", "year": p.get("year"),
        "authors": [a.get("name") for a in (p.get("authors") or [])][:6], "venue": p.get("venue") or None,
        "arxiv": ext.get("ArXiv"), "doi": ext.get("DOI"), "s2": p.get("paperId"), "cites": p.get("citationCount"),
        "url": p.get("url") or ((p.get("openAccessPdf") or {}).get("url")),
        "abstract": (p.get("abstract") or "")[:1200],
    }


def s2_headers() -> dict:
    key = os.environ.get("S2_API_KEY")
    return {"x-api-key": key} if key else {}


def s2_search_url(base: str, query: str, limit: int, year: "str | None") -> str:
    q = {"query": query, "limit": min(limit, 100), "fields": S2_FIELDS}
    if year:
        q["year"] = year
    return f"{base}/paper/search?" + urllib.parse.urlencode(q)


def s2_graph_url(base: str, pid: str, direction: str, limit: int) -> str:
    fields = ",".join(f for f in S2_FIELDS.split(",") if f != "abstract")
    return (f"{base}/paper/{urllib.parse.quote(pid, safe=':')}/{direction}?"
            + urllib.parse.urlencode({"limit": min(limit, 1000), "fields": fields}))


# ---------- refs store ----------
def load_refs(path: Path) -> list:
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("papers", []) if isinstance(data, dict) else data


def key_of(p: dict) -> list:
    keys = []
    if p.get("arxiv"):
        keys.append("arxiv:" + p["arxiv"].lower())
    if p.get("doi"):
        keys.append("doi:" + p["doi"].lower())
    if p.get("title"):
        keys.append("t:" + norm_title(p["title"]))
    return keys


def merge(existing: list, new: list, tag: str) -> tuple:
    index = {}
    for i, p in enumerate(existing):
        for k in key_of(p):
            index.setdefault(k, i)
    added = 0
    for p in new:
        hit = next((index[k] for k in key_of(p) if k in index), None)
        if hit is None:
            p = dict(p, found_by=[tag], id=f"P{len(existing) + 1:03d}")
            existing.append(p)
            for k in key_of(p):
                index.setdefault(k, len(existing) - 1)
            added += 1
        else:
            cur = existing[hit]
            for f, v in p.items():
                if v not in (None, "", []) and cur.get(f) in (None, "", []):
                    cur[f] = v
            if p.get("cites") is not None:
                cur["cites"] = max(cur.get("cites") or 0, p["cites"])
            if tag not in cur.setdefault("found_by", []):
                cur["found_by"].append(tag)
    return existing, added


def save_refs(path: Path, papers: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"updated": date.today().isoformat(), "papers": papers}, indent=1,
                               ensure_ascii=False) + "\n", encoding="utf-8")


def table(papers: list, top: int) -> str:
    lines = ["id    year  cites  title"]
    for p in papers[:top]:
        cites = "-" if p.get("cites") is None else str(p["cites"])
        ident = p.get("arxiv") and f"arXiv:{p['arxiv']}" or p.get("doi") or ""
        lines.append(f"{p.get('id', '?'):5} {p.get('year') or '----'}  {cites:>5}  {p['title'][:90]}  {ident}")
    return "\n".join(lines)


# ---------- commands ----------
def cmd_search(a) -> tuple:
    sources = [s.strip() for s in a.source.split(",")]
    urls = []
    if "arxiv" in sources:
        urls.append(("arxiv", arxiv_query_url(a.arxiv_url, a.query, a.limit)))
    if "s2" in sources:
        urls.append(("s2", s2_search_url(a.s2_url, a.query, a.limit, a.year)))
    if a.dry_run:
        return [], [u for _, u in urls]
    found = []
    for src, url in urls:
        if src == "arxiv":
            papers = parse_arxiv(http_get(url))
            if a.year:
                lo = int(a.year.split("-")[0] or 0)
                papers = [p for p in papers if (p["year"] or 0) >= lo]
            found += papers
        else:
            data = json.loads(http_get(url, s2_headers()))
            found += [from_s2(p) for p in data.get("data") or []]
    return found, [u for _, u in urls]


def cmd_snowball(a) -> tuple:
    dirs = ["references", "citations"] if a.direction == "both" else [a.direction]
    urls = [s2_graph_url(a.s2_url, a.paper_id, d, a.limit) for d in dirs]
    if a.dry_run:
        return [], urls
    found = []
    for d, url in zip(dirs, urls):
        data = json.loads(http_get(url, s2_headers()))
        key = "citedPaper" if d == "references" else "citingPaper"
        found += [from_s2(item[key]) for item in data.get("data") or [] if item.get(key, {}).get("title")]
    return found, urls


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--out", default="refs.json")
    common.add_argument("--json", action="store_true")
    common.add_argument("--dry-run", action="store_true")
    common.add_argument("--top", type=int, default=25, help="rows to print")
    common.add_argument("--arxiv-url", default=ARXIV)
    common.add_argument("--s2-url", default=S2)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search", parents=[common])
    s.add_argument("query")
    s.add_argument("--source", default="arxiv,s2")
    s.add_argument("--limit", type=int, default=20)
    s.add_argument("--year", help="e.g. 2023- or 2020-2024")
    sb = sub.add_parser("snowball", parents=[common])
    sb.add_argument("paper_id")
    sb.add_argument("--direction", choices=("references", "citations", "both"), default="both")
    sb.add_argument("--limit", type=int, default=30)
    ls = sub.add_parser("list", parents=[common])
    ls.add_argument("--sort", choices=("cites", "year", "id"), default="id")
    a = ap.parse_args(argv)
    out = Path(a.out)
    papers = load_refs(out)
    if a.cmd == "list":
        if a.sort == "cites":
            papers = sorted(papers, key=lambda p: -(p.get("cites") or 0))
        elif a.sort == "year":
            papers = sorted(papers, key=lambda p: -(p.get("year") or 0))
        print(json.dumps({"total": len(papers), "papers": [{k: p.get(k) for k in ("id", "year", "cites", "title")}
                                                           for p in papers[:a.top]]}, separators=(",", ":"))
              if a.json else f"{len(papers)} papers in {out}\n" + table(papers, a.top))
        return 0
    found, urls = cmd_search(a) if a.cmd == "search" else cmd_snowball(a)
    if a.dry_run:
        print("\n".join(urls))
        return 0
    tag = f"search:{a.query}" if a.cmd == "search" else f"snowball:{a.direction}:{a.paper_id}"
    papers, added = merge(papers, found, tag)
    save_refs(out, papers)
    hits = [p for p in papers if tag in p.get("found_by", [])]
    if a.json:
        print(json.dumps({"found": len(found), "new": added, "total": len(papers),
                          "hits": [{k: p.get(k) for k in ("id", "year", "cites", "title", "arxiv")} for p in hits[:a.top]]},
                         separators=(",", ":")))
    else:
        print(f"{len(found)} results, {added} new, {len(papers)} total in {out}\n" + table(hits, a.top))
    return 0


if __name__ == "__main__":
    sys.exit(main())
