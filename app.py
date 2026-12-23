from datetime import date
import os
import streamlit as st
from db import BLOOD_GROUPS, COMPATIBILITY, UNIT_STATUSES, BloodBankDB

st.set_page_config(page_title="CrimsonCore Blood Bank", layout="wide")

st.markdown(
    """
    <style>
    .block-container { padding-top: 2rem; max-width: 1120px; }
    h1, h2, h3 { letter-spacing: -0.02em; }
    .stMetric { background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 10px; padding: 12px 16px; }
    </style>
    """,
    unsafe_allow_html=True,
)

db = BloodBankDB()
db.seed_sample_data()


def show_feedback(ok, msg):
    if ok:
        st.success(msg)
    else:
        st.error(msg)


st.sidebar.title("CrimsonCore")
st.sidebar.caption("Blood Bank Management")
page = st.sidebar.radio(
    "Navigation",
    ("Overview", "Donors", "Blood Stock", "Requests"),
    label_visibility="collapsed",
)

if page == "Overview":
    st.title("Blood Bank Overview")
    summary = db.stock_summary()
    all_units = db.get_units()
    available_units = [u for u in all_units if u["status"] == "Available"]
    total_ml = sum(u["volume_ml"] for u in available_units)
    pending_reqs = [r for r in db.get_requests() if r["status"] == "Pending"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Available Units", len(available_units))
    c2.metric("Available Volume", f"{total_ml} ml")
    c3.metric("Registered Donors", len(db.get_donors()))
    c4.metric("Pending Requests", len(pending_reqs))

    low_groups = [bg for bg, count in summary.items() if count < 2]
    if low_groups:
        st.warning(f"Low stock (< 2 units): {', '.join(low_groups)}")

    st.subheader("Available Units by Blood Group")
    st.bar_chart(summary, color="#B91C1C")

    col_export, col_log = st.columns([1, 2])
    with col_export:
        if st.button("Export Stock CSV"):
            ok, res = db.export_stock_csv()
            if ok:
                with open(res, "rb") as f:
                    st.download_button("Download stock_report.csv", f, file_name="stock_report.csv", mime="text/csv")
            else:
                st.error(res)

    with col_log:
        if os.path.exists("activity.log"):
            with open("activity.log", "r", encoding="utf-8") as f:
                recent = f.readlines()[-6:]
            if recent:
                st.caption("Recent Activity")
                st.code("".join(recent).strip(), language="text")

elif page == "Donors":
    st.title("Donor Directory")

    with st.expander("Register New Donor", expanded=False):
        with st.form("add_donor_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            name = c1.text_input("Full Name")
            blood_group = c2.selectbox("Blood Group", BLOOD_GROUPS)
            phone = c1.text_input("Phone Number")
            age = c2.number_input("Age", min_value=1, max_value=100, value=25)
            last_don = st.date_input("Last Donation Date", value=date.today())
            if st.form_submit_button("Save Donor"):
                ok, msg = db.add_donor(name, blood_group, phone, age, str(last_don))
                show_feedback(ok, msg)

    search_text = st.text_input("Search donors by name, phone, or blood group")
    donors = db.get_donors(search_text)

    if donors:
        st.dataframe(donors, use_container_width=True, hide_index=True)

        st.subheader("Update or Remove Donor")
        donor_map = {f"#{d['id']} - {d['full_name']} ({d['blood_group']})": d for d in donors}
        selected_label = st.selectbox("Select Donor", list(donor_map.keys()))
        selected = donor_map[selected_label]

        with st.form("edit_donor_form"):
            e1, e2 = st.columns(2)
            new_name = e1.text_input("Full Name", value=selected["full_name"])
            new_bg = e2.selectbox("Blood Group", BLOOD_GROUPS, index=BLOOD_GROUPS.index(selected["blood_group"]))
            new_phone = e1.text_input("Phone", value=selected["phone"])
            new_age = e2.number_input("Age", min_value=1, max_value=100, value=int(selected["age"]))

            b1, b2 = st.columns(2)
            if b1.form_submit_button("Update Donor"):
                ok, msg = db.update_donor(selected["id"], new_name, new_bg, new_phone, new_age)
                show_feedback(ok, msg)
                if ok:
                    st.rerun()
            if b2.form_submit_button("Delete Donor"):
                ok, msg = db.delete_donor(selected["id"])
                show_feedback(ok, msg)
                if ok:
                    st.rerun()
    else:
        st.info("No matching donors found.")

elif page == "Blood Stock":
    st.title("Blood Unit Inventory")

    donors = db.get_donors()
    donor_options = {"External / Walk-in": None}
    for d in donors:
        donor_options[f"#{d['id']} - {d['full_name']} ({d['blood_group']})"] = d["id"]

    with st.expander("Log Collected Blood Unit", expanded=False):
        with st.form("add_unit_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            unit_id = c1.text_input("Unit ID (e.g. CC-1006)")
            donor_choice = c2.selectbox("Donor", list(donor_options.keys()))
            bg = c3.selectbox("Blood Group", BLOOD_GROUPS)
            vol = c1.number_input("Volume (ml)", min_value=50, max_value=700, value=450, step=50)
            col_date = c2.date_input("Collection Date", value=date.today())
            if st.form_submit_button("Add Unit"):
                ok, msg = db.add_unit(unit_id, donor_options[donor_choice], bg, vol, col_date)
                show_feedback(ok, msg)

    f1, f2 = st.columns(2)
    bg_filter = f1.selectbox("Filter by Blood Group", ("All",) + BLOOD_GROUPS)
    status_filter = f2.selectbox("Filter by Status", ("All",) + UNIT_STATUSES)

    units = db.get_units(bg_filter, status_filter)
    if units:
        st.dataframe(units, use_container_width=True, hide_index=True)

        st.subheader("Manage Unit")
        unit_ids = [u["unit_id"] for u in units]
        target_id = st.selectbox("Select Unit ID", unit_ids)
        u1, u2, u3 = st.columns([2, 1, 1])
        new_status = u1.selectbox("New Status", UNIT_STATUSES)
        if u2.button("Update Status"):
            ok, msg = db.update_unit_status(target_id, new_status)
            show_feedback(ok, msg)
            if ok:
                st.rerun()
        if u3.button("Delete Unit"):
            ok, msg = db.delete_unit(target_id)
            show_feedback(ok, msg)
            if ok:
                st.rerun()
    else:
        st.info("No blood units match the selected filters.")

elif page == "Requests":
    st.title("Hospital Blood Requests")

    with st.expander("New Blood Request", expanded=True):
        with st.form("request_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            patient = c1.text_input("Patient Name")
            req_bg = c2.selectbox("Required Blood Group", BLOOD_GROUPS)
            units_needed = c1.number_input("Units Needed", min_value=1, max_value=20, value=1)
            hospital = c2.text_input("Hospital / Ward")
            st.caption(f"Compatible donor groups for {req_bg}: {', '.join(COMPATIBILITY[req_bg])}")
            if st.form_submit_button("Submit Request"):
                ok, msg = db.create_request(patient, req_bg, units_needed, hospital)
                show_feedback(ok, msg)

    requests = db.get_requests()
    if requests:
        st.dataframe(requests, use_container_width=True, hide_index=True)

        req_map = {f"#{r['req_id']} - {r['patient_name']} ({r['units_needed']}x {r['blood_group']}, {r['status']})": r for r in requests}
        chosen_req = req_map[st.selectbox("Select Request", list(req_map.keys()))]

        a1, a2 = st.columns(2)
        if a1.button("Issue Compatible Blood"):
            ok, msg = db.issue_request(chosen_req["req_id"])
            show_feedback(ok, msg)
            if ok:
                st.rerun()
        if a2.button("Delete Request"):
            ok, msg = db.delete_request(chosen_req["req_id"])
            show_feedback(ok, msg)
            if ok:
                st.rerun()
    else:
        st.info("No blood requests recorded yet.")
