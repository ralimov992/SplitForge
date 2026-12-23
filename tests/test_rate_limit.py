def generate(client, ip):
    return client.post(
        "/api/generate",
        json={"services": ["demo"], "format": "text"},
        headers={"X-Real-IP": ip},
    ).status_code


def test_eleventh_request_is_rejected(client):
    assert [generate(client, "192.0.2.1") for _ in range(11)] == [200] * 10 + [429]


def test_other_ip_is_not_affected(client):
    for _ in range(11):
        generate(client, "192.0.2.1")
    assert generate(client, "192.0.2.2") == 200


def test_window_slides(client, clock):
    assert generate(client, "192.0.2.1") == 200
    clock.now += 30
    assert [generate(client, "192.0.2.1") for _ in range(10)] == [200] * 9 + [429]
    clock.now += 29
    assert generate(client, "192.0.2.1") == 429
    clock.now += 1
    assert generate(client, "192.0.2.1") == 200
    assert generate(client, "192.0.2.1") == 429
