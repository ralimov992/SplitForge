import ipaddress

# Historical draft of Russian ISP/service ranges. Not applied in validate_cidr.
# Kept for reference; do not wire into NON_BLOCKED_RU without review.
BLOCKED_RU_CIDRS = [
    ipaddress.ip_network("5.8.0.0/13"),
    ipaddress.ip_network("5.16.0.0/13"),
    ipaddress.ip_network("5.24.0.0/13"),
    ipaddress.ip_network("5.32.0.0/13"),
    ipaddress.ip_network("5.128.0.0/11"),
    ipaddress.ip_network("31.128.0.0/14"),
    ipaddress.ip_network("31.132.0.0/14"),
    ipaddress.ip_network("31.136.0.0/13"),
    ipaddress.ip_network("37.0.0.0/12"),
    ipaddress.ip_network("46.0.0.0/11"),
    ipaddress.ip_network("77.88.0.0/13"),
    ipaddress.ip_network("78.24.0.0/13"),
    ipaddress.ip_network("80.64.0.0/13"),
    ipaddress.ip_network("81.9.0.0/16"),
    ipaddress.ip_network("81.28.0.0/14"),
    ipaddress.ip_network("82.132.0.0/14"),
    ipaddress.ip_network("85.112.0.0/14"),
    ipaddress.ip_network("89.208.0.0/14"),
    ipaddress.ip_network("91.76.0.0/14"),
    ipaddress.ip_network("92.100.0.0/14"),
    ipaddress.ip_network("93.152.0.0/14"),
    ipaddress.ip_network("95.24.0.0/13"),
    ipaddress.ip_network("178.64.0.0/13"),
    ipaddress.ip_network("185.8.0.0/14"),
]

# Russian networks that must NOT enter generated lists.
# Stage-1/2/3 RU prefixes (banks, platforms, gov, retail, marketplaces) must never
# be added here — they are exclude-from-tunnel networks and must pass validate_cidr.
NON_BLOCKED_RU = []

RESERVED_RANGES = [
    # IPv4
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("192.0.0.0/24"),
    ipaddress.ip_network("192.0.2.0/24"),
    ipaddress.ip_network("198.51.100.0/24"),
    ipaddress.ip_network("203.0.113.0/24"),
    ipaddress.ip_network("224.0.0.0/4"),
    ipaddress.ip_network("240.0.0.0/4"),
    ipaddress.ip_network("255.255.255.255/32"),
    # IPv6
    ipaddress.ip_network("::/128"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("::ffff:0:0/96"),
    ipaddress.ip_network("64:ff9b::/96"),
    ipaddress.ip_network("64:ff9b:1::/48"),
    ipaddress.ip_network("100::/64"),
    ipaddress.ip_network("2001:db8::/32"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
    ipaddress.ip_network("ff00::/8"),
]


def validate_cidr(cidr: str) -> bool:
    try:
        net = ipaddress.ip_network(cidr, strict=False)
    except ValueError:
        return False

    for reserved in RESERVED_RANGES:
        if net.version != reserved.version:
            continue
        if net.overlaps(reserved):
            return False

    for ru_net in NON_BLOCKED_RU:
        if net.version != ru_net.version:
            continue
        if net.overlaps(ru_net):
            return False

    return True
