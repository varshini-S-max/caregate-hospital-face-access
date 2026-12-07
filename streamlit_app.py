"""CareGate : Hospital Zone Pass - Face Recognition Access Control (Streamlit)."""
from datetime import timedelta

import cv2
import numpy as np
import pandas as pd
import streamlit as st

from caregate import config, db, policy

st.set_page_config(page_title="CareGate", page_icon="🏥", layout="wide")

st.markdown("""
<style>
h1,h2,h3{color:#00695C!important;}
.card{background:#fff;border:1px solid #B2DFDB;border-radius:14px;padding:14px 18px;
      box-shadow:0 2px 8px #00897B18;}
.big{font-size:1.9rem;font-weight:800;text-align:center;padding:22px;border-radius:14px;margin-top:6px;}
.ok{color:#1B5E20;background:#E8F5E9;border:2px solid #43A047;}
.no{color:#B71C1C;background:#FFEBEE;border:2px solid #E53935;}
.blue{color:#0D47A1;background:#E3F2FD;border:2px solid #1E88E5;}
.sub{text-align:center;color:#37474F;margin-top:6px;}
.code{background:#C62828;color:#fff;font-weight:800;text-align:center;padding:10px;
      border-radius:10px;letter-spacing:2px;}
</style>""", unsafe_allow_html=True)


@st.cache_resource
def get_con():
    return db.connect()


@st.cache_resource
def get_engine():
    from caregate.model_fetch import ensure_models
    from caregate.face_engine import FaceEngine
    with st.spinner("Downloading AI models (first run only)..."):
        ensure_models()
    return FaceEngine()


def decode(upload):
    return cv2.imdecode(np.frombuffer(upload.getvalue(), np.uint8), cv2.IMREAD_COLOR)


def draw_box(img, box, color):
    x, y, w, h = box
    cv2.rectangle(img, (x, y), (x + w, y + h), color, 4)
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


con = get_con()
emergency = db.get_setting(con, "emergency", "0") == "1"

st.sidebar.title("🏥 CareGate")
st.sidebar.caption("Hospital Zone Pass · Face Access Control")
page = st.sidebar.radio("MENU", ["📊 Overview", "🚪 Zone Scanner", "➕ Register Person",
                                 "👥 Registry", "📜 Audit Logs"])
st.sidebar.markdown("---")
st.sidebar.markdown("**🚨 Emergency Control**")
new_em = st.sidebar.toggle("CODE BLUE", value=emergency,
                           help="Doctors, nurses, security and admin can enter clinical zones at any hour.")
if new_em != emergency:
    db.set_setting(con, "emergency", "1" if new_em else "0")
    emergency = new_em
    st.rerun()
if emergency:
    st.markdown('<div class="code">🚨 CODE BLUE ACTIVE</div>', unsafe_allow_html=True)
st.sidebar.caption(f"Hospital time: {config.now().strftime('%d %b %Y, %H:%M')}")

# ---------------------------------------------------------------- OVERVIEW
if page.startswith("📊"):
    st.title("Hospital Access Overview")
    users = db.list_users(con)
    logs = pd.DataFrame([dict(r) for r in db.recent_logs(con, 2000)])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Registered people", len(users))
    c2.metric("Total scans", len(logs))
    if len(logs):
        c3.metric("Granted", int(logs["granted"].sum()))
        c4.metric("Denied", int((1 - logs["granted"]).sum()))
        a, b = st.columns(2)
        with a:
            st.subheader("Scans by zone")
            st.bar_chart(logs.groupby("zone").size())
        with b:
            st.subheader("Top denial reasons")
            den = logs[logs["granted"] == 0]
            if len(den):
                st.bar_chart(den.groupby("reason").size())
            else:
                st.caption("No denials yet.")
    else:
        c3.metric("Granted", 0)
        c4.metric("Denied", 0)
        st.info("No scans yet. Register a person, then open Zone Scanner.")
    st.markdown('<div class="card">Flow: Camera → Face detect → Quality check → 128-D embedding → '
                'Match → Role + Shift + Expiry rules → Grant / Deny → Audit log</div>',
                unsafe_allow_html=True)

# ---------------------------------------------------------------- SCANNER
elif page.startswith("🚪"):
    st.title("Zone Scanner")
    zone = st.selectbox("Door / Zone", list(config.ZONES.keys()),
                        format_func=lambda z: f"{z} · {config.ZONES[z]}")
    shot = st.camera_input("Look at the camera")
    if shot is not None:
        img = decode(shot)
        try:
            eng = get_engine()
        except Exception as e:
            st.error(f"Could not load face models: {e}")
            st.stop()
        res = eng.analyse(img)
        if res is None:
            st.warning("No face detected.")
        elif not res.quality_ok:
            st.image(draw_box(img.copy(), res.box, (0, 165, 255)), width=380)
            st.warning(f"Quality check failed: {res.quality_msg}")
        else:
            uid, score = eng.best_match(res.embedding, db.all_embeddings(con))
            user = db.get_user(con, uid) if uid is not None else None
            dec = policy.decide(user, zone, emergency=emergency)
            db.log_event(con, uid, user["name"] if user else "UNKNOWN", user["role"] if user else None,
                         zone, score, dec.granted, dec.reason)
            left, right = st.columns(2)
            left.image(draw_box(img.copy(), res.box, (67, 160, 71) if dec.granted else (53, 57, 229)))
            with right:
                if dec.granted and "CODE BLUE" in dec.reason:
                    cls, txt = "blue", "EMERGENCY ACCESS"
                elif dec.granted:
                    cls, txt = "ok", "ACCESS GRANTED"
                else:
                    cls, txt = "no", "ACCESS DENIED"
                st.markdown(f'<div class="big {cls}">{txt}</div>', unsafe_allow_html=True)
                who = f"{user['name']} · {user['role']}" if user else "Unknown person"
                st.markdown(f'<div class="sub"><b>{who}</b><br>{dec.reason}<br>'
                            f'Zone: {zone} · match score {score:.3f}</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- REGISTER
elif page.startswith("➕"):
    st.title("Register Person")
    st.caption("Capture 3-5 samples (front, slightly left, slightly right) for better accuracy.")
    c1, c2, c3 = st.columns(3)
    name = c1.text_input("Full name")
    role = c2.selectbox("Role", list(config.ROLE_ACCESS.keys()), index=1)
    shift = c3.selectbox("Shift", list(config.SHIFTS.keys()))
    days = st.number_input("Pass valid for (days) - 0 means no expiry (use 1-3 for visitors)",
                           min_value=0, max_value=365, value=0)
    shot = st.camera_input("Capture sample")
    if shot is not None:
        if not name.strip():
            st.warning("Enter the name first.")
        elif st.button("💾 Save sample", type="primary"):
            try:
                eng = get_engine()
            except Exception as e:
                st.error(f"Could not load face models: {e}")
                st.stop()
            res = eng.analyse(decode(shot))
            if res is None:
                st.error("No face found.")
            elif not res.quality_ok:
                st.error(res.quality_msg)
            else:
                user = db.find_user(con, name, role)
                if user:
                    uid = user["id"]
                else:
                    s, e = config.SHIFTS[shift]
                    vu = (config.now().date() + timedelta(days=int(days))).isoformat() if days else None
                    uid = db.add_user(con, name, role, s, e, vu)
                db.add_embedding(con, uid, res.embedding)
                n = con.execute("SELECT COUNT(*) c FROM embeddings WHERE user_id=?", (uid,)).fetchone()["c"]
                st.success(f"Sample saved for {name} (total samples: {n})")

# ---------------------------------------------------------------- REGISTRY
elif page.startswith("👥"):
    st.title("Registry")
    users = db.list_users(con)
    if not users:
        st.info("No one registered yet.")
    for u in users:
        c = st.columns([3, 2, 2, 2, 1, 1, 1])
        c[0].markdown(f"**{u['name']}**")
        c[1].write(u["role"])
        c[2].write(f"{u['start_hour']}:00-{u['end_hour']}:00")
        c[3].write(f"till {u['valid_until']}" if u["valid_until"] else "no expiry")
        c[4].write(f"{u['samples']} 📸")
        if c[5].button("Disable" if u["active"] else "Enable", key=f"t{u['id']}"):
            db.set_active(con, u["id"], not u["active"])
            st.rerun()
        if c[6].button("🗑️", key=f"d{u['id']}"):
            db.delete_user(con, u["id"])
            st.rerun()

# ---------------------------------------------------------------- LOGS
else:
    st.title("Audit Logs")
    rows = db.recent_logs(con, 500)
    if rows:
        df = pd.DataFrame([dict(r) for r in rows])
        df["result"] = df["granted"].map({1: "GRANTED", 0: "DENIED"})
        pick = st.multiselect("Filter", ["GRANTED", "DENIED"], default=["GRANTED", "DENIED"])
        df = df[df["result"].isin(pick)]
        st.dataframe(df[["ts", "name", "role", "zone", "result", "score", "reason"]])
        st.download_button("⬇️ Export CSV", df.to_csv(index=False), "caregate_logs.csv", "text/csv")
    else:
        st.info("No logs yet.")
