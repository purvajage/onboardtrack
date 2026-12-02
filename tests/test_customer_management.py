import pytest
from src import database
from src.database import init_db
from src.authentication import create_user
from src.customer_management import (
    ensure_customer_table, create_customer, list_customers,
    update_customer, customer_interactions,
)

@pytest.fixture
def accounts(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "customers.db")
    monkeypatch.setattr(database, "DATA_DIR", tmp_path)
    init_db()
    ensure_customer_table()
    admin = create_user("admin", "StrongPass123", "admin")
    emp1 = create_user("emp1", "StrongPass123", "employee",
                       employee_code="EMP-01", employee_name="Employee One",
                       created_by=admin)
    emp2 = create_user("emp2", "StrongPass123", "employee",
                       employee_code="EMP-02", employee_name="Employee Two",
                       created_by=admin)
    return admin, emp1, emp2

def test_employee_can_create_and_see_own_customer(accounts):
    admin, emp1, emp2 = accounts
    create_customer(emp1, "CUST-001", "Test customer", notes="Call next week")
    own = list_customers(emp1)
    other = list_customers(emp2)
    assert len(own) == 1
    assert own[0]["customer_ref"] == "CUST-001"
    assert other == []

def test_admin_can_assign_and_employee_cannot_reassign(accounts):
    admin, emp1, emp2 = accounts
    create_customer(admin, "CUST-002", "Customer", assigned_employee_code="EMP-01")
    with pytest.raises(PermissionError):
        update_customer(emp2, "CUST-002", "Follow-up")
    update_customer(admin, "CUST-002", "Onboarded", "EMP-02", "Completed")
    assert list_customers(emp2)[0]["customer_status"] == "Onboarded"

def test_duplicate_customer_reference_is_rejected(accounts):
    admin, emp1, emp2 = accounts
    create_customer(emp1, "CUST-003")
    with pytest.raises(ValueError):
        create_customer(emp1, "CUST-003")
