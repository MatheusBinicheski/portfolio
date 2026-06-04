#!/usr/bin/env python3
"""Collect remote-friendly jobs from public sources and rank by match to profile.

Sources (all public, no scraping of authenticated pages):
- RemoteOK JSON API
- WeWorkRemotely RSS (back-end, devops, full-stack, all-other-programming)
- HackerNews "Who is hiring" current-month thread via Algolia API

Output:
- /jobhunter/apply/jobs/<source>_<slug>.txt  (one JD per file, plain text)
- /jobhunter/apply/jobs/_INDEX.md            (ranked top 20 with link + score + variant hint)
"""

from __future__ import annotations

import html as html_unescape
import json
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

ROOT = Path("/Users/matheus.binicheski/jobhunter")
JOBS_DIR = ROOT / "apply" / "jobs"
JOBS_DIR.mkdir(parents=True, exist_ok=True)

UA = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
}

# Keywords we want to MATCH (higher = better)
POSITIVE_KW = {
    # Backend/Node
    "node.js": 6, "node": 5, "typescript": 5, "express": 4, "fastapi": 5,
    "postgresql": 5, "postgres": 5, "sql server": 3, "graphql": 3,
    "python": 4, "backend": 5, "back-end": 5, "api": 3, "rest": 2,
    # Stack adjacent
    "react": 4, "next.js": 3, "next": 2, "fullstack": 4, "full-stack": 4,
    "docker": 3, "aws": 3, "ci/cd": 2, "railway": 2, "kubernetes": 2,
    # VoIP niche
    "asterisk": 8, "freepbx": 8, "voip": 7, "sip": 5, "telephony": 6,
    # Seniority
    "senior": 4, "staff": 5, "lead": 3, "principal": 3, "10+ years": 4, "10 years": 4,
    # Geography friendly to BR
    "latam": 8, "latin america": 8, "anywhere": 6, "remote-first": 4,
    "americas": 5, "global": 3, "worldwide": 3,
    "contractor": 5, "contract": 4, "b2b": 6, "1099": 3, "eor": 6, "deel": 5,
    # AI / Automation
    "playwright": 5, "automation": 3, "llm": 3, "anthropic": 3, "claude": 3, "openai": 2,
}

# Keywords that DISQUALIFY or strongly downweight (US-only, requires visa, on-site)
NEGATIVE_KW = {
    "us only": -20, "u.s. only": -20, "usa only": -20, "us citizens only": -25,
    "must be located in": -15, "must reside in": -15,
    "no contractors": -15, "no agencies": -8,
    "w2 only": -15, "w-2 only": -15,
    "on-site": -10, "onsite": -10, "in-office": -10, "hybrid": -6,
    "visa sponsorship not available": -10,
    "security clearance": -25, "clearance required": -25,
    "junior": -5, "intern": -10, "entry-level": -10, "entry level": -10,
}


def fetch(url: str, accept: str = None, timeout: int = 20) -> bytes:
    req = urllib.request.Request(url, headers={**UA, **({"Accept": accept} if accept else {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def strip_html(s: str) -> str:
    if not s:
        return ""
    s = html_unescape.unescape(s)
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"</p>", "\n\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()


def slugify(s: str, n: int = 60) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s.lower()).strip("-")
    return s[:n] or "job"


def score(text: str) -> int:
    t = text.lower()
    pos = sum(w for k, w in POSITIVE_KW.items() if k in t)
    neg = sum(w for k, w in NEGATIVE_KW.items() if k in t)
    return pos + neg


def hint_variant(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ["asterisk", "freepbx", "voip", "sip", "telephony", "pbx"]):
        return "sre_voip"
    if any(k in t for k in ["engineering manager", "tech lead", "team lead", "staff engineer"]):
        return "engineering_manager"
    return "swe_senior"


# ---------- RemoteOK ----------
def collect_remoteok() -> list[dict]:
    try:
        data = json.loads(fetch("https://remoteok.com/api"))
    except Exception as e:
        print(f"[remoteok] FAIL: {e}")
        return []
    jobs = []
    for j in data:
        if not isinstance(j, dict) or "position" not in j:
            continue
        body_html = j.get("description", "") or ""
        body = strip_html(body_html)
        title = j.get("position", "") or ""
        company = j.get("company", "") or ""
        location = j.get("location", "") or ""
        tags = ", ".join(j.get("tags", []) or [])
        url = j.get("url") or j.get("apply_url") or ""
        date = j.get("date", "")
        full_text = f"{title}\n{company}\n{location}\nTags: {tags}\n\n{body}"
        s = score(full_text)
        if s < 6:
            continue
        jobs.append({
            "source": "remoteok",
            "title": title,
            "company": company,
            "location": location,
            "tags": tags,
            "url": url,
            "date": date,
            "text": full_text,
            "score": s,
            "variant_hint": hint_variant(full_text),
        })
    print(f"[remoteok] kept {len(jobs)} jobs")
    return jobs


# ---------- WeWorkRemotely ----------
WWR_CATS = [
    "remote-back-end-programming-jobs",
    "remote-full-stack-programming-jobs",
    "remote-devops-sysadmin-jobs",
    "remote-all-other-programming-jobs",
]


def collect_wwr() -> list[dict]:
    jobs = []
    for cat in WWR_CATS:
        try:
            data = fetch(f"https://weworkremotely.com/categories/{cat}.rss")
        except Exception as e:
            print(f"[wwr/{cat}] FAIL: {e}")
            continue
        try:
            root = ET.fromstring(data)
        except Exception as e:
            print(f"[wwr/{cat}] XML FAIL: {e}")
            continue
        for item in root.iter("item"):
            title = (item.findtext("title") or "").strip()
            desc = strip_html(item.findtext("description") or "")
            link = (item.findtext("link") or "").strip()
            region = (item.findtext("region") or "").strip()
            country = (item.findtext("country") or "").strip()
            full = f"{title}\nRegion: {region} {country}\n\n{desc}"
            s = score(full)
            if s < 8:
                continue
            jobs.append({
                "source": "wwr",
                "title": title,
                "company": "",
                "location": f"{region} {country}".strip(),
                "tags": "",
                "url": link,
                "date": "",
                "text": full,
                "score": s,
                "variant_hint": hint_variant(full),
            })
    print(f"[wwr] kept {len(jobs)} jobs")
    return jobs


# ---------- HackerNews Who is Hiring ----------
def find_latest_whoshiring_id() -> int | None:
    # Algolia search for "Ask HN: Who is hiring?" by user whoishiring
    try:
        data = json.loads(fetch(
            "https://hn.algolia.com/api/v1/search_by_date?"
            "tags=story,author_whoishiring&hitsPerPage=10"
        ))
    except Exception as e:
        print(f"[hn] search FAIL: {e}")
        return None
    for hit in data.get("hits", []):
        title = hit.get("title", "") or ""
        if title.lower().startswith("ask hn: who is hiring"):
            return int(hit["objectID"])
    return None


def collect_hn() -> list[dict]:
    story_id = find_latest_whoshiring_id()
    if not story_id:
        print("[hn] no current Who is hiring thread found")
        return []
    print(f"[hn] using thread {story_id}")
    try:
        story = json.loads(fetch(f"https://hn.algolia.com/api/v1/items/{story_id}"))
    except Exception as e:
        print(f"[hn] item FAIL: {e}")
        return []
    jobs = []

    def walk(node):
        for c in node.get("children", []) or []:
            text_raw = c.get("text") or ""
            body = strip_html(text_raw)
            if body and len(body) > 80:
                # Top-level comments are jobs; replies usually are not
                full = body
                s = score(full)
                # REMOTE-friendliness bonus
                if "remote" in full.lower():
                    s += 5
                if s >= 10:
                    # Use first line as title
                    title = body.splitlines()[0][:140]
                    url = f"https://news.ycombinator.com/item?id={c.get('id')}"
                    jobs.append({
                        "source": "hn_whoshiring",
                        "title": title,
                        "company": "",
                        "location": "",
                        "tags": "",
                        "url": url,
                        "date": c.get("created_at", ""),
                        "text": full,
                        "score": s,
                        "variant_hint": hint_variant(full),
                    })
            # don't walk replies (rarely jobs)

    walk(story)
    print(f"[hn] kept {len(jobs)} jobs")
    return jobs


# ---------- Main ----------
def main():
    all_jobs = collect_remoteok() + collect_wwr() + collect_hn()
    all_jobs.sort(key=lambda j: -j["score"])
    top = all_jobs[:25]

    # Wipe & write
    for old in JOBS_DIR.glob("*"):
        if old.is_file():
            old.unlink()

    index_lines = [
        "# Hot Jobs — collected " + datetime.utcnow().isoformat() + "Z",
        "",
        f"Sources scanned: RemoteOK, WeWorkRemotely (4 categories), HN Who is hiring.",
        f"Total kept after filter: {len(all_jobs)} | Top 25 below.",
        "",
        "| # | Score | Source | Title | Company | Variant | Link | Slug |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for i, j in enumerate(top, 1):
        slug = f"{j['source']}_{i:02d}_{slugify(j['title'], 40)}"
        path = JOBS_DIR / f"{slug}.txt"
        header = (
            f"SOURCE: {j['source']}\n"
            f"TITLE: {j['title']}\n"
            f"COMPANY: {j['company']}\n"
            f"LOCATION: {j['location']}\n"
            f"TAGS: {j['tags']}\n"
            f"URL: {j['url']}\n"
            f"DATE: {j['date']}\n"
            f"SCORE: {j['score']}\n"
            f"VARIANT_HINT: {j['variant_hint']}\n"
            "----- JOB DESCRIPTION -----\n\n"
        )
        path.write_text(header + j["text"])
        title_md = j["title"].replace("|", "/")[:60]
        company_md = (j["company"] or "—")[:30]
        link_md = f"[link]({j['url']})" if j["url"] else "—"
        index_lines.append(
            f"| {i} | {j['score']} | {j['source']} | {title_md} | {company_md} | {j['variant_hint']} | {link_md} | `{slug}` |"
        )

    (JOBS_DIR / "_INDEX.md").write_text("\n".join(index_lines))
    print(f"\nDONE → {len(top)} JDs written to {JOBS_DIR}")
    print(f"Index: {JOBS_DIR / '_INDEX.md'}")


if __name__ == "__main__":
    main()
