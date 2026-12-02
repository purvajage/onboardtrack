import streamlit as st
import plotly.express as px

from src.ui import apply_design, show_header, show_login, section_heading
from src.database import init_db
from src.customer_management import (ensure_customer_table, create_customer, list_customers, update_customer, customer_interactions)
from src.targets import (ensure_target_tables, employee_call_count, assign_target, list_targets, get_notifications, mark_notifications_read)
from src.authentication import (
    authenticate_user, count_admins, get_active_user,
    create_user, list_users, set_user_active,
    reset_user_password, change_own_password,
)
from src.importers import import_call_file, import_onboarding_file
from src.analytics import (
    dashboard_metrics, employee_summary, call_situation_summary,
    employee_situation_summary, funnel_summary,
    onboarding_blocker_summary, onboarding_stage_summary,
    contact_status_summary, followup_summary, overdue_followups,
    daily_call_trend, call_type_trend, unclassified_remarks,
    repeat_situation_summary, update_classification,
    employee_call_summary, employee_call_history,
    employee_situation_breakdown, employee_daily_trend,
    employee_followups, add_employee_call,
)

# Page configuration must happen before any Streamlit UI is rendered.
apply_design()
init_db()
ensure_customer_table()
ensure_target_tables()

if "user" not in st.session_state:
    st.session_state.user = None

show_header()

# First-run setup: the first admin is created through the terminal.
if count_admins() == 0:
    st.warning("No administrator account exists yet.")
    st.write("Run this command from the project directory:")
    st.code("python setup_admin.py", language="bash")
    st.info("Create the first admin, then refresh this page.")
    st.stop()

# Login.
if st.session_state.user is None:
    submitted, username, password = show_login()
    if submitted:
        account = authenticate_user(username, password)
        if account:
            st.session_state.user = account
            st.rerun()
        st.error("Invalid username/password, or the account is disabled.")
    st.stop()

# Re-check account status on every rerun. Disabled accounts are logged out.
user = get_active_user(st.session_state.user["user_id"])
if user is None:
    st.session_state.user = None
    st.error("Your account is disabled or no longer exists. Contact an administrator.")
    st.stop()
st.session_state.user = user

# Sidebar.
with st.sidebar:
    st.markdown("### OnboardTrack")
    st.write(f"**{user['username']}**")
    st.caption(f"Role: {user['role'].title()}")
    if user["role"] == "employee":
        st.caption(f"Employee: {user.get('employee_name') or user.get('employee_code')}")
        unread_count = len(get_notifications(user["user_id"], unread_only=True))
        if unread_count:
            st.warning(f"🔔 {unread_count} unread notification(s) — see My Targets & Notifications")
    st.divider()
    if st.button("Logout", use_container_width=True):
        st.session_state.user = None
        st.rerun()

    with st.expander("Change my password"):
        with st.form("change_password_form", clear_on_submit=True):
            current_password = st.text_input("Current password", type="password")
            new_password = st.text_input("New password (10+ characters)", type="password")
            confirm_password = st.text_input("Confirm new password", type="password")
            change_submitted = st.form_submit_button("Update password")
        if change_submitted:
            if new_password != confirm_password:
                st.error("New passwords do not match.")
            else:
                try:
                    change_own_password(
                        user["user_id"], current_password, new_password
                    )
                    st.success("Password updated. Please log in again.")
                    st.session_state.user = None
                    st.rerun()
                except (ValueError, PermissionError) as exc:
                    st.error(str(exc))

# ADMIN AREA.
if user["role"] == "admin":
    section_heading("Operations Overview", "A clear view of calling activity, customer situations and onboarding progress.")
    st.warning(
        "Privacy: use only data you are authorised to process. "
        "Do not publish identifiable customer data or real employee records."
    )

    # Create employee accounts.
    with st.expander("＋ Create Employee Account", expanded=False):
        st.write("Only an active administrator can create employee accounts.")
        with st.form("create_employee_form", clear_on_submit=True):
            employee_name = st.text_input("Employee name")
            employee_code = st.text_input("Employee ID / code")
            new_username = st.text_input("Login username")
            new_password = st.text_input("Temporary password (10+ characters)", type="password")
            create_submitted = st.form_submit_button("Create employee", type="primary")
        if create_submitted:
            try:
                if not employee_name.strip() or not employee_code.strip():
                    raise ValueError("Employee name and ID are required.")
                account_id = create_user(
                    username=new_username,
                    password=new_password,
                    role="employee",
                    employee_code=employee_code,
                    employee_name=employee_name,
                    created_by=user["user_id"],
                )
                st.success(f"Employee account created. Account ID: {account_id}")
            except (ValueError, PermissionError) as exc:
                st.error(str(exc))

    # Manage accounts: view, enable/disable, reset password.
    with st.expander("Manage Accounts", expanded=False):
        try:
            accounts = list_users(user["user_id"])
            if accounts:
                st.dataframe(accounts, use_container_width=True, hide_index=True)
                account_map = {
                    f"{a['username']} | {a['role']} | ID {a['user_id']}": a
                    for a in accounts
                }
                chosen_label = st.selectbox("Select account", list(account_map))
                chosen = account_map[chosen_label]

                if chosen["user_id"] == user["user_id"]:
                    st.caption("You cannot disable your own currently signed-in account.")
                elif chosen["is_active"]:
                    if st.button("Disable selected account"):
                        set_user_active(user["user_id"], chosen["user_id"], False)
                        st.success("Account disabled.")
                        st.rerun()
                else:
                    if st.button("Enable selected account"):
                        set_user_active(user["user_id"], chosen["user_id"], True)
                        st.success("Account enabled.")
                        st.rerun()

                st.markdown("#### Reset account password")
                with st.form("admin_reset_password_form", clear_on_submit=True):
                    reset_password = st.text_input(
                        "New temporary password (10+ characters)", type="password"
                    )
                    reset_confirm = st.text_input("Confirm temporary password", type="password")
                    reset_submitted = st.form_submit_button("Reset selected account password")
                if reset_submitted:
                    if reset_password != reset_confirm:
                        st.error("Passwords do not match.")
                    else:
                        try:
                            reset_user_password(
                                user["user_id"], chosen["user_id"], reset_password
                            )
                            st.success("Password reset successfully.")
                        except (ValueError, PermissionError) as exc:
                            st.error(str(exc))
            else:
                st.info("No user accounts found.")
        except PermissionError as exc:
            st.error(str(exc))

    # Customer directory and interaction history.
    with st.expander("👥 Customer Management", expanded=False):
        st.caption("Create customer profiles using approved reference codes. Avoid storing PAN, Aadhaar, phone numbers or other sensitive identifiers.")
        admin_accounts = list_users(user["user_id"])
        employee_accounts = [a for a in admin_accounts if a.get("role") == "employee" and a.get("is_active")]
        employee_options = {"Unassigned": ""}
        employee_options.update({
            f"{a.get('employee_name') or a['username']} ({a.get('employee_code') or 'no code'})": a.get("employee_code") or ""
            for a in employee_accounts
        })
        with st.form("admin_create_customer_form", clear_on_submit=True):
            st.markdown("**Create customer profile**")
            cr1, cr2 = st.columns(2)
            with cr1:
                new_customer_ref = st.text_input("Customer reference *")
                new_customer_label = st.text_input("Display label (optional)")
            with cr2:
                new_customer_status = st.selectbox("Status", ["Active", "Follow-up", "Onboarded", "Inactive"])
                new_customer_owner_label = st.selectbox("Assign employee", list(employee_options))
            new_customer_notes = st.text_area("Notes (optional)")
            create_customer_submit = st.form_submit_button("Create customer", type="primary")
        if create_customer_submit:
            try:
                create_customer(user["user_id"], new_customer_ref, new_customer_label,
                                new_customer_status, employee_options[new_customer_owner_label],
                                new_customer_notes)
                st.success("Customer profile created.")
                st.rerun()
            except (ValueError, PermissionError) as exc:
                st.error(str(exc))

        customer_search = st.text_input("Search customer reference or label", key="admin_customer_search")
        customer_rows = list_customers(user["user_id"], customer_search)
        if customer_rows:
            st.dataframe(customer_rows, use_container_width=True, hide_index=True)
            customer_choices = {f"{c['customer_ref']} — {c.get('customer_label') or 'No label'}": c for c in customer_rows}
            selected_customer = st.selectbox("Select customer to manage", list(customer_choices), key="admin_customer_select")
            selected = customer_choices[selected_customer]
            with st.form("admin_update_customer_form"):
                status_value = st.selectbox("Update status", ["Active", "Follow-up", "Onboarded", "Inactive"],
                                            index=["Active", "Follow-up", "Onboarded", "Inactive"].index(selected["customer_status"]))
                current_owner = selected.get("assigned_employee_code") or ""
                owner_labels = list(employee_options)
                owner_index = next((i for i, label in enumerate(owner_labels) if employee_options[label] == current_owner), 0)
                owner_value = st.selectbox("Assigned employee", owner_labels, index=owner_index)
                notes_value = st.text_area("Notes", value=selected.get("notes") or "")
                update_submit = st.form_submit_button("Save customer changes")
            if update_submit:
                try:
                    update_customer(user["user_id"], selected["customer_ref"], status_value,
                                    employee_options[owner_value], notes_value)
                    st.success("Customer profile updated.")
                    st.rerun()
                except (ValueError, PermissionError) as exc:
                    st.error(str(exc))
            st.markdown("**Customer interaction timeline**")
            history = customer_interactions(user["user_id"], selected["customer_ref"])
            if history:
                st.dataframe(history, use_container_width=True, hide_index=True)
            else:
                st.info("No calls have been linked to this customer reference yet.")
        else:
            st.info("No customer profiles match this search.")

    # Import data.
    with st.expander("Import Analytics Data", expanded=False):
        st.caption("Upload your Digital NT60 JSON export or tab-separated calling file. Onboarding data must be CSV.")
        upload_left, upload_right = st.columns(2)
        with upload_left:
            st.markdown("**☎️ Call tracking data**")
            call_file = st.file_uploader("JSON / JSONL / TXT / TSV", type=["txt", "tsv", "json", "jsonl"], key="call_upload")
            st.caption("Supports the Digital NT60 JSON export structure.")
        with upload_right:
            st.markdown("**🗂️ Customer onboarding data**")
            onboarding_file = st.file_uploader("CSV file", type=["csv"], key="onboarding_upload")
            st.caption("CSV columns are validated before import.")
        if st.button("Import selected file(s)", type="primary"):
            if call_file is None and onboarding_file is None:
                st.info("Select at least one file.")
            else:
                try:
                    if call_file is not None:
                        call_file.seek(0)
                        imported_calls = import_call_file(call_file)
                        st.success(f"Successfully imported {imported_calls:,} calling records from {call_file.name}.")
                    if onboarding_file is not None:
                        onboarding_file.seek(0)
                        imported_onboarding = import_onboarding_file(onboarding_file)
                        st.success(f"Successfully imported {imported_onboarding:,} onboarding records from {onboarding_file.name}.")
                except Exception as exc:
                    st.error(f"Import failed: {exc}")

    st.divider()

    admin_call_tab, admin_onboard_tab, admin_target_tab = st.tabs(["☎️ Calling Analytics", "🗂️ Onboarding Analytics", "🎯 Employee Targets"])

    with admin_call_tab:
        # Calling analytics.
        section_heading("Calling Analytics", "Understand call volumes, outcomes and customer situations across the team.")
        calls = call_situation_summary()
        if calls.empty:
            st.info("No call records have been imported yet.")
        else:
            st.plotly_chart(
                px.bar(calls, x="Situation", y="Records", title="Call activity by situation"),
                use_container_width=True,
            )
            st.dataframe(calls, use_container_width=True, hide_index=True)

        employee_calls = employee_summary()
        if not employee_calls.empty:
            st.subheader("Employee Calling Activity")
            st.dataframe(employee_calls, use_container_width=True, hide_index=True)
            st.plotly_chart(
                px.bar(employee_calls, x="Employee", y="Call_Records", color="Employee",
                       text="Call_Records", title="Calling activity by employee"),
                use_container_width=True,
            )

        employee_situations = employee_situation_summary()
        if not employee_situations.empty:
            st.subheader("Situation-wise Employee Comparison")
            st.dataframe(employee_situations, use_container_width=True, hide_index=True)
            st.plotly_chart(
                px.bar(employee_situations, x="Employee", y="Records", color="Situation",
                       barmode="group", title="Customer situations handled by each employee"),
                use_container_width=True,
            )


        # Advanced calling analytics.
        section_heading("Advanced Calling Analytics", "Explore employee-level patterns, follow-up priorities and classification quality.")

        # Daily activity trend and new-vs-follow-up trend.
        trend = daily_call_trend()
        type_trend = call_type_trend()
        trend_left, trend_right = st.columns(2)
        with trend_left:
            st.subheader("Daily Calling Trend")
            if trend.empty:
                st.info("No valid call dates available for trend analysis.")
            else:
                st.plotly_chart(
                    px.line(trend, x="Call_Date", y="Records", markers=True,
                            title="Daily calling records"),
                    use_container_width=True,
                )
        with trend_right:
            st.subheader("New Calls vs Follow-ups")
            if type_trend.empty:
                st.info("No dated call records available.")
            else:
                type_long = type_trend.melt(
                    id_vars=["Call_Date"],
                    value_vars=["New_Calls", "Follow_ups"],
                    var_name="Call_Type",
                    value_name="Records",
                )
                st.plotly_chart(
                    px.line(type_long, x="Call_Date", y="Records",
                            color="Call_Type", markers=True,
                            title="New call and follow-up trend"),
                    use_container_width=True,
                )

        # Contact status distribution.
        st.subheader("Contact Status")
        contact_status = contact_status_summary()
        if not contact_status.empty:
            st.plotly_chart(
                px.bar(contact_status, x="Status", y="Records",
                       title="Spoken, not spoken, busy and other contact statuses"),
                use_container_width=True,
            )
            st.dataframe(contact_status, use_container_width=True, hide_index=True)

        # Follow-up status and overdue detection.
        st.subheader("Follow-up Analysis")
        followup_metrics = followup_summary()
        f1, f2, f3, f4 = st.columns(4)
        f1.metric("Follow-up records", int(followup_metrics.get("Followup_Records", 0)))
        f2.metric("Overdue", int(followup_metrics.get("Overdue", 0)))
        f3.metric("Due today", int(followup_metrics.get("Due_Today", 0)))
        f4.metric("Upcoming", int(followup_metrics.get("Upcoming", 0)))
        overdue = overdue_followups()
        if not overdue.empty:
            st.warning("Follow-ups below have a due date before today and are still flagged as required.")
            st.dataframe(overdue, use_container_width=True, hide_index=True)
        else:
            st.success("No overdue follow-ups found in the imported records.")

        # Employee x situation heatmap: volume only, not a performance score.
        st.subheader("Employee-wise Situation Heatmap")
        st.caption("Shows record counts by employee and situation. Higher counts are not automatically better or worse performance.")
        heatmap_data = employee_situation_summary()
        if not heatmap_data.empty:
            pivot = heatmap_data.pivot_table(
                index="Employee", columns="Situation", values="Records",
                aggfunc="sum", fill_value=0
            )
            st.plotly_chart(
                px.imshow(
                    pivot,
                    labels=dict(x="Situation", y="Employee", color="Records"),
                    aspect="auto",
                    title="Call record volume by employee and situation",
                ),
                use_container_width=True,
            )

        # Repeat situation patterns for contextual review.
        st.subheader("Repeat Situation Analysis")
        repeat_data = repeat_situation_summary()
        if not repeat_data.empty:
            st.dataframe(repeat_data, use_container_width=True, hide_index=True)

        # Manual classification correction by an administrator.
        st.subheader("Remark Classification Review")
        review_data = unclassified_remarks()
        if review_data.empty:
            st.success("No unclassified remarks currently require review.")
        else:
            st.caption("Review the original remark, then correct its situation. The original remark remains unchanged.")
            st.dataframe(review_data, use_container_width=True, hide_index=True)
            record_options = {
                f"Record {int(row.Record_ID)} — {str(row.Original_Remark)[:75]}":
                    int(row.Record_ID)
                for row in review_data.itertuples(index=False)
            }
            with st.form("classification_correction_form"):
                chosen_record_label = st.selectbox(
                    "Select record to correct", list(record_options.keys())
                )
                correction_options = [
                    "Already Started", "Not Interested", "Funds Not Available",
                    "Language Barrier", "Interested – Start Later",
                    "Unable to Connect", "Special / Internal Case", "Needs Review",
                ]
                corrected_situation = st.selectbox(
                    "Correct situation", correction_options
                )
                correction_submitted = st.form_submit_button("Save classification correction")
            if correction_submitted:
                try:
                    update_classification(
                        user["user_id"],
                        record_options[chosen_record_label],
                        corrected_situation,
                    )
                    st.success("Classification correction saved.")
                    st.rerun()
                except (ValueError, PermissionError) as exc:
                    st.error(str(exc))


    with admin_onboard_tab:
        # Onboarding analytics.
        section_heading("Onboarding Analytics", "Monitor onboarding stages and identify process verification blockers.")
        situations = funnel_summary()
        blockers = onboarding_blocker_summary()
        stage_detail = onboarding_stage_summary()
        left, right = st.columns(2)

        with left:
            st.subheader("Onboarding Situation")
            if situations.empty:
                st.info("No onboarding records imported yet.")
            else:
                st.plotly_chart(
                    px.bar(situations, x="Situation", y="Records", title="Onboarding by situation"),
                    use_container_width=True,
                )
                st.dataframe(situations, use_container_width=True, hide_index=True)

        with right:
            st.subheader("Verification and Process Blockers")
            if blockers.empty:
                st.info("No onboarding blocker data available.")
            else:
                st.plotly_chart(
                    px.bar(blockers, x="Blocker", y="Records", title="Pending verification checks"),
                    use_container_width=True,
                )
                st.dataframe(blockers, use_container_width=True, hide_index=True)

        st.subheader("Funnel Stage and Platform Breakdown")
        if stage_detail.empty:
            st.info("No funnel-stage data available.")
        else:
            st.dataframe(stage_detail, use_container_width=True, hide_index=True)

        st.caption(
            "A single onboarding record can have multiple pending checks; "
            "blocker counts overlap and should not be added together."
        )

    with admin_target_tab:
        section_heading("Employee Call Targets", "Review an employee's recorded call volume, then assign a call target and deadline.")
        active_employees = [a for a in list_users(user["user_id"]) if a.get("role") == "employee" and a.get("is_active")]
        if not active_employees:
            st.info("Create and activate an employee account before assigning a target.")
        else:
            emp_map = {f"{a.get('employee_name') or a['username']} ({a.get('employee_code') or 'No employee ID'})": a for a in active_employees}
            selected_emp_label = st.selectbox("Select employee", list(emp_map), key="target_employee_select")
            selected_emp = emp_map[selected_emp_label]
            period = st.selectbox("Call count period", ["All time", "Last 7 days", "This month", "Custom dates"], key="target_count_period")
            from datetime import date, timedelta
            today = date.today()
            if period == "Last 7 days":
                count_start, count_end = today - timedelta(days=6), today
            elif period == "This month":
                count_start, count_end = today.replace(day=1), today
            elif period == "Custom dates":
                dc1, dc2 = st.columns(2)
                with dc1: count_start = st.date_input("Count from", value=today.replace(day=1), key="target_count_from")
                with dc2: count_end = st.date_input("Count through", value=today, key="target_count_to")
                if count_end < count_start:
                    st.error("End date must be on or after start date.")
                    count_end = count_start
            else:
                count_start = count_end = None
            selected_count = employee_call_count(selected_emp["user_id"], count_start, count_end)
            st.metric("Calls made in selected period", selected_count)
            st.caption("Call count uses calling records only. Onboarding records are not included.")
            with st.form("assign_call_target_form", clear_on_submit=True):
                t1, t2, t3 = st.columns(3)
                with t1: target_calls = st.number_input("Target number of calls", min_value=1, max_value=100000, value=100, step=5)
                with t2: target_start = st.date_input("Target start date", value=today, key="target_start_date")
                with t3: target_due = st.date_input("Complete by", value=today + timedelta(days=7), key="target_due_date")
                assign_submitted = st.form_submit_button("Assign target and notify employee", type="primary")
            if assign_submitted:
                try:
                    target_id = assign_target(user["user_id"], selected_emp["user_id"], target_calls, target_start, target_due)
                    st.success(f"Target #{target_id} assigned. An in-app notification is now available to the employee.")
                    st.rerun()
                except (ValueError, PermissionError) as exc:
                    st.error(str(exc))
        st.subheader("Assigned target history")
        target_rows = list_targets(actor_id=user["user_id"])
        if target_rows:
            import pandas as pd
            target_view = pd.DataFrame([{ "Employee": r.get("employee_name") or r.get("username"), "Target Calls": r["target_calls"], "Completed Calls": r["completed_calls"], "Remaining": r["remaining_calls"], "Progress %": r["progress_pct"], "Start": r["start_date"], "Deadline": r["due_date"], "Active": "Yes" if r["is_active"] else "No" } for r in target_rows])
            st.dataframe(target_view, use_container_width=True, hide_index=True)
        else:
            st.info("No targets have been assigned yet.")

# EMPLOYEE AREA.
elif user["role"] == "employee":
    from datetime import date
    name = user.get("employee_name") or user["username"]
    employee_code = user.get("employee_code") or ""
    section_heading(f"Welcome, {name}", "Your personal calling workspace — record interactions and track your own activity.")
    st.caption(f"Employee ID: {employee_code or 'Not assigned'}")

    tab_overview, tab_add, tab_history, tab_customers, tab_targets = st.tabs(
        ["📊 My Overview", "＋ Add Call", "🗂️ My Calls & Follow-ups", "👥 My Customers", "🎯 My Targets & Notifications"]
    )

    with tab_overview:
        personal_metrics = employee_call_summary(user["user_id"], employee_code)
        metric_cols = st.columns(5)
        for col, (label, value) in zip(metric_cols, personal_metrics.items()):
            col.metric(label, value)

        personal_situations = employee_situation_breakdown(user["user_id"], employee_code)
        personal_trend = employee_daily_trend(user["user_id"], employee_code)
        chart_left, chart_right = st.columns(2)
        with chart_left:
            st.subheader("My customer situations")
            if personal_situations.empty:
                st.info("Your call situation analytics will appear after calls are recorded or imported for your employee ID.")
            else:
                st.plotly_chart(
                    px.pie(personal_situations, names="Situation", values="Records",
                           hole=0.58, title="My situation distribution"),
                    use_container_width=True,
                )
        with chart_right:
            st.subheader("My daily calling activity")
            if personal_trend.empty:
                st.info("No dated calls are available for your account yet.")
            else:
                st.plotly_chart(
                    px.line(personal_trend, x="Call_Date", y="Records",
                            markers=True, title="Calls recorded per day"),
                    use_container_width=True,
                )
        st.caption("These charts describe recorded activity and customer situations; they are not employee quality scores.")

    with tab_add:
        st.subheader("Record a customer interaction")
        st.caption("Enter only an approved customer reference. Do not enter PAN, Aadhaar, phone numbers or other sensitive identifiers in remarks.")
        with st.form("employee_add_call_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                call_date = st.date_input("Call date", value=date.today())
                call_type = st.selectbox("Call type", ["New Call", "Follow-up Call"])
                customer_ref = st.text_input("Customer reference (optional)")
                st.caption("Create the customer profile in My Customers first to build a customer interaction timeline.")
                issue_category = st.selectbox(
                    "Issue / interaction category",
                    ["KYC Verification", "Profile Verification", "Document Submission",
                     "Account Activation", "Application Status", "Technical Issue",
                     "General Query", "Other"]
                )
                call_duration = st.number_input("Call duration (minutes)", min_value=0.0, max_value=600.0, value=0.0, step=1.0)
            with c2:
                contact_status = st.selectbox(
                    "Contact status",
                    ["Spoken", "Not Spoken", "Busy", "Not Reachable",
                     "No Answer", "Callback Required"]
                )
                onboarding_stage = st.selectbox(
                    "Onboarding stage",
                    ["Registration", "Document Collection", "KYC Verification",
                     "Profile Verification", "Account Activation", "Completed", "Not Applicable"]
                )
                followup_required = st.checkbox("Follow-up required?")
                followup_date = st.date_input("Follow-up date", value=date.today()) if followup_required else None
            remarks = st.text_area("Call remarks", placeholder="Summarise the interaction and outcome...", height=110)
            save_call = st.form_submit_button("Save call record", type="primary", use_container_width=True)

        if save_call:
            try:
                new_call_id = add_employee_call(
                    user["user_id"],
                    {
                        "activity_date": call_date.isoformat(),
                        "call_type": call_type,
                        "customer_ref": customer_ref,
                        "issue_category": issue_category,
                        "call_duration_min": call_duration,
                        "contact_status": contact_status,
                        "onboarding_stage": onboarding_stage,
                        "follow_up_required": followup_required,
                        "follow_up_date": followup_date.isoformat() if followup_date else None,
                        "remarks": remarks,
                    },
                )
                st.success(f"Call record #{new_call_id} saved successfully.")
                st.rerun()
            except (ValueError, PermissionError) as exc:
                st.error(str(exc))

    with tab_history:
        st.subheader("My call history")
        history = employee_call_history(user["user_id"], employee_code)
        if history.empty:
            st.info("No call records are linked to your employee account yet.")
        else:
            st.dataframe(history, use_container_width=True, hide_index=True)
        st.subheader("My follow-ups")
        my_followups = employee_followups(user["user_id"], employee_code)
        if my_followups.empty:
            st.info("No follow-ups are currently marked as required.")
        else:
            st.dataframe(my_followups, use_container_width=True, hide_index=True)

    with tab_customers:
        st.subheader("My Customer Directory")
        st.caption("Create and manage customer profiles assigned to your employee ID. Use approved reference codes only.")
        with st.form("employee_create_customer_form", clear_on_submit=True):
            ec1, ec2 = st.columns(2)
            with ec1:
                employee_customer_ref = st.text_input("Customer reference *", key="emp_customer_ref")
                employee_customer_label = st.text_input("Display label (optional)", key="emp_customer_label")
            with ec2:
                employee_customer_status = st.selectbox("Customer status", ["Active", "Follow-up", "Onboarded", "Inactive"], key="emp_customer_status")
            employee_customer_notes = st.text_area("Notes (optional)", key="emp_customer_notes")
            employee_customer_submit = st.form_submit_button("Create my customer", type="primary")
        if employee_customer_submit:
            try:
                create_customer(user["user_id"], employee_customer_ref, employee_customer_label,
                                employee_customer_status, notes=employee_customer_notes)
                st.success("Customer profile created.")
                st.rerun()
            except (ValueError, PermissionError) as exc:
                st.error(str(exc))
        my_customer_rows = list_customers(user["user_id"])
        if my_customer_rows:
            st.dataframe(my_customer_rows, use_container_width=True, hide_index=True)
            my_customer_map = {f"{c['customer_ref']} — {c.get('customer_label') or 'No label'}": c for c in my_customer_rows}
            my_selected_label = st.selectbox("View customer", list(my_customer_map), key="my_customer_timeline_select")
            my_selected = my_customer_map[my_selected_label]
            with st.form("employee_update_customer_form"):
                my_status = st.selectbox("Customer status", ["Active", "Follow-up", "Onboarded", "Inactive"],
                                         index=["Active", "Follow-up", "Onboarded", "Inactive"].index(my_selected["customer_status"]))
                my_notes = st.text_area("Notes", value=my_selected.get("notes") or "")
                my_update = st.form_submit_button("Update my customer")
            if my_update:
                try:
                    update_customer(user["user_id"], my_selected["customer_ref"], my_status, notes=my_notes)
                    st.success("Customer updated.")
                    st.rerun()
                except (ValueError, PermissionError) as exc:
                    st.error(str(exc))
            st.markdown("**Interaction history**")
            my_history = customer_interactions(user["user_id"], my_selected["customer_ref"])
            if my_history:
                st.dataframe(my_history, use_container_width=True, hide_index=True)
            else:
                st.info("No calls linked to this customer reference yet.")
        else:
            st.info("You have not created or been assigned any customer profiles yet.")


    with tab_targets:
        section_heading("My Targets & Notifications", "See targets assigned by your administrator and track your progress.")
        notices = get_notifications(user["user_id"], unread_only=True)
        if notices:
            st.info(f"You have {len(notices)} unread notification(s).")
            for notice in notices:
                st.markdown(f"**{notice['title']}** — {notice['message']}  ")
                st.caption(f"Received: {notice['created_at']}")
            if st.button("Mark notifications as read"):
                mark_notifications_read(user["user_id"])
                st.rerun()
        else:
            st.caption("No unread notifications.")
        st.subheader("My assigned targets")
        my_targets = list_targets(employee_user_id=user["user_id"])
        if not my_targets:
            st.info("Your administrator has not assigned a call target yet.")
        else:
            for target in my_targets:
                st.markdown(f"**Target: {target['target_calls']} calls** · Deadline: **{target['due_date']}**")
                m1, m2, m3 = st.columns(3)
                m1.metric("Completed", target["completed_calls"])
                m2.metric("Remaining", target["remaining_calls"])
                m3.metric("Progress", f"{target['progress_pct']}%")
                st.progress(target["progress_pct"] / 100)
                if target["is_active"]:
                    st.caption(f"Period: {target['start_date']} to {target['due_date']} · Active target")
                else:
                    st.caption(f"Period: {target['start_date']} to {target['due_date']} · Previous target")
        st.subheader("Notification history")
        all_notices = get_notifications(user["user_id"], unread_only=False)
        if all_notices:
            st.dataframe(all_notices, use_container_width=True, hide_index=True)
        else:
            st.caption("No notifications yet.")


else:
    st.error("Unknown account role. Contact your administrator.")
