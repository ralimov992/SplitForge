---
title: "#43 Cursor short-list audit"
date: 2026-12-04
issue: 43
---

# #43 — Аудит короткого списка Cursor

Дата сверки: **2026-12-04** (Europe/Moscow). База: `main` после merge Z.ai #62 (`497f153`).

Z.ai в этом PR **не** трогаем — уже закрыто в #62 / `docs/audit/43-z-ai.md`.

## Итог

| Вопрос | Ответ |
|--------|-------|
| Короткий список — потеря данных? | **Нет.** Ожидаемо для L3 на чужой AWS ALB + Cloudflare |
| Официальный inbound IP-фид? | **Нет.** Docs: domain allowlist; «rather than maintaining IP address lists (which can change)» |
| `ips.json`? | Только **egress** (`cloudAgents`, `gitEgressProxy`) — не клиентский inbound; не берём |
| Свой ASN? | **Нет** на клиентском пути (AS14618/AS16509 AWS, AS13335 Cloudflare) |
| Covering шире `/20`? | AWS ALB parents типично `/11–/14` → `covering_prefix` отбрасывает → остаются `/32` |
| Что сделано | Расширен `HOSTS` до documented NAL + covering ≤ `/20`; без dump CF/AWS/S3 |

## Таблица аудита

| Проверка | Результат | Дата |
|----------|-----------|------|
| `cursor_update.py` ×3 (старый HOSTS, без covering) | ~24–27 IPv4 `/32`, 10 IPv6 `/128`; ротация ALB `/32` между прогонами | 2026-12-04 |
| Официальный список IP | Domain patterns only; granular host list в enterprise network-configuration | 2026-12-04 |
| `https://cursor.com/docs/ips.json` | Egress Cloud Agents / git proxy — не inbound split-tunnel | 2026-12-04 |
| Свой ASN | Нет; api2/agent/repo42 → AS14618; api4/gcpp → AS16509 GA; api3/CDN/auth → AS13335 | 2026-12-04 |
| Gaps vs docs | Добавлены: `api5`, `us-*.gcpp`, `adminportal42`, `authenticate`/`authentication`, `accounts.spacexsi.com`, `accounts.x.ai`, `cursor.com`/`www` | 2026-12-04 |
| NXDOMAIN (оставлены в HOSTS) | `api5.cursor.sh`, `us-asia/us-eu.gcpp.cursor.sh`, `authentication.cursor.sh` — CI подхватит при появлении DNS | 2026-12-04 |
| Covering ≤ `/20` | CF/GA `/20`–`/24` принимаются; ALB `/11–/14` → `/32` | 2026-12-04 |
| S3 / Azure blob | `anysphere-binaries` / `agent-stores` / `cursor.blob.core.windows.net` — shared storage, parents часто > `/20`, сильная ротация → **не берём**; updates через `downloads.cursor.com` | by design |
| `*.cursorvm.com` | Wildcard без стабильного KNOWN set → не резолвим; domain allowlist only | by design |
| Dump Cloudflare / AWS ASN? | **Не берём** (shared CDN / cloud) | by design |
| После расширения HOSTS + covering ×3 | **~25–28** IPv4 (mix `/20`/`/24` + ALB `/32`), **6** IPv6; CF/GA стабильны; ALB `/32` слегка ротируют | 2026-12-04 |

## Before → after (committed lists)

| Family | Before | After |
|--------|--------|-------|
| IPv4 `cursor.txt` | 24 (все `/32`) | 28 (covering `/19`–`/24` + ALB `/32`) |
| IPv6 `cursor.v6.txt` | 10 (все `/128`) | 6 (covering `/44`–`/48`) |

## Стабильность (3 прогона, расширенный HOSTS + covering)

- CF/CDN covering: `104.18.0.0/19` (collapse смежных `/20`), `104.21.64.0/20`, `172.67.192.0/20`, auth `/24` — стабильно.
- Global Accelerator: `13.248.240.0/20`, `35.71.160.0/20`, `75.2.64.0/20`, `99.83.160.0/20` — стабильно.
- Dashboard (Vercel-like): `76.76.21.0/24`, `66.33.60.0/24` — стабильно.
- AWS ALB `/32` (`api2`, `repo42`, `agent*`, `prod.authentication`): ядро повторяется; отдельные адреса ротируют между прогонами (ALB/target churn) — ожидаемо без covering ≤ `/20`.

## Grok / shared HOSTS

`HOSTS` остаётся в `cursor_update.py` и импортируется `grok_update.py` (Grok ⊇ Cursor). Расширение списка улучшает оба чекбокса; `grok_update.py` / `grok.txt` в этом PR **не** переписывались.

## Правки в этом PR

| Файл | Что |
|------|-----|
| `services/cursor/cursor_update.py` | Расширен `HOSTS`; covering ≤ `/20`; docstring: short list expected; без dump CF/AWS/S3/egress `ips.json` |
| `services/cursor/cursor.txt` / `cursor.v6.txt` | Обновлены прогоном скрипта |
| `services/README.md` | Строки Cursor (+ Grok/CDN note): короткий список ожидаем + ссылка на этот audit |
| `docs/audit/43-cursor.md` | Этот отчёт |

## Leftover

| Тема | Куда |
|------|------|
| `*.cursorvm.com` / nested Grok Bot VMs без KNOWN host list | follow-up, если появятся стабильные имена |
| S3/Azure blob inbound, если Cursor опубликует узкие префиксы | follow-up |
| `ips.json` если когда-нибудь добавит inbound client ranges | follow-up |
