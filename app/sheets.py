import json

import gspread

from app.config import get_settings

COLUMNS = ["Company Name", "Website", "Status", "Fit Call", "Confidence",
           "Evidence", "Follow-up Question", "Reasoning", "Last Updated"]


def open_sheet():
    s = get_settings()
    client = gspread.service_account_from_dict(json.loads(s.google_credentials_json))
    client.set_timeout(30)
    return client.open_by_key(s.sheet_id).worksheet(s.worksheet_name)


def _records(ws) -> list[dict]:
    values = ws.get_all_values()
    if not values:
        raise ValueError("Sheet is empty; add the header row")
    header = [h.strip() for h in values[0]]
    missing = [c for c in COLUMNS if c not in header]
    if missing:
        raise ValueError(f"Missing sheet columns: {missing}")
    records = []
    for number, row in enumerate(values[1:], start=2):
        padded = row + [""] * (len(header) - len(row))
        record = {h: v.strip() for h, v in zip(header, padded)}
        record.update(row=number, header=header)
        records.append(record)
    return records


def read_pending(ws) -> list[dict]:
    return [r for r in _records(ws)
            if r["Company Name"] and r["Status"].lower() in ("", "pending")]


def write_result(ws, record: dict, updates: dict):
    # Re-read first: someone may have sorted or inserted rows during the run
    key = (record["Company Name"], record["Website"])
    matches = [r for r in _records(ws) if (r["Company Name"], r["Website"]) == key]
    if not matches:
        raise ValueError(f"Row for {key[0]} no longer exists")
    target = next((r for r in matches if r["row"] == record["row"]), matches[0])
    cells = [{"range": gspread.utils.rowcol_to_a1(target["row"],
                                                  target["header"].index(col) + 1),
              "values": [[str(val)[:45000]]]} for col, val in updates.items()]
    # RAW stops scraped text from being executed as a formula
    ws.batch_update(cells, value_input_option="RAW")
