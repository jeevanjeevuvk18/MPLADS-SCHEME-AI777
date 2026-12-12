import json
import pandas as pd
import plotly.express as px
import streamlit as st
import analytics, database
from auth_backend import client, sidebar
from header import render_header
from photos import show

st.set_page_config(page_title="MPLADS Intelligence", layout="wide")
st.markdown("""<style>h1,h2,h3{font-family:Georgia,serif;border-bottom:2px solid #D6B56D}
[data-testid=stMetric]{background:#fff;border-left:4px solid #D6B56D;padding:8px 12px;border-radius:8px}
[data-testid=stSidebar]{background:#EAEDE7}
[data-testid=stImage] img{aspect-ratio:4/3;object-fit:cover;border-radius:10px;border:2px solid #D6B56D}
</style>""", unsafe_allow_html=True)

try:
    URLS = json.loads((A / "photos.json").read_text())
except Exception:
    URLS = {}


def photo(key):
    """Local file assets/<key>.* first, otherwise a URL from assets/photos.json."""
    p = next(iter(A.glob(key + ".*")), None)
    return str(p) if p else (URLS.get(key) or None)


db = client()
user = sidebar(db)
role = user["role"] if user else "public"
staff = role in ("admin", "officer", "dept_officer")
render_header()
full, source = database.projects(db)
full = analytics.risk(full)
today = pd.Timestamp.today().normalize()
GREEN = ["#173D32", "#D6B56D", "#6B8F71", "#B5562B"]
LEADERS = [("Siddaramaiah", "Chief Minister of Karnataka", "leader_cm", "Siddaramaiah"),
           ("D. K. Shivakumar", "Deputy Chief Minister of Karnataka", "leader_dcm", "D._K._Shivakumar"),
           ("Satish Jarkiholi", "Minister, Public Works Department", "leader_pwd", "Satish_Jarkiholi")]
GALLERY = [("Highway construction", "highway construction India"), ("Rural road development", "rural road construction India"),
           ("Government school construction", "school building construction India"),
           ("Hospital and healthcare infrastructure", "hospital building India"),
           ("Bridge construction", "bridge construction India"), ("Government building development", "Vidhana Soudha Bengaluru"),
           ("Drinking water infrastructure", "water tank pipeline India"), ("Drainage and sanitation", "drain construction India"),
           ("Community infrastructure", "community hall village India")]


def gallery():
    for i, (t, q) in enumerate(GALLERY, 1):
        if i % 3 == 1:
            cols = st.columns(3)
        show(cols[(i - 1) % 3], f"infrastructure_{i}", t, query=q)

pages = ["Home", "Dashboard", "Projects", "Districts", "Funds", "AI Intelligence", "Delay Alerts",
         "Transparency", "Notifications", "Contractors", "Gallery", "Feedback", "Reports"]
if staff:
    pages += ["Documents", "Inspections"]
if role == "admin":
    pages += ["Audit Trail", "Administration"]
page = st.sidebar.radio("Navigate", pages)

df = full
for col, label in [("district", "District"), ("constituency", "Constituency"), ("category", "Category"),
                   ("status", "Status"), ("financial_year", "Financial year")]:
    pick = st.sidebar.multiselect(label, sorted(df[col].dropna().unique()))
    if pick:
        df = df[df[col].isin(pick)]
lo, hi = st.sidebar.slider("Completion %", 0, 100, (0, 100))
if (lo, hi) != (0, 100):
    df = df[df.progress.fillna(0).between(lo, hi)]
st.caption(f"{len(df):,} works | Source: {source}")


def chart(fig):
    st.plotly_chart(fig.update_layout(colorway=GREEN), use_container_width=True)


def table(data):
    st.dataframe(data, hide_index=True, use_container_width=True)


def save(query, ok="Saved"):
    try:
        query.execute()
        st.success(ok)
        return True
    except Exception as e:
        st.error(f"Not saved: {e}")
        return False


def rows(name, order="id"):
    try:
        return db.table(name).select("*").order(order, desc=True).execute().data if db else []
    except Exception as e:
        st.error(f"Could not read {name}: {e}")
        return []


def delayed(d):
    return d[(d.status != "Completed") & (d.expected_date < today)]


if page == "Home":
    st.subheader("Karnataka leadership")
    for c, (n, d, f) in zip(st.columns(3), LEADERS):
        p = photo(f)
        if p:
            c.image(p)
        else:
            c.warning(f"Photo not added: put assets/{f}.jpg")
        c.markdown(f"**{n}**  \n{d}")
    st.subheader("About MPLADS")
    st.write("The Members of Parliament Local Area Development Scheme lets MPs recommend development works "
             "in their constituencies. This portal monitors those works in Karnataka.")
    st.caption("Academic project. Not an official government website.")
elif df.empty and page not in ("Notifications", "Contractors", "Gallery", "Feedback", "Documents",
                               "Audit Trail", "Administration"):
    st.info("No records match these filters.")
elif page == "Dashboard":
    s = analytics.summary(df)
    for c, (k, v) in zip(st.columns(4), s.items()):
        c.metric(k, v)
    n = [(df.status == x).sum() for x in ("Ongoing", "Proposed", "Approved")]
    for c, (k, v) in zip(st.columns(4), [("Ongoing", n[0]), ("Pending (proposed/approved)", n[1] + n[2]),
                                         ("Delayed", len(delayed(df))), ("Utilised (Rs cr)", f"{df.utilised_amount.sum() / 1e7:,.2f}")]):
        c.metric(k, v)
    chart(px.pie(df, names="status", title="Project status"))
    d = df.groupby("category").size().nlargest(10).reset_index(name="works")
    chart(px.bar(d, x="category", y="works", title="Works by category (top 10)"))
    m = df.dropna(subset=["completion_date"]).groupby(df.completion_date.dt.strftime("%Y-%m")).size()
    chart(px.line(x=m.index, y=m.values, title="Works completed per month", labels={"x": "Month", "y": "Works"}))
elif page == "Projects":
    q = st.text_input("Search by ID or name")
    view = df[df.name.str.contains(q, case=False, regex=False) | df.id.astype(str).str.contains(q, regex=False)] if q else df
    table(view.drop(columns=["officer_id"]))
    pts = view.dropna(subset=["latitude", "longitude"])
    if len(pts):
        st.subheader("Project locations (GPS)")
        st.map(pts, latitude="latitude", longitude="longitude")
    mine = view if role == "admin" else view[view.officer_id == (user or {}).get("id")] if staff else view.iloc[0:0]
    if len(mine):
        st.subheader("Update project")
        pid = int(st.selectbox("Project", mine.id))
        r = mine[mine.id == pid].iloc[0]
        with st.form("upd"):
            c = st.columns(3)
            status = c[0].selectbox("Status", ["Proposed", "Approved", "Ongoing", "Completed", "Delayed", "On Hold"])
            prog = c[1].number_input("Progress %", 0, 100, int(r.progress) if pd.notna(r.progress) else 0)
            reason = c[2].text_input("Delay reason", r.delay_reason or "")
            c = st.columns(2)
            lat = c[0].number_input("Latitude (Karnataka 11-19)", 0.0, 90.0, float(r.latitude) if pd.notna(r.latitude) else 0.0, format="%.5f")
            lng = c[1].number_input("Longitude (Karnataka 74-79)", 0.0, 180.0, float(r.longitude) if pd.notna(r.longitude) else 0.0, format="%.5f")
            note = st.text_area("Progress note (required)")
            fields = {}
            if role == "admin":
                c = st.columns(3)
                exp = c[0].date_input("Expected completion", None)
                fy = c[1].text_input("Financial year (e.g. 2024-25)", r.financial_year or "")
                cons = rows("contractors")
                ct = c[2].selectbox("Contractor", [None] + [x["id"] for x in cons],
                                    format_func=lambda i: "None" if i is None else next(x["name"] for x in cons if x["id"] == i))
                fields = {"expected_date": str(exp) if exp else None, "financial_year": fy or None, "contractor_id": ct}
            if st.form_submit_button("Save update"):
                if not note.strip():
                    st.error("Enter a progress note.")
                elif lat and not (11 <= lat <= 19 and 74 <= lng <= 79):
                    st.error("Coordinates are outside Karnataka.")
                else:
                    body = {"status": status, "progress": prog, "delay_reason": reason or None,
                            "latitude": lat or None, "longitude": lng or None, **fields}
                    if save(db.table("projects").update(body).eq("id", pid)):
                        save(db.table("project_updates").insert({"project_id": pid, "progress": prog, "stage": status, "note": note}))
        st.subheader("Timeline")
        hist = [x for x in rows("project_updates", "created_at") if x["project_id"] == pid]
        table(hist) if hist else st.caption("No updates recorded yet.")
    if role == "admin":
        with st.expander("Add new project"):
            with st.form("new"):
                name = st.text_input("Description")
                c = st.columns(3)
                dist = c[0].selectbox("District", sorted(full.district.dropna().unique()))
                cat = c[1].selectbox("Category", sorted(full.category.dropna().unique()))
                amt = c[2].number_input("Sanctioned amount (Rs)", 0.0)
                cons_ = st.text_input("Constituency")
                if st.form_submit_button("Create project"):
                    if not name.strip() or amt <= 0:
                        st.error("Description and a positive amount are required.")
                    else:
                        save(db.table("projects").insert({"id": int(full.id.max()) + 1, "name": name, "district": dist,
                             "category": cat, "constituency": cons_, "sanctioned_amount": amt, "status": "Approved"}))
        with st.expander("Delete project"):
            did = int(st.number_input("Project ID", 0, step=1))
            if st.checkbox("I confirm this permanent deletion") and st.button("Delete"):
                save(db.table("projects").delete().eq("id", did))
elif page == "Districts":
    g = df.groupby("district").agg(works=("id", "count"), completed=("status", lambda s: (s == "Completed").sum()),
                                   sanctioned=("sanctioned_amount", "sum")).reset_index()
    g["pending"] = g.works - g.completed
    g["completion_%"] = (g.completed / g.works * 100).round(1)
    chart(px.bar(g, x="district", y=["completed", "pending"], barmode="stack", title="District comparison"))
    chart(px.bar(g, x="district", y="sanctioned", title="Sanctioned funds by district (Rs)"))
    table(g)
    st.caption(f"{len(g)} districts in data. Interactive boundary map needs assets/karnataka.geojson (not included).")
elif page == "Funds":
    g = df.groupby("district")[["recommended_amount", "sanctioned_amount", "actual_cost"]].sum().reset_index()
    chart(px.bar(g, x="district", y=list(g.columns[1:]), barmode="group", title="Amounts by district (Rs)"))
    rel, used = df.released_amount.sum(), df.utilised_amount.sum()
    if rel:
        c = st.columns(3)
        c[0].metric("Released (Rs)", f"{rel:,.0f}")
        c[1].metric("Utilised (Rs)", f"{used:,.0f}")
        c[2].metric("Utilisation", f"{used / rel:.1%}")
    else:
        st.info("No released/utilised amounts recorded yet. Admins can add transactions below.")
    tx = rows("fund_transactions")
    if tx:
        t = pd.DataFrame(tx)
        chart(px.bar(t.groupby(["financial_year", "kind"], dropna=False).amount.sum().reset_index(),
                     x="financial_year", y="amount", color="kind", barmode="group", title="Financial year comparison"))
        table(t)
    if role == "admin":
        with st.form("tx"):
            c = st.columns(4)
            pid = c[0].selectbox("Project ID", df.id)
            kind = c[1].selectbox("Type", ["released", "utilised"])
            amt = c[2].number_input("Amount (Rs)", 0.0)
            fy = c[3].text_input("Financial year", "2024-25")
            note = st.text_input("Note")
            if st.form_submit_button("Record transaction"):
                if amt <= 0:
                    st.error("Amount must be positive.")
                else:
                    save(db.table("fund_transactions").insert({"project_id": int(pid), "kind": kind, "amount": amt,
                         "financial_year": fy, "note": note}), "Recorded. Utilised cannot exceed released (database rule).")
elif page == "AI Intelligence":
    st.caption("Rule-based screening plus anomaly detection (scikit-learn). Review each flag.")
    chart(px.histogram(df, x="risk", title="Risk distribution"))
    table(df[df.risk != "Low"].sort_values("risk_score", ascending=False)[["id", "name", "district", "risk", "risk_score", "reason"]])
    st.subheader("AI-generated summary")
    key = st.secrets.get("ANTHROPIC_API_KEY") if hasattr(st, "secrets") else None
    if not key:
        st.info("No ANTHROPIC_API_KEY secret configured, so no AI text is generated. Everything above is rule-based.")
    elif st.button("Generate AI summary"):
        try:
            import anthropic
            facts = df.groupby("district").agg(works=("id", "count"), high_risk=("risk", lambda s: (s == "High").sum()),
                                               completed=("status", lambda s: (s == "Completed").sum())).nlargest(15, "works")
            msg = anthropic.Anthropic(api_key=key).messages.create(
                model="claude-sonnet-4-6", max_tokens=700,
                messages=[{"role": "user", "content": "Summarise these MPLADS Karnataka district statistics in under "
                           "150 words and give 3 recommendations:\n" + facts.to_csv()}])
            st.markdown(msg.content[0].text)
            st.caption("Generated by an AI model from aggregate district counts only. Verify before acting.")
        except Exception as e:
            st.error(f"AI request failed: {e}")
elif page == "Delay Alerts":
    d = delayed(df)
    st.metric("Delayed projects", len(d))
    d = d.assign(days_overdue=(today - d.expected_date).dt.days)
    table(d[["id", "name", "district", "expected_date", "days_overdue", "delay_reason"]].sort_values("days_overdue", ascending=False))
    st.caption("Only works with an expected completion date can be flagged. Admins set it under Projects.")
elif page == "Transparency":
    st.write("Public view of budgets and progress. No login required.")
    q = st.text_input("Search by ID, name or district")
    v = df[df[["name", "district"]].apply(lambda c: c.str.contains(q, case=False, regex=False)).any(axis=1) |
           df.id.astype(str).eq(q)] if q else df
    table(v[["id", "name", "district", "category", "status", "progress", "sanctioned_amount", "utilised_amount", "expected_date"]])
elif page == "Notifications":
    for n in rows("notifications"):
        (st.error if n["level"] == "alert" else st.info)(f"**{n['title']}** ({n['created_at'][:10]})  \n{n['body'] or ''}")
    if role == "admin":
        with st.form("nt"):
            t, b = st.text_input("Title"), st.text_area("Message")
            lv = st.selectbox("Level", ["info", "alert"])
            if st.form_submit_button("Publish") and t.strip():
                save(db.table("notifications").insert({"title": t, "body": b, "level": lv}), "Published")
elif page == "Contractors":
    cons = rows("contractors")
    if cons:
        perf = full.dropna(subset=["contractor_id"]).groupby("contractor_id").agg(
            works=("id", "count"), completed=("status", lambda s: (s == "Completed").sum()), avg_progress=("progress", "mean"))
        table(pd.DataFrame(cons).merge(perf, left_on="id", right_index=True, how="left"))
    else:
        st.info("No contractors recorded yet.")
    if role == "admin":
        with st.form("ct"):
            c = st.columns(4)
            n, a, ph = c[0].text_input("Name"), c[1].text_input("Agency"), c[2].text_input("Contact")
            rt = c[3].number_input("Rating (1-5)", 1, 5, 3)
            if st.form_submit_button("Add contractor") and n.strip():
                save(db.table("contractors").insert({"name": n, "agency": a, "contact": ph, "rating": rt}))
elif page == "Gallery":
    st.subheader("Infrastructure gallery")
    gallery()
elif page == "Feedback":
    if not user:
        st.info("Log in to submit or track complaints.")
    else:
        with st.form("fb"):
            pid = st.selectbox("Project", full.id)
            kind = st.selectbox("Type", ["Complaint", "Suggestion", "Incomplete project", "Infrastructure problem"])
            text = st.text_area("Describe the issue")
            if st.form_submit_button("Submit") and text.strip():
                save(db.table("citizen_feedback").insert({"project_id": int(pid), "description": f"[{kind}] {text}",
                     "district": full.loc[full.id == pid, "district"].iloc[0]}), "Submitted. Your reference ID is in the table below.")
        fb = rows("citizen_feedback")
        table(fb)
        if role == "admin" and fb:
            fid = st.selectbox("Reference ID", [x["id"] for x in fb])
            stt = st.selectbox("Status", ["Under Review", "In Progress", "Resolved", "Rejected"])
            reply = st.text_input("Response")
            if st.button("Update complaint"):
                save(db.table("citizen_feedback").update({"status": stt, "response": reply}).eq("id", fid))
elif page == "Reports":
    kind = st.selectbox("Report", ["Project-wise", "District-wise", "Department/category-wise", "Delayed projects",
                                   "Completed projects", "Financial", "Citizen grievances"])
    if kind == "District-wise":
        r = df.groupby("district").agg(works=("id", "count"), sanctioned=("sanctioned_amount", "sum")).reset_index()
    elif kind == "Department/category-wise":
        r = df.groupby("category").agg(works=("id", "count"), sanctioned=("sanctioned_amount", "sum")).reset_index()
    elif kind == "Delayed projects":
        r = delayed(df)
    elif kind == "Completed projects":
        r = df[df.status == "Completed"]
    elif kind == "Financial":
        r = df[["id", "district", "recommended_amount", "sanctioned_amount", "released_amount", "utilised_amount", "actual_cost"]]
    elif kind == "Citizen grievances":
        r = pd.DataFrame(rows("citizen_feedback")) if user else pd.DataFrame()
    else:
        r = df
    if r.empty:
        st.info("Nothing to report for this selection.")
    else:
        table(r)
        st.download_button("CSV", r.to_csv(index=False), "report.csv")
        st.download_button("Excel", analytics.excel(r), "report.xlsx")
        st.download_button("PDF summary", analytics.pdf(df, f"MPLADS INTELLIGENCE - {kind}"), "report.pdf")
elif page == "Documents":
    docs = rows("documents")
    table(docs)
    with st.form("doc"):
        c = st.columns(3)
        pid = c[0].selectbox("Project", full.id)
        kind = c[1].selectbox("Type", ["Approval", "Work order", "Completion certificate", "Photo before", "Photo during", "Photo after", "Other"])
        title = c[2].text_input("Title")
        f = st.file_uploader("File")
        if st.form_submit_button("Upload"):
            if not f or not title.strip():
                st.error("Choose a file and enter a title.")
            else:
                try:
                    path = f"{int(pid)}/{pd.Timestamp.now():%Y%m%d%H%M%S}_{f.name}"
                    db.storage.from_("project-files").upload(path, f.getvalue())
                    save(db.table("documents").insert({"project_id": int(pid), "kind": kind, "title": title, "file_path": path}))
                except Exception as e:
                    st.error(f"Upload failed (is the project-files bucket created?): {e}")
    if docs:
        pick = st.selectbox("Download", docs, format_func=lambda d: f"{d['id']} - {d['title']}")
        if st.button("Prepare download"):
            try:
                st.download_button("Download file", db.storage.from_("project-files").download(pick["file_path"]), pick["file_path"].split("_", 1)[-1])
            except Exception as e:
                st.error(str(e))
elif page == "Inspections":
    mine = df if role == "admin" else df[df.officer_id == user["id"]]
    if mine.empty:
        st.info("No projects are assigned to you.")
    else:
        with st.form("ins"):
            pid = st.selectbox("Project", mine.id)
            day, obs, act = st.date_input("Inspection date"), st.text_area("Observations"), st.text_input("Corrective action")
            if st.form_submit_button("Save inspection") and obs.strip():
                save(db.table("inspections").insert({"project_id": int(pid), "inspected_on": str(day), "observations": obs, "action": act}))
    table(db.table("inspections").select("*").execute().data)
elif page == "Audit Trail":
    a = rows("audit_logs")
    table([{k: v for k, v in x.items() if k != "detail"} for x in a]) if a else st.info("No audit entries yet.")
elif page == "Administration":
    if st.button("Import CSV data into Supabase"):
        try:
            st.success(f"Processed {database.import_csv(db):,} records")
        except Exception as e:
            st.error(str(e))
    people = db.table("profiles").select("*").execute().data
    table(people)
    who = st.selectbox("User", people, format_func=lambda p: p["email"])
    c = st.columns(3)
    new_role = c[0].selectbox("Role", ["citizen", "officer", "dept_officer", "admin"])
    if c[0].button("Change role"):
        save(db.table("profiles").update({"role": new_role}).eq("id", who["id"]))
    if c[1].button("Deactivate" if who["active"] else "Reactivate"):
        save(db.table("profiles").update({"active": not who["active"]}).eq("id", who["id"]))
    pid = c[2].number_input("Assign project ID", 0, step=1)
    if c[2].button("Assign to user"):
        save(db.table("projects").update({"officer_id": who["id"]}).eq("id", int(pid)))
