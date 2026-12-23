# Agent Instructions

SplitForge is a web tool for generating per-service IP lists for routing (JSON, MikroTik, plain text). The user selects services, picks a format, and downloads a ready-to-import file.

Read this file before any change. This file is the operating contract for agents.

## Language

- **Think** in English, or in another language if it clearly improves reasoning for the model in use.
- **Reply to the user in Russian only.** Widely known English terms are allowed (Git, commit, Docker, API, CIDR, BGP, and similar).
- Write this file, code comments, and other agent-facing artifacts in English.

## Default Behavior

1. Do nothing unless the user asked for it.
2. Be short, concrete, and pragmatic. No filler.
3. Follow instructions literally.
4. Stay on the current task.
5. On first contact with a new area, read the relevant files before editing.
6. Do not scan the whole project unless the task needs it.

### БННД / бннд

Means **"Больше ничего не делай"** ("do nothing else").

- Do only the requested action.
- No extra steps, refactors, or follow-ups.
- No unsolicited advice.
- Stop when the task is done.

Expect this abbreviation often.

## Project Overview

SplitForge generates per-service CIDR lists for network engineers (routing policies, BGP communities, firewall address lists). Users pick services via checkboxes, choose an output format, and get a downloadable file.

**What it does NOT do:**
- No user accounts or authentication.
- No database. All state is in `.txt` files on disk.
- No script execution on the VPS. Update scripts run on GitHub Actions (daily). The VPS only reads pre-computed `.txt` files, refreshed hourly from `origin/main` (see Deployment).

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11+ / FastAPI / uvicorn |
| Frontend | Vanilla HTML + CSS + JS (single `index.html`) |
| CI/CD | GitHub Actions (daily update scripts) |
| Container | Docker / docker-compose |
| Reverse proxy | Nginx + Let's Encrypt |
| VPS | Linux VPS |

## Project Structure

```
splitforge/
├── app.py                  # FastAPI application: API endpoints + business logic
├── requirements.txt        # Python dependencies
├── requirements-dev.txt    # Test dependencies
├── .gitleaks.toml          # Secret and host data scanner rules
├── .pre-commit-config.yaml # Local gitleaks hook
├── tests/                  # pytest: output formats, rate limit
├── Dockerfile
├── docker-compose.yml
├── AGENTS.md               # This file. Agent contract.
├── README.md               # Human-facing project overview
├── .github/
│   └── workflows/
│       ├── checks.yml           # GitHub Actions: tests and gitleaks on every PR and nightly data commit
│       ├── update-services.yml  # GitHub Actions: daily script runner
│       └── deploy.yml           # GitHub Actions: code deploy to VPS
├── static/
│   └── index.html          # Frontend (single file, zero dependencies)
├── services/
│   ├── youtube/
│   │   ├── youtube.txt      # Current IPv4 CIDR data
│   │   ├── youtube.v6.txt   # Optional IPv6 CIDR data
│   │   └── youtube_update.py
│   ├── aws/
│   │   ├── aws.txt
│   │   ├── aws.v6.txt
│   │   └── aws_update.py
│   └── ...                 # One folder per service
├── cidr_io.py              # Shared helpers for dual-stack update scripts
├── validators.py           # CIDR validation (bogon, RFC1918, CGNAT, multicast, IPv6 reserved, RUNET)
└── formatters.py           # Output format converters
```

## API Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/services` | List available services with IPv4 (`count`) and IPv6 (`count_v6`) CIDR counts |
| `POST` | `/api/generate` | Generate and download a file for selected services and format |

`/api/generate` body: `{ "services": [...], "format": "...", "ipv6": false }`. When `ipv6` is true, pre-computed `<name>.v6.txt` ranges are merged with IPv4. No scripts are executed at generation time — data is updated daily by GitHub Actions.

## Services Convention

Each service lives in `services/<name>/` with these files:

| File | Purpose |
|------|---------|
| `<name>.txt` | Current IPv4 CIDR data, one CIDR per line |
| `<name>.v6.txt` | Optional IPv6 CIDR data, one CIDR per line (omit if the service has no IPv6) |
| `<name>_update.py` | Update script that refreshes the lists |

**Naming:** folder name, txt filename, and script filename must all match. Use underscores in filenames (`youtube_update.py`, not `youtube-update.py`).

**Why separate `.v6.txt`:** keeps existing IPv4 lists stable, lets the UI opt into IPv6 without changing default downloads, and avoids mixed-version sorting surprises in raw data files. Dual-stack networks otherwise route IPv6 traffic outside the policy.

**JSON + hostname format** (API id `amnezia`) (produced only at compile time by `formatters.py`; IPv4 and IPv6 CIDRs use the same shape):
```json
[
  {"hostname": "142.250.0.0/15", "ip": "", "ips": []},
  {"hostname": "2a00:1450:4001::/48", "ip": "", "ips": []}
]
```

**Update script contract:**
- Must be runnable standalone: `python3 youtube_update.py`
- Must accept an optional path argument for the IPv4 output: `python3 youtube_update.py /path/to/output.txt` (defaults to sibling `<name>.txt`). The IPv6 path is derived as sibling `<name>.v6.txt` (or `<stem>.v6.txt` when a custom `.txt` path is given).
- Prefer `cidr_io.write_service_lists` / `resolve_host` / `covering_prefix` from the repo root helper. RIPEstat DNS covering defaults: IPv4 not wider than `/20`, IPv6 not wider than `/48` (wider → `None` → host `/32` or `/128`). Own-ASN `announced-prefixes` and official L1 feeds are not filtered by this cap.
- Output is plain text lists: one CIDR per line, no JSON; IPv4 and IPv6 stay in separate files
- Must NOT overwrite a list file with empty content for IPv4: write `<name>.txt` only when IPv4 ranges were collected. For IPv6: write `<name>.v6.txt` when IPv6 ranges were collected; if this run collected zero IPv6, the existing `.v6.txt` is kept and a warning is printed to stderr (a failed AAAA lookup must not wipe it). If neither family produced ranges, print an error to stderr and exit non-zero
- Must NOT treat a partial source failure as success: `write_service_lists` refuses to overwrite (exit non-zero, keep the previous file) when the new list, after collapse, has fewer than `MIN_LIST_RATIO` of the old networks or address space *and* no longer covers more than half of the old list. Collapsing, merging `/32`s into a covering prefix and DNS rotation pass; lost hosts and wide prefixes replaced by narrow ones are refused. Prefer shared `covering_prefix` / `resolve_host` so RIPEstat and DNS failures warn on stderr; fallback branches must also warn on stderr before relying on embedded ranges
- Own-ASN prefixes: use `cidr_io.collect_asn_prefixes(v4, v6, ASNS)`, never a direct RIPEstat request. It retries, logs every failed attempt to stderr, and exits non-zero without touching either list file if any ASN stays unavailable. An ASN that answers with no prefixes is not a failure. Only a script with a full embedded baseline (`telegram`) may use `fetch_asn_prefixes` and continue after a failure
- The shrink threshold is `MIN_LIST_RATIO` for every service. Exceptions go only into `SERVICE_MIN_LIST_RATIO` in `cidr_io.py` (used by the script and by `tools/detect_list_shrink.py`), with the reason next to the value
- `write_service_lists` collapses overlapping/adjacent prefixes via `ipaddress.collapse_addresses` before writing (same coverage, fewer lines)
- DNS resolution: query both `A` and `AAAA`; try `dig @8.8.8.8` first, fall back to the system resolver (public DNS UDP is blocked on some networks)
- Exit code 0 on success, non-zero on failure
- No interactive input (`input()` is forbidden)
- Print a one-line summary on success covering what was written, e.g. `Updated <path>: <N> IPv4 ranges; <v6path>: <M> IPv6 ranges`

**AWS and GCP keep full official IPv4 lists** (issue #15, option 2). Do not hand-trim `aws.txt` / `gcp.txt` and do not skip them in `update-services.yml`. The update scripts write every IPv4 prefix from the vendor JSON feeds (`ip-ranges.amazonaws.com`, `gstatic.com/ipranges/cloud.json`). Full coverage is required for routing policies that target those clouds; a trimmed subset silently misses regions and services. Overlaps are collapsed in `write_service_lists` (`ipaddress.collapse_addresses`), which keeps the same coverage in fewer lines (AWS ~1.8k instead of ~8k, GCP ~470 instead of ~1k).

## Source of Services

Services were originally migrated from the author's private notes. When adding a service:

1. Copy the service folder.
2. Rename hyphens to underscores: `youtube-update.py` → `youtube_update.py`.
3. Adapt the script to accept `sys.argv[1]` for the output path.
4. Remove any `input()` calls.
5. Collect IPv6 where the source provides it (official JSON, RIPEstat, AAAA DNS) and write `<name>.v6.txt`.

## Output Formats

| Format | Description |
|--------|-------------|
| `amnezia` | JSON + hostname (`[{"hostname": "CIDR", "ip": "", "ips": []}]`) — IPv4 and IPv6 CIDRs |
| `mikrotik` | MikroTik script: `/ip firewall address-list` for IPv4 and `/ipv6 firewall address-list` for IPv6 |
| `text` | One CIDR per line (mixed families when IPv6 is enabled) |
| `comma` | Comma-separated CIDRs on a single line |
| `json` | Plain JSON array of CIDR strings |

## Validation Rules

`validators.py` must reject:
- RFC1918 private ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`)
- CGNAT (`100.64.0.0/10`)
- Loopback, link-local, multicast, reserved
- TEST-NET ranges
- IPv6 reserved: `::/128`, `::1/128`, `::ffff:0:0/96`, NAT64 (`64:ff9b::/96`, `64:ff9b:1::/48`), discard (`100::/64`), documentation (`2001:db8::/32`), ULA (`fc00::/7`), link-local (`fe80::/10`), multicast (`ff00::/8`)
- Non-blocklisted Russian IPs (Yandex, Mail.ru, VK, Gosuslugi, etc.)

`NON_BLOCKED_RU` is empty by design — no Russian IP filter is active. RU whitelist prefixes (banks, platforms, gov, retail, etc.) must never be added there; they are regular service networks and must pass `validate_cidr`. Do not wire historical `BLOCKED_RU_CIDRS` into `NON_BLOCKED_RU` without review.

## Rate Limiting

Up to 10 generation requests per 60-second sliding window per client IP (`RATE_LIMIT_REQUESTS` / `RATE_LIMIT_WINDOW` in `app.py`). In-memory, no database.

## Design

Modern Dark Minimal UI. Style guide palette:

| Token | Value | Purpose |
|-------|-------|---------|
| `--bg` | `#0B0F1A` | Page background |
| `--surface` | `#111318` | Cards, panels |
| `--accent` | `#7C3AED` | Buttons, links, focus (dark purple) |
| `--text` | `#E6E8EB` | Primary text |
| `--text-muted` | `#9AA3AE` | Secondary text |

Font: Inter or `ui-sans-serif`.

## Code Style

- Python: no type hints unless they clarify a non-obvious interface. Keep it minimal.
- No comments unless the logic is genuinely confusing.
- Follow existing patterns already in the codebase. Do not introduce new frameworks or libraries without explicit ask.
- Do not add linting, formatting, or testing tools unless asked.

## Docker

- Container exposes port `8000` (uvicorn).
- `services/` directory is mounted as a volume for live data.
- Nginx runs on the host, not inside the container.

## Deployment

The app is deployed from `main`: nginx on the host proxies to the container bound to `127.0.0.1:8000`. Host details live outside the repo.

**Data and code are deployed separately — do not mix them:**

- **Data** (`services/*.txt`) refreshes itself every hour. No restart is needed: `services/` is a bind mount and the app reads the files per request.
- **Code** is never touched by the timer. A code release is a manual step in the app path: `git pull --ff-only origin main`, then `docker compose up -d --build`. Until that runs, the container keeps the image built from the previously deployed commit.

The stand holds no secrets: no `.env`, no tokens, and the only key is a read-only deploy key on the host.

## Git

- **Default and deployed branch:** `main`.
- **Legacy branches:** `dev`, `dev-ci-runner`, `ci-runners` — kept for history, not deployed.
- Commit messages: English.
- Do not commit, push, or rewrite history unless asked.
- Do not add secrets, API keys, or `.env` files to the repo.
- Respect `.gitignore`.

## Sensitive Data

- No API keys or tokens in the repo.
- No real host IPs, private domains, e-mails or SSH targets. gitleaks (`.gitleaks.toml`) checks this in pre-commit and on every PR. Use documentation ranges and `example.com` in examples.
- No user data collection.
- Rate limiting is IP-based, ephemeral, in-memory only.
