---
title: "#44 Short service lists audit (1–4 lines)"
date: 2026-12-04
issue: 44
---

# #44 — Аудит коротких списков (1–4 строки)

Дата сверки: **2026-12-04** (Europe/Moscow). База: `main` @ `6399077`.

## Итог

Все 10 сервисов из issue — **короткий список ожидаем** (не потеря данных). Источники расширять не нужно; правки только в документации.

| Сервис | строк IPv4 | Вердикт | Причина (кратко) |
|--------|------------|---------|------------------|
| max | 1 | ожидаем | выделенный `155.212.192.0/20` внутри AS47764; DNS max/oneme внутри `/20`; полный VK — сервис `vk` |
| mvideo | 2 | ожидаем | AS52047 = 1 префикс RIPEstat + covering Storm `185.71.67.0/24`; весь AS43298 не берём |
| perplexity | 2 | ожидаем | L3 за Cloudflare/Vercel; covering ≤ `/20` покрывает все DNS A; весь CF не берём |
| wink | 2 | ожидаем | своего ASN нет; covering wink.ru / more.tv (`93.93.88.0/23`, `212.193.152.0/23`); Rostelecom/CCT wholesale не берём |
| kimi | 3 | ожидаем | L3 Volcengine/Aliyun/CF; covering покрывает DNS A; полные CDN ASN не берём |
| raiffeisen | 3 | ожидаем | AS31174 announced-prefixes = ровно 3 IPv4; DNS внутри ASN |
| sfr | 3 | ожидаем | AS34851+AS199922 = 2 префикса + covering `/32` для `sso.sfr.gov.ru` (AS12389); чужой ASN не дампим |
| claude | 4 | ожидаем | docs → `KNOWN` (inbound+outbound); HTML не парсится; collapse `/21`+`/23` → 3 IPv4 + IPv6 при прогоне (#46) |
| psb | 4 | ожидаем | AS42231/42554/42758 = 4 IPv4; AS43095 silent removed 2026-12-05 (#69); DNS внутри ASN |
| reddit | 4 | ожидаем | Fastly anycast covering `/22` ×4; все DNS A покрыты; весь Fastly/AS54113 не берём |

## Таблица аудита

| Сервис | Проверка | Результат | Дата |
|--------|----------|-----------|------|
| max | DNS HOSTS vs `155.212.192.0/20` | все резолвящиеся A внутри `/20`; `i.max.ru` NXDOMAIN | 2026-12-04 |
| mvideo | RIPEstat AS52047 | 1 IPv4 `91.220.181.0/24`; file = ASN + covering `185.71.67.0/24` (AS43298 Storm) | 2026-12-04 |
| mvideo | DNS | mvideo/eldorado → `185.71.67.*`; covering `/24`; `www.mvid.ru` NXDOMAIN | 2026-12-04 |
| perplexity | DNS covering | A → `104.18.16.0/20` / `76.76.21.0/24`; uncovered IPv4 = 0 | 2026-12-04 |
| wink | prefix-overview | `93.93.88.0/23` AS34879 CCT; `212.193.152.0/23` AS204878 CCT-M9P1; своего ASN нет | 2026-12-04 |
| wink | DNS covering | wink.ru / more.tv покрыты; cdn/player.wink + api/static.more.tv NXDOMAIN | 2026-12-04 |
| kimi | DNS covering | moonshot/kimi A покрыты (`103.143.16.0/23`, `8.147.223.37/32`, CF `/20`); uncovered IPv4 = 0 | 2026-12-04 |
| raiffeisen | RIPEstat AS31174 | ровно 3 IPv4 = file; DNS online/rbo внутри ASN | 2026-12-04 |
| sfr | RIPEstat AS34851/AS199922 | 2 IPv4; file + `213.59.250.103/32` (sso → AS12389 covering) | 2026-12-04 |
| claude | docs `KNOWN` | inbound `/23`+`/22`+IPv6 `/48`, outbound `/21`+`/20`; DNS A/AAAA внутри KNOWN; phased-out GCP `/32` не берём | 2026-12-04 |
| psb | RIPEstat AS42231/42554/42758/43095 | 4+0 IPv4 = file; DNS psbank/psb внутри ASN | 2026-12-04 |
| reddit | DNS covering | все A в `151.101.{0,64,128,192}.0/22`; uncovered IPv4 = 0 | 2026-12-04 |

## Counts on `main` (IPv4 `.txt`)

| Сервис | строк | Содержимое |
|--------|-------|------------|
| max | 1 | `155.212.192.0/20` |
| mvideo | 2 | `91.220.181.0/24`, `185.71.67.0/24` |
| perplexity | 2 | `76.76.21.0/24`, `104.18.16.0/20` |
| wink | 2 | `93.93.88.0/23`, `212.193.152.0/23` |
| kimi | 3 | `8.147.223.37/32`, `103.143.16.0/23`, `104.18.16.0/20` |
| raiffeisen | 3 | `193.28.44.0/24`, `195.238.72.0/24`, `195.238.73.0/24` |
| sfr | 3 | `193.148.44.0/24`, `195.161.52.0/23`, `213.59.250.103/32` |
| claude | 4 | `153.61.208.0/20`, `153.61.224.0/22`, `160.79.104.0/21`, `160.79.104.0/23` |
| psb | 4 | `91.198.33.0/24`, `91.223.63.0/24`, `193.33.122.0/24`, `193.200.10.0/24` |
| reddit | 4 | `151.101.0.0/22`, `151.101.64.0/22`, `151.101.128.0/22`, `151.101.192.0/22` |

## Правки в этом PR

| Файл | Что |
|------|-----|
| `services/README.md` | Одна строка «короткий список ожидаем: …» на каждый из 10 сервисов (существующие ряды + Wink в L3) |
| `docs/audit/44-short-lists.md` | Этот отчёт |

Скрипты и `.txt` **не** менялись — источники уже корректны.

## Leftover

| Тема | Куда |
|------|------|
| Claude committed `.txt` ещё без collapse `/21`+`/23` и без `claude.v6.txt` | следующий `update-services` CI (#46 уже поправил скрипт) |
| IPv6 covering для perplexity/kimi/reddit (AAAA есть, `.v6.txt` нет) | follow-up / CI refresh при желании dual-stack |
| NXDOMAIN хосты (wink cdn/player, more.tv api/static, i.max.ru, www.mvid.ru, www.psb.ru) | шум L3; не баг короткого списка |
