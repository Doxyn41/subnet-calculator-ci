import json
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from src.subnet_calc import calculate_subnet

app = FastAPI(title="SubnetCalc API")
BASE_DIR = Path(__file__).resolve().parent
INDEX_FILE = BASE_DIR / "templates" / "index.html"
HISTORY_FILE = BASE_DIR / "history.json"


class SubnetRequest(BaseModel):
    ip: str
    prefix: int = Field(..., ge=0, le=32)


def _normalize_history_entry(entry: dict) -> dict:
    if not isinstance(entry, dict):
        return {}

    # Format lama: {"timestamp": "...", "results": [{"Parameter": "...", "Nilai": "..."}]}
    results = entry.get("results")
    if isinstance(results, list):
        by_param = {
            row.get("Parameter"): row.get("Nilai")
            for row in results
            if isinstance(row, dict)
        }
        ip_prefix = str(by_param.get("Input IP / Prefix", ""))
        ip_val, prefix_val = "", ""
        if "/" in ip_prefix:
            ip_val, prefix_val = ip_prefix.split("/", 1)
        return {
            "timestamp": entry.get("timestamp", "-"),
            "ip": entry.get("ip") or ip_val or "-",
            "prefix": entry.get("prefix") if entry.get("prefix") is not None else (prefix_val or "-"),
            "network": entry.get("network") or by_param.get("Network Address") or "-",
            "broadcast": entry.get("broadcast") or by_param.get("Broadcast Address") or "-",
            "results": results,
        }

    # Format flat (jika ada)
    return {
        "timestamp": entry.get("timestamp", "-"),
        "ip": entry.get("ip", "-"),
        "prefix": entry.get("prefix", "-"),
        "network": entry.get("network", "-"),
        "broadcast": entry.get("broadcast", "-"),
        "results": [],
    }


def _load_history() -> list:
    if not HISTORY_FILE.exists():
        return []
    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            return []
        return [_normalize_history_entry(item) for item in data]
    except json.JSONDecodeError:
        return []


def _append_history(ip: str, prefix: int, net_info, rows: list) -> None:
    raw_items = []
    if HISTORY_FILE.exists():
        try:
            loaded = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                raw_items = loaded
        except json.JSONDecodeError:
            raw_items = []

    results = [
        {"Parameter": "Input IP / Prefix", "Nilai": f"{ip}/{prefix}"},
        {"Parameter": "Network Address", "Nilai": str(net_info.network_address)},
        {"Parameter": "Broadcast Address", "Nilai": str(net_info.broadcast_address)},
        {"Parameter": "Subnet Mask", "Nilai": str(net_info.netmask)},
        {"Parameter": "Wildcard Mask", "Nilai": str(net_info.hostmask)},
    ]
    for r in rows:
        if isinstance(r, dict) and "Parameter" in r and "Nilai" in r:
            results.append({"Parameter": r["Parameter"], "Nilai": r["Nilai"]})

    new_entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "results": results,
    }
    raw_items.insert(0, new_entry)
    HISTORY_FILE.write_text(
        json.dumps(raw_items[:50], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


@app.get("/", response_class=HTMLResponse)
def web_ui():
    return INDEX_FILE.read_text(encoding="utf-8")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/history")
def get_history():
    return {"items": _load_history()}


@app.post("/subnet")
def calc(req: SubnetRequest):
    try:
        net_info, df = calculate_subnet(req.ip, req.prefix)
        rows = df.to_dict(orient="records")
        _append_history(req.ip, req.prefix, net_info, rows)
        return {
            "network": str(net_info.network_address),
            "broadcast": str(net_info.broadcast_address),
            "rows": rows,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
