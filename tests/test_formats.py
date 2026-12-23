import json

import pytest

V4 = ["1.1.1.0/24", "8.8.4.0/24"]
V6 = ["2606:4700::/32"]


def generate(client, fmt, ipv6):
    response = client.post(
        "/api/generate", json={"services": ["demo"], "format": fmt, "ipv6": ipv6}
    )
    assert response.status_code == 200
    return response


@pytest.mark.parametrize("ipv6, expected", [(False, V4), (True, V4 + V6)])
@pytest.mark.parametrize("fmt, content_type, extension", [
    ("amnezia", "application/json", "json"),
    ("mikrotik", "text/plain", "rsc"),
    ("text", "text/plain", "txt"),
    ("comma", "text/plain", "txt"),
    ("json", "application/json", "json"),
])
def test_format(client, fmt, content_type, extension, ipv6, expected):
    response = generate(client, fmt, ipv6)
    assert response.headers["content-type"].startswith(content_type)
    assert response.headers["content-disposition"].endswith(f'.{extension}"')

    if fmt == "amnezia":
        assert json.loads(response.text) == [
            {"hostname": cidr, "ip": "", "ips": []} for cidr in expected
        ]
    elif fmt == "json":
        assert json.loads(response.text) == expected
    elif fmt == "text":
        assert response.text == "\n".join(expected) + "\n"
    elif fmt == "comma":
        assert response.text == ",".join(expected) + "\n"
    else:
        assert response.text == mikrotik_script(ipv6)


def mikrotik_script(ipv6):
    sections = [("ip", V4)] + ([("ipv6", V6)] if ipv6 else [])
    blocks = []
    for family, cidrs in sections:
        lines = [
            f'/{family} firewall address-list remove [find list="splitforge_demo" dynamic=no];',
            ":delay 5s",
            "",
            f"/{family} firewall address-list",
        ]
        lines += [
            f'add list=splitforge_demo address={cidr} comment="splitforge"' for cidr in cidrs
        ]
        blocks.append("\n".join(lines) + "\n")
    return "\n".join(blocks)


def test_unknown_format_is_rejected(client):
    response = client.post("/api/generate", json={"services": ["demo"], "format": "nope"})
    assert response.status_code == 400
