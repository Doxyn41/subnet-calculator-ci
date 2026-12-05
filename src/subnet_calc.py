import ipaddress
import pandas as pd


def calculate_subnet(ip_str: str, prefix_len: int):
    if isinstance(prefix_len, bool) or not isinstance(prefix_len, int):
        raise ValueError("Prefix harus berupa bilangan bulat.")
    if not (0 <= prefix_len <= 32):
        raise ValueError("Prefix IPv4 harus berada pada rentang 0 sampai 32.")

    ip_clean = str(ip_str).strip()
    network = ipaddress.ip_network(f"{ip_clean}/{prefix_len}", strict=False)

    if network.version != 4:
        raise ValueError("Hanya mendukung alamat IPv4.")

    total_hosts = network.num_addresses
    usable_hosts = max(0, total_hosts - 2) if total_hosts > 2 else 0

    if usable_hosts > 0:
        hosts = list(network.hosts())
        first_usable = str(hosts[0])
        last_usable = str(hosts[-1])
    else:
        first_usable = "N/A"
        last_usable = "N/A"

    data = {
        "Parameter": [
            "IP Input",
            "Subnet Mask",
            "Wildcard Mask",
            "Network Address",
            "Broadcast Address",
            "Total IP / Hosts",
            "Usable Hosts",
            "First Usable IP",
            "Last Usable IP",
            "IPv",
        ],
        "Nilai": [
            ip_clean,
            str(network.netmask),
            str(network.hostmask),
            str(network.network_address),
            str(network.broadcast_address),
            total_hosts,
            usable_hosts,
            first_usable,
            last_usable,
            f"IPv{network.version}",
        ],
    }

    df = pd.DataFrame(data)
    return network, df