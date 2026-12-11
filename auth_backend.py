import streamlit as st
from supabase import create_client

def client():
    """One client per browser session, so logins are never shared."""
    if "db" not in st.session_state:
        try:
            st.session_state.db = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
        except Exception:
            st.session_state.db = None
    return st.session_state.db

def sidebar(db):
    user = st.session_state.get("user")
    with st.sidebar:
        if not db:
            st.warning("Supabase not configured")
        elif user:
            st.write(f"{user['email']} ({user['role']})")
            if st.button("Log out"):
                db.auth.sign_out()
                st.session_state.clear()
                st.rerun()
        else:
            email = st.text_input("Email")
            pw = st.text_input("Password", type="password")
            a, b = st.columns(2)
            try:
                if a.button("Log in"):
                    u = db.auth.sign_in_with_password({"email": email, "password": pw}).user
                    role = db.table("profiles").select("role,active").eq("id", u.id).single().execute().data
                    if not role["active"]:
                        db.auth.sign_out()
                        raise Exception("This account is deactivated.")
                    role = role["role"]
                    st.session_state.user = {"id": u.id, "email": u.email, "role": role}
                    st.rerun()
                if b.button("Sign up"):
                    db.auth.sign_up({"email": email, "password": pw})
                    st.success("Account created. Confirm by email if asked, then log in.")
            except Exception as e:
                st.error(str(e))
    return user
