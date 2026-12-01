import streamlit as st
import requests
import os
import html
from datetime import date

st.set_page_config(
    page_title="BlueCarbonGuard — MRV AI",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")

if "show_dashboard" not in st.session_state:
    st.session_state.show_dashboard = False

# ══════════════════════════════════════════════════════════════
#  GLOBAL CSS
# ══════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

html, body, [data-testid="stAppViewContainer"] {
    font-family: 'Inter', sans-serif !important;
    background: #0a0f0d !important;
    color: #e2efe9;
}
[data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stSidebar"], [data-testid="collapsedControl"],
#MainMenu, footer { display: none !important; }
.block-container { padding: 0 !important; max-width: 100% !important; }
[data-testid="stAppViewContainer"] > section > div:first-child {
    padding-top: 0 !important;
}

/* ── DASHBOARD NAV ── */
.dnav {
    display: flex; align-items: center; justify-content: space-between;
    padding: 16px 40px;
    border-bottom: 1px solid rgba(255,255,255,.07);
    background: rgba(10,15,13,.96);
    position: sticky; top: 0; z-index: 100;
    backdrop-filter: blur(12px);
}
.dnav-logo { font-size: 1.05rem; font-weight: 800; color: #fff; }
.dnav-logo b { color: #2dd4bf; }
.dpill {
    display: inline-flex; align-items: center; gap: 5px;
    background: rgba(34,197,94,.12); border: 1px solid rgba(34,197,94,.28);
    border-radius: 100px; padding: 3px 12px;
    font-size: .73rem; font-weight: 600; color: #4ade80;
}
.dpill.off { background: rgba(239,68,68,.12); border-color: rgba(239,68,68,.28); color: #f87171; }

/* ── METRIC GRID ── */
.mgrid {
    display: grid; grid-template-columns: repeat(4,1fr);
    gap: 12px; padding: 22px 40px 6px;
}
.mc {
    background: rgba(255,255,255,.03); border: 1px solid rgba(255,255,255,.07);
    border-radius: 12px; padding: 16px 18px; transition: border-color .2s;
}
.mc:hover { border-color: rgba(45,212,191,.28); }
.mc-lbl {
    font-size: .68rem; font-weight: 600; text-transform: uppercase;
    letter-spacing: .8px; color: rgba(200,230,220,.40); margin-bottom: 6px;
}
.mc-val { font-size: 1.85rem; font-weight: 800; color: #2dd4bf; line-height: 1; }
.mc-sub { font-size: .68rem; color: rgba(200,230,220,.32); margin-top: 4px; }

/* ── TABS ── */
.stTabs [data-baseweb="tab-list"] {
    background: transparent !important;
    border-bottom: 1px solid rgba(255,255,255,.07) !important;
    padding: 0 40px !important; gap: 0 !important;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important; color: rgba(200,230,220,.42) !important;
    font-weight: 500 !important; font-size: .875rem !important;
    border-bottom: 2px solid transparent !important;
    padding: 12px 20px !important; border-radius: 0 !important;
}
.stTabs [aria-selected="true"] {
    color: #2dd4bf !important; border-bottom-color: #2dd4bf !important;
}
.stTabs [data-testid="stTabsContent"] { padding: 24px 40px !important; }

/* ── CARDS ── */
.card {
    background: rgba(255,255,255,.03); border: 1px solid rgba(255,255,255,.07);
    border-radius: 12px; padding: 18px 22px; margin-bottom: 10px;
}
.card-row {
    display: grid; grid-template-columns: repeat(3,1fr);
    gap: 14px; font-size: .8rem; color: rgba(200,230,220,.52);
}
.card-lbl {
    font-size: .65rem; text-transform: uppercase; letter-spacing: .8px;
    color: rgba(200,230,220,.28); margin-bottom: 3px;
}

/* ── BADGES ── */
.badge {
    display: inline-block; padding: 2px 10px; border-radius: 100px;
    font-size: .68rem; font-weight: 700; letter-spacing: .5px; text-transform: uppercase;
}
.b-registered      { background: rgba(100,116,139,.20); color: #94a3b8; }
.b-analyzing       { background: rgba(59,130,246,.18);  color: #60a5fa; }
.b-needs_evidence  { background: rgba(234,179,8,.18);   color: #fbbf24; }
.b-ready_for_review{ background: rgba(34,197,94,.18);   color: #4ade80; }
.b-approved        { background: rgba(45,212,191,.18);  color: #2dd4bf; }
.b-rejected        { background: rgba(239,68,68,.18);   color: #f87171; }

/* ── RESULT BOXES ── */
.rbox {
    background: rgba(45,212,191,.06); border: 1px solid rgba(45,212,191,.18);
    border-radius: 10px; padding: 14px 16px; margin: 8px 0;
}
.rbox.warn   { background: rgba(234,179,8,.06);  border-color: rgba(234,179,8,.22); }
.rbox.danger { background: rgba(239,68,68,.06);  border-color: rgba(239,68,68,.22); }
.rbox.neutral{ background: rgba(255,255,255,.025); border-color: rgba(255,255,255,.08); }

.rval       { font-size: 1.5rem; font-weight: 800; color: #2dd4bf; line-height: 1; }
.rval-warn  { font-size: 1.5rem; font-weight: 800; color: #fbbf24; line-height: 1; }
.rval-danger{ font-size: 1.5rem; font-weight: 800; color: #f87171; line-height: 1; }
.rlbl       { font-size: .68rem; font-weight: 700; text-transform: uppercase;
              letter-spacing: .8px; color: rgba(200,230,220,.40); margin-bottom: 6px; }

/* ── KEY-VALUE ROWS ── */
.kv {
    display: flex; justify-content: space-between; align-items: center;
    padding: 5px 0; border-bottom: 1px solid rgba(255,255,255,.05);
    font-size: .82rem; color: rgba(200,230,220,.60);
}
.kv:last-child { border-bottom: none; }
.kv b { color: #e2efe9; }

/* ── CONFLICT ROWS ── */
.cfrow {
    display: flex; align-items: flex-start; gap: 10px;
    padding: 10px; border-radius: 8px; margin-bottom: 8px;
    background: rgba(234,179,8,.07); border: 1px solid rgba(234,179,8,.18);
}
.cfrow.crit { background: rgba(239,68,68,.07); border-color: rgba(239,68,68,.20); }
.step-hdr {
    font-size: .75rem; font-weight: 700; color: #2dd4bf;
    text-transform: uppercase; letter-spacing: 1px; margin: 14px 0 8px;
}

/* ── BUTTON ── */
.stButton > button {
    background: linear-gradient(135deg, #0d9488, #0f766e) !important;
    color: #fff !important; border: none !important; border-radius: 8px !important;
    font-weight: 700 !important; font-size: .9rem !important;
    padding: 11px 24px !important;
    box-shadow: 0 4px 18px rgba(13,148,136,.28) !important;
    transition: opacity .2s !important;
}
.stButton > button:hover { opacity: .88 !important; }

/* ── INPUTS ── */
.stTextInput input, .stNumberInput input { color: #e2efe9 !important; }
label { color: rgba(200,230,220,.65) !important; }

/* ── SELECT ── */
.stSelectbox [data-baseweb="select"] { color: #e2efe9 !important; }

/* ── MISC ── */
hr { border-color: rgba(255,255,255,.07) !important; }
::-webkit-scrollbar { width: 5px; }
::-webkit-scrollbar-track { background: #0a0f0d; }
::-webkit-scrollbar-thumb { background: rgba(45,212,191,.22); border-radius: 3px; }

/* ══ RESPONSIVE ══ */
@media (max-width: 1024px) {
    .mgrid { grid-template-columns: repeat(2,1fr) !important; padding: 16px 24px 4px !important; }
    .stTabs [data-testid="stTabsContent"] { padding: 16px 20px !important; }
    .dnav { padding: 12px 24px !important; }
}
@media (max-width: 768px) {
    .mgrid { grid-template-columns: repeat(2,1fr) !important; padding: 12px 16px 4px !important; }
    .card-row { grid-template-columns: 1fr 1fr !important; }
    .stTabs [data-baseweb="tab-list"] { padding: 0 8px !important; overflow-x: auto !important; }
    .stTabs [data-baseweb="tab"] { padding: 10px 12px !important; font-size: .78rem !important; }
    .stTabs [data-testid="stTabsContent"] { padding: 14px 14px !important; }
    .dnav { padding: 10px 16px !important; }
    .dnav-logo { font-size: .9rem !important; }
}
@media (max-width: 480px) {
    .mgrid { gap: 8px !important; }
    .mc-val { font-size: 1.35rem !important; }
    .mc { padding: 10px 12px !important; }
    .card { padding: 12px 14px !important; }
    .rbox { padding: 10px 12px !important; }
    .kv { font-size: .75rem !important; }
    .badge { font-size: .62rem !important; padding: 2px 7px !important; }
}
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
#  LANDING PAGE
# ══════════════════════════════════════════════════════════════
if not st.session_state.show_dashboard:

    # Background image injection
    st.markdown("""
    <script>
    (function inject(){
        var c = window.parent.document.querySelector('[data-testid="stAppViewContainer"]');
        if(!c){ setTimeout(inject,200); return; }
        c.style.backgroundImage =
            "linear-gradient(to bottom,rgba(3,12,8,.18) 0%,rgba(3,12,8,.52) 45%,rgba(3,12,8,.90) 100%),"
            +"url('https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=1920&q=80')";
        c.style.backgroundSize="cover";
        c.style.backgroundPosition="center top";
        c.style.backgroundRepeat="no-repeat";
        c.style.backgroundAttachment="fixed";
        c.style.minHeight="100vh";
    })();
    </script>
    <style>
    /* Hide the Streamlit button completely — nav button is HTML */
    section[data-testid="stMain"] .stButton{ display:none !important; }
    </style>
    """, unsafe_allow_html=True)

    # Full landing page HTML — nav "Open Dashboard →" triggers hidden Streamlit button via JS
    st.markdown("""
    <style>
    .lnav {
        display:flex; align-items:center; justify-content:space-between;
        padding:26px 60px 0; position:relative; z-index:10;
    }
    .lnav-logo {
        font-size:1.25rem; font-weight:800; color:#fff; letter-spacing:-.3px;
        display:flex; align-items:center; gap:8px;
    }
    .lnav-logo span { color:#2dd4bf; }
    .lnav-links { display:flex; gap:30px; }
    .lnav-links a {
        color:rgba(255,255,255,.65); text-decoration:none;
        font-size:.875rem; font-weight:500; transition:color .2s;
    }
    .lnav-links a:hover { color:#fff; }
    .lnav-cta {
        border:1.5px solid rgba(255,255,255,.50); color:#fff;
        padding:8px 20px; border-radius:6px; font-size:.82rem; font-weight:600;
        cursor:pointer; background:transparent; transition:background .2s,border-color .2s;
        font-family:'Inter',sans-serif; letter-spacing:.2px;
    }
    .lnav-cta:hover { background:rgba(255,255,255,.10); border-color:rgba(255,255,255,.80); }

    .hero {
        display:flex; flex-direction:column; align-items:center;
        justify-content:center; text-align:center;
        padding:88px 32px 60px; min-height:72vh;
    }
    .hero-eyebrow {
        font-size:.63rem; font-weight:700; letter-spacing:4px;
        color:rgba(255,255,255,.42); text-transform:uppercase; margin-bottom:22px;
    }
    .hero h1 {
        font-size:clamp(2rem,4.5vw,3.8rem); font-weight:800; line-height:1.1;
        color:#fff; letter-spacing:-1px; max-width:820px; margin:0 auto;
    }
    .hero h1 em { color:#2dd4bf; font-style:normal; }
    .hero p {
        margin-top:18px; font-size:.98rem; color:rgba(255,255,255,.56);
        max-width:440px; line-height:1.65;
    }
    .hero-pills {
        display:flex; gap:10px; justify-content:center;
        flex-wrap:wrap; margin-top:40px;
    }
    .pill {
        display:inline-flex; align-items:center; gap:8px;
        background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.15);
        border-radius:100px; padding:9px 20px; font-size:.72rem; font-weight:700;
        letter-spacing:2px; text-transform:uppercase; color:rgba(255,255,255,.85);
    }
    .scroll-hint {
        display:flex; flex-direction:column; align-items:center; gap:6px;
        padding-bottom:40px; color:rgba(255,255,255,.28); font-size:.8rem;
    }
    .scroll-mouse {
        width:20px; height:32px; border:2px solid rgba(255,255,255,.28);
        border-radius:10px; display:flex; align-items:flex-start;
        justify-content:center; padding-top:4px;
    }
    .scroll-dot {
        width:3px; height:6px; background:rgba(255,255,255,.45); border-radius:2px;
    }
    @media(max-width:768px){
        .lnav{ padding:18px 24px 0; }
        .lnav-links{ display:none; }
        .hero{ padding:60px 20px 40px; }
    }
    </style>

    <!-- NAV -->
    <div class="lnav">
        <div class="lnav-logo">
            &#127758; Blue<span>Carbon</span>Guard
        </div>
        <div class="lnav-links">
            <a href="#">Dashboard</a>
            <a href="#">Projects</a>
            <a href="#">Evidence</a>
            <a href="#">Agents</a>
        </div>
        <button class="lnav-cta" onclick="
            var btns = window.parent.document.querySelectorAll('button');
            for(var i=0;i<btns.length;i++){
                if(btns[i].innerText.trim().startsWith('Open Dashboard')){
                    btns[i].click(); break;
                }
            }
        ">Open Dashboard &rarr;</button>
    </div>

    <!-- HERO -->
    <div class="hero">
        <div class="hero-eyebrow">BLUE CARBON MRV &nbsp;&#183;&nbsp; AGENTIC AI</div>
        <h1>
            Blue Carbon Verification<br>
            <em>with Multi-Agent Intelligence</em>
        </h1>
        <p>
            Evidence-driven monitoring, carbon assessment and verification
            across coastal ecosystems.
        </p>
        <div class="hero-pills">
            <span class="pill">&#127807;&nbsp; Mangrove</span>
            <span class="pill">&#127807;&nbsp; Seagrass</span>
            <span class="pill">&#127965;&nbsp; Salt Marsh</span>
        </div>
    </div>

    <!-- SCROLL HINT -->
    <div class="scroll-hint">
        <div class="scroll-mouse"><div class="scroll-dot"></div></div>
        <span>&#8595;</span>
    </div>
    """, unsafe_allow_html=True)

    # Hidden Streamlit button — triggered by the nav CTA via JS click above
    if st.button("Open Dashboard →", key="open_dash_hidden"):
        st.session_state.show_dashboard = True
        st.rerun()

    st.stop()


# ══════════════════════════════════════════════════════════════
#  DASHBOARD
# ══════════════════════════════════════════════════════════════
st.markdown("""
<script>
(function(){
    var el = window.parent.document.querySelector('[data-testid="stAppViewContainer"]');
    if(el){ el.style.backgroundImage="none"; el.style.background="#0a0f0d"; }
})();
</script>""", unsafe_allow_html=True)

# ── Backend status ────────────────────────────────────────────
try:
    health     = requests.get(f"{BACKEND_URL}/health", timeout=2).json()
    backend_ok = True
    db_ok      = health.get("database", "") == "healthy"
except Exception:
    backend_ok = False
    db_ok      = False

pill_cls = "dpill" if backend_ok else "dpill off"
pill_txt = "&#9679; Online" if backend_ok else "&#9679; Offline"

st.markdown(f"""
<div class="dnav">
    <div class="dnav-logo">&#127754; Blue<b>Carbon</b>Guard</div>
    <div style="display:flex;align-items:center;gap:16px;">
        <div class="{pill_cls}">{pill_txt}</div>
        <div style="font-size:.72rem;color:rgba(200,230,220,.32);">
            DB: {"healthy" if db_ok else "unreachable"}
        </div>
    </div>
</div>""", unsafe_allow_html=True)

# ── Fetch projects ────────────────────────────────────────────
projects_list = []
if backend_ok:
    try:
        resp = requests.get(f"{BACKEND_URL}/projects", timeout=3)
        if resp.status_code == 200:
            projects_list = resp.json()
    except Exception:
        pass

total      = len(projects_list)
analyzing  = sum(1 for p in projects_list if p.get("status") in ("registered", "analyzing"))
needs_ev   = sum(1 for p in projects_list if p.get("status") == "needs_evidence")
ready      = sum(1 for p in projects_list if p.get("status") == "ready_for_review")

st.markdown(f"""
<div class="mgrid">
    <div class="mc">
        <div class="mc-lbl">Total Projects</div>
        <div class="mc-val">{total}</div>
        <div class="mc-sub">Registered</div>
    </div>
    <div class="mc">
        <div class="mc-lbl">Under Analysis</div>
        <div class="mc-val" style="color:#60a5fa">{analyzing}</div>
        <div class="mc-sub">Agents active</div>
    </div>
    <div class="mc">
        <div class="mc-lbl">Needs Evidence</div>
        <div class="mc-val" style="color:#fbbf24">{needs_ev}</div>
        <div class="mc-sub">Gaps found</div>
    </div>
    <div class="mc">
        <div class="mc-lbl">Ready for Review</div>
        <div class="mc-val" style="color:#4ade80">{ready}</div>
        <div class="mc-sub">Human queue</div>
    </div>
</div>""", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs([
    "&#128202;  Projects",
    "&#128221;  Register",
    "&#129302;  Agent Activity",
    "&#128737;&#65039;  Human Review",
])


# ══════════════════════════════════════════════════════════════
# TAB 1 — Projects
# ══════════════════════════════════════════════════════════════
with tab1:
    if not backend_ok:
        st.error("Backend offline — run: `uvicorn backend.main:app --reload`")
    elif not projects_list:
        st.markdown("""
        <div style="text-align:center;padding:72px 20px;">
            <div style="font-size:3rem;margin-bottom:14px;">🌊</div>
            <div style="font-size:1rem;font-weight:600;color:rgba(200,230,220,.5);">No projects yet</div>
            <div style="font-size:.85rem;color:rgba(200,230,220,.28);margin-top:6px;">
                Use the Register tab to add your first blue carbon project
            </div>
        </div>""", unsafe_allow_html=True)
    else:
        # Refresh button
        if st.button("🔄 Refresh Projects", key="refresh_projects"):
            st.rerun()

        for proj in projects_list:
            status   = proj.get("status", "registered")
            docs_cnt = len(proj.get("documents", []))
            try:
                lat = f"{float(proj.get('location_lat', 0)):.4f}"
                lon = f"{float(proj.get('location_lon', 0)):.4f}"
            except Exception:
                lat, lon = "—", "—"
            ptype = proj.get("project_type", "").replace("_", " ").title()
            pname = proj.get("project_name", "Unnamed")
            pid_  = proj.get("project_id", "")

            st.markdown(f"""
            <div class="card">
              <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;">
                <span style="font-weight:700;font-size:.95rem;color:#e2efe9;">
                  🌿 {pname}
                  <span style="color:rgba(200,230,220,.28);font-weight:400;font-size:.8rem;margin-left:8px;">
                    #{pid_}
                  </span>
                </span>
                <span class="badge b-{status}">{status.replace('_', ' ')}</span>
              </div>
              <div class="card-row">
                <div><div class="card-lbl">Ecosystem</div>{ptype}</div>
                <div><div class="card-lbl">Location</div>{lat}, {lon}</div>
                <div><div class="card-lbl">Documents</div>{docs_cnt} file(s)</div>
              </div>
            </div>""", unsafe_allow_html=True)

            if proj.get("documents"):
                with st.expander(f"📄 Documents — {pname}"):
                    for d in proj["documents"]:
                        st.markdown(
                            f"<div class='kv'><span>📎 {d.get('filename','')}</span>"
                            f"<span style='color:rgba(45,212,191,.8);'>{d.get('doc_type','')}</span></div>",
                            unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# TAB 2 — Register
# ══════════════════════════════════════════════════════════════
with tab2:
    if not backend_ok:
        st.error("Backend offline — cannot register projects.")
    else:
        st.markdown("<div style='max-width:680px'>", unsafe_allow_html=True)
        with st.form("reg_form", clear_on_submit=False):
            p_name = st.text_input("Project Name *", placeholder="e.g., Sundarbans Mangrove Restoration")
            fc1, fc2, fc3 = st.columns(3)
            with fc1:
                p_type = st.selectbox("Ecosystem *", [
                    "mangrove_restoration", "afforestation", "reforestation",
                    "seagrass_meadow", "salt_marsh", "coastal_wetland", "blue_carbon"])
            with fc2:
                p_lat = st.number_input("Latitude *",  value=21.9497, format="%.4f", min_value=-90.0,  max_value=90.0)
            with fc3:
                p_lon = st.number_input("Longitude *", value=88.2314, format="%.4f", min_value=-180.0, max_value=180.0)
            fd1, fd2 = st.columns(2)
            with fd1:
                p_base = st.date_input("Baseline Start *", value=date(2022, 1, 1))
            with fd2:
                p_mon  = st.date_input("Monitoring End *",  value=date(2030, 12, 31))
            uploaded = st.file_uploader(
                "Upload Documents (PDF / DOCX)",
                type=["pdf", "docx"],
                accept_multiple_files=True)
            doc_cat = st.selectbox("Document Category", [
                "project_proposal", "monitoring_report", "baseline_evidence",
                "coordinates_boundary", "land_documentation", "satellite_data", "other"])
            sub = st.form_submit_button("Register Project", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

        if sub:
            if not p_name.strip():
                st.error("Project name is required.")
            elif p_base >= p_mon:
                st.error("Monitoring End must be after Baseline Start.")
            else:
                try:
                    with st.spinner("Registering project and running initial analysis…"):
                        res = requests.post(f"{BACKEND_URL}/projects", json={
                            "project_name":  p_name.strip(),
                            "project_type":  p_type,
                            "location_lat":  float(p_lat),
                            "location_lon":  float(p_lon),
                            "baseline_start": p_base.isoformat(),
                            "monitoring_end": p_mon.isoformat(),
                        }, timeout=30)

                    if res.status_code == 201:
                        proj_data  = res.json()
                        new_id     = proj_data["project_id"]
                        new_status = proj_data.get("status", "analyzing")

                        # Upload documents if provided
                        if uploaded:
                            with st.spinner(f"Uploading {len(uploaded)} document(s)…"):
                                dr = requests.post(
                                    f"{BACKEND_URL}/projects/{new_id}/documents",
                                    files=[("files", (f.name, f.getvalue(), f.type)) for f in uploaded],
                                    data={"doc_type": doc_cat},
                                    timeout=30)
                            if dr.status_code == 201:
                                st.info(f"✅ {len(dr.json())} document(s) uploaded successfully.")
                            else:
                                st.warning(f"Documents upload failed: {dr.text[:200]}")

                        # Status result badge
                        STATUS_INFO = {
                            "needs_evidence":   ("⚠️", "warn",    "Needs Evidence — upload missing documents"),
                            "ready_for_review": ("✅", "rbox",    "Ready for Review — queued for human certification"),
                            "analyzing":        ("🔄", "neutral", "Analyzing — agents still running"),
                            "rejected":         ("❌", "danger",  "Rejected — check Agent Activity for details"),
                        }
                        icon, box, label = STATUS_INFO.get(new_status, ("📋", "neutral", new_status))
                        st.markdown(f"""
                        <div class="rbox {box}" style="margin-top:14px;">
                            <div class="rlbl">Project Registered</div>
                            <div style="font-size:1.1rem;font-weight:800;color:#e2efe9;margin:6px 0;">
                                {icon} {p_name}
                                <span style="font-size:.78rem;font-weight:400;
                                             color:rgba(200,230,220,.4);margin-left:8px;">#{new_id}</span>
                            </div>
                            <div style="font-size:.82rem;color:rgba(200,230,220,.6);margin-top:4px;">
                                {label}
                            </div>
                        </div>""", unsafe_allow_html=True)
                        st.caption("Go to Projects tab to view this project, or Agent Activity to run the full pipeline.")
                    else:
                        st.error(f"Registration failed ({res.status_code}): {res.text[:300]}")
                except requests.exceptions.Timeout:
                    st.error("Request timed out. The backend may be busy — try again.")
                except requests.exceptions.ConnectionError:
                    st.error("Cannot reach backend. Is it running on port 8000?")
                except Exception as e:
                    st.error(f"Unexpected error: {e}")


# ══════════════════════════════════════════════════════════════
# TAB 3 — Agent Activity
# ══════════════════════════════════════════════════════════════
with tab3:
    if not backend_ok:
        st.error("Backend offline.")
    elif not projects_list:
        st.info("Register a project first to use Agent Activity.")
    else:
        pid = st.selectbox(
            "Select Project",
            options=[(p["project_id"], p["project_name"]) for p in projects_list],
            format_func=lambda x: f"{x[1]}  (#{x[0]})",
            key="agent_project_sel"
        )[0]

        st.divider()

        # ── Row 1: Individual agent buttons ──────────────────────────────
        btn_understand = st.button("📋 Project Understanding", use_container_width=True, key="btn_understand")
        btn_docanalysis = st.button("📄 Document Analysis", use_container_width=True, key="btn_docanalysis")
        btn_checklist   = st.button("✅ Evidence Checklist", use_container_width=True, key="btn_checklist")

        if btn_understand:
            with st.spinner("Indexing documents and classifying evidence…"):
                try:
                    r       = requests.post(f"{BACKEND_URL}/projects/{pid}/understand", timeout=45)
                    r.raise_for_status()
                    data    = r.json()
                    found   = data.get("available_evidence", [])
                    missing = data.get("missing_evidence", [])

                    col_a, col_b = st.columns(2)
                    col_a.metric("Categories Found",   len(found))
                    col_b.metric("Categories Missing", len(missing))

                    if found:
                        st.markdown(
                            "**Found:** " +
                            "  ".join(f"`{e.replace('_',' ')}`" for e in found))
                    if missing:
                        st.markdown(
                            "**Missing:** " +
                            "  ".join(f"`{e.replace('_',' ')}`" for e in missing))
                    if data.get("reasoning"):
                        st.caption(data["reasoning"])
                except Exception as e:
                    st.error(f"Project Understanding failed: {e}")

        if btn_docanalysis:
            with st.spinner("Extracting dates, coordinates, activities…"):
                try:
                    r = requests.post(
                        f"{BACKEND_URL}/projects/{pid}/analyze-documents", timeout=30)
                    r.raise_for_status()
                    data    = r.json()
                    results = data.get("results", [])
                    flags_t = sum(len(d.get("inconsistencies_flagged", [])) for d in results)

                    col_a, col_b = st.columns(2)
                    col_a.metric("Documents Analyzed", data.get("documents_analyzed", 0))
                    col_b.metric("Inconsistency Flags", flags_t)

                    for doc in results:
                        has_flag = bool(doc.get("inconsistencies_flagged"))
                        box_cls  = "warn" if has_flag else "neutral"
                        acts     = ", ".join(doc.get("activities_extracted", [])) or "—"
                        flag_html = (
                            f"<div style='color:#fbbf24;font-size:.75rem;margin-top:6px;'>"
                            f"⚠ {len(doc.get('inconsistencies_flagged',[]))} inconsistency flag(s)</div>"
                            if has_flag else ""
                        )
                        st.markdown(f"""
                        <div class="rbox {box_cls}">
                          <div class="rlbl">{doc.get('filename','')}</div>
                          <div class="kv"><span>Category</span>
                            <b>{doc.get('category_inferred','').replace('_',' ').title()}</b></div>
                          <div class="kv"><span>Dates found</span>
                            <b>{len(doc.get('dates_extracted',[]))}</b></div>
                          <div class="kv"><span>Activities</span><b>{acts}</b></div>
                          {flag_html}
                        </div>""", unsafe_allow_html=True)
                except Exception as e:
                    st.error(f"Document Analysis failed: {e}")

        if btn_checklist:
            with st.spinner("Loading evidence checklist…"):
                try:
                    r = requests.get(
                        f"{BACKEND_URL}/projects/{pid}/knowledge-checklist", timeout=15)
                    r.raise_for_status()
                    data      = r.json()
                    checklist = data.get("checklist", [])
                    st.metric("Checklist Items", len(checklist))
                    for item in checklist:
                        w     = item.get("weight", 1)
                        color = "#4ade80" if w >= 4 else "#fbbf24" if w >= 3 else "#94a3b8"
                        cat   = item.get("category", "").replace("_", " ").title()
                        st.markdown(
                            f"<div class='kv'>"
                            f"<span>{cat}</span>"
                            f"<span style='color:{color};font-weight:600;'>Weight {w}</span>"
                            f"</div>", unsafe_allow_html=True)
                except Exception as e:
                    st.error(f"Checklist failed: {e}")

        st.divider()

        # ── Row 2: Carbon + MRV ───────────────────────────────────────────
        btn_carbon = st.button("💰 Carbon Impact Calculator", use_container_width=True, key="btn_carbon")
        btn_mrv    = st.button("🔬 MRV Verification (10 Criteria)", use_container_width=True, key="btn_mrv")

        if btn_carbon:
            with st.spinner("Running IPCC + CCN model…"):
                try:
                    r = requests.post(
                        f"{BACKEND_URL}/projects/{pid}/calculate-carbon", timeout=30)
                    r.raise_for_status()
                    data = r.json()
                    ci   = data.get("carbon_impact", {})

                    col_a, col_b, col_c = st.columns(3)
                    col_a.metric("Annual Seq.",
                                 f"{ci.get('annual_sequestration', 0):.1f} tCO2/yr")
                    col_b.metric("Credits",
                                 f"{ci.get('carbon_credits', 0):.0f}")
                    col_c.metric("Revenue",
                                 f"${ci.get('estimated_revenue_usd', 0):,.0f}")

                    st.markdown(f"""
                    <div class="rbox neutral">
                      <div class="kv"><span>Confidence</span>
                        <b>{ci.get('confidence_pct', 0):.0f}%</b></div>
                      <div class="kv"><span>Methodology</span>
                        <b style="font-size:.73rem">{ci.get('methodology','')}</b></div>
                      <div class="kv"><span>Duration</span>
                        <b>{ci.get('duration_years', 0)} years</b></div>
                    </div>""", unsafe_allow_html=True)

                    sdgs = ci.get("sdg_contributions", [])
                    if sdgs:
                        st.markdown("**SDG Contributions:**")
                        for sdg in sdgs:
                            sc = sdg.get("score", 0)
                            st.write(f"SDG {sdg.get('goal')} {sdg.get('name')}  —  `{sc}/100`")
                except Exception as e:
                    st.error(f"Carbon Calculator failed: {e}")

        if btn_mrv:
            with st.spinner("Running scientific MRV verification…"):
                try:
                    r = requests.post(
                        f"{BACKEND_URL}/projects/{pid}/mrv-verify", timeout=60)
                    r.raise_for_status()
                    data  = r.json()
                    rep   = data.get("mrv_report", {})
                    score = float(rep.get("overall_score", 0))
                    dec   = rep.get("decision", "N/A")

                    icon = "✅" if score >= 0.8 else ("⚠️" if score >= 0.55 else "❌")
                    box  = "rbox" if score >= 0.8 else ("rbox warn" if score >= 0.55 else "rbox danger")
                    rval_cls = "rval" if score >= 0.8 else ("rval-warn" if score >= 0.55 else "rval-danger")
                    score_pct = f"{score:.1%}"

                    st.markdown(f"""
                    <div class="{box}">
                      <div class="rlbl">MRV Overall Score</div>
                      <div class="{rval_cls}">{score_pct}</div>
                      <div style="margin-top:8px;font-size:.85rem;color:#e2efe9;">
                        {icon} {dec}</div>
                    </div>""", unsafe_allow_html=True)

                    st.progress(score)

                    for rec in rep.get("recommendations", []):
                        st.write(f"→ {rec}")

                    for cr in rep.get("criteria_results", []):
                        tick  = "✅" if cr.get("passed") else "❌"
                        name  = cr.get("criteria", "").replace("_", " ").title()
                        sc2   = cr.get("score", 0)
                        dets  = cr.get("details", "")
                        st.markdown(
                            f"{tick} **{name}** — `{sc2:.2f}`\n\n"
                            f"<span style='font-size:.73rem;color:rgba(200,230,220,.42);'>"
                            f"{dets}</span>",
                            unsafe_allow_html=True)
                except Exception as e:
                    st.error(f"MRV Verification failed: {e}")

        st.divider()

        # ── Full 7-Agent Pipeline ─────────────────────────────────────────
        st.markdown(
            "<div style='font-size:.85rem;font-weight:700;color:#2dd4bf;"
            "text-transform:uppercase;letter-spacing:1px;margin-bottom:10px;'>"
            "Full Verification Pipeline — All 7 Agents</div>",
            unsafe_allow_html=True)

        fp1, fp2 = st.columns([2, 1])
        with fp1:
            claimed_ha = st.number_input(
                "Claimed area (ha) — 0 = auto-detect from documents",
                value=0.0, min_value=0.0, step=10.0,
                key="claimed_ha_input",
                help="Set to 0 to let the Geo Agent extract area from uploaded documents.")
        with fp2:
            scenario = st.selectbox(
                "Scenario",
                ["normal", "complete", "incomplete", "contradictory", "satellite_mismatch"],
                key="scenario_sel",
                help="Use 'normal' for real projects. Others are for demo/testing only.")

        if st.button("🚀 Run Full 7-Agent Pipeline", use_container_width=True, key="btn_pipeline"):
            with st.spinner("Running 7-agent pipeline… this may take up to 60 seconds."):
                try:
                    r = requests.post(
                        f"{BACKEND_URL}/projects/{pid}/full-verification",
                        params={"claimed_area_ha": claimed_ha, "scenario": scenario},
                        timeout=120)
                    r.raise_for_status()
                    data = r.json()

                    dec    = data.get("final_decision", "N/A")
                    pstatus = data.get("project_status", "")

                    DECISION_ICON = {
                        "READY_FOR_REVIEW": "✅", "FLAG_FOR_REVIEW": "⚠️",
                        "REQUEST_EVIDENCE": "📋"}
                    DECISION_BOX = {
                        "READY_FOR_REVIEW": "rbox", "FLAG_FOR_REVIEW": "rbox warn",
                        "REQUEST_EVIDENCE": "rbox warn"}

                    d_icon = DECISION_ICON.get(dec, "❓")
                    d_box  = DECISION_BOX.get(dec, "rbox neutral")

                    st.markdown(f"""
                    <div class="{d_box}" style="margin-bottom:20px;">
                        <div class="rlbl">Final Decision</div>
                        <div style="font-size:1.55rem;font-weight:800;color:#e2efe9;line-height:1;">
                            {html.escape(str(d_icon + ' ' + dec.replace('_', ' ')))}
                        </div>
                        <div style="font-size:.75rem;color:rgba(200,230,220,.42);margin-top:6px;">
                            Project status updated to: <b style="color:#e2efe9;">{html.escape(str(pstatus))}</b>
                        </div>
                    </div>""", unsafe_allow_html=True)

                    steps = data.get("pipeline_steps", {})
                    lc, rc = st.columns(2)

                    with lc:
                        # Step 1 — Document Understanding
                        s1      = steps.get("1_document_understanding", {})
                        found2  = s1.get("available_evidence", [])
                        missing2 = s1.get("missing_evidence", [])
                        st.markdown("<div class='step-hdr'>1 · Document Understanding</div>",
                                    unsafe_allow_html=True)
                        cats_str = html.escape(" · ".join(e.replace("_", " ") for e in found2) or "—")
                        st.markdown(f"""
                        <div class="rbox neutral">
                          <div class="kv"><span>Found</span>
                            <b style="color:#4ade80">{len(found2)} / 6</b></div>
                          <div class="kv"><span>Missing</span>
                            <b style="color:#f87171">{len(missing2)}</b></div>
                          <div style="font-size:.73rem;color:rgba(200,230,220,.45);margin-top:6px;">
                            {cats_str}
                          </div>
                        </div>""", unsafe_allow_html=True)

                        # Step 2 — MRV Score
                        s2   = steps.get("2_mrv_score", {})
                        sc2  = float(s2.get("score", 0))
                        sc2_pct = f"{sc2:.1%}"
                        rval2 = "rval" if sc2 >= 0.8 else "rval-warn"
                        st.markdown("<div class='step-hdr'>2 · MRV Score</div>",
                                    unsafe_allow_html=True)
                        st.markdown(f"""
                        <div class="rbox neutral">
                          <div class="{rval2}">{sc2_pct}</div>
                          <div style="font-size:.73rem;color:rgba(200,230,220,.42);margin-top:6px;">
                            {html.escape(str(s2.get('decision',''))[:55])}
                          </div>
                        </div>""", unsafe_allow_html=True)

                        # Step 3 — Geo Agent
                        s3    = steps.get("3_geo_agent", {})
                        delta_raw = s3.get("delta_pct")
                        delta = float(delta_raw) if delta_raw is not None else None
                        dcol  = "#9ca3af" if delta is None else "#f87171" if delta > 25 else "#fbbf24" if delta > 12 else "#4ade80"
                        st.markdown("<div class='step-hdr'>3 · Geo Agent</div>",
                                    unsafe_allow_html=True)
                        st.markdown(f"""
                        <div class="rbox neutral">
                          <div class="kv"><span>Claimed</span>
                            <b>{html.escape(str(s3.get('claimed_ha') if s3.get('claimed_ha') is not None else '—'))} ha</b></div>
                          <div class="kv"><span>Measured</span>
                            <b>{html.escape(str(s3.get('measured_ha') if s3.get('measured_ha') is not None else '—'))} ha</b></div>
                          <div class="kv"><span>Area delta</span>
                            <b style="color:{dcol}">{f'{delta:.1f}%' if delta is not None else 'Unavailable'}</b></div>
                          <div class="kv"><span>Method</span>
                            <b>{html.escape(str(s3.get('method', '')))}</b></div>
                        </div>""", unsafe_allow_html=True)

                        # Step 4 — Satellite
                        s4   = steps.get("4_satellite_agent", {})
                        ndvi = float(s4.get("ndvi_change", 0))
                        is_demo_satellite = s4.get("data_source") == "simulated_sentinel2"
                        ncol = "#9ca3af" if is_demo_satellite else "#f87171" if ndvi < 0.05 else "#fbbf24" if ndvi < 0.10 else "#4ade80"
                        st.markdown("<div class='step-hdr'>4 · Satellite Agent</div>",
                                    unsafe_allow_html=True)
                        st.markdown(f"""
                        <div class="rbox neutral">
                          <div class="kv"><span>{'Demo NDVI Change' if s4.get('data_source') == 'simulated_sentinel2' else 'NDVI Change'}</span>
                            <b style="color:{ncol}">+{ndvi:.3f}</b></div>
                          <div class="kv"><span>Detected area</span>
                            <b>{html.escape(str(s4.get('detected_ha') if s4.get('detected_ha') is not None else '—'))} ha</b></div>
                          <div class="kv"><span>Vegetation</span>
                            <b>{html.escape(str(s4.get('health', '—')))}</b></div>
                          <div class="kv"><span>Source</span>
                            <b>{html.escape(str(s4.get('data_source', 'unknown')))}</b></div>
                        </div>""", unsafe_allow_html=True)
                        for flag in s4.get("flags", []):
                            st.warning(flag)

                    with rc:
                        # Step 5 — Carbon
                        s5 = steps.get("5_carbon_agent", {})
                        has_carbon_estimate = s5.get("annual_sequestration") is not None
                        annual_seq = float(s5.get("annual_sequestration") or 0)
                        credits    = float(s5.get("credits") or 0)
                        revenue    = float(s5.get("revenue_usd") or 0)
                        st.markdown("<div class='step-hdr'>5 · Carbon Agent</div>",
                                    unsafe_allow_html=True)
                        st.markdown(f"""
                        <div class="rbox neutral">
                          <div class="kv"><span>Annual Seq. estimate</span>
                            <b>{f'{annual_seq:.1f} tCO2/yr' if has_carbon_estimate else 'Unavailable'}</b></div>
                          <div class="kv"><span>Credits estimate</span>
                            <b>{f'{credits:.0f}' if has_carbon_estimate else '—'}</b></div>
                          <div class="kv"><span>Revenue estimate</span>
                            <b>{f'${revenue:,.0f}' if has_carbon_estimate else '—'}</b></div>
                          <div style="font-size:.7rem;color:rgba(200,230,220,.45)">{'Based on claimed area; not measured carbon.' if has_carbon_estimate else 'No area claim available; no carbon estimate produced.'}</div>
                        </div>""", unsafe_allow_html=True)

                        # Step 6 — Contradiction
                        s6    = steps.get("6_contradiction_agent", {})
                        ncrit = int(s6.get("critical", 0))
                        nwarn = int(s6.get("warnings", 0))
                        ccol  = "#f87171" if ncrit else "#fbbf24" if nwarn else "#4ade80"
                        st.markdown("<div class='step-hdr'>6 · Contradiction Agent</div>",
                                    unsafe_allow_html=True)
                        st.markdown(f"""
                        <div class="rbox neutral">
                          <div class="kv"><span>Total conflicts</span>
                            <b style="color:{ccol}">{s6.get('conflicts_found', 0)}</b></div>
                          <div class="kv"><span>Critical</span>
                            <b style="color:#f87171">{ncrit}</b></div>
                          <div class="kv"><span>Warnings</span>
                            <b style="color:#fbbf24">{nwarn}</b></div>
                        </div>""", unsafe_allow_html=True)

                        for conf in s6.get("conflicts", []):
                            sev     = conf.get("severity", "")
                            row_cls = "cfrow crit" if sev == "CRITICAL" else "cfrow"
                            ico     = "🔴" if sev == "CRITICAL" else "🟡"
                            ctype   = conf.get("conflict_type", "").replace("_", " ").title()
                            cdesc   = html.escape(str(conf.get("description", ""))[:85])
                            st.markdown(f"""
                            <div class="{row_cls}">
                              <span>{ico}</span>
                              <div>
                                <div style="font-size:.78rem;font-weight:700;color:#e2efe9;">{html.escape(ctype)}</div>
                                <div style="font-size:.73rem;color:rgba(200,230,220,.52);margin-top:2px;">
                                  {cdesc}</div>
                              </div>
                            </div>""", unsafe_allow_html=True)

                        # Step 7 — Reflection
                        s7   = steps.get("7_reflection_agent", {})
                        dec7 = s7.get("decision", "")
                        if dec7 == "READY_FOR_REVIEW":
                            rb7 = "rbox"
                        elif "FLAG" in dec7 or "EVIDENCE" in dec7 or "HUMAN" in dec7:
                            rb7 = "rbox warn"
                        else:
                            rb7 = "rbox warn"
                        reasoning = html.escape(str(s7.get("reasoning", ""))[:250])
                        decision_text = html.escape(str(dec7).replace('_', ' '))

                        st.markdown("<div class='step-hdr'>7 · Reflection Agent</div>",
                                    unsafe_allow_html=True)
                        st.markdown(f"""
                        <div class="{rb7}">
                          <div class="kv"><span>Decision</span>
                            <b>{decision_text}</b></div>
                          <div class="kv"><span>Decision type</span>
                            <b>Advisory; human review is final</b></div>
                          <div style="font-size:.73rem;color:rgba(200,230,220,.48);
                                      margin-top:8px;line-height:1.5;">
                            {reasoning}
                          </div>
                        </div>""", unsafe_allow_html=True)

                        for action in s7.get("evidence_requests", [])[:3]:
                            st.markdown(
                                f"<div style='font-size:.75rem;color:rgba(200,230,220,.55);"
                                f"margin:3px 0;'>→ Provide {html.escape(str(action).replace('_', ' '))}</div>",
                                unsafe_allow_html=True)

                except requests.exceptions.Timeout:
                    st.error("Pipeline timed out. Retry, or check backend logs for the slow stage.")
                except requests.exceptions.ConnectionError:
                    st.error("Cannot reach backend.")
                except Exception as e:
                    st.error(f"Pipeline error: {e}")

        st.divider()

        # ── ReAct + Multi-Agent ───────────────────────────────────────────
        btn_react  = st.button("🧠 ReAct Agent (Autonomous)", use_container_width=True, key="btn_react")
        btn_multi  = st.button("👥 Multi-Agent System",       use_container_width=True, key="btn_multi")

        if btn_react:
            with st.spinner("Think → Act → Observe → Reflect…"):
                try:
                    r = requests.post(
                        f"{BACKEND_URL}/projects/{pid}/verify-agentic", timeout=90)
                    r.raise_for_status()
                    data   = r.json()
                    result = data.get("result", {})
                    llm_b  = data.get("llm_backend", {}).get("backend", "N/A")

                    st.markdown(f"""
                    <div class="rbox neutral">
                      <div class="kv"><span>Status</span>
                        <b>{result.get('status', '—')}</b></div>
                      <div class="kv"><span>Iterations</span>
                        <b>{result.get('iterations', 0)}</b></div>
                      <div class="kv"><span>Actions taken</span>
                        <b>{result.get('actions_taken', 0)}</b></div>
                      <div class="kv"><span>LLM backend</span>
                        <b>{llm_b}</b></div>
                    </div>""", unsafe_allow_html=True)

                    for step in result.get("reasoning_trace", [])[:5]:
                        act = step.get("action", "")
                        ref = step.get("reflection", "")[:60]
                        st.markdown(
                            f"<div style='font-size:.73rem;color:rgba(200,230,220,.52);"
                            f"border-left:2px solid rgba(45,212,191,.3);padding-left:8px;margin:4px 0;'>"
                            f"<b>{act}</b> → {ref}</div>",
                            unsafe_allow_html=True)
                except Exception as e:
                    st.error(f"ReAct Agent failed: {e}")

        if btn_multi:
            with st.spinner("Coordinator → Evidence + Validator + Planner…"):
                try:
                    r = requests.post(
                        f"{BACKEND_URL}/projects/{pid}/verify-multi-agent", timeout=90)
                    r.raise_for_status()
                    data = r.json()
                    rep  = data.get("result", {})
                    sc   = float(rep.get("completeness_score", 0))
                    scol = "#4ade80" if sc >= 0.8 else "#fbbf24" if sc >= 0.5 else "#f87171"
                    sc_pct = f"{sc:.1%}"

                    st.markdown(f"""
                    <div class="rbox neutral">
                      <div class="kv"><span>Decision</span>
                        <b>{rep.get('decision', '—')}</b></div>
                      <div class="kv"><span>Completeness</span>
                        <b style="color:{scol}">{sc_pct}</b></div>
                      <div class="kv"><span>Recommendation</span>
                        <b>{rep.get('recommendation', '—')}</b></div>
                      <div class="kv"><span>Agents</span>
                        <b>{', '.join(rep.get('agents_involved', []))}</b></div>
                    </div>""", unsafe_allow_html=True)

                    for ev in rep.get("evidence_missing", []):
                        st.markdown(
                            f"<div style='font-size:.75rem;color:#fbbf24;margin:2px 0;'>"
                            f"❌ {ev.replace('_', ' ').title()}</div>",
                            unsafe_allow_html=True)
                except Exception as e:
                    st.error(f"Multi-Agent System failed: {e}")

        st.divider()

        # ── CCN Knowledge Base ────────────────────────────────────────────
        st.markdown(
            "<div style='font-size:.85rem;font-weight:700;color:#2dd4bf;"
            "text-transform:uppercase;letter-spacing:1px;margin-bottom:10px;'>"
            "CCN Scientific Knowledge Base (Smithsonian)</div>",
            unsafe_allow_html=True)

        ccn_q = st.text_input(
            "Query real-world carbon data",
            value="mangrove carbon stock tropical waterlogged",
            key="ccn_query")

        ccn_col1, ccn_col2 = st.columns([1, 1])
        with ccn_col1:
            if st.button("📥 Load CCN Database", use_container_width=True, key="btn_load_ccn"):
                with st.spinner("Loading CCN samples into ChromaDB… (30–60 s)"):
                    try:
                        r = requests.post(
                            f"{BACKEND_URL}/projects/admin/load-ccn-knowledge",
                            params={"max_rows": 200},
                            timeout=120)
                        r.raise_for_status()
                        st.success(f"Loaded: {r.json().get('stats', r.json())}")
                    except Exception as e:
                        st.error(f"CCN load failed: {e}")
        with ccn_col2:
            if st.button("🔍 Search CCN Database", use_container_width=True, key="btn_search_ccn"):
                with st.spinner("Querying…"):
                    try:
                        r = requests.get(
                            f"{BACKEND_URL}/projects/admin/ccn-query",
                            params={"q": ccn_q},
                            timeout=15)
                        r.raise_for_status()
                        data    = r.json()
                        results = data.get("results", [])
                        if results:
                            st.caption(f"Source: {data.get('source', '')}")
                            for i, res in enumerate(results, 1):
                                st.markdown(f"""
                                <div class="rbox neutral" style="margin-bottom:6px;">
                                  <div class="rlbl">Result {i}</div>
                                  <div style="font-size:.8rem;color:rgba(200,230,220,.72);line-height:1.5;">
                                    {str(res)[:260]}
                                  </div>
                                </div>""", unsafe_allow_html=True)
                        else:
                            st.info("No results — load CCN DB first.")
                    except Exception as e:
                        st.error(f"CCN query failed: {e}")


# ══════════════════════════════════════════════════════════════
# TAB 4 — Human Review
# ══════════════════════════════════════════════════════════════
with tab4:
    review_list = [p for p in projects_list if p.get("status") == "ready_for_review"]

    if not backend_ok:
        st.error("Backend offline.")
    elif not review_list:
        st.markdown("""
        <div style="text-align:center;padding:72px 20px;">
            <div style="font-size:2.5rem;margin-bottom:14px;">🛡️</div>
            <div style="font-size:1rem;font-weight:600;color:rgba(200,230,220,.45);">
                No projects awaiting review
            </div>
            <div style="font-size:.85rem;color:rgba(200,230,220,.25);margin-top:6px;">
                Run the full pipeline on a project to queue it here
            </div>
        </div>""", unsafe_allow_html=True)
    else:
        st.markdown(
            f"<div style='font-size:.82rem;color:rgba(200,230,220,.45);margin-bottom:16px;'>"
            f"{len(review_list)} project(s) awaiting human decision</div>",
            unsafe_allow_html=True)

        for p in review_list:
            pid_r  = p["project_id"]
            pname  = p.get("project_name", "Unnamed")
            ptype  = p.get("project_type", "").replace("_", " ").title()
            docs_n = len(p.get("documents", []))
            try:
                plat = f"{float(p.get('location_lat', 0)):.4f}"
                plon = f"{float(p.get('location_lon', 0)):.4f}"
            except Exception:
                plat, plon = "—", "—"

            st.markdown(f"""
            <div class="card">
              <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;">
                <span style="font-weight:700;color:#e2efe9;">
                  📋 {pname}
                  <span style="color:rgba(200,230,220,.28);font-weight:400;font-size:.8rem;
                               margin-left:8px;">#{pid_r}</span>
                </span>
                <span class="badge b-ready_for_review">Ready for Review</span>
              </div>
              <div class="card-row">
                <div><div class="card-lbl">Type</div>{ptype}</div>
                <div><div class="card-lbl">Location</div>{plat}, {plon}</div>
                <div><div class="card-lbl">Documents</div>{docs_n}</div>
              </div>
            </div>""", unsafe_allow_html=True)

            rv1, rv2, rv3 = st.columns(3)

            if rv1.button("✅ Approve", key=f"ap_{pid_r}", use_container_width=True):
                try:
                    requests.post(
                        f"{BACKEND_URL}/projects/{pid_r}/review",
                        json={"decision": "approve", "reviewer": "human", "comments": ""},
                        timeout=10)
                except Exception:
                    pass
                st.success(f"Project #{pid_r} approved — status updated.")
                st.rerun()

            if rv2.button("❌ Reject", key=f"rj_{pid_r}", use_container_width=True):
                try:
                    requests.post(
                        f"{BACKEND_URL}/projects/{pid_r}/review",
                        json={"decision": "reject", "reviewer": "human", "comments": ""},
                        timeout=10)
                except Exception:
                    pass
                st.error(f"Project #{pid_r} rejected.")
                st.rerun()

            if rv3.button("📤 Request Evidence", key=f"re_{pid_r}", use_container_width=True):
                try:
                    requests.post(
                        f"{BACKEND_URL}/projects/{pid_r}/review",
                        json={"decision": "request_evidence", "reviewer": "human", "comments": ""},
                        timeout=10)
                except Exception:
                    pass
                st.warning(f"Evidence requested for project #{pid_r}.")
                st.rerun()

            st.divider()


# ── Back to Landing ───────────────────────────────────────────
st.markdown("<div style='padding:8px 40px 20px;'>", unsafe_allow_html=True)
if st.button("← Back to Landing", key="back_landing"):
    st.session_state.show_dashboard = False
    st.rerun()
st.markdown("</div>", unsafe_allow_html=True)
