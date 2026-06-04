# Matheus Binicheski — Engineering Portfolio

Senior software engineer with 10+ years across backend systems, full-stack web apps, and telecom infrastructure. I build things that ship, measure, and don't fall over at 3 AM.

I'm based in Brasília, Brazil (UTC−3) and currently open to remote contractor / EOR roles with US, Canada and EU teams.

- LinkedIn → [linkedin.com/in/matheus-binicheski-81354ba8](https://www.linkedin.com/in/matheus-binicheski-81354ba8)
- Email → binimasteritguy@gmail.com

---

## What's in this repo

This is a **curated showcase** — a few small projects that demonstrate patterns I use in production every day. None of these contain client code. Where I reference real-world platforms I've built, I've reconstructed the pattern from scratch with synthetic data.

| Project | What it shows | Stack |
|---|---|---|
| [`jobhunter/`](./jobhunter) | A personal-use platform: scrape public job boards, score against my profile, generate ATS-tailored PDFs per job. Real production code I use daily. | Python · FastAPI · Jinja2 · headless Chrome PDF · HN/RemoteOK/WWR APIs |
| [`meta-capi-bridge-example/`](./meta-capi-bridge-example) | A reference implementation of the pattern I've shipped to production: HTTP webhook → enrichment → Meta Conversions API v21 with event-id deduplication, fbc/fbp matching, replay tolerance. | Python · FastAPI · httpx · Pydantic · pytest |
| [`playwright-fastapi-starter/`](./playwright-fastapi-starter) | The "scraper + API + worker" pattern I've used across several insurance-quoting automations. Concurrency-bounded with `Semaphore` to avoid OOM, containerized, healthchecked. | Python · FastAPI · Playwright · Docker · asyncio |
| [`asterisk-dialplan-templates/`](./asterisk-dialplan-templates) | Production-grade dial-plan patterns I've used as a Digium Certified Asterisk Administrator (DCAA): multi-tenant routing, IVR with business-hours, skill-based queue routing. | Asterisk · FreePBX · SIP |

---

## What I've shipped (highlights)

- **$1.2M USD/year operational cost reduction** for a public-sector contact center, by replacing manual workflows with a Node.js event-driven automation platform.
- **2 hours → under 20 seconds** end-to-end on a public vaccination management system — query-plan analysis, DDL refactoring, and PostgreSQL connection pooling with PgCat.
- **End-to-end chatbot with real-time payment integration** (boleto generation on SQL Server) for a security-services company. Self-service flow replacing a manual collections team.
- **Multiple parallel B2B engagements** running on Docker / AWS / Railway with CI/CD: insurance carrier automation, executive analytics dashboards, marketing event bridges, conversational SDR bots.

---

## Stack I work in daily

**Backend** — Node.js, TypeScript, Express, Python, FastAPI, REST/GraphQL APIs
**Data** — PostgreSQL (deep: indexes, query plans, PgCat pooling), SQL Server, MySQL
**Frontend** — React, Next.js, React Native, TailwindCSS, Redux, GraphQL
**Cloud / DevOps** — Docker, AWS, Railway, GitHub Actions / GitLab CI, Linux
**Automation / AI** — Playwright, Selenium, Claude API, Anthropic SDK, Meta Graph API
**Telecom / VoIP** — Asterisk, FreePBX, Elastix, SIP, PFSense, OpenVPN, IPsec, OSPF, Active Directory
**Approach** — TDD where it pays off · code review · mentorship · pragmatic AI-native workflows (Claude Code is my IDE)

---

## Certifications & education

- **DCAA — Digium Certified Asterisk Administrator** (2018)
- **Executive MBA** in Entrepreneurship, Marketing and Finance — Unyleya (2024–2025)
- **B.Sc. in Management Information Systems** — Universidade Paulista (2013–2017)

---

## License

All code in this repository is published under the [MIT License](./LICENSE).
