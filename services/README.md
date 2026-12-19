# Сервисы — источники данных

Каждый сервис — папка с текстовым списком CIDR (по одному на строку) и скриптом обновления. Формат выгрузки (JSON, MikroTik и т.д.) собирается на сервере при генерации.

IPv4 хранится в `<name>.txt`, IPv6 — в опциональном `<name>.v6.txt`. Скрипты обновления собирают оба семейства (официальные фиды, RIPEstat, A/AAAA). В UI галочка «IPv6» выключена по умолчанию; без неё IPv6 из выгрузки вырезается.

## Принцип определения адресов

Выбор метода зависит от того, **где размещён сервис**. Приоритет всегда один:

**Официальный источник > BGP своего ASN > DNS-резолвинг**

### Уровень 1. Официальные источники

Сервис сам публикует свои IP-диапазоны — берём их как истину:

| Сервис | Источник |
|--------|----------|
| AWS | `ip-ranges.amazonaws.com/ip-ranges.json` (`prefixes` / `ipv6_prefixes`; скрипт качает фид) |
| GCP | `www.gstatic.com/ipranges/cloud.json` (`ipv4Prefix` / `ipv6Prefix`; скрипт качает фид) |
| Cloudflare | `www.cloudflare.com/ips-v4` + `ips-v6` (plain text; fallback = снимок фида 2026-12-04). В UI — группа CDN |
| CloudFront | `ip-ranges.amazonaws.com/ip-ranges.json`, только `service=CLOUDFRONT` (не весь AWS). Группа CDN |
| Fastly | `api.fastly.com/public-ip-list` (`addresses` / `ipv6_addresses`). Группа CDN |
| Akamai | **Inbound:** RIPEstat AS20940/AS16625 (клиентские edge). Origin IP ACL `techdocs…/akamai_ipv{4,6}_CIDRs.txt` — короткий egress-to-origin allowlist (широкие агрегаты), не полный edge-инвентарь; аудит shrink сравнивает ASN, не этот фид. Группа CDN |
| BunnyCDN | `bunnycdn.com/api/system/edgeserverlist` + `/IPv6` (JSON array of edge IPs → `/32`/`/128`). Группа CDN |
| GitHub | `api.github.com/meta` (ключи `api`/`web`/`git`/`hooks`/`pages`/`importer`/`github_enterprise_importer` + DNS Copilot; не весь meta) |
| Discord | `cdn.discordapp.com/ipranges/discord.json` (egress `ipv4Prefix`/`ipv6Prefix`) + Cloudflare client `162.159.128.0/17` + DNS (см. ограничения) |
| Telegram | `core.telegram.org/resources/cidr.txt` + RIPEstat AS62041/AS59930/AS44907 + встроенный FALLBACK (= снимок cidr.txt 2026-12-04; домен из РФ может быть недоступен) |
| Azure | Microsoft Service Tags Public JSON через download details `id=56519` (#45); fallback — conservative MSFT ARIN |
| Claude / Anthropic | Docs `platform.claude.com/docs/en/api/ip-addresses` → захардкоженный `KNOWN` (inbound IPv4+IPv6 + outbound IPv4, verified 2026-12-04) + DNS; HTML docs не парсятся. Короткий список ожидаем: docs KNOWN (не live JSON) — `docs/audit/44-short-lists.md` |
| Hugging Face | `huggingface.co/.well-known/meta.json` (`cdnIps` inbound + DNS `hubDomains`/`cdnDomains`/`lfsDomains`; без egress `*NatIps` и без bare S3) |

### Уровень 2. BGP-анонсы ASN

Провайдер владеет своей автономной системой, но не публикует JSON — смотрим анонсируемые префиксы через RIPEstat (`announced-prefixes`). Сверка владельцев: 2026-12-04 (#48).

| Сервис | ASN | Источник / заметка |
|--------|-----|-------------------|
| Hetzner | AS24940, AS213230 | Hetzner Online (+ Cloud2) |
| DigitalOcean | AS14061, AS393406, AS46652 | DO + ServerStack |
| Claude/Anthropic | AS399358 | BGP подтверждает inbound `160.79.104.0/23`; полный список — docs (Уровень 1) |
| Netflix | AS2906, AS40027, AS55095 | Streaming + NFLXCORP; **не** AS11403 (NYI) |
| Steam/Valve | AS32590 | Игровые серверы и загрузки |
| Zoom | AS30103 | Собственная сеть Zoom |
| Wikipedia/Wikimedia | AS14907 | Инфраструктура Wikimedia |
| Telegram | AS62041, AS59930, AS44907, AS211157 | + официальный cidr.txt (Уровень 1) |
| YouTube | AS36040 | + статические Google CDN (гибрид) |
| X.com / Twitter | AS13414 | + DNS covering ≤ /20 (IPv6 ≤ /48; без dump Cloudflare) |
| LinkedIn | AS14413 | + DNS covering ≤ /20 (IPv6 ≤ /48) |
| Dropbox | AS19679 | + seed `162.125.0.0/16` |
| Yandex | AS13238 | |
| VK | AS47764, AS47541, AS47542, AS28709 | |
| MAX | AS47764 (выделенный префикс) | `155.212.192.0/20` + DNS; полный VK — сервис `vk`. Короткий список ожидаем: один выделенный `/20` — `docs/audit/44-short-lists.md` |
| Alfa-Bank | AS15632 | |
| Avito | AS201012 | |
| Beeline | AS16345, AS29125, AS57363 | AS57363 = CDNvideo affiliate (не SOVAM AS3216) |
| CDEK | AS42524, AS202250, AS210787, AS212211 | AS212214 silent (0 prefixes) — removed 2026-12-05 |
| Citilink | AS206904 | |
| 2GIS | AS197482 | |
| DNS Shop | AS57898 | |
| Gazprombank | AS35022, AS48033, AS51536 | |
| Gosuslugi | AS196747 | Electronic-government / Rostelecom |
| HH | AS47724, AS59601 | |
| IVI | AS57629 | |
| Lamoda | AS57906 | + covering edge; не ServicePipe |
| Lenta | AS49012, AS201394 | |
| Magnit | AS57319 | Tander (юрлицо Magnit) |
| MegaFon | AS31133, AS25159 | |
| MTS | AS60490 | Только MTS-CLOUD; не backbone AS8359 |
| M.Video | AS52047 | + covering; не Storm Networks. Короткий список ожидаем: AS52047 = 1 префикс RIPEstat + covering Storm — `docs/audit/44-short-lists.md` |
| NSPK / Мир | AS21292, AS50339, AS41187 | |
| Okko | AS211609 | |
| Ozon | AS44386 | |
| Почта России | AS49002 | |
| PSB | AS42231, AS42554, AS42758 | AS43095 silent — removed 2026-12-05; короткий список ожидаем — `docs/audit/44-short-lists.md` |
| Raiffeisen RU | AS31174 | Короткий список ожидаем: AS31174 announced-prefixes = 3 IPv4 — `docs/audit/44-short-lists.md` |
| Rosbank | AS12686 | Сейчас holder TBANK (общий ASN с T-Bank) |
| Rostelecom | AS8342, AS34879 | RTComm + NGENIX/CCT CDN; не AS12389 last-mile |
| Rutube | AS207353 | Ruform (владелец Rutube) |
| Sber | AS35237, AS43396, AS44408, AS45000, AS47457, AS60122, AS205161 | AS33844/48826/58112 silent — removed 2026-12-05 |
| SFR / СФР | AS34851, AS199922 | Короткий список ожидаем: 2 ASN-префикса + covering sso — `docs/audit/44-short-lists.md` |
| Sovcombank | AS197258, AS209973, AS51136 | Silent ASNs (AS199463/34155/34336/43600/44165/49241) — removed 2026-12-05 |
| T-Bank | AS43399, AS12686, AS28712 | |
| Tele2 | AS12958, AS15378, AS34287, AS41330, AS42437, AS48092, AS48190 | T2 Mobile; AS41592 silent — removed 2026-12-05 |
| Vkusvill | AS213506 | |
| VTB | AS24823, AS41551, AS60702, AS41226, AS41430 | AS34662/45003/51418/216062 silent — removed 2026-12-05 |
| Wildberries | AS57073, AS201512, AS213105, AS201513, AS211517, AS215070 | AS49053 silent — removed 2026-12-05 |
| X5 | AS44704, AS198027 | |
| Booking.com | AS43996, AS202196 | + DNS covering ≤ /20 (IPv6 ≤ /48; www/secure на CloudFront; весь AWS не берём) |

### Уровень 3. DNS-резолвинг

Сервис размещён на чужой инфраструктуре (за CDN). Хостинг определяется по заголовкам ответа (`Server: cloudflare`) и CNAME-записям (`aliyun...alb`, `vercel-dns` и т.д.). Резолвим домены через `dig @8.8.8.8` A и AAAA (с fallback на системный резолвер) и получаем точечные `/32` / `/128`:

| Сервис | Хостинг | Домены |
|--------|---------|--------|
| OpenAI | Cloudflare | DNS covering ≤ /20 / IPv6 ≤ /48 (`chatgpt.com`, `api.openai.com`, …). Официальные JSON — egress; AS401518 не на клиентском пути. Весь CF не берём. |
| Grok | Cloudflare + Cursor backends | `x.ai`/`grok.com`/`api.x.ai` + Cursor HOSTS (`cursor_update.py`). AS400297 есть (`31.207.0.0/24`), но клиент за CF — BGP не дампим. Cursor short-list ожидаем — `docs/audit/43-cursor.md`. |
| OpenRouter | Cloudflare | `openrouter.ai`, `status.openrouter.ai` |
| Mistral | Cloudflare | DNS covering (`mistral.ai`, `api`/`chat`/`codestral`). AS212949/AS209952 = HQ/compute, не клиентский CF-путь; crawler IPs = egress. |
| Z.ai | Alibaba Cloud / Taobao CDN | DNS z.ai/bigmodel (api/chat/image/zcode/zchat/docs + cdn/static) + covering ≤ `/20` (IPv6 ≤ `/48`). Своего ASN/IP-фида нет; Aliyun parents `/17–/18` → `/32`. Короткий список **ожидаем** (не потеря данных) — `docs/audit/43-z-ai.md`. Полный Aliyun/Taobao ASN не берём. |
| MiniMax | Alibaba Cloud | `minimax.io`, `api.minimax.chat` |
| Qwen | Alibaba Cloud | `qwen.ai`, `chat.qwen.ai`, `api.qwen.ai` |
| Kimi | Volcengine / Aliyun / Cloudflare | Расширенный DNS moonshot/kimi + covering ≤ `/20` (IPv6 ≤ `/48`). Полные CDN ASN не берём. Короткий список ожидаем: covering за чужим CDN — `docs/audit/44-short-lists.md` |
| Discord | Cloudflare + official egress | Официальный `cdn.discordapp.com/ipranges/discord.json` (egress Discordbot/media/api) + клиентский Cloudflare `162.159.128.0/17` + DNS. Клиентский UI/gateway — за Cloudflare; весь Cloudflare не берём. |
| Exa | Vercel | Vercel CDN-диапазоны + `exa.ai`, `api.exa.ai` и др. |
| Rutracker | — | Зеркала (`rutracker.org`, `rutracker.top` и др.), часто меняются |
| Perplexity | Cloudflare | Расширенный DNS + covering ≤ `/20` (IPv6 ≤ `/48`). Весь Cloudflare не берём. Короткий список ожидаем: covering за CF — `docs/audit/44-short-lists.md` |
| Wink | CCT / NGENIX (без своего ASN) | DNS covering wink.ru / more.tv ≤ `/20` (IPv6 ≤ `/48`). Rostelecom last-mile / CCT wholesale не берём. Короткий список ожидаем: 2 covering-префикса — `docs/audit/44-short-lists.md` |
| DeepSeek | CloudFront + сторонние CDN | Расширенный DNS (`chat`/`api`/`cdn`/`static`/`download`/`status`/…) + covering ≤ `/20` (IPv6 ≤ `/48`). Своего ASN нет; полный CloudFront не берём. |
| Spotify | GCP (+ inactive AS8403) | DNS `spotify.com` / accounts / api / player. AS8403 SPOTIFYLTD — 0 анонсов. |
| Docker Hub | Cloudflare + AWS | Domain allowlist docs → DNS covering (`hub`/`registry-1`/`auth`/`production.cloudflare|cloudfront.docker.com`, …). IP-фида нет. |
| Gemini | Google | `gemini.google.com` (DNS). Полный Google AS15169 / goog.json не берём. |
| GitHub Copilot | GitHub + Azure | DNS covering Copilot hosts. AS36459 = весь GitHub → сервис `github` (L1 meta), здесь не дампим. |
| Cursor | AWS + Cloudflare | Domain NAL из enterprise docs (`api2`–`api5`/`gcpp`/`repo42`, agent NAL, auth, CDN, `cursor.com`) + covering ≤ `/20` (IPv6 ≤ `/48`). `ips.json` = egress Cloud Agents — не inbound. AWS ALB parents `/11–/14` → `/32`. Короткий список **ожидаем** (не потеря данных) — `docs/audit/43-cursor.md`. S3/Azure blob и весь CF/AWS не берём. |
| Reddit | Fastly | DNS + covering `/22` Fastly edge. Весь Fastly / AS54113 не берём. Короткий список ожидаем: 4 Fastly `/22` — `docs/audit/44-short-lists.md` |
| GitLab | Cloudflare + GCP | Документированные диапазоны Web/API/registry/Pages + DNS covering. UI `gitlab.com` за Cloudflare (весь CF не берём). |
| Airbnb | Akamai + AWS (own ASN silent) | DNS `airbnb.com` / www / api. AS54229/… зарегистрированы, 0 BGP-анонсов. |

### Гибридный подход

Статические известные CIDR + DNS как дополнение. DNS-адрес добавляется `/32`/`/128` (или covering ≤ `/20` IPv4 / ≤ `/48` IPv6) только если **не попадает** в известный диапазон. Сверка статики: 2026-12-04 (#48).

| Сервис | Статика / BGP |
|--------|---------------|
| YouTube | Google AS15169 CIDR (очищены чужие) + BGP AS36040 + DNS |
| Facebook, Instagram, WhatsApp | Meta AS32934/AS54115 CIDR only (очищены чужие) + DNS |
| X.com | BGP AS13414 + Twitter seeds; CF только через DNS covering ≤ `/20` (IPv6 ≤ `/48`) |
| Twitch | DNS + covering ≤ `/20` (IPv6 ≤ `/48`; без dump Fastly/CloudFront/AWS `/16`) |
| LinkedIn | BGP AS14413 + DNS covering ≤ `/20` (IPv6 ≤ `/48`) |
| Dropbox | BGP AS19679 + `162.125.0.0/16` (убран чужой `136.22.128.0/19`) |
| GitHub | meta.json + DNS-хосты Copilot (живут в Azure) |
| Netflix | BGP AS2906/AS40027/AS55095 + DNS (api на AWS) |
| Steam | BGP AS32590 + DNS магазина (Akamai) |
| Zoom | BGP AS30103 + DNS (совпадает с BGP) |
| MAX | `155.212.192.0/20` (выделенный блок VK) + DNS max.ru / oneme.ru |
| Booking.com | BGP AS43996/AS202196 + DNS covering ≤ /20 (IPv6 ≤ /48; CloudFront edge) |
| Hugging Face | meta.json `cdnIps` + DNS hub/cdn/lfs domains (covering ≤ /20 / IPv6 ≤ /48) |

## Ограничения

- **Снимок на момент запуска.** Все скрипты дают состояние «здесь и сейчас» — скрипт нужно перезапускать при обновлении. Автоматический запуск — ежедневно через GitHub Actions.
- **GeoDNS.** Из разных регионов домены резолвятся в разные IP. Для консистентности сначала используется `dig @8.8.8.8`, при сбое — системный резолвер.
- **Общие CDN-IP.** Диапазоны Cloudflare/Vercel/Fastly делят тысячи сайтов. В списках отдельных сервисов весь CDN не берём: точечные `/32`/`/128` или covering-префикс из RIPEstat не шире `/20` (IPv4) / `/48` (IPv6) (см. таблицу ниже). Чтобы осознанно взять весь CDN, включите провайдера в группе **CDN** во вкладке «Международные» (Cloudflare, CloudFront, Fastly, Akamai, BunnyCDN) — по умолчанию выключено.
- **Shared infrastructure.** AWS, GCP, Azure, Cloudflare, Hetzner, DigitalOcean — через их диапазоны проходят сотни чужих сервисов. Это осознанный компромисс.
- **Gazprombank / Kaspersky edge.** Публичный сайт может резолвиться в AS209030 (KL-KDP). Это чужой ASN — берём covering точечного префикса, не весь AS209030.
- **M.Video / Storm Networks.** Живой сайт часто за AS43298 (Storm Networks) — общий хостинг. Берём свой AS52047 + covering точечных edge, не весь Storm Networks.
- **Lamoda / ServicePipe.** Живой сайт часто за AS201706 (SERVICEPIPE) — общий scrubbing. Берём свой AS57906 + covering точечных edge, не весь ServicePipe.
- **MAX / VK.** MAX живёт в выделенном `155.212.192.0/20` внутри AS47764. Полный VK ASN намеренно не включаем (это сервис `vk`); Mail.ru / OK.ru делят ту же компанию.

### Cloudflare / CDN — явные лимиты по сервисам

В списках брендов ниже полный CDN намеренно не включается. Опциональный полный охват — группа **CDN** во вкладке «Международные» (#58).

| Сервис | CDN | Что это значит для списка |
|--------|-----|---------------------------|
| DeepSeek | CloudFront + сторонние CDN | Основной сайт/API за CloudFront; cdn/static — китайские CDN; status — Aliyun. Своего ASN нет; полный CloudFront не берём (см. сервис `cloudfront`). |
| GitLab | Cloudflare (+ GCP registry/pages) | `gitlab.com` / UI за Cloudflare; официальные диапазоны Web/API fleet и registry — отдельные. Весь Cloudflare не включаем (см. `cloudflare`). |
| Discord | Cloudflare | Клиентский UI/gateway живут на Cloudflare anycast (`162.159.128.0/17`). Официальный JSON — **egress** Discordbot/media/api, не полный клиентский вход. Весь Cloudflare не включаем. |
| Perplexity | Cloudflare | UI/API за Cloudflare; covering-префиксы точечных edge, не весь CF. |
| Kimi | Volcengine / Aliyun / Cloudflare | Moonshot edge + CF на www.kimi.com; covering точечных префиксов, не весь CDN. |
| Reddit | Fastly | Клиентский UI на Fastly anycast; covering `/22`, не весь Fastly public-ip-list (см. `fastly`). |
| Z.ai | Alibaba Cloud / Taobao CDN | Точечные covering ≤ `/20` (IPv6 ≤ `/48`) + `/32`/`/128` ALB/GA; Aliyun `/17–/18` parents отбрасываются. Короткий список ожидаем (#43 / `docs/audit/43-z-ai.md`). |
| Cursor | AWS + Cloudflare | Domain NAL + covering ≤ `/20` (IPv6 ≤ `/48`); ALB `/32` при parent > `/20`. Короткий список ожидаем (#43 / `docs/audit/43-cursor.md`). Весь CF/AWS не берём. |
| X.com | Cloudflare | UI за CF; статический dump `/13–/16` убран (#48) — только covering ≤ `/20` (IPv6 ≤ `/48`). |
| Twitch | Fastly + AWS/CloudFront | Статические `/16` CDN убраны (#48); DNS + covering ≤ `/20` (IPv6 ≤ `/48`). AS46489 зарегистрирован, но RIPEstat `announced-prefixes` = 0 (#47). |
| LinkedIn | Cloudflare + Fastly (+ own AS14413) | CDN dump убран (#48); BGP LinkedIn + covering. |
| Booking.com | CloudFront (+ own AS43996/AS202196) | BGP своего ASN + covering CF edge ≤ `/20` (IPv6 ≤ `/48`); весь AWS/CloudFront не берём. |
| OpenAI / Grok / Mistral | Cloudflare | Клиентский UI/API за CF; свои ASN либо пустые, либо не на клиентском пути — covering точечных edge, не весь CF. |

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
