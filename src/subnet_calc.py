import ipaddress
import json
from datetime import datetime
from pathlib import Path
import pandas as pd

DEFAULT_HISTORY_FILE = Path("history.json")


def calculate_subnet(ip_str: str, prefix: int):
    if not (0 <= prefix <= 32):
        raise ValueError("Prefix harus berada di rentang 0 sampai 32.")

    # Validasi IP dan konstruksi network
    ipaddress.IPv4Address(ip_str)
    network = ipaddress.IPv4Network(f"{ip_str}/{prefix}", strict=False)

    total_addresses = network.num_addresses
    if prefix == 32:
        usable_hosts = 1
        first_usable = str(network.network_address)
        last_usable = str(network.network_address)
    elif prefix == 31:
        usable_hosts = 2
        first_usable = str(network.network_address)
        last_usable = str(network.broadcast_address)
    else:
        usable_hosts = max(0, total_addresses - 2)
        hosts = list(network.hosts())
        first_usable = str(hosts[0])
        last_usable = str(hosts[-1])

    data = [
        {"Parameter": "Input IP / Prefix", "Nilai": f"{ip_str}/{prefix}"},
        {"Parameter": "Network Address", "Nilai": str(network.network_address)},
        {"Parameter": "Broadcast Address", "Nilai": str(network.broadcast_address)},
        {"Parameter": "Subnet Mask", "Nilai": str(network.netmask)},
        {"Parameter": "Wildcard Mask", "Nilai": str(network.hostmask)},
        {"Parameter": "First Usable Host", "Nilai": first_usable},
        {"Parameter": "Last Usable Host", "Nilai": last_usable},
        {"Parameter": "Total Addresses", "Nilai": str(total_addresses)},
        {"Parameter": "Usable Hosts", "Nilai": str(usable_hosts)},
    ]

    df = pd.DataFrame(data)
    return network, df


def load_history(history_path: Path = DEFAULT_HISTORY_FILE) -> list[dict]:
    if not history_path.exists():
        return []
    with open(history_path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_history(
    ip_str: str,
    prefix: int,
    df: pd.DataFrame,
    history_path: Path = DEFAULT_HISTORY_FILE,
) -> dict:
    records = load_history(history_path)
    result_map = dict(zip(df["Parameter"], df["Nilai"]))
    entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "input": f"{ip_str}/{prefix}",
        "network_address": result_map["Network Address"],
        "broadcast_address": result_map["Broadcast Address"],
        "subnet_mask": result_map["Subnet Mask"],
        "usable_hosts": int(result_map["Usable Hosts"]),
    }
    records.append(entry)
    with open(history_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)
    return entry