import pytest
from src import database
from src.database import init_db, get_connection
from src.authentication import create_user
from src.analytics import add_employee_call
from src.targets import assign_target, employee_call_count, list_targets, get_notifications, mark_notifications_read

@pytest.fixture
def target_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, 'DB_PATH', tmp_path / 'targets.db')
    monkeypatch.setattr(database, 'DATA_DIR', tmp_path)
    init_db()
    admin = create_user('admin', 'StrongPassword123', 'admin')
    employee = create_user('worker', 'StrongPassword123', 'employee', employee_code='EMP-1', employee_name='Worker One', created_by=admin)
    return admin, employee

def test_admin_assigns_target_and_employee_gets_notification(target_db):
    admin, employee = target_db
    add_employee_call(employee, {'activity_date':'2026-12-01','call_type':'New Call','issue_category':'KYC Verification','contact_status':'Spoken','remarks':'Completed verification'})
    assert employee_call_count(employee, '2026-12-01', '2026-12-01') == 1
    target_id = assign_target(admin, employee, 10, '2026-12-01', '2026-12-10')
    rows = list_targets(employee_user_id=employee)
    assert rows[0]['target_id'] == target_id
    assert rows[0]['completed_calls'] == 1
    assert rows[0]['remaining_calls'] == 9
    notices = get_notifications(employee, unread_only=True)
    assert len(notices) == 1
    assert '10 calls' in notices[0]['message']
    mark_notifications_read(employee)
    assert get_notifications(employee, unread_only=True) == []

def test_employee_cannot_assign_target(target_db):
    admin, employee = target_db
    with pytest.raises(PermissionError):
        assign_target(employee, employee, 5, '2026-12-01', '2026-12-05')

def test_invalid_target_dates_rejected(target_db):
    admin, employee = target_db
    with pytest.raises(ValueError):
        assign_target(admin, employee, 5, '2026-12-10', '2026-12-01')
