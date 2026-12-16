import pytest
from src.subnet_calc import calculate_subnet, load_history, save_history


def test_valid_subnet_slash_30():
    network, df = calculate_subnet("192.168.1.10", 30)
    assert str(network.network_address) == "192.168.1.8"
    assert str(network.broadcast_address) == "192.168.1.255"
    assert len(df) == 9


def test_slash_32_host_route():
    network, df = calculate_subnet("10.0.0.5", 32)
    assert str(network.network_address) == "10.0.0.5"
    usable_row = df.loc[df["Parameter"] == "Usable Hosts", "Nilai"].values[0]
    assert usable_row == "1"


@pytest.mark.parametrize(
    "ip_addr,prefix",
    [
        ("999.999.1.1", 24),
        ("192.168.1.1", 33),
        ("192.168.1.1", -1),
    ],
)
def test_invalid_inputs_raise_error(ip_addr, prefix):
    with pytest.raises(ValueError):
        calculate_subnet(ip_addr, prefix)


def test_save_and_load_history(tmp_path):
    history_file = tmp_path / "test_history.json"
    _, df = calculate_subnet("192.168.10.1", 24)
    save_history("192.168.10.1", 24, df, history_path=history_file)

    records = load_history(history_path=history_file)
    assert len(records) == 1
    assert "timestamp" in records[0]

    result_map = {item["Parameter"]: item["Nilai"] for item in records[0]["results"]}
    assert result_map["Input IP / Prefix"] == "192.168.10.1/24"
    assert result_map["Network Address"] == "192.168.10.0"
    assert result_map["Usable Hosts"] == "254"


def test_load_empty_history_file(tmp_path):
    history_file = tmp_path / "empty_history.json"
    history_file.write_text("", encoding="utf-8")
    assert load_history(history_path=history_file) == []