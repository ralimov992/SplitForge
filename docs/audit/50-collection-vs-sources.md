---
title: "#50 Collection audit — one-shot script run vs sources"
date: 2026-12-04
issue: 50
---

# #50 — Сверка сбора списков со источниками

Разовый прогон всех `services/*/*_update.py` в чистый каталог `/tmp/splitforge-audit-50` (без записи в дерево репозитория). База: `main` после merge #54 (`be24ac6`).

## Итог

- Скриптов: **85**; успех: **85**; ошибок: **0**; время: **321.8 с**.
- Код в этом PR: `write_service_lists` теперь **схлопывает** пересечения/смежные префиксы; при пустом IPv6 существующий `.v6.txt` сохраняется с предупреждением в stderr; sharp-shrink (#49) сравнивает и число строк, и покрытие — оба после collapse.
- Массовый refresh `services/*/*.txt` **не коммитится** — следующий CI `update-services` применит collapse/v6. Исключение не требуется для демонстрации: см. таблицы ниже.

## Правки кода (в scope #50)

| Изменение | Зачем |
|-----------|-------|
| `cidr_io._collapse` + collapse в `write_service_lists` | Вложенные сети (пример: `claude.txt` `/21`+`/23`) и ASN-списки без ручного collapse в каждом скрипте |
| Пустой IPv6 не удаляет `.v6.txt`, только предупреждение | Сбой AAAA не должен стирать список (как в #49); устаревшая запись безвредна, пропавшая — нет |
| Sharp-shrink по строкам и покрытию, оба после collapse | Collapse не даёт ложной «усадки» (github.v6 6→2 строки при том же покрытии), а потеря DNS `/32` рядом с большими префиксами всё равно ловится |
| `AGENTS.md` контракт | Документирует collapse, сохранение `.v6.txt`, shrink по строкам и покрытию |

## Ручная сверка (выборка)

| Сервис | Источник | Ожидание | Прогон | Вердикт |
|--------|----------|----------|--------|---------|
| AWS | `ip-ranges.amazonaws.com` raw 10823/7067 | collapse → 1759/2362 | 1759/2362 | OK, полное покрытие |
| GCP | `gstatic.com/ipranges/cloud.json` raw 1058/95 | collapse → 467/28 | 467/28 | OK |
| Cloudflare | `ips-v4`/`ips-v6` 15/7 | 15/7 (не схлопывается) | 15/7 | OK (+ embedded extras уже входят в официальные) |
| Azure | Service Tags | committed 3022/5383 | 3022/5383 | OK |
| Hetzner | RIPEstat AS24940 raw 95/5 | collapse 85/4 | 85/4 | OK |
| DigitalOcean | RIPEstat AS14061 + DNS | ASN collapse ~176/13 + DNS | 178/15 | OK (DNS сверху ASN) |
| Claude | docs inbound+outbound | `/23` вложен в `/21` → 3 IPv4 | 3 IPv4 + 1 AAAA | OK после collapse |
| Telegram | `cidr.txt` 14 строк + ASN fallback | v4/v6 split + collapse + fallback extras | 8/4 | OK (fallback шире официального файла) |
| OpenAI | dig A/AAAA Cloudflare | точечные /32+/128 | 7/5 | OK (DNS L3) |
| GitHub | `api.github.com/meta` ключи api/web/git/… + Copilot DNS | не весь meta (~4k); subset + DNS | 122/2 | OK по дизайну скрипта; см. note ниже |

### GitHub note

Скрипт берёт только ключи `api,web,git,hooks,pages,importer,github_enterprise_importer` из meta, плюс Copilot DNS. Полный meta (~4027 IPv4) намеренно не берётся. Committed `github.v6.txt` содержал host `/128` внутри `2606:50c0::/32` — после collapse остаётся 2 префикса при том же покрытии.

## Collapse: экономия на committed IPv4 (без записи в PR)

53 сервиса имеют вложенные/смежные префиксы. Топ:

| Сервис | Сейчас | После collapse | Экономия |
|--------|--------|----------------|----------|
| digitalocean | 885 | 178 | 707 |
| megafon | 553 | 67 | 486 |
| zoom | 317 | 32 | 285 |
| netflix | 301 | 39 | 262 |
| beeline | 278 | 147 | 131 |
| rostelecom | 200 | 106 | 94 |
| tele2 | 93 | 35 | 58 |
| vk | 139 | 98 | 41 |
| youtube | 56 | 20 | 36 |
| github | 149 | 122 | 27 |
| steam | 52 | 27 | 25 |
| mts | 70 | 47 | 23 |
| tbank | 31 | 10 | 21 |
| wildberries | 33 | 15 | 18 |
| yandex | 30 | 14 | 16 |
| claude | 4 | 3 | 1 |

Полный эффект появится после следующего успешного `update-services` CI (или ручного прогона скриптов на стенде).

## Stale `.v6.txt`

Сейчас в дереве 9 файлов `*.v6.txt`. В этом прогоне **ни один не оказался пустым** (все 9 снова получили IPv6).

Зато **41 сервис** собрал IPv6 в temp, но committed `.v6.txt` отсутствует (в т.ч. `aws` 2362, `gcp` 28, `youtube` 25, `dockerhub` 30). Они появятся при следующем CI-коммите данных. Не bloating этот PR.

Поведение после фикса: если прогон записал IPv4 и IPv6=∅ — sibling `.v6.txt` удаляется.

## Fallback / DNS warnings (stderr)

Сервисы с предупреждениями (резолв отдельных хостов не удался; список всё равно собран из ASN/статики/других DNS):

| Сервис | Предупреждения |
|--------|----------------|
| discord | Warning: DNS resolution failed for attachments.discordapp.net; Warning: DNS resolution failed for cdn.discord.com |
| exa | Warning: DNS resolution failed for cdn.exa.ai |
| gazprombank | Warning: DNS resolution failed for online.gazprombank.ru |
| github | Warning: DNS resolution failed for copilot.individual.githubcopilot.com; Warning: DNS resolution failed for copilot-proxy.individual.githubcopilot.com; Warning: DNS resolution failed for copilot-proxy.business.githubcopilot.com |
| instagram | Warning: DNS resolution failed for cdninstagram.com |
| magnit | Warning: DNS resolution failed for tander.ru |
| max | Warning: DNS resolution failed for i.max.ru |
| mvideo | Warning: DNS resolution failed for www.mvid.ru |
| nspk | Warning: DNS resolution failed for mironline.ru; Warning: DNS resolution failed for www.mironline.ru |
| psb | Warning: DNS resolution failed for www.psb.ru |
| rosbank | Warning: DNS resolution failed for online.rosbank.ru; Warning: DNS resolution failed for ib.rosbank.ru |
| rutracker | Warning: DNS resolution failed for rutracker.cc; Warning: DNS resolution failed for rutracker.se; Warning: DNS resolution failed for rutracker.me; Warning: DNS resolution failed for static.rutracker.org |
| tbank | Warning: DNS resolution failed for online.tbank.ru |
| twitch | Warning: DNS resolution failed for ext-twitch.tv |
| vtb | Warning: DNS resolution failed for telebank.vtb.ru |
| wink | Warning: DNS resolution failed for cdn.wink.ru; Warning: DNS resolution failed for player.wink.ru; Warning: DNS resolution failed for api.more.tv; Warning: DNS resolution failed for static.more.tv |

Ошибок уровня exit≠0 не было. Отдельные NXDOMAIN/таймауты DNS — ожидаемый шум L3, не блокер #50.

## Полная сводка прогона

| Сервис | exit | IPv4 записано | IPv6 записано | fallback/warn | ошибка |
|--------|------|---------------|---------------|---------------|--------|
| airbnb | 0 | 14 | 0 |  |  |
| alfa | 0 | 7 | 1 |  |  |
| avito | 0 | 4 | 0 |  |  |
| aws | 0 | 1759 | 2362 |  |  |
| azure | 0 | 3022 | 5383 |  |  |
| beeline | 0 | 147 | 8 |  |  |
| booking | 0 | 6 | 0 |  |  |
| cdek | 0 | 12 | 0 |  |  |
| citilink | 0 | 2 | 1 |  |  |
| claude | 0 | 3 | 1 |  |  |
| cloudflare | 0 | 15 | 7 |  |  |
| copilot | 0 | 8 | 0 |  |  |
| cursor | 0 | 27 | 10 |  |  |
| deepseek | 0 | 7 | 0 |  |  |
| dgis | 0 | 6 | 0 |  |  |
| digitalocean | 0 | 178 | 15 |  |  |
| discord | 0 | 21 | 5 | yes |  |
| dns_shop | 0 | 8 | 0 |  |  |
| dockerhub | 0 | 26 | 30 |  |  |
| dropbox | 0 | 2 | 4 |  |  |
| exa | 0 | 7 | 2 | yes |  |
| facebook | 0 | 26 | 4 |  |  |
| fns | 0 | 13 | 0 |  |  |
| gazprombank | 0 | 5 | 0 | yes |  |
| gcp | 0 | 467 | 28 |  |  |
| gemini | 0 | 8 | 8 |  |  |
| github | 0 | 122 | 2 | yes |  |
| gitlab | 0 | 12 | 7 |  |  |
| gosuslugi | 0 | 9 | 0 |  |  |
| grok | 0 | 30 | 16 |  |  |
| hetzner | 0 | 85 | 4 |  |  |
| hh | 0 | 1 | 0 |  |  |
| huggingface | 0 | 10 | 8 |  |  |
| instagram | 0 | 25 | 2 | yes |  |
| ivi | 0 | 2 | 42 |  |  |
| kimi | 0 | 3 | 1 |  |  |
| lamoda | 0 | 5 | 0 |  |  |
| lenta | 0 | 7 | 0 |  |  |
| linkedin | 0 | 7 | 11 |  |  |
| magnit | 0 | 8 | 0 | yes |  |
| max | 0 | 1 | 0 | yes |  |
| megafon | 0 | 67 | 44 |  |  |
| minimax | 0 | 20 | 0 |  |  |
| mistral | 0 | 3 | 3 |  |  |
| mts | 0 | 47 | 2 |  |  |
| mvideo | 0 | 2 | 0 | yes |  |
| netflix | 0 | 39 | 11 |  |  |
| nspk | 0 | 7 | 0 | yes |  |
| okko | 0 | 14 | 0 |  |  |
| openai | 0 | 7 | 5 |  |  |
| openrouter | 0 | 6 | 2 |  |  |
| ozon | 0 | 11 | 0 |  |  |
| perplexity | 0 | 2 | 1 |  |  |
| pochta | 0 | 5 | 0 |  |  |
| psb | 0 | 4 | 0 | yes |  |
| qwen | 0 | 6 | 0 |  |  |
| raiffeisen | 0 | 2 | 0 |  |  |
| reddit | 0 | 4 | 5 |  |  |
| rosbank | 0 | 6 | 0 | yes |  |
| rostelecom | 0 | 106 | 6 |  |  |
| rutracker | 0 | 10 | 6 | yes |  |
| rutube | 0 | 13 | 0 |  |  |
| sber | 0 | 11 | 1 |  |  |
| sfr | 0 | 3 | 0 |  |  |
| sovcombank | 0 | 8 | 0 |  |  |
| spotify | 0 | 5 | 5 |  |  |
| steam | 0 | 30 | 12 |  |  |
| tbank | 0 | 10 | 0 | yes |  |
| tele2 | 0 | 35 | 0 |  |  |
| telegram | 0 | 8 | 4 |  |  |
| twitch | 0 | 16 | 16 | yes |  |
| twitter | 0 | 13 | 0 |  |  |
| vk | 0 | 98 | 16 |  |  |
| vkusvill | 0 | 5 | 0 |  |  |
| vtb | 0 | 8 | 1 | yes |  |
| whatsapp | 0 | 16 | 4 |  |  |
| wikipedia | 0 | 6 | 10 |  |  |
| wildberries | 0 | 15 | 2 |  |  |
| wink | 0 | 2 | 0 | yes |  |
| x5 | 0 | 10 | 1 |  |  |
| x_com | 0 | 9 | 0 |  |  |
| yandex | 0 | 14 | 1 |  |  |
| youtube | 0 | 20 | 25 |  |  |
| z_ai | 0 | 9 | 1 |  |  |
| zoom | 0 | 32 | 28 |  |  |

## Расхождения / leftover (не блокируют Fixes #50)

1. **Массовый data refresh** (collapse + недостающие `.v6.txt`) — следующий `update-services`, не этот PR.
2. **Глубокий L1/L2/L3 аудит источников** — issues #46/#47/#48 (не стартовать здесь).
3. **DNS host drift** (rutracker зеркала, wink/more.tv, часть RU банковских хостов) — шум L3; при необходимости отдельные issues после #47.
4. **GitHub meta subset** — by design; если нужен более широкий набор ключей meta — отдельный issue.

## Как воспроизвести

```bash
rm -rf /tmp/splitforge-audit-50 && mkdir -p /tmp/splitforge-audit-50
for d in services/*/; do
  n=$(basename "$d")
  mkdir -p "/tmp/splitforge-audit-50/$n"
  python3 "${d}${n}_update.py" "/tmp/splitforge-audit-50/$n/${n}.txt"
done
```

