---
title: "#46 Official L1 sources audit"
date: 2026-12-04
issue: 46
---

# #46 — Аудит официальных источников (уровень 1)

Дата сверки: **2026-12-04** (Europe/Moscow). База: `main` после merge #55 (`a2492d3`).

## Итог

| Вердикт | Сервисы |
|---------|---------|
| OK, фид жив, парсер совпадает, скрипт качает | AWS, GCP, GitHub, Discord, Azure (#45), Telegram (cidr+RIPE) |
| OK после фикса в этом PR | Cloudflare (неполный embedded fallback + всегда мержился), Claude (нет inbound IPv6), Discord (`ipv6Prefix`), Telegram FALLBACK |
| Docs → KNOWN/DNS (не live JSON) | Claude, GitLab, Cursor — ожидаемо; даты сверки в комментариях |
| Leftover / другие issues | Cursor host gaps → #43; GitHub `meta.copilot` не берётся → note; GitLab runners IPs не в KNOWN → by design |

## Таблица сверки (уровень 1 + вызовы из issue)

| Сервис | URL / docs | Жив | Формат = парсер | Скрипт читает фид | Совпадает с `.txt` / прогон | Дата |
|--------|------------|-----|-----------------|-------------------|-----------------------------|------|
| AWS | `https://ip-ranges.amazonaws.com/ip-ranges.json` | да (10825/7067 raw) | `ip_prefix` / `ipv6_prefix` | да | collapse → 1760/2362 (committed 1759 v4, без v6 файла) | 2026-12-04 |
| GCP | `https://www.gstatic.com/ipranges/cloud.json` | да (1058+95) | `ipv4Prefix` / `ipv6Prefix` | да | 467/28 | 2026-12-04 |
| Cloudflare | `https://www.cloudflare.com/ips-v4` + `ips-v6` | да (15/7) | plain CIDR lines | да | **было:** committed без `104.16.0.0/13`,`104.24.0.0/14`; **после фикса скрипта:** 15/7 = официальный | 2026-12-04 |
| GitHub | `https://api.github.com/meta` | да | list CIDR per key | да (subset keys + Copilot DNS) | 122/2; полный meta ~4k не берём | 2026-12-04 |
| Discord | `https://cdn.discordapp.com/ipranges/discord.json` | да (20 prefixes, notes=egress) | `ipv4Prefix` (+ теперь `ipv6Prefix`) | да + KNOWN_CLIENT + DNS | 21 IPv4 (= feed+`162.159.128.0/17`) | 2026-12-04 |
| Telegram | `https://core.telegram.org/resources/cidr.txt` + RIPEstat AS62041/59930/44907 | да (14 строк; RIPE ok) | one CIDR/line | да + FALLBACK | 8/4 после collapse/ASN | 2026-12-04 |
| Azure | details `id=56519` → `ServiceTags_Public_*.json` | да (3398 values, JSON 20261123) | `values[].properties.addressPrefixes` | да (#45) | 3022/5383 | 2026-12-04 |
| Claude | `https://platform.claude.com/docs/en/api/ip-addresses` | да | docs HTML **не парсится** → `KNOWN` | нет (hardcoded) | было 4 IPv4; после: 3 IPv4 + `2607:6bc0::/48` | 2026-12-04 |
| GitLab | `https://docs.gitlab.com/user/gitlab_com/` | да | docs → `KNOWN` + DNS covering | нет (hardcoded+DNS) | KNOWN = Web/API `/28`+`/24`, registry, Pages CDN/IP — совпадает с docs | 2026-12-04 |
| Cursor | `https://cursor.com/docs/enterprise/network-configuration` | да | domain allowlist → DNS `HOSTS` | нет (DNS only) | 24/10; docs host gaps → #43 | 2026-12-04 |

## Правки кода (в этом PR)

| Файл | Что |
|------|-----|
| `services/cloudflare/cloudflare_update.py` | Fallback = актуальный снимок ips-v4/v6 (добавлены `104.16.0.0/13`, `104.24.0.0/14`); fallback только если семейство фида упало; убран вечный merge устаревшего `extra`; docstring без мёртвого `ranges.cloudflare.com` |
| `services/telegram/telegram_update.py` | FALLBACK дополнен `91.105.192.0/23`, `185.76.151.0/24` и IPv6 из cidr.txt; IPv6 fallback кладётся в `v6_nets` |
| `services/claude/claude_update.py` | В `KNOWN` inbound IPv6 `2607:6bc0::/48`; комментарий verified 2026-12-04 |
| `services/discord/discord_update.py` | Парсер читает `ipv6Prefix`; дата у KNOWN_CLIENT |
| `services/gitlab/gitlab_update.py` | Комментарий verified 2026-12-04 (диапазоны без изменений) |
| `services/cursor/cursor_update.py` | Комментарий: docs→DNS, gaps → #43 |
| `services/azure/azure_update.py` | Комментарий verified 2026-12-04 |
| `services/README.md` | Таблица «Уровень 1» приведена к фактическому поведению скриптов |

`.txt` / `.v6.txt` **не коммитятся** — следующий `update-services` CI подтянет данные.

## Hardcoded списки — сверка с docs

| Список | Статус |
|--------|--------|
| Claude `KNOWN` | IPv4 inbound+outbound = docs; **добавлен** inbound IPv6 `2607:6bc0::/48`; phased-out GCP `/32` не включены (правильно) |
| Telegram `FALLBACK` | Был неполный vs cidr.txt; **дополнен** до снимка 2026-12-04 |
| Discord `KNOWN_CLIENT` | `162.159.128.0/17` по-прежнему нужен (клиент/gateway не в egress JSON) |
| Cloudflare embedded | Был неполный и всегда мержился; **заменён** на per-family fallback |
| GitLab `KNOWN` | Совпадает с секцией IP range + registry/Pages в docs |
| Cursor `HOSTS` | Подмножество docs; нет: `api5.cursor.sh`, `us-*.gcpp.cursor.sh`, `authenticate`/`authentication.cursor.sh`, `accounts.spacexsi.com` / `accounts.x.ai`, `adminportal42`, S3 binaries → **#43** |

## Leftover (не в этом PR)

| Тема | Куда |
|------|------|
| Расширить Cursor `HOSTS` по актуальной NAL-доке | #43 |
| Опционально брать `meta.copilot` из GitHub meta вместо/вместе с DNS | follow-up / note (не баг парсера) |
| GitLab CI runner IPs из той же docs-страницы не в `KNOWN` | by design (Web/API+registry+Pages); DNS covering для UI |
| Массовый refresh `.txt` | CI `update-services` / #50 процесс |

## Прогон (команды)

```text
$ python3 -m py_compile services/{aws,gcp,cloudflare,github,discord,telegram,azure,claude,gitlab,cursor}/*_update.py
py_compile OK

# after → /tmp/sf46/after/<service>/
cloudflare  15/7   (diff vs official: empty)
telegram     8/4
claude       3/1   (v6 = 2607:6bc0::/48)
discord     21/5
gitlab      12/7
cursor      24/10
azure     3022/5383
aws       1760/2362
gcp        467/28
github     122/2
```

### Before → after (changed scripts; committed `.txt` vs temp run)

| Сервис | committed v4/v6 | after v4/v6 | Заметка |
|--------|-----------------|-------------|---------|
| cloudflare | 15/7 | 15/7 | то же число, но **другой** набор: появляются `104.16/13`+`104.24/14`, уходят subset extras |
| telegram | 8/4 | 8/4 | FALLBACK теперь полный; покрытие при отказе cidr.txt лучше |
| claude | 4/0 | 3/1 | collapse `/21`+`/23`; появился docs IPv6 |
| discord | 21/0 | 21/5 | IPv6 из DNS; парсер готов к `ipv6Prefix` в фиде |
