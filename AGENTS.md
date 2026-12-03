# Agent Instructions

SplitForge is a web tool for generating IP split-tunneling lists for VPN clients (Amnezia VPN, MikroTik, and others). The user selects services, picks a format, and downloads a ready-to-import file.

Read this file before any change. This file is the operating contract for agents.

## Language

- **Think** in English, or in another language if it clearly improves reasoning for the model in use.
- **Reply to the user in Russian only.** Widely known English terms are allowed (Git, commit, Docker, API, CIDR, split tunneling, and similar).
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

SplitForge generates CIDR lists for VPN split tunneling. Users pick services via checkboxes, choose an output format, and get a downloadable file.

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
| VPS | Timeweb Cloud |

## Project Structure

```
splitforge/
├── app.py                  # FastAPI application: API endpoints + business logic
├── requirements.txt        # Python dependencies
├── Dockerfile
├── docker-compose.yml
├── AGENTS.md               # This file. Agent contract.
├── README.md               # Human-facing project overview
├── .github/
│   └── workflows/
│       ├── update-services.yml  # GitHub Actions: daily script runner
│       └── deploy.yml           # GitHub Actions: code deploy to VPS
├── static/
│   └── index.html          # Frontend (single file, zero dependencies)
├── services/
│   ├── youtube/
│   │   ├── youtube.txt      # Current CIDR data
│   │   └── youtube_update.py
│   ├── aws/
│   │   ├── aws.txt
│   │   └── aws_update.py
│   └── ...                 # One folder per service
├── validators.py           # CIDR validation (bogon, RFC1918, CGNAT, multicast)
└── formatters.py           # Output format converters
```

## API Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/services` | List available services with CIDR counts |
| `POST` | `/api/generate` | Generate and download a file for selected services and format |

`/api/generate` reads pre-computed `.txt` files and compiles them to the chosen format. No scripts are executed at generation time — data is updated daily by GitHub Actions.

## Services Convention

Each service lives in `services/<name>/` with exactly two files:

| File | Purpose |
|------|---------|
| `<name>.txt` | Current CIDR data, one CIDR per line |
| `<name>_update.py` | Update script that refreshes the txt list |

**Naming:** folder name, txt filename, and script filename must all match. Use underscores in filenames (`youtube_update.py`, not `youtube-update.py`).

**Amnezia JSON format** (produced only at compile time by `formatters.py`):
```json
[
  {"hostname": "142.250.0.0/15", "ip": "", "ips": []},
  {"hostname": "216.58.208.78/32", "ip": "", "ips": []}
]
```

**Update script contract:**
- Must be runnable standalone: `python3 youtube_update.py`
- Must accept an optional path argument: `python3 youtube_update.py /path/to/output.txt` (defaults to sibling `<name>.txt`)
- Output is a plain text list: one CIDR per line, no JSON
- Must NOT overwrite the output file with empty content: if zero ranges were collected, print an error to stderr and exit non-zero
- DNS resolution: try `dig @8.8.8.8` first, fall back to the system resolver (public DNS UDP is blocked on some networks)
- Exit code 0 on success, non-zero on failure
- No interactive input (`input()` is forbidden)
- Print a one-line summary on success: `Updated <path>: <N> IPv4 ranges`

**AWS and GCP keep full official IPv4 lists** (issue #15, option 2). Do not hand-trim `aws.txt` / `gcp.txt` and do not skip them in `update-services.yml`. The update scripts write every IPv4 prefix from the vendor JSON feeds (`ip-ranges.amazonaws.com`, `gstatic.com/ipranges/cloud.json`). Full coverage is required for split tunneling through those clouds; a trimmed subset silently misses regions and services. The scripts collapse adjacent and overlapping prefixes (`ipaddress.collapse_addresses`), which keeps the same coverage in fewer lines (AWS ~1.8k instead of ~8k, GCP ~470 instead of ~1k).

## Source of Services

Services are migrated from the Obsidian vault at `E:\NextCloud\notes.ralimov.space\IT\Amnezia\Обновление списков\Сервисы\`. That vault remains the **primary** reference. When migrating:

1. Copy the service folder.
2. Rename hyphens to underscores: `youtube-update.py` → `youtube_update.py`.
3. Adapt the script to accept `sys.argv[1]` for the output path.
4. Remove any `input()` calls.

## Output Formats

| Format | Description |
|--------|-------------|
| `amnezia` | Amnezia VPN JSON (`[{"hostname": "CIDR", "ip": "", "ips": []}]`) |
| `mikrotik` | MikroTik firewall address-list script |
| `text` | One CIDR per line |
| `comma` | Comma-separated CIDRs on a single line |
| `json` | Plain JSON array of CIDR strings |

## Validation Rules

`validators.py` must reject:
- RFC1918 private ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`)
- CGNAT (`100.64.0.0/10`)
- Loopback, link-local, multicast, reserved
- TEST-NET ranges

`NON_BLOCKED_RU` is empty by design — no Russian IP filter is active. RU whitelist prefixes (banks, platforms, gov, retail, etc.) must never be added there; they are exclude-from-tunnel networks and must pass `validate_cidr`. Do not wire historical `BLOCKED_RU_CIDRS` into `NON_BLOCKED_RU` without review.

## Rate Limiting

One generation request per 2 minutes. In-memory, no database.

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

## Deployment (dev01 test stand)

Live since 2026-09-17.

| Item | Value |
|------|-------|
| Host | `dev01.ralimov.space` (Timeweb Cloud, ru-1 / spb-3), IPv4 `193.168.3.131`, IPv6 `2a03:6f01:1:2::2:207f` |
| App path | `/home/mercury/apps/SplitForge`, ops user `mercury` |
| Deployed branch | `main` |
| Container | `splitforge` (docker compose, `restart: unless-stopped`), bound to `127.0.0.1:8000` only |
| Reverse proxy | nginx on the host: `splitforge.ralimov.space` and `sf.ralimov.space` → `127.0.0.1:8000`; Let's Encrypt via `certbot.timer` |
| Firewall | ufw: deny incoming by default; OpenSSH + Nginx Full allowed |
| Data sync | `splitforge-data-sync.timer` (systemd, hourly at `:20`) → `services/` refreshed from `origin/main` |
| Data sync auth | read-only deploy key `/home/mercury/.ssh/github_splitforge_ro`, ssh alias `github-splitforge` |
| Data sync log | `/home/mercury/logs/splitforge-data-sync.log`; applied revision in `/home/mercury/apps/.splitforge-data-rev` |

**Data and code are deployed separately — do not mix them:**

- **Data** (`services/*.txt`) refreshes itself every hour. No restart is needed: `services/` is a bind mount and the app reads the files per request.
- **Code** is never touched by the timer. A code release is a manual step in the app path: `git pull --ff-only origin main`, then `docker compose up -d --build`. Until that runs, the container keeps the image built from the previously deployed commit.

The stand holds no secrets: no `.env`, no tokens, and the only key is the read-only deploy key on the host.

## Git

- **Default and deployed branch:** `main`.
- **Legacy branches:** `dev`, `dev-ci-runner`, `ci-runners` — kept for history, not deployed.
- Commit messages: English.
- Do not commit, push, or rewrite history unless asked.
- Do not add secrets, API keys, or `.env` files to the repo.
- Respect `.gitignore`.

## Sensitive Data

- No API keys or tokens in the repo.
- No user data collection.
- Rate limiting is IP-based, ephemeral, in-memory only.

## Source Reference

The Obsidian vault notes at `E:\NextCloud\notes.ralimov.space\IT\Amnezia\` contain the full implementation plan, design specs, and service reference. Consult them when working on SplitForge, but keep this repo self-contained for deployment.
