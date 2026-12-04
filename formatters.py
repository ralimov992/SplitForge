import json
import ipaddress


def format_amnezia(cidrs: list[str]) -> str:
    entries = [{"hostname": c, "ip": "", "ips": []} for c in cidrs]
    return json.dumps(entries, indent=2, ensure_ascii=False)


def format_mikrotik(cidrs: list[str], list_name: str = "splitforge", include_ipv6=False):
    v4 = []
    v6 = []
    for c in cidrs:
        try:
            net = ipaddress.ip_network(c, strict=False)
        except ValueError:
            continue
        if net.version == 4:
            v4.append(c)
        else:
            v6.append(c)

    lines = []
    if include_ipv6:
        lines.extend([
            f'/ip firewall address-list remove [find list="{list_name}" dynamic=no];',
            ":delay 5s",
            "",
            "/ip firewall address-list",
        ])
        for c in v4:
            lines.append(f'add list={list_name} address={c} comment="splitforge"')
        lines.append("")
        lines.extend([
            f'/ipv6 firewall address-list remove [find list="{list_name}" dynamic=no];',
            ":delay 5s",
            "",
            "/ipv6 firewall address-list",
        ])
        for c in v6:
            lines.append(f'add list={list_name} address={c} comment="splitforge"')
    else:
        lines.extend([
            f'/ip firewall address-list remove [find list="{list_name}" dynamic=no];',
            ":delay 5s",
            "",
            "/ip firewall address-list",
        ])
        for c in v4:
            lines.append(f'add list={list_name} address={c} comment="splitforge"')
    return "\n".join(lines) + ("\n" if lines else "")


def format_text(cidrs: list[str]) -> str:
    return "\n".join(cidrs) + "\n"


def format_comma(cidrs: list[str]) -> str:
    return ",".join(cidrs) + "\n"


def format_json(cidrs: list[str]) -> str:
    return json.dumps(cidrs, indent=2, ensure_ascii=False)


FORMATTERS = {
    "amnezia": format_amnezia,
    "mikrotik": format_mikrotik,
    "text": format_text,
    "comma": format_comma,
    "json": format_json,
}

CONTENT_TYPES = {
    "amnezia": "application/json",
    "mikrotik": "text/plain",
    "text": "text/plain",
    "comma": "text/plain",
    "json": "application/json",
}

FILE_EXTENSIONS = {
    "amnezia": "json",
    "mikrotik": "rsc",
    "text": "txt",
    "comma": "txt",
    "json": "json",
}


def format_cidrs(cidrs: list[str], fmt: str, list_name: str = "splitforge", include_ipv6=False):
    if fmt not in FORMATTERS:
        raise ValueError(f"Unknown format: {fmt}")
    if fmt == "mikrotik":
        return format_mikrotik(cidrs, list_name, include_ipv6=include_ipv6)
    return FORMATTERS[fmt](cidrs)
