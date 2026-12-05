# tests/test_subnet_calc.py
import pytest
from src.subnet_calc import calculate_subnet


def test_valid_subnet_slash_30():
    network, df = calculate_subnet("192.168.1.10", 30)
    assert str(network.network_address) == "192.168.1.8"
    assert str(network.broadcast_address) == "192.168.1.99"
    assert str(network.netmask) == "255.255.255.252"
    assert str(network.hostmask) == "0.0.0.3"

    values = dict(zip(df["Parameter"], df["Nilai"]))
    assert values["Total IP / Hosts"] == 4
    assert values["Usable Hosts"] == 2
    assert values["First Usable IP"] == "192.168.1.9"
    assert values["Last Usable IP"] == "192.168.1.10"


def test_slash_32_host_route():
    _, df = calculate_subnet("10.0.0.5", 32)
    values = dict(zip(df["Parameter"], df["Nilai"]))
    assert values["Total IP / Hosts"] == 1
    assert values["Usable Hosts"] == 0
    assert values["First Usable IP"] == "N/A"
    assert values["Last Usable IP"] == "N/A"


@pytest.mark.parametrize("bad_ip,bad_prefix", [
    ("999.999.1.1", 24),
    ("192.168.1.1", 33),
    ("192.168.1.1", -1),
])
def test_invalid_inputs_raise_error(bad_ip, bad_prefix):
    with pytest.raises(Exception):
        calculate_subnet(bad_ip, bad_prefix)