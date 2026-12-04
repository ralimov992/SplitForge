---
title: "#51 Monthly source audit"
date: 2026-12-04
issue: 51
---

# #51 — Ежемесячный автоаудит источников

## Scope

Process 1 of 2. Workflow checks **source health**, not on-disk list size (that is #52).

| File | Role |
|------|------|
| `.github/workflows/audit-sources.yml` | cron `0 6 1 * *` + `workflow_dispatch` (`services` input) |
| `tools/audit_sources.py` | Read-only auditor; Markdown report → GitHub issue |

## Checks

1. **L1 official feeds** — HTTP 200, parseable, live prefix count not below `MIN_LIST_RATIO` of committed `.txt`/`.v6.txt` (feeds larger than disk always pass).
2. **ASN** — every ASN from update scripts (+ README L2 / Meta/Claude extras): RIPEstat `announced-prefixes` ≥ 1; `as-overview` holder matches expected markers from #48.
3. **L3 DNS** — checklist with hosting/domains from `services/README.md` and doc links; always present even when (1)/(2) are clean.

## Report

- Title: `Аудит источников YYYY-MM`, label `P2`
- Sections: Ошибки / Предупреждения / Ручная проверка
- One open issue per month (create or update body)
- `services` input → those folders listed first

## Non-goals

- No writes to `services/*/*.txt`
- No git commit/push of data
- No daily shrink watch (#52)
