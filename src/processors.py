"""Input parsing and cleaning for calling and onboarding source files.

Calling imports support the supplied Digital NT60 JSON export, generic JSON/JSONL,
and tab-separated TXT/TSV. Onboarding imports remain CSV-only.
"""
import json
import re
from collections.abc import Mapping

import pandas as pd

from src.config import CALL_COLUMNS, ONBOARDING_FIELDS
from src.cleaning import clean_call_frame, clean_onboarding_frame
from src.classification import add_call_situations, add_onboarding_situations


def _normalise_key(value):
    value = str(value).strip()
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", value)
    value = re.sub(r"[^A-Za-z0-9]+", "_", value)
    return value.strip("_").lower()


# The first alias in each list is the exact field used by the supplied export.
CALL_FIELD_ALIASES = {
    "activity_date": {"Assign Date", "activity_date", "call_date", "date", "activitydate"},
    "customer_ref": {"Client Code", "customer_ref", "customer_reference", "customer_id", "client_id", "client_ref"},
    "customer_name": {"Client Name", "customer_name", "client_name", "name"},
    "call_type": {"Current Status", "call_type", "activity_type", "call_category", "type"},
    "follow_up_date": {"Next Response Date", "follow_up_date", "followup_date", "next_follow_up_date", "callback_date"},
    "assigned_employee": {"User Name", "assigned_employee", "employee", "employee_name", "agent", "agent_name", "assigned_to", "owner"},
    "team": {"Branch Name", "team", "team_name", "department", "branch_name"},
    "call_time": {"call_time", "duration", "call_duration", "duration_minutes"},
    "contact_status": {"Action Type", "contact_status", "call_status", "connection_status", "status", "disposition"},
    "original_customer_date": {"Last Trading Date", "original_customer_date", "customer_since", "first_call_date"},
    "follow_up_flag": {"follow_up_flag", "followup_flag", "follow_up_required", "is_follow_up", "callback_required"},
    "campaign": {"Process Name", "campaign", "campaign_name", "source", "process_name"},
    "call_created_at": {"FirstSpokenDate", "call_created_at", "created_at", "created_timestamp"},
    "call_updated_at": {"FirstRemarkDate", "call_updated_at", "updated_at", "updated_timestamp"},
    "remarks": {"remarks", "remark", "call_remarks", "comments", "comment", "notes", "description", "customer_response", "reason"},
}


def _extract_json_records(payload):
    """Extract records from arrays, JSON export wrappers, or single objects."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, Mapping):
        # Exact wrapper in the supplied file: {"digital_nt_60_may26": [...]}
        for value in payload.values():
            if isinstance(value, list) and value and all(isinstance(x, Mapping) for x in value):
                return value
        for key in ("data", "records", "results", "calls", "items", "activities", "rows"):
            if key in payload:
                found = _extract_json_records(payload[key])
                if found is not None:
                    return found
        if payload and any(_normalise_key(k) in {_normalise_key(a) for aliases in CALL_FIELD_ALIASES.values() for a in aliases} for k in payload):
            return [payload]
        for value in payload.values():
            if isinstance(value, (Mapping, list)):
                found = _extract_json_records(value)
                if found is not None:
                    return found
    return None


def _read_uploaded_text(file_object):
    try:
        file_object.seek(0)
    except (AttributeError, OSError):
        pass
    raw = file_object.read()
    if isinstance(raw, bytes):
        return raw.decode("utf-8-sig")
    return str(raw)


def _json_to_call_frame(file_object):
    raw_text = _read_uploaded_text(file_object)
    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError:
        # JSON Lines: one JSON object per line.
        records = []
        for line_number, line in enumerate(raw_text.splitlines(), start=1):
            if line.strip():
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        "Calling JSON is not valid JSON/JSONL. "
                        f"Problem on line {line_number}: {exc.msg}."
                    ) from exc
        payload = records

    records = _extract_json_records(payload)
    if not records:
        raise ValueError("No calling records found. Expected a JSON array or an object containing an array of call records.")

    if all(isinstance(row, (list, tuple)) for row in records):
        frame = pd.DataFrame(records).reindex(columns=range(len(CALL_COLUMNS)))
        frame.columns = CALL_COLUMNS
        return frame
    if not all(isinstance(row, Mapping) for row in records):
        raise ValueError("Calling JSON records must be objects with named fields or positional arrays.")

    source = pd.json_normalize(records, sep="_")
    normalised_columns = {_normalise_key(col): col for col in source.columns}
    mapped = pd.DataFrame(index=source.index)
    for target, aliases in CALL_FIELD_ALIASES.items():
        source_col = next((normalised_columns[_normalise_key(a)] for a in aliases if _normalise_key(a) in normalised_columns), None)
        mapped[target] = source[source_col] if source_col is not None else None

    # This export labels follow-up records in Current Status rather than a separate flag.
    if "Current Status" in source.columns and mapped["follow_up_flag"].isna().all():
        mapped["follow_up_flag"] = source["Current Status"].astype(str).str.strip().str.lower().eq("follow up").map({True: "Yes", False: "No"})
    # Use action timestamp only when it is genuinely available; do not treat it as call duration.
    return mapped


def process_calls(file_object, filename=None):
    """Process calling TXT/TSV, JSON, or JSONL uploads."""
    file_name = (filename or getattr(file_object, "name", "") or "").lower()
    try:
        file_object.seek(0)
    except (AttributeError, OSError):
        pass

    if file_name.endswith((".json", ".jsonl")):
        raw = _json_to_call_frame(file_object)
    else:
        try:
            raw = pd.read_csv(file_object, sep="\t", header=None, dtype=str,
                              names=CALL_COLUMNS, engine="python", keep_default_na=False)
        except Exception as exc:
            raise ValueError(
                "Could not read this calling file as tab-separated TXT/TSV. "
                "Upload .json/.jsonl for JSON exports."
            ) from exc

    raw = raw.dropna(how="all")
    if raw.empty:
        raise ValueError("The calling file contains no records.")
    cleaned = clean_call_frame(raw)
    return add_call_situations(cleaned)


def process_onboarding(file_object):
    """Read and validate the onboarding CSV. JSON is not accepted here."""
    try:
        file_object.seek(0)
    except (AttributeError, OSError):
        pass
    raw = pd.read_csv(file_object, dtype=str)
    available = [c for c in ONBOARDING_FIELDS if c in raw.columns]
    missing = sorted(set(ONBOARDING_FIELDS) - set(available))
    if missing:
        raise ValueError("Onboarding CSV is missing expected fields: " + ", ".join(missing))
    df = raw[available].copy()
    # Keep only aggregate onboarding attributes; remove direct customer identifiers.
    df = df.drop(columns=["client_detail_id_incr", "client_id"], errors="ignore")
    return add_onboarding_situations(clean_onboarding_frame(df))
