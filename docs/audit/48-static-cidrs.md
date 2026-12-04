---
title: "#48 Static hybrid CIDR audit"
date: 2026-12-04
issue: 48
---

# #48 — Аудит статических CIDR (гибридные скрипты)

Дата сверки: **2026-12-04** (Europe/Moscow).  
Источник: RIPEstat `network-info` / `whois` / `as-overview`.

## Итог

| Сервис | Было | Стало | Вердикт |
|--------|------|-------|---------|
| youtube | 24 static (вкл. Microsoft/ZenFi/XL/GCP `/12`) | 18 Google CIDR + BGP AS36040 + DNS | **fixed** |
| facebook / instagram | 26 Meta-ish (13+ чужих) | 13 Meta-only + DNS | **fixed** |
| whatsapp | 17 (4 чужих) | 13 Meta-only + DNS | **fixed** |
| x_com | Twitter + CF `/13–/16` | AS13414 BGP + seeds; CF via covering ≤ `/20` | **fixed** |
| twitter | 4 (1 Hivelocity) | как x_com (без CF dump) | **fixed** |
| twitch | Fastly/AWS/CloudFront `/16` | DNS + covering ≤ `/20` | **fixed** |
| linkedin | GCP + CF/Fastly dump | BGP AS14413 + covering ≤ `/20` | **fixed** |
| dropbox | `162.125/16` + `136.22.128/19` (YouTube!) | AS19679 + `162.125/16` | **fixed** |
| max | `155.212.192.0/20` | без изменений (AS47764 VK — OK) | OK |

## Таблица: CIDR / владелец / действие

### YouTube

| CIDR | Владелец сейчас | Действие |
|------|-----------------|----------|
| `142.250.0.0/15`, `172.217.0.0/16`, `172.253.0.0/16`, `216.58.192.0/19`, `216.239.32.0/20`, `108.177.*`, `74.125.0.0/16`, `209.85.*`, `64.233.160.0/19`, `66.102.0.0/20`, `66.249.64.0/19`, `72.14.192.0/18`, `173.194.0.0/16`, `192.178.0.0/16`, `192.179.0.0/16` | AS15169 GOOGLE | keep |
| `204.79.195.0/24`, `204.79.196.0/22`, `204.79.197.0/24` | Microsoft AS8075/8068 | **remove** |
| `136.22.0.0/16` | ZenFi AS394699 | **remove** (YouTube specifics → AS36040) |
| `140.213.0.0/16` | XL Axiata AS24203 | **remove** |
| `136.112.0.0/12` | GCP AS396982 (анонс `/16`, не YouTube) | **remove** |

### Facebook / Instagram / WhatsApp

| CIDR | Владелец | Действие |
|------|----------|----------|
| `31.13.24.0/21`, `31.13.64.0/18`, `57.144.0.0/16`, `66.220.144.0/20`, `69.63.176.0/20`, `69.171.224.0/19`, `103.4.96.0/22`, `157.240.0.0/16`, `173.252.64.0/18`, `179.60.192.0/22`, `185.60.216.0/22`, `199.201.64.0/22`, `204.15.20.0/22` | Facebook AS32934 / AS54115 | keep |
| `66.112.176.0/20` | MCSNet | **remove** |
| `66.96.224.0/19` | MyRepublic | **remove** |
| `69.30.0.0/18` | Digital Fortress | **remove** |
| `69.162.128.0/18` | Hivelocity | **remove** |
| `69.195.160.0/19` | Cloudflare | **remove** |
| `69.197.128.0/18` | Wholesale Internet | **remove** |
| `69.50.192.0/19` | NewtekOne | **remove** |
| `69.48.216.0/21` | GCP | **remove** |
| `69.192.0.0/17`, `69.192.0.0/16` | Akamai | **remove** |
| `173.252.192.0/18` | Take2 Hosting | **remove** |
| `179.60.196.0/22` | COTELCAM | **remove** |
| `185.188.28.0/22` | IANA-BLK (не анонсирован) | **remove** |
| `31.13.64.0/19` | subset of `/18` | drop redundant |

### X.com / Twitter

| CIDR | Владелец | Действие |
|------|----------|----------|
| `199.59.148.0/22`, `199.16.156.0/22`, `199.96.56.0/21` (registry TWITTER-NETWORK), + AS13414 announces | Twitter Inc AS13414 | keep / BGP |
| `199.193.112.0/21` | Hivelocity AS29802 | **remove** |
| `172.64.0.0/13`, `172.67.0.0/16`, `162.158.0.0/15`, `162.159.0.0/16`, `104.18.0.0/16`, `104.16.0.0/16` | Cloudflare (шире `/20`) | **remove**; DNS covering |

### Twitch / LinkedIn / Dropbox / MAX

| Сервис | Проблема | Действие |
|--------|----------|----------|
| twitch | Fastly `/16–/17`, AWS/CloudFront `/16` | убрать static; DNS + `covering_prefix` ≤ `/20` |
| linkedin | GCP `/16` + CF `/13` + Fastly `/16` | BGP AS14413 + covering |
| dropbox | `136.22.128.0/19` → YouTube AS36040 | **remove**; + BGP AS19679 |
| max | `155.212.192.0/20` → AS47764 VK | OK, без изменений |

## Leftover

| Тема | Куда |
|------|------|
| Полный BGP Meta (AS32934/54115/63293) вместо static seed | optional follow-up |
| Twitch list станет короче (GeoDNS) vs прежний CDN dump | ожидаемо; CI обновит `.txt` |
| `twitter` UI-скрыт — держим в синхроне с `x_com` | by design |

## Правки кода (статика)

| Файл | Что |
|------|-----|
| `youtube_update.py` | clean KNOWN + AS36040 |
| `facebook/instagram/whatsapp_update.py` | Meta-only KNOWN |
| `x_com/twitter_update.py` | AS13414 + seeds; no CF dump |
| `twitch_update.py` | DNS + covering only |
| `linkedin_update.py` | AS14413 + covering |
| `dropbox_update.py` | AS19679; drop YouTube CIDR |
| `services/README.md` | гибрид + CDN limits |
