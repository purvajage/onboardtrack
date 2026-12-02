import io
import json

from src.processors import process_calls


def test_process_calls_from_json_array():
    payload = [
        {
            "callDate": "02 May 2026",
            "callType": "New Call",
            "employeeName": "Demo Employee",
            "callStatus": "No Answer",
            "remarks": "Customer not answering",
            "followUpRequired": "No",
        }
    ]
    uploaded = io.BytesIO(json.dumps(payload).encode("utf-8"))
    uploaded.name = "calls.json"

    result = process_calls(uploaded)

    assert len(result) == 1
    assert result.loc[0, "call_type"] == "New Call"
    assert result.loc[0, "assigned_employee"] == "Demo Employee"
    assert result.loc[0, "remarks"] == "Customer not answering"
    assert result.loc[0, "situation_group"] == "Unable to Connect"


def test_process_calls_from_wrapped_json():
    payload = {
        "status": "success",
        "data": {
            "records": [
                {
                    "activity_date": "2026-05-02",
                    "call_type": "Follow-up Call",
                    "assigned_employee": "Demo Employee",
                    "remark": "Will start trading next week",
                }
            ]
        },
    }
    uploaded = io.BytesIO(json.dumps(payload).encode("utf-8"))
    uploaded.name = "calls.json"

    result = process_calls(uploaded)

    assert len(result) == 1
    assert result.loc[0, "situation_group"] == "Interested – Start Later"


def test_process_calls_from_jsonl():
    payload = '{"call_type":"New Call","remark":"Line busy"}\n'
    uploaded = io.BytesIO(payload.encode("utf-8"))
    uploaded.name = "calls.jsonl"

    result = process_calls(uploaded)

    assert len(result) == 1
    assert result.loc[0, "situation_group"] == "Unable to Connect"


def test_digital_nt60_export_field_mapping():
    payload = {
        "digital_nt_60_may26": [
            {
                "Assign Date": "02 May 2026",
                "Client Code": "DEMO001",
                "Client Name": "Synthetic Customer",
                "Current Status": "Follow Up",
                "Next Response Date": "2026-05-10",
                "User Name": "Demo Employee",
                "Branch Name": "9 DIGITAL",
                "Action Type": "Not Spoken",
                "Last Trading Date": "02 Mar 2026",
                "Trade Flag": "No",
                "Process Name": "Digital NT60",
                "FirstSpokenDate": None,
                "FirstRemarkDate": None,
                "remarks": "Client will start trading after some days",
                "F16": None,
            }
        ]
    }
    uploaded = io.BytesIO(json.dumps(payload).encode("utf-8"))
    uploaded.name = "digital_nt_60_may26.json"
    result = process_calls(uploaded)

    assert len(result) == 1
    row = result.iloc[0]
    assert row["activity_date"] == "2026-05-02"
    assert row["call_type"] == "Follow Up"
    assert row["assigned_employee"] == "Demo Employee"
    assert row["contact_status"] == "Not Spoken"
    assert row["follow_up_flag"] == "Yes"
    assert row["situation_group"] == "Interested – Start Later"
