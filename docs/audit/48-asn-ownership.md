---
title: "#48 ASN ownership audit"
date: 2026-12-04
issue: 48
---

# #48 — Аудит ASN (BGP / RIPEstat as-overview)

Дата сверки: **2026-12-04** (Europe/Moscow). База: `main` после merge #56 (`9a1358a`).
Источник holder: `stat.ripe.net/data/as-overview`.

## Итог

| Вердикт | Что |
|---------|-----|
| OK (holder = сервис / юрлицо) | 40/44 BGP-сервисов без правок ASN |
| Исправлено в этом PR | Netflix (−AS11403 NYI, +AS55095); Telegram (+AS211157); Hetzner (+AS213230); DigitalOcean (+AS393406, AS46652) |
| Намеренные «не бренд» ASN (оставить) | Beeline AS57363 CDNvideo; Rostelecom AS34879 NGENIX/CCT — задокументированы в скриптах |
| Не добавлять (слишком широкий last-mile) | MTS AS8359; Beeline AS3216/AS8402; Megafon regional dumps — уже исключены в docstring |
| Leftover | Meta AS32934/54115/63293 как полный BGP вместо static seed → follow-up; Yandex Cloud/Nebius AS208722 не Yandex LLC |

## Таблица: сервис / ASN / holder / статус

| Сервис | ASN | Holder (RIPEstat) | Статус |
|--------|-----|-------------------|--------|
| alfa | AS15632 | Alfa-Bank-AS JSC "Alfa-Bank" | OK |
| avito | AS201012 | Avito_LLC KEH eCommerce LLC | OK |
| beeline | AS16345 | BEE-AS PJSC "Vimpelcom" | OK |
| beeline | AS29125 | TATINT-AS PJSC "Vimpelcom" | OK |
| beeline | AS57363 | CDNvideo-AS CDNvideo LLC | OK intentional (CDN affiliate; не SOVAM) |
| cdek | AS42524, AS202250, AS210787, AS212211, AS212214 | CDEK-Global LLC | OK |
| citilink | AS206904 | Citilink-AS LLC "Citilink" | OK |
| dgis | AS197482 | DGIS DoubleGIS LLC | OK |
| digitalocean | AS14061 | DIGITALOCEAN-ASN | OK |
| digitalocean | AS393406, AS46652 | DigitalOcean / ServerStack | **added** |
| dns_shop | AS57898 | DNS Retail Ltd. | OK |
| gazprombank | AS35022, AS48033, AS51536 | Gazprombank JSC | OK |
| gosuslugi | AS196747 | Electronic-government PJSC Rostelecom | OK |
| hetzner | AS24940 | HETZNER-AS Hetzner Online GmbH | OK |
| hetzner | AS213230 | HETZNER-CLOUD2-AS Hetzner Online GmbH | **added** |
| hh | AS47724, AS59601 | HeadHunter | OK |
| ivi | AS57629 | IVI-RU LLC IVI.RU | OK |
| lamoda | AS57906 | LAMODA-AS Kupishoes LLC | OK |
| lenta | AS49012, AS201394 | Lenta Ltd | OK |
| magnit | AS57319 | TANDER-AS JSC "Tander" | OK (юрлицо Magnit) |
| megafon | AS31133, AS25159 | PJSC MegaFon | OK |
| mts | AS60490 | MTS-CLOUD MTS PJSC | OK (не AS8359) |
| mvideo | AS52047 | M-Video-AS OOO "MVM" | OK |
| netflix | AS2906, AS40027 | Netflix Streaming Services Inc. | OK |
| netflix | AS11403 | NYINTERNET - NYI | **removed** (не Netflix) |
| netflix | AS55095 | AS-NFLXCORP - Netflix Inc | **added** |
| nspk | AS21292, AS50339, AS41187 | NSPK | OK |
| okko | AS211609 | OKKO-AS OKKO LLC | OK |
| ozon | AS44386 | OZON-AS LLC Internet Solutions | OK |
| pochta | AS49002 | RUSPOST JSC "Russian Post" | OK |
| psb | AS42231, AS42554, AS42758, AS43095 | PJSC Promsvyazbank | OK |
| raiffeisen | AS31174 | RBRU-AS AO RAIFFEISENBANK | OK |
| rosbank | AS12686 | rosbank-as "TBANK" JSC | OK (общий с T-Bank) |
| rostelecom | AS8342 | RTCOMM-AS JSC RTComm.RU | OK |
| rostelecom | AS34879 | CCT-AS / NGENIX | OK intentional (CDN; не AS12389) |
| rutube | AS207353 | Ruform Ruform LLC | OK (владелец Rutube; mnt NOC-Rutube) |
| sber | AS35237…AS205161 (10 ASN) | Sberbank of Russia PJSC | OK |
| sfr | AS34851, AS199922 | Pension and Social Insurance Fund | OK |
| sovcombank | 9 ASN | PJSC Sovkombank / Sovcombank | OK |
| steam | AS32590 | VALVE-CORPORATION | OK |
| tbank | AS43399, AS12686, AS28712 | "TBANK" JSC | OK |
| tele2 | 8 ASN | T2 Mobile LLC | OK |
| telegram | AS62041, AS59930, AS44907 | Telegram Messenger Inc | OK |
| telegram | AS211157 | Telegram-AS Telegram Messenger Inc | **added** |
| vk | AS47764, AS47541, AS47542, AS28709 | LLC VK | OK |
| vkusvill | AS213506 | VKUSVILL-AS | OK |
| vtb | 9 ASN | VTB Bank PJSC | OK |
| wikipedia | AS14907 | WIKIMEDIA | OK |
| wildberries | 7 ASN | LLC Wildberries | OK |
| x5 | AS44704, AS198027 | X5 / Perekrestok | OK |
| yandex | AS13238 | YANDEX YANDEX LLC | OK |
| zoom | AS30103 | ZOOM-VIDEO-COMM-AS | OK |

Гибриды с BGP после #48: youtube AS36040, x_com/twitter AS13414, linkedin AS14413, dropbox AS19679 — см. `48-static-cidrs.md`.

## Правки кода (ASN)

| Файл | Изменение |
|------|-----------|
| `services/netflix/netflix_update.py` | −AS11403; +AS55095 |
| `services/telegram/telegram_update.py` | +AS211157 |
| `services/hetzner/hetzner_update.py` | +AS213230 |
| `services/digitalocean/digitalocean_update.py` | +AS393406, AS46652 |
| `services/README.md` | Таблица «Уровень 2» дополнена всеми BGP-сервисами |

`.txt` не коммитятся — обновит CI `update-services`.
