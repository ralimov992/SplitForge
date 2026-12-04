---
title: "#43 Z.ai short-list audit"
date: 2026-12-04
issue: 43
---

# #43 — Аудит короткого списка Z.ai (Zhipu / BigModel)

Дата сверки: **2026-12-04** (Europe/Moscow). База: `main` после fetch (`0b0ec7a`+).

Cursor в этом PR **не** трогаем — отдельный PR на вторую половину #43.

## Итог

| Вопрос | Ответ |
|--------|-------|
| Короткий список — потеря данных? | **Нет.** Ожидаемо для L3 на чужой Aliyun/Taobao инфраструктуре |
| Официальный inbound IP-фид? | **Нет** (docs.z.ai / BigModel: только API endpoints и customer IP-whitelist UI, не свои CIDR) |
| Свой ASN? | **Нет** (RIPEstat search `zhipu` / `bigmodel` пустой; IP в AS45102 Alibaba, AS24429 Taobao, Mintlify/AWS для docs) |
| Covering шире `/20`? | Aliyun parents типично `/17–/18` → `covering_prefix` отбрасывает → остаются `/32` ALB/GA |
| Что сделано | Расширен `HOSTS` (image/zcode/zchat/docs + cdn/static/api.bigmodel); covering ≤ `/20` без dump Aliyun/CDN ASN |

## Таблица аудита

| Проверка | Результат | Дата |
|----------|-----------|------|
| `z_ai_update.py` ×5 (старый HOSTS) | 9 IPv4 стабильно; ротация covering `155.102.59.0/24` ↔ `47.246.22.0/24` (Taobao chat CDN); 1 IPv6 `240b:4002::/33` | 2026-12-04 |
| Официальный список IP | Нет inbound feed; `bigmodel.cn/.../ip-whitelist` — whitelist **клиентских** IP, не egress Z.ai | 2026-12-04 |
| Свой ASN (RIPEstat) | Пусто по org; хосты: AS45102 / AS24429 / AS16509 (docs Mintlify) | 2026-12-04 |
| Новые хосты | `image.z.ai` (= ALB z.ai); `zcode.z.ai` / `zchat.z.ai` (Taobao `/24`); `docs.z.ai` (Mintlify); `cdn`/`static`/`api.bigmodel.cn` | 2026-12-04 |
| Covering ≤ `/20` | `/24` CDN edges принимаются; Aliyun `/17–/18` parents → `/32` fallback | 2026-12-04 |
| После расширения HOSTS ×5 | **19–20** IPv4, **2** IPv6; ядро ALB/API `/32` стабильно; CDN `/24` и docs Mintlify слегка ротируют | 2026-12-04 |
| Dump Aliyun / Taobao ASN? | **Не берём** (shared CDN) | by design |

## Before → after (committed lists)

| Family | Before | After |
|--------|--------|-------|
| IPv4 `z_ai.txt` | 9 | 19 |
| IPv6 `z_ai.v6.txt` | отсутствует (0) | 2 |

## Стабильность (5 прогонов, расширенный HOSTS)

- Ядро: `8.216.131.{83,99,225}/32`, `8.221.126.63/32`, `47.85.103.59/32`, `47.253.{34.159,242.212}/32`, `119.23.85.51/32` — во всех прогонах.
- CDN covering (`43.152.*`, `43.168.*`, `163.181.60.0/24`, `47.246.22.0/24`, …) — набор `/24` почти стабилен; отдельные edge (`43.175.171.0/24`, `155.102.59.0/24`) появляются/пропадают между прогонами (GeoDNS / CDN schedule).
- Docs Mintlify: `76.76.21.0/24` и/или `66.33.60.0/24`.
- IPv6: `240b:4002::/33` (GA) + `2404:2280:187::/48` (static CDN) — стабильно в 5/5.

## Правки в этом PR

| Файл | Что |
|------|-----|
| `services/z_ai/z_ai_update.py` | Расширен `HOSTS`; docstring: short list expected; без dump Aliyun |
| `services/z_ai/z_ai.txt` / `z_ai.v6.txt` | Обновлены прогоном скрипта |
| `services/README.md` | Строки Z.ai: короткий список ожидаем + ссылка на этот audit |
| `docs/audit/43-z-ai.md` | Этот отчёт |

## Leftover

| Тема | Куда |
|------|------|
| Cursor short-list / HOSTS vs enterprise network docs | #43 (отдельный PR) |
