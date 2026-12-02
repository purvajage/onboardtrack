import pytest
from src import database
from src.database import init_db, get_connection
from src.authentication import create_user
from src.analytics import (
    add_employee_call, employee_call_summary, employee_call_history,
    employee_followups,
)


@pytest.fixture
def employee_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(database, "DATA_DIR", tmp_path)
    init_db()
    admin_id = create_user("admin", "StrongPass123", "admin")
    employee_id = create_user(
        "worker", "StrongPass123", "employee",
        employee_code="EMP-01", employee_name="Test Employee",
        created_by=admin_id,
    )
    return employee_id


def test_employee_can_add_and_view_own_call(employee_db):
    call_id = add_employee_call(employee_db, {
        "activity_date": "2026-12-01",
        "call_type": "New Call",
        "issue_category": "KYC Verification",
        "contact_status": "Spoken",
        "remarks": "Customer not answering",
        "call_duration_min": 4,
        "follow_up_required": False,
    })
    assert call_id > 0
    metrics = employee_call_summary(employee_db, "EMP-01")
    assert metrics["Total calls"] == 1
    assert metrics["New calls"] == 1
    history = employee_call_history(employee_db, "EMP-01")
    assert len(history) == 1
    assert history.iloc[0]["Situation"] == "Unable to Connect"


def test_employee_followup_is_visible(employee_db):
    add_employee_call(employee_db, {
        "activity_date": "2026-12-01",
        "call_type": "Follow-up Call",
        "issue_category": "Application Status",
        "contact_status": "Callback Required",
        "remarks": "Will start trading next week",
        "follow_up_required": True,
        "follow_up_date": "2026-12-03",
    })
    followups = employee_followups(employee_db, "EMP-01")
    assert len(followups) == 1


def test_employee_cannot_add_call_for_other_role(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "admin.db")
    monkeypatch.setattr(database, "DATA_DIR", tmp_path)
    init_db()
    admin_id = create_user("admin2", "StrongPass123", "admin")
    with pytest.raises(PermissionError):
        add_employee_call(admin_id, {
            "call_type": "New Call", "issue_category": "Other",
            "contact_status": "Spoken", "remarks": "test",
        })
