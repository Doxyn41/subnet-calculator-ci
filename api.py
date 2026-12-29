from datetime import datetime
import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from src.subnet_calc import calculate_subnet

BASE_DIR = Path(__file__).resolve().parent
INDEX_FILE = BASE_DIR / "templates" / "index.html"
HISTORY_FILE = BASE_DIR / "history.json"

app = FastAPI(title="SubnetCalc CI API")


class SubnetRequest(BaseModel):
    ip: str = Field(..., min_length=1)
    prefix: int = Field(..., ge=0, le=32)


def _normalize_history_entry(entry: Any) -> dict[str, Any] | None:
    if not isinstance(entry, dict):
        return None

    timestamp = str(entry.get("timestamp", ""))
    raw_results = entry.get("results")
    results: list[dict[str, Any]] = []

    if isinstance(raw_results, list):
        merged: dict[str, Any] = {}
        for row in raw_results:
            if isinstance(row, dict) and "Parameter" in row and "Nilai" in row:
                merged[str(row["Parameter"])] = row["Nilai"]
        results = [{"Parameter": k, "Nilai": v} for k, v in merged.items()]

    lookup = {item["Parameter"]: item["Nilai"] for item in results}
    ip_prefix = str(lookup.get("Input IP / Prefix", ""))
    ip_val = str(
        entry.get("ip")
        or (ip_prefix.split("/")[0] if "/" in ip_prefix else ip_prefix)
    )
    prefix_val = str(
        entry.get("prefix")
        or (ip_prefix.split("/")[1] if "/" in ip_prefix else "")
    )
    network_val = str(entry.get("network") or lookup.get("Network Address", ""))
    broadcast_val = str(
        entry.get("broadcast") or lookup.get("Broadcast Address", "")
    )

    return {
        "timestamp": timestamp,
        "ip": ip_val,
        "prefix": prefix_val,
        "network": network_val,
        "broadcast": broadcast_val,
        "results": results,
    }


def _append_history(
    ip: str, prefix: int, net_info: Any, rows: list[dict[str, Any]]
) -> None:
    raw_items: list[Any] = []
    if HISTORY_FILE.exists():
        try:
            loaded = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                raw_items = loaded
        except json.JSONDecodeError:
            raw_items = []

    merged: dict[str, Any] = {}
    for row in rows:
        if isinstance(row, dict) and "Parameter" in row and "Nilai" in row:
            merged[str(row["Parameter"])] = row["Nilai"]

    fallback_defaults = [
        ("Input IP / Prefix", f"{ip}/{prefix}"),
        ("Network Address", str(net_info.network_address)),
        ("Broadcast Address", str(net_info.broadcast_address)),
        ("Subnet Mask", str(net_info.netmask)),
        ("Wildcard Mask", str(net_info.hostmask)),
    ]
    for key, val in fallback_defaults:
        merged.setdefault(key, val)

    results = [{"Parameter": k, "Nilai": v} for k, v in merged.items()]

    new_entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "ip": ip,
        "prefix": str(prefix),
        "network": str(net_info.network_address),
        "broadcast": str(net_info.broadcast_address),
        "results": results,
    }

    raw_items.insert(0, new_entry)
    HISTORY_FILE.write_text(
        json.dumps(raw_items[:50], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def _extract_subnet_output(result: Any) -> tuple[Any, list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []

    if isinstance(result, tuple) and len(result) == 2:
        net_info, table_data = result
        if hasattr(table_data, "to_dict"):
            records = table_data.to_dict(orient="records")
            if isinstance(records, list):
                rows = [r for r in records if isinstance(r, dict)]
        elif isinstance(table_data, list):
            rows = [r for r in table_data if isinstance(r, dict)]
        return net_info, rows

    if isinstance(result, dict):
        net_info = result.get("net_info")
        raw_rows = result.get("rows", [])
        if isinstance(raw_rows, list):
            rows = [r for r in raw_rows if isinstance(r, dict)]
        return net_info, rows

    net_info = getattr(result, "net_info", result)
    raw_rows = getattr(result, "rows", [])
    if isinstance(raw_rows, list):
        rows = [r for r in raw_rows if isinstance(r, dict)]
    return net_info, rows


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    if not INDEX_FILE.exists():
        raise HTTPException(status_code=404, detail="index.html not found")
    return HTMLResponse(content=INDEX_FILE.read_text(encoding="utf-8"))


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/history")
def get_history() -> dict[str, list[dict[str, Any]]]:
    if not HISTORY_FILE.exists():
        return {"items": []}
    try:
        loaded = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"items": []}

    if not isinstance(loaded, list):
        return {"items": []}

    items = [
        normalized
        for entry in loaded
        if (normalized := _normalize_history_entry(entry)) is not None
    ]
    return {"items": items}


@app.post("/subnet")
def post_subnet(payload: SubnetRequest) -> dict[str, Any]:
    ip_clean = payload.ip.strip()
    try:
        result = calculate_subnet(ip_clean, payload.prefix)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    net_info, rows = _extract_subnet_output(result)
    if net_info is None or not hasattr(net_info, "network_address"):
        raise HTTPException(
            status_code=500, detail="Invalid subnet calculation output"
        )

    _append_history(ip_clean, payload.prefix, net_info, rows)

    return {
        "network": str(net_info.network_address),
        "broadcast": str(net_info.broadcast_address),
        "rows": rows,
    }
