import pytest
import src.database as database
from src.database import init_db
from src.authentication import (
    create_user, authenticate_user, count_admins, get_active_user,
    list_users, set_user_active, reset_user_password, change_own_password,
)


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(database, "DATA_DIR", tmp_path)
    init_db()
    return tmp_path


def test_first_admin_and_employee_login(isolated_db):
    admin_id = create_user("admin1", "VerySecurePass123", "admin")
    employee_id = create_user(
        "employee1", "AnotherSecurePass123", "employee",
        employee_code="E001", employee_name="Demo Employee",
        created_by=admin_id,
    )
    assert count_admins() == 1
    assert authenticate_user("ADMIN1", "VerySecurePass123")["role"] == "admin"
    employee = authenticate_user("employee1", "AnotherSecurePass123")
    assert employee["employee_code"] == "E001"
    assert get_active_user(employee_id)["role"] == "employee"


def test_employee_cannot_create_accounts(isolated_db):
    admin_id = create_user("admin1", "VerySecurePass123", "admin")
    employee_id = create_user(
        "employee1", "AnotherSecurePass123", "employee",
        employee_code="E001", employee_name="Demo Employee",
        created_by=admin_id,
    )
    with pytest.raises(PermissionError):
        create_user(
            "employee2", "AnotherSecurePass456", "employee",
            employee_code="E002", employee_name="Second Employee",
            created_by=employee_id,
        )


def test_account_enable_disable_and_admin_list(isolated_db):
    admin_id = create_user("admin1", "VerySecurePass123", "admin")
    employee_id = create_user(
        "employee1", "AnotherSecurePass123", "employee",
        employee_code="E001", employee_name="Demo Employee",
        created_by=admin_id,
    )
    assert len(list_users(admin_id)) == 2
    set_user_active(admin_id, employee_id, False)
    assert authenticate_user("employee1", "AnotherSecurePass123") is None
    assert get_active_user(employee_id) is None
    set_user_active(admin_id, employee_id, True)
    assert authenticate_user("employee1", "AnotherSecurePass123") is not None


def test_last_admin_cannot_be_disabled(isolated_db):
    admin_id = create_user("admin1", "VerySecurePass123", "admin")
    with pytest.raises(ValueError):
        set_user_active(admin_id, admin_id, False)


def test_admin_reset_and_user_change_password(isolated_db):
    admin_id = create_user("admin1", "VerySecurePass123", "admin")
    employee_id = create_user(
        "employee1", "AnotherSecurePass123", "employee",
        employee_code="E001", employee_name="Demo Employee",
        created_by=admin_id,
    )
    reset_user_password(admin_id, employee_id, "ResetPassword123")
    assert authenticate_user("employee1", "ResetPassword123") is not None
    change_own_password(employee_id, "ResetPassword123", "NewPassword123")
    assert authenticate_user("employee1", "NewPassword123") is not None


def test_duplicate_username_and_short_password_rejected(isolated_db):
    admin_id = create_user("admin1", "VerySecurePass123", "admin")
    with pytest.raises(ValueError):
        create_user("admin1", "AnotherSecurePass123", "employee",
                    employee_code="E001", employee_name="Duplicate", created_by=admin_id)
    with pytest.raises(ValueError):
        create_user("short", "short", "employee",
                    employee_code="E002", employee_name="Second")


def test_non_admin_cannot_view_user_list(isolated_db):
    admin_id = create_user("admin1", "VerySecurePass123", "admin")
    employee_id = create_user(
        "employee1", "AnotherSecurePass123", "employee",
        employee_code="E001", employee_name="Demo Employee",
        created_by=admin_id,
    )
    with pytest.raises(PermissionError):
        list_users(employee_id)
