
def get_network_key(command: list[str]) -> str | None:
    return (
        "interfaces" if "address" in command else
        "ipv4_routes" if "-4" in command else
        "ipv6_routes" if "-6" in command else
        "neighbors" if "neigh" in command else
        "dns" if "/etc/resolv.conf" in command else
        "link_statistics" if "link" in command else
        None
    )