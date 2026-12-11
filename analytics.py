import io
import pandas as pd
from sklearn.ensemble import IsolationForest
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph

def risk(df):
    """Preliminary, rule-based screening. Not a validated prediction."""
    today = pd.Timestamp.today().normalize()
    open_ = df.status != "Completed"
    amt = df[["sanctioned_amount"]].dropna()
    odd = pd.Series(False, index=df.index)
    if len(amt) > 50:
        odd.loc[amt.index] = IsolationForest(contamination=0.02, random_state=42).fit_predict(amt) == -1
    rules = [
        (open_ & (df.expected_date < today), 60, "Deadline passed"),
        (open_ & ((today - df.sanction_date).dt.days > 365), 40, "Open over a year after sanction"),
        (df.actual_cost > df.sanctioned_amount, 40, "Cost above sanction"),
        (df.sanction_date.isna() & ((today - df.recommendation_date).dt.days > 180), 30, "No sanction date after 180 days"),
        (odd, 20, "Unusual sanction amount"),
    ]
    score, why = pd.Series(0, index=df.index), pd.Series("", index=df.index)
    for mask, pts, text in rules:
        score += mask.astype(int) * pts
        why.loc[mask] += text + "; "
    level = pd.cut(score, [-1, 29, 59, 999], labels=["Low", "Medium", "High"]).astype(str)
    return df.assign(risk_score=score.clip(upper=100), risk=level, reason=why)

def summary(df):
    return {"Works": f"{len(df):,}", "Completed": f"{(df.status == 'Completed').sum():,}",
            "Recommended (Rs cr)": f"{df.recommended_amount.sum() / 1e7:,.2f}",
            "Sanctioned (Rs cr)": f"{df.sanctioned_amount.sum() / 1e7:,.2f}"}

def excel(df):
    b = io.BytesIO()
    df.to_excel(b, index=False)
    return b.getvalue()

def pdf(df, title):
    b, s = io.BytesIO(), getSampleStyleSheet()
    lines = [f"{k}: {v}" for k, v in summary(df).items()]
    lines += [f"{d}: {n} works" for d, n in df.district.value_counts().items()]
    story = [Paragraph(title, s["Title"]), Paragraph(f"Generated {pd.Timestamp.today():%d %b %Y}. Academic project.", s["Normal"])]
    SimpleDocTemplate(b, pagesize=A4).build(story + [Paragraph(x, s["Normal"]) for x in lines])
    return b.getvalue()
