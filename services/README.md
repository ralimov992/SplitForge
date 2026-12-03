# Сервисы — источники данных

Каждый сервис — папка с текстовым списком CIDR (по одному на строку) и скриптом обновления. Формат выгрузки (Amnezia, MikroTik и т.д.) собирается на сервере при генерации.

## Принцип определения адресов

Выбор метода зависит от того, **где размещён сервис**. Приоритет всегда один:

**Официальный источник > BGP своего ASN > DNS-резолвинг**

### Уровень 1. Официальные источники

Сервис сам публикует свои IP-диапазоны — берём их как истину:

| Сервис | Источник |
|--------|----------|
| AWS | `ip-ranges.amazonaws.com/ip-ranges.json` |
| GCP | `gstatic.com/ipranges/cloud.json` |
| Cloudflare | `cloudflare.com/ips-v4` |
| GitHub | `api.github.com/meta` |
| Discord | `cdn.discordapp.com/ipranges/discord.json` (egress; клиентский UI — Cloudflare, см. ограничения) |
| Telegram | `core.telegram.org/resources/cidr.txt` (fallback: встроенный список + RIPEstat AS62041/AS59930/AS44907; домен Telegram из РФ недоступен — нужен fallback) |
| Azure | Microsoft Service Tags (fallback: известные CIDR) |
| Claude / Anthropic | `platform.claude.com/docs/en/api/ip-addresses` (inbound + outbound IPv4) |

### Уровень 2. BGP-анонсы ASN

Провайдер владеет своей автономной системой, но не публикует JSON — смотрим анонсируемые префиксы через RIPEstat:

| Сервис | ASN | Источник |
|--------|-----|----------|
| Hetzner | AS24940 | `stat.ripe.net/data/announced-prefixes` |
| DigitalOcean | AS14061 | то же |
| Claude/Anthropic | AS399358 | BGP подтверждает inbound `160.79.104.0/23`; полный список — официальные docs (см. Уровень 1) |
| Netflix | AS2906, AS11403, AS40027 | RIPEstat (стриминг-сеть + Open Connect Appliances) |
| Steam/Valve | AS32590 | RIPEstat (игровые серверы и загрузки) |
| Zoom | AS30103 | RIPEstat (собственная сеть Zoom) |
| Wikipedia/Wikimedia | AS14907 | RIPEstat (собственная инфраструктура Wikimedia) |
| PSB | AS42231, AS42554, AS42758 | Собственные ASN; короткий список = анонсы банка |
| Raiffeisen RU | AS31174 | Собственный ASN (3 префикса) — короткий список ожидаем |
| SFR / ПФР | AS34851, AS199922 | Собственные ASN; размер списка = анонсы ASN (+ covering SSO при необходимости) |
| MAX | AS47764 (выделенный префикс) | Известный `155.212.192.0/20` + DNS max.ru/oneme.ru. Полный VK ASN — сервис `vk`, сюда не включаем. |

### Уровень 3. DNS-резолвинг

Сервис размещён на чужой инфраструктуре (за CDN). Хостинг определяется по заголовкам ответа (`Server: cloudflare`) и CNAME-записям (`aliyun...alb`, `vercel-dns` и т.д.). Резолвим домены через `dig @8.8.8.8` (с fallback на системный резолвер) и получаем точечные `/32`:

| Сервис | Хостинг | Домены |
|--------|---------|--------|
| OpenAI | Cloudflare | `chat.openai.com`, `api.openai.com` |
| Grok | Cloudflare | `x.ai`, `grok.com` |
| OpenRouter | Cloudflare | `openrouter.ai`, `status.openrouter.ai` |
| Mistral | Cloudflare | `mistral.ai`, `api.mistral.ai`, `chat.mistral.ai`, `codestral.mistral.ai` |
| Z.ai | Alibaba Cloud | DNS z.ai/bigmodel + covering `/20+`. Полный Aliyun ASN не берём. |
| MiniMax | Alibaba Cloud | `minimax.io`, `api.minimax.chat` |
| Qwen | Alibaba Cloud | `qwen.ai`, `chat.qwen.ai`, `api.qwen.ai` |
| Kimi | Volcengine / Aliyun / Cloudflare | Расширенный DNS moonshot/kimi + covering `/20+`. Полные CDN ASN не берём. |
| Discord | Cloudflare | `discord.com`, `gateway.discord.gg` + диапазон `162.159.128.0/17` |
| Kimi | Volcengine | `kimi.moonshot.cn`, `api.moonshot.cn`, `platform.moonshot.cn` |
| Discord | Cloudflare + official egress | Официальный `cdn.discordapp.com/ipranges/discord.json` (egress Discordbot/media/api) + клиентский Cloudflare `162.159.128.0/17` + DNS. Клиентский UI/gateway — за Cloudflare; весь Cloudflare не берём. |
| Exa | Vercel | Vercel CDN-диапазоны + `exa.ai`, `api.exa.ai` и др. |
| Rutracker | — | Зеркала (`rutracker.org`, `rutracker.top` и др.), часто меняются |
| DeepSeek | CloudFront | `deepseek.com`, `chat.deepseek.com`, `api.deepseek.com` |
| Perplexity | Cloudflare | Расширенный DNS + covering `/20+`. Весь Cloudflare не берём. |
| DeepSeek | CloudFront + сторонние CDN | Расширенный DNS (`chat`/`api`/`cdn`/`static`/`download`/`status`/…) + covering `/20+`. Своего ASN нет; полный CloudFront не берём. |
| Perplexity | Cloudflare | `perplexity.ai`, `api.perplexity.ai` |
| Spotify | GCP + Fastly | `spotify.com`, `accounts.spotify.com`, `api.spotify.com`, `player.spotify.com` |
| Docker Hub | Cloudflare + AWS | `hub.docker.com`, `registry-1.docker.io`, `auth.docker.io`, `production.cloudflare.docker.com` |
| Gemini | Google | `gemini.google.com` |
| GitHub Copilot | GitHub + Azure | `githubcopilot.com`, `api.githubcopilot.com`, `copilot-proxy.githubusercontent.com` |
| Hugging Face | CloudFront + AWS | `huggingface.co`, `hf.co` |
| Reddit | Fastly | DNS + covering `/22` Fastly edge. Весь Fastly / AS54113 не берём. |
| GitLab | GCP | `gitlab.com` |
| Reddit | Fastly | `reddit.com`, `old.reddit.com`, `api.reddit.com`, `oauth.reddit.com`, `gateway.reddit.com` |
| GitLab | Cloudflare + GCP | Документированные диапазоны Web/API/registry/Pages + DNS covering. UI `gitlab.com` за Cloudflare (весь CF не берём). |
| Booking | CloudFront | `booking.com`, `www.booking.com`, `secure.booking.com` |
| Airbnb | Own + Akamai | `airbnb.com`, `www.airbnb.com`, `api.airbnb.com` |

### Гибридный подход

Статические известные CIDR + DNS как дополнение. DNS-адрес добавляется `/32` только если **не попадает** в известный диапазон:

| Сервис | Статика |
|--------|---------|
| YouTube | ~20 Google/YouTube CIDR |
| Facebook, Instagram, WhatsApp | Meta CIDR (общая инфраструктура) |
| X.com | Twitter/X CIDR + Cloudflare CDN |
| Twitch | Fastly + AWS + CloudFront |
| LinkedIn | GCP + Fastly + Cloudflare |
| Dropbox | Известные Dropbox CIDR |
| GitHub | meta.json + DNS-хосты Copilot (живут в Azure) |
| Netflix | BGP AS2906/AS11403/AS40027 + DNS (api на AWS) |
| Steam | BGP AS32590 + DNS магазина (Akamai) |
| Zoom | BGP AS30103 + DNS (совпадает с BGP) |
| MAX | `155.212.192.0/20` (выделенный блок VK) + DNS max.ru / oneme.ru |

## Ограничения

- **Снимок на момент запуска.** Все скрипты дают состояние «здесь и сейчас» — скрипт нужно перезапускать при обновлении. Автоматический запуск — ежедневно через GitHub Actions.
- **GeoDNS.** Из разных регионов домены резолвятся в разные IP. Для консистентности сначала используется `dig @8.8.8.8`, при сбое — системный резолвер.
- **Общие CDN-IP.** Диапазоны Cloudflare/Vercel/Fastly делят тысячи сайтов. Для AI-сервисов берём точечные `/32`, а не весь CDN.
- **Shared infrastructure.** AWS, GCP, Azure, Cloudflare, Hetzner, DigitalOcean — через их диапазоны проходят сотни чужих сервисов. Это осознанный компромисс.
- **Gazprombank / Kaspersky edge.** Публичный сайт может резолвиться в AS209030 (KL-KDP). Это чужой ASN — берём covering точечного префикса, не весь AS209030.
- **M.Video / Storm Networks.** Живой сайт часто за AS43298 (Storm Networks) — общий хостинг. Берём свой AS52047 + covering точечных edge, не весь Storm Networks.
- **Lamoda / ServicePipe.** Живой сайт часто за AS201706 (SERVICEPIPE) — общий scrubbing. Берём свой AS57906 + covering точечных edge, не весь ServicePipe.
- **MAX / VK.** MAX живёт в выделенном `155.212.192.0/20` внутри AS47764. Полный VK ASN намеренно не включаем (это сервис `vk`); Mail.ru / OK.ru делят ту же компанию.

### Cloudflare / CDN — явные лимиты по сервисам

| Сервис | CDN | Что это значит для списка |
|--------|-----|---------------------------|
| DeepSeek | CloudFront + сторонние CDN | Основной сайт/API за CloudFront; cdn/static — китайские CDN; status — Aliyun. Своего ASN нет; полный CloudFront не берём. |
| GitLab | Cloudflare (+ GCP registry/pages) | `gitlab.com` / UI за Cloudflare; официальные диапазоны Web/API fleet и registry — отдельные. Весь Cloudflare не включаем. |
| Discord | Cloudflare | Клиентский UI/gateway живут на Cloudflare anycast (`162.159.128.0/17`). Официальный JSON — **egress** Discordbot/media/api, не полный клиентский вход. Весь Cloudflare не включаем. |

### Cloudflare / CDN — явные лимиты по сервисам

| Сервис | CDN | Что это значит для списка |
|--------|-----|---------------------------|
| Perplexity | Cloudflare | UI/API за Cloudflare; covering-префиксы точечных edge, не весь CF. |

### Cloudflare / CDN — явные лимиты по сервисам

| Сервис | CDN | Что это значит для списка |
|--------|-----|---------------------------|
| Kimi | Volcengine / Aliyun / Cloudflare | Moonshot edge + CF на www.kimi.com; covering точечных префиксов, не весь CDN. |

### Cloudflare / CDN — явные лимиты по сервисам

| Сервис | CDN | Что это значит для списка |
|--------|-----|---------------------------|
| Reddit | Fastly | Клиентский UI на Fastly anycast; covering `/22`, не весь Fastly public-ip-list. |

### Cloudflare / CDN — явные лимиты по сервисам

| Сервис | CDN | Что это значит для списка |
|--------|-----|---------------------------|
| Z.ai | Alibaba Cloud / Taobao CDN | Точечные covering-префиксы; Aliyun `/17–/18` parents отбрасываются. |

## Контракт update-скриптов

- Запускаются самостоятельно: `python3 youtube_update.py`
- Принимают опциональный путь вывода: `python3 youtube_update.py /path/to/output.txt` (по умолчанию — соседний `<name>.txt`)
- Выход — обычный текстовый список: один CIDR на строку, без JSON
- Если собрано 0 диапазонов — ошибка в stderr, exit 1, файл не перезаписывается
- DNS-резолвинг: сначала `dig @8.8.8.8`, при сбое — системный резолвер (публичный DNS по UDP блокируется на некоторых сетях)
- Exit code 0 при успехе, ненулевой при ошибке
- Без интерактивного ввода (`input()` запрещён)
- Выводят одну строку: `Updated <path>: <N> IPv4 ranges`
- Скрипты живут в репо, но выполняются на GitHub Actions (ежедневно, 03:00 UTC = 06:00 МСК)
- Локально скрипты можно запускать через Docker: `docker exec splitforge python /app/services/<name>/<name>_update.py`

## Сервисы вне UI

Файлы остаются в репо, но скрыты из интерфейса как дубли:

| Папка | Причина | Заменитель |
|-------|---------|------------|
| `twitter` | Дубль `x.com` (одна инфраструктура) | `x_com` |
