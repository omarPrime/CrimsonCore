from datetime import date
import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT_DIR, "code"))
sys.path.insert(0, os.path.join(ROOT_DIR, "database"))

import streamlit as st
from config import BLOOD_GROUPS, COMPATIBILITY, UNIT_STATUSES
from database import Database
from reports import export_stock_csv, read_recent_logs, stock_summary
from services import BloodBankService

st.set_page_config(page_title="CrimsonCore Blood Bank", layout="wide")

db = Database()
db.seed_sample_data()
svc = BloodBankService(db)


def feedback(ok, msg, refresh=False):
    if ok:
        st.success(msg)
        if refresh:
            st.rerun()
    else:
        st.error(msg)


st.sidebar.title("CrimsonCore")
st.sidebar.caption("Blood Bank Management")
page = st.sidebar.radio("Navigation", ("Overview", "Donors", "Blood Stock", "Requests"), label_visibility="collapsed")

if page == "Overview":
    st.title("Blood Bank Overview")
    summary = stock_summary(db)
    avail = svc.get_units(status="Available")
    pending = [r for r in svc.get_requests() if r["status"] == "Pending"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Available Units", len(avail))
    c2.metric("Available Volume", f"{sum(u['volume_ml'] for u in avail)} ml")
    c3.metric("Registered Donors", len(svc.get_donors()))
    c4.metric("Pending Requests", len(pending))

    low = [bg for bg, n in summary.items() if n < 2]
    if low:
        st.warning(f"Low stock (< 2 units): {', '.join(low)}")

    st.subheader("Available Units by Blood Group")
    st.bar_chart(summary, color="#B91C1C")

    c_exp, c_log = st.columns([1, 2])
    with c_exp:
        if st.button("Export Stock CSV"):
            ok, res = export_stock_csv(svc.get_units())
            if ok:
                with open(res, "rb") as f:
                    st.download_button("Download stock_report.csv", f, file_name="stock_report.csv", mime="text/csv")
            else:
                st.error(res)
    with c_log:
        recent = read_recent_logs()
        if recent:
            st.caption("Recent Activity")
            st.code(recent, language="text")

elif page == "Donors":
    st.title("Donor Directory")
    with st.expander("Register New Donor"):
        with st.form("add_donor", clear_on_submit=True):
            c1, c2 = st.columns(2)
            name = c1.text_input("Full Name")
            bg = c2.selectbox("Blood Group", BLOOD_GROUPS)
            phone = c1.text_input("Phone Number")
            age = c2.number_input("Age", 1, 100, 25)
            last_don = st.date_input("Last Donation Date", date.today())
            if st.form_submit_button("Save Donor"):
                feedback(*svc.add_donor(name, bg, phone, age, str(last_don)))

    donors = svc.get_donors(st.text_input("Search donors by name, phone, or blood group"))
    if not donors:
        st.info("No matching donors found.")
    else:
        st.dataframe(donors, use_container_width=True, hide_index=True)
        dmap = {f"#{d['id']} - {d['full_name']} ({d['blood_group']})": d for d in donors}
        sel = dmap[st.selectbox("Select Donor", list(dmap))]
        with st.form("edit_donor"):
            e1, e2 = st.columns(2)
            n_name = e1.text_input("Full Name", sel["full_name"])
            n_bg = e2.selectbox("Blood Group", BLOOD_GROUPS, index=BLOOD_GROUPS.index(sel["blood_group"]))
            n_phone = e1.text_input("Phone", sel["phone"])
            n_age = e2.number_input("Age", 1, 100, int(sel["age"]))
            b1, b2 = st.columns(2)
            if b1.form_submit_button("Update Donor"):
                feedback(*svc.update_donor(sel["id"], n_name, n_bg, n_phone, n_age), refresh=True)
            if b2.form_submit_button("Delete Donor"):
                feedback(*svc.delete_donor(sel["id"]), refresh=True)

elif page == "Blood Stock":
    st.title("Blood Unit Inventory")
    donor_opts = {"External / Walk-in": None, **{f"#{d['id']} - {d['full_name']} ({d['blood_group']})": d["id"] for d in svc.get_donors()}}

    with st.expander("Log Collected Blood Unit"):
        with st.form("add_unit", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            uid = c1.text_input("Unit ID (e.g. CC-1006)")
            d_pick = c2.selectbox("Donor", list(donor_opts))
            bg = c3.selectbox("Blood Group", BLOOD_GROUPS)
            vol = c1.number_input("Volume (ml)", 50, 700, 450, step=50)
            cdate = c2.date_input("Collection Date", date.today())
            if st.form_submit_button("Add Unit"):
                feedback(*svc.add_unit(uid, donor_opts[d_pick], bg, vol, cdate))

    f1, f2 = st.columns(2)
    units = svc.get_units(
        f1.selectbox("Filter by Blood Group", ("All",) + BLOOD_GROUPS),
        f2.selectbox("Filter by Status", ("All",) + UNIT_STATUSES),
    )
    if not units:
        st.info("No blood units match the selected filters.")
    else:
        st.dataframe(units, use_container_width=True, hide_index=True)
        target = st.selectbox("Select Unit ID", [u["unit_id"] for u in units])
        u1, u2, u3 = st.columns([2, 1, 1])
        new_st = u1.selectbox("New Status", UNIT_STATUSES)
        if u2.button("Update Status"):
            feedback(*svc.update_unit_status(target, new_st), refresh=True)
        if u3.button("Delete Unit"):
            feedback(*svc.delete_unit(target), refresh=True)

elif page == "Requests":
    st.title("Hospital Blood Requests")
    with st.expander("New Blood Request", expanded=True):
        with st.form("req_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            patient = c1.text_input("Patient Name")
            r_bg = c2.selectbox("Required Blood Group", BLOOD_GROUPS)
            needed = c1.number_input("Units Needed", 1, 20, 1)
            hosp = c2.text_input("Hospital / Ward")
            st.caption(f"Compatible donor groups for {r_bg}: {', '.join(COMPATIBILITY[r_bg])}")
            if st.form_submit_button("Submit Request"):
                feedback(*svc.create_request(patient, r_bg, needed, hosp))

    reqs = svc.get_requests()
    if not reqs:
        st.info("No blood requests recorded yet.")
    else:
        st.dataframe(reqs, use_container_width=True, hide_index=True)
        rmap = {f"#{r['req_id']} - {r['patient_name']} ({r['units_needed']}x {r['blood_group']}, {r['status']})": r for r in reqs}
        chosen = rmap[st.selectbox("Select Request", list(rmap))]
        a1, a2 = st.columns(2)
        if a1.button("Issue Compatible Blood"):
            feedback(*svc.issue_request(chosen["req_id"]), refresh=True)
        if a2.button("Delete Request"):
            feedback(*svc.delete_request(chosen["req_id"]), refresh=True)
