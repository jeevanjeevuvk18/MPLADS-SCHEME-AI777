import pandas as pd
import plotly.express as px
import streamlit as st
import analytics, database
from auth_backend import client, sidebar
import json
from header import render_header, A
from photos import show

st.set_page_config(page_title="MPLADS Intelligence", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Poppins:wght@600;700&family=Noto+Sans+Kannada:wght@400;600&display=swap');
html,body,[class*=st-],.stApp{font-family:Inter,'Noto Sans Kannada',sans-serif;color:#173D32}
h1,h2,h3{font-family:Poppins,'Noto Sans Kannada',sans-serif;color:#173D32;border-bottom:2px solid #D6B56D;padding-bottom:4px}
h1{font-size:34px}h2{font-size:24px}h3{font-size:18px}
[data-testid=stMetric]{background:#fff;border:1px solid #E4E2D8;border-left:4px solid #D6B56D;padding:10px 14px;border-radius:12px;box-shadow:0 1px 4px rgba(23,61,50,.08);transition:transform .2s}
[data-testid=stMetric]:hover{transform:translateY(-2px)}
[data-testid=stMetricValue]{font-weight:700;color:#173D32}
[data-testid=stSidebar]{background:#F1EEE3}
[data-testid=stImage] img{aspect-ratio:4/3;object-fit:cover;border-radius:12px;border:2px solid #D6B56D;transition:transform .3s}
[data-testid=stImage] img:hover{transform:scale(1.03)}
</style>""", unsafe_allow_html=True)

db = client()
user = sidebar(db)
role = user["role"] if user else "public"
staff = role in ("admin", "officer", "dept_officer")
render_header()
full, source = database.projects(db)
full = analytics.risk(full)
today = pd.Timestamp.today().normalize()
GREEN = ["#173D32", "#D6B56D", "#6B8F71", "#B5562B"]
LEADERS = [("D. K. Shivakumar", "Chief Minister of Karnataka", "leader_cm", "D._K._Shivakumar"),
           ("Satish Jarkiholi", "Minister, Public Works Department (PWD)", "leader_pwd", "Satish_Jarkiholi")]
GALLERY = [("National and state highways", "Highway paving and widening works.", "highway construction India"),
           ("Rural road development", "Connecting villages with all-weather roads.", "rural road construction India"),
           ("Bridge construction", "Major bridges and flyovers under construction.", "bridge construction India"),
           ("Government school buildings", "New classrooms for government schools.", "government school building India"),
           ("Government hospital infrastructure", "Public health facilities and hospital buildings.", "government hospital building India"),
           ("Drinking water supply", "Overhead tanks and piped water schemes.", "drinking water tank village India"),
           ("Public building construction", "Administrative and civic buildings.", "Vidhana Soudha Bengaluru"),
           ("Road improvement and widening", "Upgrading existing roads for safer travel.", "road widening construction India"),
           ("Rural community infrastructure", "Community halls and village facilities.", "community hall village India")]


# photo file for each of the nine slots, in display order (see README: asset names)
KEYS = ["infrastructure_1", "infrastructure_2", "infrastructure_5", "infrastructure_3", "infrastructure_4",
        "infrastructure_7", "infrastructure_6", "infrastructure_8", "infrastructure_9"]


def gallery():
    for i, (t, d, q) in enumerate(GALLERY, 1):
        if i % 3 == 1:
            cols = st.columns(3)
        c = cols[(i - 1) % 3]
        show(c, KEYS[i - 1], t, query=q)
        c.caption(d)


pages = ["Home", "Dashboard", "Projects", "Districts", "Funds", "Tracking", "AI Intelligence", "Delay Alerts",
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
    fig.update_layout(colorway=GREEN, paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF", font_family="Inter",
                      font_color="#173D32", title_font_family="Poppins", margin=dict(l=20, r=20, t=50, b=20),
                      legend_title_text="")
    fig.update_xaxes(gridcolor="#E4E2D8")
    fig.update_yaxes(gridcolor="#E4E2D8")
    st.plotly_chart(fig, use_container_width=True)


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
    for c, (n, d, f, w) in zip(st.columns(2), LEADERS):
        show(c, f, n, wiki=w)
        c.markdown(f"**{n}**  \n{d}")
    st.subheader("Infrastructure gallery")
    gallery()
    st.subheader("About MPLADS")
    st.write("The Members of Parliament Local Area Development Scheme lets MPs recommend development works "
             "in their constituencies. This portal monitors those works in Karnataka.")
    st.caption("Academic project. Not an official government website.")
elif df.empty and page not in ("Notifications", "Contractors", "Gallery", "Feedback", "Documents",
                               "Audit Trail", "Administration"):
    st.info("No records match these filters.")
elif page == "Dashboard":
    sanc, rel, used = df.sanctioned_amount.sum(), df.released_amount.sum(), df.utilised_amount.sum()
    spent = df.actual_cost.sum()
    n_ = lambda s: int((df.status == s).sum())
    cr = lambda v: f"Rs {v / 1e7:,.2f} cr"
    k = [("Total projects", f"{len(df):,}"), ("Approved", n_("Approved")), ("Ongoing", n_("Ongoing")),
         ("Completed", n_("Completed")), ("Pending", n_("Proposed") + n_("Submitted") + n_("Pending")),
         ("Delayed", len(delayed(df))), ("Fund allocation (sanctioned)", cr(sanc)), ("Funds released", cr(rel)),
         ("Expenditure (actual cost)", cr(spent)), ("Remaining (sanctioned - actual)", cr(sanc - spent)),
         ("Completion rate", f"{n_('Completed') / len(df):.1%}"), ("District coverage", df.district.nunique())]
    for r in range(0, 12, 4):
        for c, (a_, b_) in zip(st.columns(4), k[r:r + 4]):
            c.metric(a_, b_)
    st.caption("Remaining funds use sanctioned minus actual cost because released/utilised amounts are not in the CSV data.")
    c1, c2 = st.columns(2)
    with c1:
        chart(px.pie(df, names="status", hole=.5, title="Project status overview"))
    with c2:
        cat = df.groupby("category")[["sanctioned_amount", "actual_cost"]].sum().nlargest(8, "sanctioned_amount").reset_index()
        chart(px.bar(cat, y="category", x=["sanctioned_amount", "actual_cost"], barmode="group", orientation="h",
                     title="Allocation vs expenditure by category (Rs)"))
    d = df.groupby("district").size().nlargest(15).reset_index(name="works")
    chart(px.bar(d, x="district", y="works", title="District-wise projects (top 15)"))
    m = df.dropna(subset=["completion_date"]).groupby(df.completion_date.dt.strftime("%Y-%m")).size()
    chart(px.area(x=m.index, y=m.values, title="Works completed per month", labels={"x": "Month", "y": "Works"}))
elif page == "Projects":
    q = st.text_input("Search by ID or name")
    view = df[df.name.str.contains(q, case=False, regex=False) | df.id.astype(str).str.contains(q, regex=False)] if q else df
    c = st.columns([2, 1, 1])
    by = c[0].selectbox("Sort by", ["id", "name", "district", "sanctioned_amount", "actual_cost", "status"])
    view = view.sort_values(by, ascending=c[1].radio("Order", ["Ascending", "Descending"], horizontal=True) == "Ascending")
    size = 25
    pages_n = max(1, -(-len(view) // size))
    pg = int(c[2].number_input(f"Page (of {pages_n})", 1, pages_n, 1))
    table(view.drop(columns=["officer_id"]).iloc[(pg - 1) * size: pg * size])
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
            status = c[0].selectbox("Status", ["Proposed", "Submitted", "Approved", "Ongoing", "Completed", "Pending", "Delayed"])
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
    gj_file = A / "karnataka_districts.geojson"
    if gj_file.exists():
        gj = json.loads(gj_file.read_text(encoding="utf-8"))
        prop = next((k for k, v in gj["features"][0]["properties"].items() if isinstance(v, str)
                     and any(x in str(v).lower() for x in ("belag", "bengal", "mysu", "dharw"))), None) or \
            next(k for k, v in gj["features"][0]["properties"].items() if isinstance(v, str))
        names = {str(f["properties"][prop]).lower(): f["properties"][prop] for f in gj["features"]}
        g["loc"] = g.district.str.lower().map(names)
        fig = px.choropleth(g.dropna(subset=["loc"]), geojson=gj, locations="loc", featureidkey=f"properties.{prop}",
                            color="works", hover_data=["completed", "pending", "completion_%", "sanctioned"],
                            color_continuous_scale=["#F1EEE3", "#D6B56D", "#173D32"], title="District map (works)")
        fig.update_geos(fitbounds="locations", visible=False)
        chart(fig)
    else:
        st.info("District boundary map: add a Karnataka district GeoJSON as assets/karnataka_districts.geojson. "
                "No boundary data is bundled, so no map is drawn.")
elif page == "Funds":
    g = df.groupby("district")[["recommended_amount", "sanctioned_amount", "actual_cost"]].sum().reset_index()
    chart(px.bar(g, x="district", y=list(g.columns[1:]), barmode="group", title="Amounts by district (Rs)"))
    c1, c2 = st.columns(2)
    with c1:
        sp, sa = df.actual_cost.sum(), df.sanctioned_amount.sum()
        chart(px.pie(names=["Expenditure (actual cost)", "Remaining sanctioned"], values=[sp, max(sa - sp, 0)], hole=.55,
                     title="Fund utilisation"))
    with c2:
        mo = df.dropna(subset=["completion_date"]).groupby(df.completion_date.dt.strftime("%Y-%m")).actual_cost.sum()
        chart(px.line(x=mo.index, y=mo.values, markers=True, title="Monthly expenditure (by completion month, Rs)",
                      labels={"x": "Month", "y": "Rs"}))
    top = df.nlargest(10, "actual_cost")
    chart(px.bar(top, y=top.id.astype(str), x="actual_cost", orientation="h", title="Project-wise expenditure (top 10, Rs)",
                 hover_name="name", labels={"y": "Project ID"}))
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
elif page == "Tracking":
    pid = int(st.selectbox("Project", df.id, format_func=lambda i: f"{i} - {str(df.loc[df.id == i, 'name'].iloc[0])[:70]}"))
    r = df[df.id == pid].iloc[0]
    prog = 100 if r.status == "Completed" else int(r.progress) if pd.notna(r.progress) else 0
    st.progress(prog / 100, text=f"{r.status} - {prog}% complete")
    c = st.columns(4)
    c[0].metric("Planned completion", str(r.expected_date.date()) if pd.notna(r.expected_date) else "Not set")
    c[1].metric("Actual completion", str(r.completion_date.date()) if pd.notna(r.completion_date) else "Not completed")
    c[2].metric("Sanctioned (Rs)", f"{r.sanctioned_amount:,.0f}" if pd.notna(r.sanctioned_amount) else "n/a")
    c[3].metric("Risk", r.risk)
    if r.status != "Completed" and pd.notna(r.expected_date) and r.expected_date < today:
        st.error(f"Delayed by {(today - r.expected_date).days} days. Reason: {r.delay_reason or 'not recorded'}")
    st.subheader("Progress history")
    h = [x for x in rows("project_updates", "created_at") if x["project_id"] == pid]
    table(pd.DataFrame(h)[["created_at", "stage", "progress", "note"]]) if h else st.caption("No updates recorded for this project.")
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
    st.subheader("Ask a question about the project data")
    qn = st.text_input("e.g. Which district has the most ongoing projects?")
    if qn.strip():
        facts = df.groupby("district").agg(works=("id", "count"), ongoing=("status", lambda s: (s == "Ongoing").sum()),
                                           completed=("status", lambda s: (s == "Completed").sum()),
                                           sanctioned=("sanctioned_amount", "sum"), spent=("actual_cost", "sum"),
                                           high_risk=("risk", lambda s: (s == "High").sum()))
        if key:
            try:
                import anthropic
                m = anthropic.Anthropic(api_key=key).messages.create(
                    model="claude-sonnet-4-6", max_tokens=500, messages=[{"role": "user", "content":
                    "Answer using only this MPLADS Karnataka district table (Rs amounts). Say if it cannot be answered.\n"
                    + facts.to_csv() + "\nQuestion: " + qn}])
                st.markdown(m.content[0].text)
                st.caption("AI-generated answer from aggregate district data. Verify before acting.")
            except Exception as e:
                st.error(f"AI request failed: {e}")
        else:
            t = qn.lower()
            st.caption("Data-analysis answer (no AI key configured; this is not AI-generated).")
            if "ongoing" in t:
                st.write(f"Most ongoing works: **{facts.ongoing.idxmax()}** ({int(facts.ongoing.max())}).")
            elif "delay" in t:
                d_ = delayed(df)
                st.write(f"{len(d_)} delayed project(s) (needs expected dates).")
                table(d_[["id", "name", "district", "expected_date"]]) if len(d_) else None
            elif "utilis" in t or "utiliz" in t:
                st.write(f"Actual cost is **{df.actual_cost.sum() / max(df.sanctioned_amount.sum(), 1):.1%}** of sanctioned funds.")
            elif "expenditure" in t or "cost" in t:
                table(df.nlargest(5, "actual_cost")[["id", "name", "district", "actual_cost"]])
            elif "monitor" in t or "risk" in t:
                st.write("Districts with most high-risk works:")
                table(facts.high_risk.nlargest(5).reset_index())
            elif "complet" in t:
                st.write(f"Overall completion: **{(df.status == 'Completed').mean():.1%}**.")
            else:
                st.info("Supported without AI: ongoing, delayed, utilisation, expenditure, monitoring/risk, completion.")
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
    st.subheader("System alerts (calculated from current data)")
    fb_open = [x for x in rows("citizen_feedback") if x.get("status") != "Resolved"] if user else []
    new_up = [x for x in rows("project_updates", "created_at") if pd.Timestamp(x["created_at"]).tz_localize(None) > today - pd.Timedelta(days=7)]
    alerts = [(len(delayed(full)), "project(s) are past their expected completion date."),
              (int((full.risk == "High").sum()), "project(s) are flagged high risk."),
              (len(fb_open), "citizen feedback item(s) are not yet resolved."),
              (len(new_up), "project update(s) were recorded in the last 7 days.")]
    for n_, text_ in alerts:
        (st.warning if n_ else st.info)(f"{n_} {text_}")
    st.subheader("Announcements")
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
            text = st.text_area("Describe the issue (at least 15 characters)")
            if st.form_submit_button("Submit"):
                last = st.session_state.get("last_fb")
                if len(text.strip()) < 15:
                    st.error("Please write at least 15 characters.")
                elif last is not None and (pd.Timestamp.now() - last).seconds < 60:
                    st.error("Please wait a minute between submissions.")
                elif save(db.table("citizen_feedback").insert({
                        "project_id": int(pid), "description": f"[{kind}] {text.strip()}",
                        "district": full.loc[full.id == pid, "district"].iloc[0]}), "Submitted. Your reference ID is in the table below."):
                    st.session_state["last_fb"] = pd.Timestamp.now()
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

