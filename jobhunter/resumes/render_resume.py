#!/usr/bin/env python3
"""Render a tailored ATS resume from master_profile.json + a JD file.

Usage:
    python render_resume.py --jd path/to/jd.txt --slug acme_backend_2026-06-04 [--variant swe_senior]

What it does:
    1. Loads master_profile.json
    2. Reads the JD (plain text)
    3. Picks a summary variant (manual via --variant, or auto from keywords)
    4. Scores each experience bullet vs. JD keywords (simple TF match), keeps the top N per role
    5. Reorders skill rows to surface the categories the JD mentions
    6. Renders single-column ATS-safe HTML
    7. Uses headless Chrome to print PDF
    8. Writes a JSON sidecar with hash(JD) + chosen bullets for audit

Dependencies: jinja2 (pip install jinja2). Chrome/Brave required for PDF.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

try:
    from jinja2 import Environment, FileSystemLoader, select_autoescape
except ImportError:
    sys.exit("Missing dependency: pip install jinja2")

ROOT = Path(__file__).resolve().parent.parent
PROFILE_PATH = ROOT / "profile" / "master_profile.json"
TEMPLATES_DIR = ROOT / "resumes" / "templates"
OUTPUT_DIR = ROOT / "resumes" / "output"

VARIANT_HINTS = {
    "sre_voip": [
        "asterisk", "freepbx", "sip", "voip", "telephony", "pbx",
        "sre", "devops", "infrastructure", "network", "linux",
        "vmware", "hyper-v", "kubernetes", "docker", "terraform",
        "firewall", "pfsense", "openvpn", "ipsec",
    ],
    "engineering_manager": [
        "engineering manager", "tech lead", "team lead", "lead engineer",
        "staff engineer", "people management", "mentor", "leadership",
        "hiring", "roadmap", "stakeholder",
    ],
    "swe_senior": [
        "node", "node.js", "typescript", "javascript", "react", "next",
        "fullstack", "full-stack", "backend", "frontend", "api",
        "postgres", "sql server", "graphql", "express", "fastapi",
    ],
}

SKILL_LABELS = {
    "languages": "Languages",
    "frontend": "Frontend",
    "backend": "Backend",
    "databases": "Databases",
    "cloud_devops": "Cloud / DevOps",
    "virtualization": "Virtualization",
    "networking": "Networking",
    "voip_telecom": "VoIP / Telecom",
    "identity_security": "Identity / Security",
    "ai_automation": "AI / Automation",
    "methodologies": "Methodologies",
}


def slugify(text: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9]+", "_", text.lower()).strip("_")
    return text[:64]


def humanize_date(yyyymm: str | None, current: bool = False) -> str:
    if current or yyyymm is None:
        return "Present"
    try:
        return datetime.strptime(yyyymm, "%Y-%m").strftime("%b %Y")
    except ValueError:
        return yyyymm


def keyword_score(text: str, keywords: set[str]) -> int:
    text_l = text.lower()
    return sum(1 for kw in keywords if kw in text_l)


def extract_keywords(jd: str) -> set[str]:
    tokens = re.findall(r"[a-zA-Z0-9\+\#\.\-]{2,}", jd.lower())
    stopwords = {
        "the", "and", "for", "with", "you", "are", "our", "will", "have",
        "team", "work", "from", "your", "this", "that", "all", "any",
        "who", "what", "able", "into", "more", "they", "their",
    }
    return {t for t in tokens if t not in stopwords and len(t) > 1}


def pick_variant(jd_keywords: set[str], override: str | None) -> str:
    if override:
        return override
    scores = {
        v: sum(1 for h in hints if h in jd_keywords)
        for v, hints in VARIANT_HINTS.items()
    }
    return max(scores, key=scores.get)


def select_bullets(bullets: list[str], jd_keywords: set[str], max_n: int) -> list[str]:
    scored = sorted(
        bullets,
        key=lambda b: (-keyword_score(b, jd_keywords), bullets.index(b)),
    )
    return scored[:max_n]


def order_skill_rows(skills: dict, jd_keywords: set[str]) -> list[dict]:
    rows = []
    for key, label in SKILL_LABELS.items():
        values = skills.get(key, [])
        if not values:
            continue
        clean = [v.split(" (__FILL__")[0] for v in values if "__FILL__" not in v]
        if not clean:
            continue
        score = sum(keyword_score(v, jd_keywords) for v in clean)
        rows.append({"label": label, "items_list": clean, "_score": score})
    rows.sort(key=lambda r: -r["_score"])
    for r in rows:
        r.pop("_score")
    return rows


def build_chrome_cmd() -> list[str] | None:
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chrome"),
    ]
    for c in candidates:
        if c and Path(c).exists():
            return [c]
    return None


def html_to_pdf(html_path: Path, pdf_path: Path) -> None:
    chrome = build_chrome_cmd()
    if not chrome:
        raise RuntimeError(
            "Chrome/Brave not found. Install one or render HTML manually."
        )
    cmd = chrome + [
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path.as_uri(),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jd", required=True, help="path to JD text file")
    ap.add_argument("--slug", required=True, help="folder slug for output, e.g. acme_backend_2026-06-04")
    ap.add_argument("--variant", choices=list(VARIANT_HINTS), help="force summary variant")
    ap.add_argument("--max-bullets", type=int, default=4)
    args = ap.parse_args()

    profile = json.loads(PROFILE_PATH.read_text())
    jd_text = Path(args.jd).read_text()
    jd_keywords = extract_keywords(jd_text)
    variant = pick_variant(jd_keywords, args.variant)

    experiences_out = []
    for job in profile["experience"]:
        chosen = select_bullets(job["bullets"], jd_keywords, args.max_bullets)
        experiences_out.append({
            **job,
            "bullets": chosen,
            "start_human": humanize_date(job.get("start")),
            "end_human": humanize_date(job.get("end"), current=job.get("current", False)),
        })

    achievements_sorted = sorted(
        profile["key_achievements"],
        key=lambda a: -keyword_score(
            " ".join([a["title"], a.get("what", ""), " ".join(a.get("stack", []))]),
            jd_keywords,
        ),
    )[:4]

    skills_rows = order_skill_rows(profile["skills"], jd_keywords)

    headline_map = {
        "swe_senior": "Senior Software Engineer — Node.js, React, PostgreSQL",
        "sre_voip": "Senior Infrastructure & VoIP Engineer — Asterisk, Linux, Cloud Automation",
        "engineering_manager": "Senior Engineer / Tech Lead — Backend, Distributed Systems, Mentorship",
    }

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    tpl = env.get_template("ats_single_column.html")
    html = tpl.render(
        identity=profile["identity"],
        headline=headline_map[variant],
        summary=profile["summary_variants"][variant],
        skills_rows=skills_rows,
        achievements=achievements_sorted,
        experience=experiences_out,
        education=profile["education"],
        certifications=profile.get("certifications", []),
        languages=profile["languages"],
    )

    out_dir = OUTPUT_DIR / args.slug
    out_dir.mkdir(parents=True, exist_ok=True)
    html_path = out_dir / "resume.html"
    pdf_path = out_dir / "resume.pdf"
    html_path.write_text(html)
    html_to_pdf(html_path, pdf_path)

    sidecar = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "jd_path": str(args.jd),
        "jd_hash_sha256": hashlib.sha256(jd_text.encode()).hexdigest(),
        "variant": variant,
        "jd_keywords_top": sorted(jd_keywords)[:40],
        "bullets_per_role": {
            job["company"] + " — " + job["role"]: experiences_out[i]["bullets"]
            for i, job in enumerate(profile["experience"])
        },
    }
    (out_dir / "audit.json").write_text(json.dumps(sidecar, indent=2))

    print(f"resume.pdf   -> {pdf_path}")
    print(f"resume.html  -> {html_path}")
    print(f"audit.json   -> {out_dir / 'audit.json'}")
    print(f"variant      -> {variant}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
