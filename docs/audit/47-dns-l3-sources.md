---
title: "#47 DNS L3 official list / ASN audit"
date: 2026-12-04
issue: 47
---

# #47 — Аудит DNS-сервисов (уровень 3): официальные списки и свой ASN

Дата сверки: **2026-12-04** (Europe/Moscow). База: `main` после merge #57 (`59330ad`).

## Итог

| Вердикт | Сервисы |
|---------|---------|
| Upgrade в этом PR | **Booking.com** → L2 hybrid (AS43996/AS202196 + DNS covering); **Hugging Face** → L1 (meta.json `cdnIps` + DNS domains) |
| L3 усилен (HOSTS / covering), уровень тот же | OpenAI, Grok, Mistral, Docker Hub, Copilot; Twitch docstring AS46489 |
| Report-only, остаётся L3 | OpenRouter, Z.ai, MiniMax, Qwen, Kimi, Exa, Rutracker, Perplexity, DeepSeek, Spotify, Gemini, Cursor, Reddit, Airbnb |
| Уже partial L1/hybrid | Discord (egress JSON + CF client), GitLab (docs KNOWN + DNS) |
| Leftover | Z.ai / Cursor deep short-list → **#43**; Twitch AS46489 пока 0 анонсов — пересмотреть, когда RIPEstat покажет routes |

## Таблица: сервис / официальный список / свой ASN / решение

| Сервис | Официальный список | Свой ASN | Решение |
|--------|--------------------|----------|---------|
| OpenAI | да, **egress** (GPTBot/User/connectors/voice JSON); inbound IP-фида нет | AS401518 (7 префиксов, не на chat/api); AS401864 (0) | L3: HOSTS + covering; egress/CF dump не берём |
| Grok / xAI | нет (domain/Cursor NAL) | AS400297 `31.207.0.0/24`; клиент за CF | L3 + covering; BGP /24 не дампим; Cursor gaps → #43 |
| OpenRouter | нет | нет | L3 |
| Mistral | crawler IPs = **egress** | AS212949 HQ + AS209952 Compute (анонсы есть); клиент за CF | L3 + covering; compute ASN не для chat UI |
| Z.ai | нет | нет (Aliyun чужой) | L3; short-list → #43 |
| MiniMax | нет | нет | L3 |
| Qwen | нет | нет (Aliyun AS45102 чужой) | L3 |
| Kimi / Moonshot | нет | AS403097 «Moonshot» — 0 анонсов / не AI path | L3 |
| Exa | нет | нет (Vercel/AWS) | L3 |
| Rutracker | нет | нет | L3 |
| Perplexity | нет inbound | нет | L3 |
| DeepSeek | нет | нет | L3 (уже covering) |
| Spotify | нет | AS8403 SPOTIFYLTD — **0 анонсов** | L3 |
| Docker Hub | **domain allowlist** (Desktop docs), IP-фида нет | нет | L3: HOSTS из docs + covering |
| Gemini | goog.json = весь Google — слишком широко | AS15169 = весь Google | L3 (не берём goog.json / AS15169) |
| Copilot | GitHub meta — в сервисе `github` | AS36459 = весь GitHub | L3 covering; полный ASN → `github` L1 |
| Cursor | domain NAL (не IP) | нет | L3; gaps → #43 |
| Hugging Face | **да** `/.well-known/meta.json` (`cdnIps` inbound + domains) | нет | **Upgrade L1** |
| Reddit | нет | нет (Fastly) | L3 (уже covering) |
| Booking.com | docs Supply API cite `5.57.16.0/23`, `5.57.18.0/23` (inbound partner) | **AS43996, AS202196** (анонсы живы); www на CloudFront | **Upgrade L2 hybrid** |
| Airbnb | нет | AS54229/… зарегистрированы, **0 анонсов**; сайт Akamai/AWS | L3 |
| Discord | egress JSON (уже L1 partial) | нет своего | уже partial |
| GitLab | docs IP ranges (уже L1/hybrid) | нет | уже partial |
| Twitch (комментарий #47) | нет | AS46489 holder OK, **announced-prefixes=0** | остаётся DNS+covering; не BGP |

## Правки кода (в этом PR)

| Файл | Что |
|------|-----|
| `services/booking/booking_update.py` | RIPEstat AS43996/AS202196 + DNS covering ≤ /20 |
| `services/huggingface/huggingface_update.py` | meta.json `cdnIps` + DNS hub/cdn/lfs; skip `*NatIps` egress и S3 |
| `services/openai/openai_update.py` | HOSTS из network docs + covering; комментарий про egress/ASN |
| `services/grok/grok_update.py` | HOSTS + covering; AS400297 noted, не дампим |
| `services/mistral/mistral_update.py` | covering; ASN noted, не дампим |
| `services/dockerhub/dockerhub_update.py` | HOSTS из Desktop allow-list + covering |
| `services/copilot/copilot_update.py` | расширенные HOSTS + covering |
| `services/twitch/twitch_update.py` | AS46489 audit note; + `gql.twitch.tv` |
| `services/README.md` | Booking → L2; HF → L1; L3/CDN таблицы обновлены |

`.txt` / `.v6.txt` **не коммитятся** — следующий `update-services` CI подтянет данные.

## Leftover

| Тема | Куда |
|------|------|
| Z.ai / Cursor deep short-list и размер списков | #43 |
| Twitch AS46489 снова анонсирует → BGP hybrid | follow-up / #47 reopen note |
| OpenAI/Mistral: если клиентский путь уйдёт с CF на свой ASN | follow-up |
| Airbnb ASN начнёт анонсировать | follow-up |
