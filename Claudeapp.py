"""
Clinical Laboratory Reagent Inventory Manager
Beckman Coulter — DxH 690T · DxI 600 · AU480
Streamlit + SQLite  |  GS1-128 Scanner  |  Mobile-optimized
"""

import streamlit as st
import sqlite3
import pandas as pd
from datetime import date, datetime, timedelta
import json, re

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Lab Inventory",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Styles (mobile-first) ─────────────────────────────────────────────────────
st.markdown("""
<style>
html, body, [class*="css"] {
    font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;
}
#MainMenu, footer, header { visibility: hidden; }
.block-container {
    padding: 1rem 1rem 4rem 1rem;
    max-width: 900px;
}

/* Header */
.app-header {
    display: flex; align-items: center; gap: 12px;
    padding-bottom: 1rem;
    border-bottom: 1.5px solid #E8ECF0;
    margin-bottom: 1.25rem;
}
.app-logo {
    width: 38px; height: 38px;
    background: linear-gradient(135deg, #2563EB 0%, #0EA5E9 100%);
    border-radius: 9px; display: flex; align-items: center;
    justify-content: center; font-size: 20px; line-height: 1; flex-shrink: 0;
}
.app-title { font-size: 1.1rem; font-weight: 700; color: #0F172A; margin: 0; }
.app-sub   { font-size: 0.72rem; color: #64748B; margin: 0; }

/* Metric cards — horizontal scroll on mobile */
.metrics-row {
    display: flex; gap: 10px; margin-bottom: 1.25rem;
    overflow-x: auto; padding-bottom: 4px;
}
.metrics-row::-webkit-scrollbar { display: none; }
.metric-card {
    background: #fff; border: 1.5px solid #E8ECF0;
    border-radius: 12px; padding: 12px 16px;
    min-width: 100px; flex-shrink: 0;
}
.metric-card .val { font-size: 1.8rem; font-weight: 800; line-height: 1; }
.metric-card .lbl { font-size: 0.68rem; color: #64748B; margin-top: 3px;
                    font-weight: 500; text-transform: uppercase; letter-spacing: .4px; }
.val-total { color: #0F172A; } .val-ok   { color: #16A34A; }
.val-low   { color: #D97706; } .val-crit { color: #DC2626; }
.val-exp   { color: #7C3AED; }

/* Badges */
.badge { display: inline-block; padding: 3px 9px; border-radius: 20px;
         font-size: 0.7rem; font-weight: 600; letter-spacing: .3px; }
.badge-ok       { background: #DCFCE7; color: #15803D; }
.badge-low      { background: #FEF3C7; color: #B45309; }
.badge-crit     { background: #FEE2E2; color: #B91C1C; }
.badge-hem      { background: #EDE9FE; color: #6D28D9; }
.badge-imm      { background: #D1FAE5; color: #065F46; }
.badge-chem     { background: #FFF7ED; color: #C2410C; }
.badge-pending  { background: #FEF3C7; color: #B45309; }
.badge-transit  { background: #EDE9FE; color: #6D28D9; }
.badge-received { background: #DCFCE7; color: #15803D; }

/* Alert cards */
.alert-card {
    background: #fff; border: 1.5px solid #E8ECF0;
    border-radius: 12px; padding: 12px 16px; margin-bottom: 8px;
    display: flex; align-items: flex-start; gap: 12px;
}
.alert-card.crit { border-left: 4px solid #DC2626; }
.alert-card.low  { border-left: 4px solid #D97706; }
.alert-name   { font-weight: 600; font-size: 0.88rem; color: #0F172A; }
.alert-detail { font-size: 0.76rem; color: #64748B; margin-top: 2px; line-height: 1.5; }

/* Scan UI */
.scan-box {
    background: #F0F7FF; border: 2px dashed #2563EB;
    border-radius: 14px; padding: 20px 16px 16px;
    margin-bottom: 1rem; text-align: center;
}
.scan-box-title { font-size: 0.95rem; font-weight: 600; color: #1E40AF; margin-bottom: 3px; }
.scan-box-sub   { font-size: 0.75rem; color: #3B82F6; }
.scan-result {
    background: #fff; border: 1.5px solid #E8ECF0;
    border-radius: 12px; padding: 14px 16px; margin-bottom: 1rem;
}
.scan-result.match   { border-left: 4px solid #16A34A; }
.scan-result.nomatch { border-left: 4px solid #D97706; }
.scan-field { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
.scan-field-item { background: #F8FAFC; border-radius: 8px; padding: 5px 10px; font-size: 0.78rem; }
.scan-field-label { color: #64748B; font-size: 0.65rem; font-weight: 600; text-transform: uppercase; }
.scan-field-value { color: #0F172A; font-weight: 600; margin-top: 1px; }

/* Audit log */
.audit-row {
    padding: 8px 0; border-bottom: 1px solid #F1F5F9;
    font-size: 0.78rem;
}
.audit-ts     { color: #94A3B8; font-size: 0.72rem; }
.audit-action { font-weight: 600; color: #0F172A; }
.audit-detail { color: #64748B; margin-top: 1px; }

.section-label {
    font-size: 0.68rem; font-weight: 600; color: #94A3B8;
    text-transform: uppercase; letter-spacing: .6px;
    margin-bottom: .4rem; margin-top: .2rem;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 0; background: #F1F5F9; border-radius: 10px;
    padding: 3px; border: none; overflow-x: auto;
    flex-wrap: nowrap;
}
.stTabs [data-baseweb="tab-list"]::-webkit-scrollbar { display: none; }
.stTabs [data-baseweb="tab"] {
    border-radius: 7px; padding: 7px 13px; font-weight: 500;
    font-size: 0.8rem; color: #64748B; border: none;
    background: transparent; white-space: nowrap;
}
.stTabs [aria-selected="true"] {
    background: #fff !important; color: #0F172A !important;
    box-shadow: 0 1px 4px rgba(0,0,0,0.08);
}
.stTabs [data-baseweb="tab-panel"] { padding-top: 1rem; }
.stTabs [data-baseweb="tab-border"] { display: none; }

/* Tables */
.stDataFrame { border-radius: 10px; overflow: hidden; }
[data-testid="stDataFrameResizable"] {
    border: 1.5px solid #E8ECF0 !important; border-radius: 10px;
}

/* Inputs */
.stTextInput input, .stSelectbox select,
.stNumberInput input, .stDateInput input {
    border-radius: 8px !important;
    border: 1.5px solid #E2E8F0 !important;
    font-size: 0.88rem !important;
}

/* Buttons — larger touch targets for mobile */
.stButton > button {
    border-radius: 8px !important; font-weight: 500 !important;
    font-size: 0.85rem !important; border: 1.5px solid #E2E8F0 !important;
    padding: 0.5rem 1rem !important; min-height: 42px;
    transition: all .15s !important;
}
.stButton > button:hover { border-color: #2563EB !important; color: #2563EB !important; }
[data-testid="stBaseButton-primary"] > button {
    background: #2563EB !important; color: white !important;
    border-color: #2563EB !important;
}

.stAlert { border-radius: 10px !important; }
.stSuccess { background: #F0FDF4 !important; }

.empty-state {
    text-align: center; padding: 40px 20px;
    color: #94A3B8; font-size: 0.88rem;
}
.empty-icon { font-size: 2.2rem; margin-bottom: 8px; }
.hdivider { border: none; border-top: 1.5px solid #E8ECF0; margin: .75rem 0; }
</style>
""", unsafe_allow_html=True)

# ── Database ──────────────────────────────────────────────────────────────────
DB_PATH = "inventory.db"

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_conn() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS reagents (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            analyzer   TEXT NOT NULL,
            part       TEXT DEFAULT '',
            lot        TEXT DEFAULT '',
            exp_date   TEXT DEFAULT '',
            stock      INTEGER DEFAULT 0,
            threshold  INTEGER DEFAULT 2,
            unit_size  TEXT DEFAULT '',
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS usage_log (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            reagent_id   INTEGER,
            reagent_name TEXT,
            analyzer     TEXT,
            qty          INTEGER,
            log_date     TEXT,
            notes        TEXT DEFAULT '',
            scan_raw     TEXT DEFAULT '',
            logged_at    TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS orders (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            reagent_id   INTEGER,
            reagent_name TEXT,
            analyzer     TEXT,
            part         TEXT DEFAULT '',
            qty          INTEGER,
            order_date   TEXT,
            po_number    TEXT DEFAULT '',
            status       TEXT DEFAULT 'Pending',
            created_at   TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS audit_log (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            ts         TEXT DEFAULT (datetime('now')),
            action     TEXT NOT NULL,
            table_name TEXT DEFAULT '',
            record_id  INTEGER DEFAULT 0,
            detail     TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS stock_history (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            reagent_id   INTEGER NOT NULL,
            reagent_name TEXT,
            analyzer     TEXT,
            part         TEXT DEFAULT '',
            stock_before INTEGER,
            stock_after  INTEGER,
            change_type  TEXT,
            notes        TEXT DEFAULT '',
            ts           TEXT DEFAULT (datetime('now'))
        );
        """)
        count = conn.execute("SELECT COUNT(*) FROM reagents").fetchone()[0]
        if count == 0:
            seed = [
                ("DxH Diluent",        "DxH 690T","628017",   "LOT240101","2025-12-31",3,2,"10 L"),
                ("DxH Cell Lyse",      "DxH 690T","628019",   "LOT240102","2025-09-15",1,2,"5 L"),
                ("DxH Diff Pack",      "DxH 690T","628020",   "LOT240103","2025-11-30",4,2,"EA"),
                ("DxH Retic Pack",     "DxH 690T","628021",   "LOT240104","2025-10-20",2,2,"EA"),
                ("6C Cell Control",    "DxH 690T","628027",   "LOT240105","2025-08-01",1,1,"12x3.5mL"),
                ("Access Ferritin",    "DxI 600", "A29002",   "LOT240201","2026-03-31",5,2,"2x100T"),
                ("Access TSH 3rd IS",  "DxI 600", "B10197",   "LOT240202","2025-07-10",1,2,"2x100T"),
                ("Access AccuTnI+3",   "DxI 600", "B22785",   "LOT240203","2026-01-15",3,2,"2x100T"),
                ("Access Free T4",     "DxI 600", "B06936",   "LOT240204","2025-12-01",4,2,"2x100T"),
                ("DxI Wash Buffer II", "DxI 600", "A16793",   "LOT240205","2026-06-30",6,3,"4L"),
                ("Albumin BCP",        "AU480",   "C22855",   "LOT240301","2026-02-28",8,3,"6x450T"),
                ("ALT (ALAT)",         "AU480",   "A11A01633","LOT240302","2025-11-15",2,3,"4x330T"),
                ("AST (ASAT)",         "AU480",   "A11A01634","LOT240303","2026-01-30",5,3,"4x330T"),
                ("Creatinine OSR",     "AU480",   "OSR61204", "LOT240304","2025-09-30",1,3,"4x330T"),
                ("Glucose HK",         "AU480",   "OSR6121",  "LOT240305","2026-04-15",7,3,"4x330T"),
            ]
            conn.executemany(
                "INSERT INTO reagents (name,analyzer,part,lot,exp_date,stock,threshold,unit_size) VALUES (?,?,?,?,?,?,?,?)",
                seed
            )
            conn.executemany(
                "INSERT INTO orders (reagent_name,analyzer,part,qty,order_date,po_number,status) VALUES (?,?,?,?,?,?,?)",
                [
                    ("DxH Cell Lyse",    "DxH 690T","628019",  3,"2024-05-20","PO-2024-031","Received"),
                    ("Access TSH 3rd IS","DxI 600", "B10197",  2,"2024-06-01","PO-2024-044","Pending"),
                    ("Creatinine OSR",   "AU480",   "OSR61204",4,"2024-06-03","PO-2024-047","In transit"),
                ]
            )

init_db()

# ── Migrations ────────────────────────────────────────────────────────────────
def migrate_db():
    cols = [
        ("usage_log",    "scan_raw",  "TEXT"),
        ("usage_log",    "logged_at", "TEXT"),
        ("reagents",     "created_at","TEXT"),
        ("orders",       "created_at","TEXT"),
        ("audit_log",    "ts",        "TEXT"),
        ("stock_history","ts",        "TEXT"),
    ]
    with get_conn() as conn:
        for table, col, typ in cols:
            existing = [r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
            if col not in existing:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {typ}")
                default = "''" if col == "scan_raw" else "datetime('now')"
                conn.execute(f"UPDATE {table} SET {col}={default} WHERE {col} IS NULL")

migrate_db()

# ── Constants ─────────────────────────────────────────────────────────────────
ANALYZERS      = ["DxH 690T", "DxI 600", "AU480"]
ORDER_STATUSES = ["Pending", "In transit", "Received", "Cancelled"]

# ── Audit + stock history ─────────────────────────────────────────────────────
def audit(action, table="", record_id=0, detail=""):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO audit_log (action,table_name,record_id,detail) VALUES (?,?,?,?)",
            (action, table, record_id, detail)
        )

def record_stock_change(reagent_id, name, analyzer, part,
                        before, after, change_type, notes=""):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO stock_history
               (reagent_id,reagent_name,analyzer,part,stock_before,stock_after,change_type,notes)
               VALUES (?,?,?,?,?,?,?,?)""",
            (reagent_id, name, analyzer, part, before, after, change_type, notes)
        )

# ── GS1-128 parser ────────────────────────────────────────────────────────────
def _gs1_date(s):
    try:
        s = s.strip()[:6]
        yy,mm,dd = int(s[0:2]),int(s[2:4]),int(s[4:6])
        yyyy = 2000+yy if yy < 50 else 1900+yy
        if dd == 0:
            last = (date(yyyy,mm+1,1) if mm<12 else date(yyyy+1,1,1)) - timedelta(days=1)
            return last.isoformat()
        return date(yyyy,mm,dd).isoformat()
    except:
        return ""

def parse_gs1(raw):
    r = {"gtin":"","part":"","lot":"","exp_date":"","raw":raw}
    s = raw.strip()
    if "(" in s:
        for ai,val in re.findall(r'\((\d{2,4})\)([^(]*)', s):
            val = val.strip()
            if ai=="01":   r["gtin"]=val; r["part"]=val.lstrip("0")[-13:]
            elif ai=="10": r["lot"]=val
            elif ai=="17": r["exp_date"]=_gs1_date(val)
        return r
    if s.startswith("]C1") or s.startswith("]d2"): s=s[3:]
    s = s.replace("\x1d","")
    i=0
    while i<len(s):
        ai=s[i:i+2]
        if ai=="01" and len(s)-i>=16:
            r["gtin"]=s[i+2:i+16]; r["part"]=r["gtin"].lstrip("0"); i+=16
        elif ai=="17" and len(s)-i>=8:
            r["exp_date"]=_gs1_date(s[i+2:i+8]); i+=8
        elif ai=="10":
            lot=s[i+2:min(i+22,len(s))]
            for stop in ["11","13","15","17","21","30","31","37"]:
                idx=lot.find(stop)
                if idx>0: lot=lot[:idx]; break
            r["lot"]=lot; i+=2+len(lot)
        else: i+=1
    return r

def lookup_by_barcode(parsed):
    with get_conn() as conn:
        for p in [parsed["part"], parsed["part"].lstrip("0") if parsed["part"] else "", parsed["gtin"]]:
            if p:
                row=conn.execute("SELECT * FROM reagents WHERE TRIM(part)=? COLLATE NOCASE LIMIT 1",(p,)).fetchone()
                if row: return dict(row)
        if parsed["lot"]:
            row=conn.execute("SELECT * FROM reagents WHERE TRIM(lot)=? COLLATE NOCASE LIMIT 1",(parsed["lot"],)).fetchone()
            if row: return dict(row)
    return None

# ── Helpers ───────────────────────────────────────────────────────────────────
def get_status(stock, threshold, exp_date):
    try: days=(datetime.strptime(exp_date,"%Y-%m-%d").date()-date.today()).days
    except: days=999
    if stock==0 or days<0: return "critical"
    if stock<=threshold or days<30: return "low"
    return "ok"

def status_badge(s):
    cls={"ok":"badge-ok","low":"badge-low","critical":"badge-crit"}.get(s,"badge-ok")
    return f'<span class="badge {cls}">{s.capitalize()}</span>'

def analyzer_badge(a):
    cls={"DxH 690T":"badge-hem","DxI 600":"badge-imm","AU480":"badge-chem"}.get(a,"badge-hem")
    return f'<span class="badge {cls}">{a}</span>'

def exp_display(exp_date):
    try:
        d=(datetime.strptime(exp_date,"%Y-%m-%d").date()-date.today()).days
        if d<0:  return f"⛔ {exp_date} (expired)"
        if d<30: return f"⚠️ {exp_date} ({d}d)"
        return exp_date
    except: return exp_date

def _days_left(exp_date):
    try: return (datetime.strptime(exp_date,"%Y-%m-%d").date()-date.today()).days
    except: return None

def load_reagents(analyzer=None, search="", status_filter="All"):
    q="SELECT * FROM reagents WHERE 1=1"; p=[]
    if analyzer: q+=" AND analyzer=?"; p.append(analyzer)
    if search:   q+=" AND (name LIKE ? OR part LIKE ?)"; p+=[f"%{search}%"]*2
    q+=" ORDER BY name"
    with get_conn() as conn: rows=[dict(r) for r in conn.execute(q,p).fetchall()]
    if status_filter!="All":
        rows=[r for r in rows if get_status(r["stock"],r["threshold"],r["exp_date"]).capitalize()==status_filter]
    return rows

def load_usage(analyzer=None):
    q="SELECT * FROM usage_log"; p=[]
    if analyzer: q+=" WHERE analyzer=?"; p.append(analyzer)
    q+=" ORDER BY log_date DESC, logged_at DESC LIMIT 500"
    with get_conn() as conn: return [dict(r) for r in conn.execute(q,p).fetchall()]

def load_orders(analyzer=None):
    q="SELECT * FROM orders"; p=[]
    if analyzer: q+=" WHERE analyzer=?"; p.append(analyzer)
    q+=" ORDER BY order_date DESC"
    with get_conn() as conn: return [dict(r) for r in conn.execute(q,p).fetchall()]

def load_all_reagents():
    with get_conn() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM reagents ORDER BY analyzer,name").fetchall()]

def compute_metrics(reagents):
    total=len(reagents)
    s=[get_status(r["stock"],r["threshold"],r["exp_date"]) for r in reagents]
    crit=s.count("critical"); low=s.count("low")
    exp_soon=sum(1 for r in reagents if _days_left(r["exp_date"]) is not None and 0<=_days_left(r["exp_date"])<30)
    return total, total-crit-low, low, crit, exp_soon

# ── App header ────────────────────────────────────────────────────────────────
st.markdown("""
<div class="app-header">
  <div class="app-logo">🧪</div>
  <div>
    <p class="app-title">Lab Reagent Inventory</p>
    <p class="app-sub">Beckman Coulter &nbsp;·&nbsp; DxH 690T · DxI 600 · AU480</p>
  </div>
</div>
""", unsafe_allow_html=True)

# ── Metrics ───────────────────────────────────────────────────────────────────
all_reagents = load_all_reagents()
total,ok,low,crit,exp_soon = compute_metrics(all_reagents)
alerts_count = low + crit

st.markdown(f"""
<div class="metrics-row">
  <div class="metric-card"><div class="val val-total">{total}</div><div class="lbl">Total</div></div>
  <div class="metric-card"><div class="val val-ok">{ok}</div><div class="lbl">OK</div></div>
  <div class="metric-card"><div class="val val-low">{low}</div><div class="lbl">Low</div></div>
  <div class="metric-card"><div class="val val-crit">{crit}</div><div class="lbl">Critical</div></div>
  <div class="metric-card"><div class="val val-exp">{exp_soon}</div><div class="lbl">Expiring</div></div>
</div>
""", unsafe_allow_html=True)

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_labels = [
    "🔍 Scan",
    "📦 DxH 690T",
    "🔬 DxI 600",
    "⚗️ AU480",
    f"🔔 Alerts{'●' if alerts_count else ''}",
    "📋 Usage",
    "🛒 Orders",
    "📈 History",
    "🔎 Audit",
    "💾 Backup",
]
tabs = st.tabs(tab_labels)

# ══════════════════════════════════════════════════════════════════════════════
# ANALYZER TAB HELPER
# ══════════════════════════════════════════════════════════════════════════════
def render_analyzer_tab(analyzer):
    # ── Search + filter ──
    c1,c2 = st.columns([3,2])
    search = c1.text_input("Search",placeholder="Name or part #…",
                           key=f"s_{analyzer}",label_visibility="collapsed")
    sf = c2.selectbox("Status",["All","Ok","Low","Critical"],
                      key=f"sf_{analyzer}",label_visibility="collapsed")

    add_clicked = st.button("＋ Add Reagent",key=f"add_{analyzer}",use_container_width=True)
    if add_clicked: st.session_state[f"show_add_{analyzer}"] = True

    if st.session_state.get(f"show_add_{analyzer}"):
        with st.expander("➕ New Reagent",expanded=True):
            with st.form(key=f"addform_{analyzer}"):
                name = st.text_input("Reagent name *")
                c1,c2 = st.columns(2)
                part = c1.text_input("Part #"); lot = c2.text_input("Lot #")
                c3,c4 = st.columns(2)
                exp_date = c3.date_input("Expiration",value=date.today()+timedelta(days=365))
                unit_size = c4.text_input("Unit size",placeholder="10 L / EA")
                c5,c6 = st.columns(2)
                stock     = c5.number_input("Stock (units)",min_value=0,value=0)
                threshold = c6.number_input("Reorder at",min_value=1,value=2)
                b1,b2 = st.columns([1,1])
                sub = b1.form_submit_button("Save",type="primary",use_container_width=True)
                can = b2.form_submit_button("Cancel",use_container_width=True)
                if sub:
                    if not name.strip(): st.error("Name required.")
                    else:
                        with get_conn() as conn:
                            cur=conn.execute(
                                "INSERT INTO reagents (name,analyzer,part,lot,exp_date,stock,threshold,unit_size) VALUES (?,?,?,?,?,?,?,?)",
                                (name.strip(),analyzer,part.strip(),lot.strip(),
                                 exp_date.isoformat(),int(stock),int(threshold),unit_size.strip())
                            )
                            rid=cur.lastrowid
                        record_stock_change(rid,name.strip(),analyzer,part.strip(),0,int(stock),"edit","Initial entry")
                        audit("ADD_REAGENT","reagents",rid,f"{name} | {analyzer} | Stock:{stock}")
                        st.success(f"✅ {name} added.")
                        st.session_state[f"show_add_{analyzer}"]=False; st.rerun()
                if can: st.session_state[f"show_add_{analyzer}"]=False; st.rerun()

    # ── Table ──
    reagents = load_reagents(analyzer=analyzer, search=search,
                             status_filter=sf.capitalize() if sf!="All" else "All")
    if not reagents:
        st.markdown('<div class="empty-state"><div class="empty-icon">🔍</div>No reagents found.</div>',
                    unsafe_allow_html=True); return

    rows=[]
    for r in reagents:
        s=get_status(r["stock"],r["threshold"],r["exp_date"])
        rows.append({"Reagent":r["name"],"Part #":r["part"],"Lot #":r["lot"],
                     "Expiration":exp_display(r["exp_date"]),
                     "Stock":r["stock"],"Min":r["threshold"],
                     "Size":r["unit_size"],"Status":s.capitalize()})
    st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True,
                 column_config={"Stock":st.column_config.NumberColumn(format="%d"),
                                "Min":st.column_config.NumberColumn(format="%d")})

    # ── Actions ──
    st.markdown('<p class="section-label">Select a reagent to act on</p>',unsafe_allow_html=True)
    sel_name = st.selectbox("Reagent",[r["name"] for r in reagents],
                            key=f"sel_{analyzer}",label_visibility="collapsed")
    sel = next((r for r in reagents if r["name"]==sel_name),None)

    if sel:
        b1,b2,b3 = st.columns(3)
        edit_clicked  = b1.button("✏️ Edit",   key=f"edit_{analyzer}",  use_container_width=True)
        log_clicked   = b2.button("− Usage",   key=f"log_{analyzer}",   use_container_width=True)
        order_clicked = b3.button("🛒 Order",  key=f"order_{analyzer}", use_container_width=True)

        if edit_clicked:  st.session_state[f"show_edit_{analyzer}"]  = True
        if log_clicked:   st.session_state[f"show_log_{analyzer}"]   = True
        if order_clicked: st.session_state[f"show_order_{analyzer}"] = True

        # Edit form
        if st.session_state.get(f"show_edit_{analyzer}"):
            with st.expander(f"✏️ Edit — {sel['name']}",expanded=True):
                with st.form(key=f"editform_{analyzer}_{sel['id']}"):
                    e_name = st.text_input("Name",value=sel["name"])
                    c1,c2  = st.columns(2)
                    e_part = c1.text_input("Part #",value=sel["part"])
                    e_lot  = c2.text_input("Lot #", value=sel["lot"])
                    c3,c4  = st.columns(2)
                    try:    def_exp=datetime.strptime(sel["exp_date"],"%Y-%m-%d").date()
                    except: def_exp=date.today()
                    e_exp    = c3.date_input("Expiration",value=def_exp)
                    e_size   = c4.text_input("Unit size",value=sel["unit_size"])
                    c5,c6    = st.columns(2)
                    e_stock  = c5.number_input("Stock",min_value=0,value=int(sel["stock"]))
                    e_thresh = c6.number_input("Reorder at",min_value=1,value=int(sel["threshold"]))
                    b1,b2,b3 = st.columns(3)
                    upd = b1.form_submit_button("Update",type="primary",use_container_width=True)
                    dlt = b2.form_submit_button("🗑 Delete",use_container_width=True)
                    can = b3.form_submit_button("Cancel",use_container_width=True)
                    if upd:
                        old=sel["stock"]
                        with get_conn() as conn:
                            conn.execute(
                                "UPDATE reagents SET name=?,part=?,lot=?,exp_date=?,stock=?,threshold=?,unit_size=? WHERE id=?",
                                (e_name.strip(),e_part.strip(),e_lot.strip(),e_exp.isoformat(),
                                 int(e_stock),int(e_thresh),e_size.strip(),sel["id"])
                            )
                        if int(e_stock)!=old:
                            record_stock_change(sel["id"],e_name,analyzer,e_part,old,int(e_stock),"edit","Manual edit")
                        audit("EDIT_REAGENT","reagents",sel["id"],
                              f"{e_name} | Stock:{old}→{e_stock} | Lot:{e_lot}")
                        st.success("✅ Updated.")
                        st.session_state[f"show_edit_{analyzer}"]=False; st.rerun()
                    if dlt:
                        with get_conn() as conn:
                            conn.execute("DELETE FROM reagents WHERE id=?",(sel["id"],))
                        audit("DELETE_REAGENT","reagents",sel["id"],f"Deleted: {sel['name']}")
                        st.warning(f"🗑 {sel['name']} deleted.")
                        st.session_state[f"show_edit_{analyzer}"]=False; st.rerun()
                    if can: st.session_state[f"show_edit_{analyzer}"]=False; st.rerun()

        # Log usage form
        if st.session_state.get(f"show_log_{analyzer}"):
            with st.expander(f"📋 Log Usage — {sel['name']}",expanded=True):
                with st.form(key=f"logform_{analyzer}_{sel['id']}"):
                    c1,c2  = st.columns(2)
                    l_qty  = c1.number_input("Units used",min_value=1,value=1)
                    l_date = c2.date_input("Date",value=date.today())
                    l_notes= st.text_input("Notes (optional)",placeholder="e.g. morning run")
                    b1,b2  = st.columns(2)
                    lsub   = b1.form_submit_button("Log",type="primary",use_container_width=True)
                    lcan   = b2.form_submit_button("Cancel",use_container_width=True)
                    if lsub:
                        new=max(0,int(sel["stock"])-int(l_qty))
                        with get_conn() as conn:
                            conn.execute(
                                "INSERT INTO usage_log (reagent_id,reagent_name,analyzer,qty,log_date,notes) VALUES (?,?,?,?,?,?)",
                                (sel["id"],sel["name"],analyzer,int(l_qty),l_date.isoformat(),l_notes.strip())
                            )
                            conn.execute("UPDATE reagents SET stock=? WHERE id=?",(new,sel["id"]))
                        record_stock_change(sel["id"],sel["name"],analyzer,sel["part"],
                                            sel["stock"],new,"usage",l_notes.strip())
                        audit("LOG_USAGE","usage_log",sel["id"],
                              f"{sel['name']} | -{l_qty} | Stock:{sel['stock']}→{new}")
                        st.success(f"✅ Logged. New stock: {new}.")
                        st.session_state[f"show_log_{analyzer}"]=False; st.rerun()
                    if lcan: st.session_state[f"show_log_{analyzer}"]=False; st.rerun()

        # Order form
        if st.session_state.get(f"show_order_{analyzer}"):
            with st.expander(f"🛒 New Order — {sel['name']}",expanded=True):
                with st.form(key=f"orderform_{analyzer}_{sel['id']}"):
                    c1,c2  = st.columns(2)
                    o_qty  = c1.number_input("Quantity",min_value=1,value=1)
                    o_date = c2.date_input("Order date",value=date.today())
                    c3,c4  = st.columns(2)
                    o_po   = c3.text_input("PO / Ref #",placeholder="PO-2024-001")
                    o_st   = c4.selectbox("Status",ORDER_STATUSES)
                    b1,b2  = st.columns(2)
                    osub   = b1.form_submit_button("Save Order",type="primary",use_container_width=True)
                    ocan   = b2.form_submit_button("Cancel",use_container_width=True)
                    if osub:
                        with get_conn() as conn:
                            cur=conn.execute(
                                "INSERT INTO orders (reagent_id,reagent_name,analyzer,part,qty,order_date,po_number,status) VALUES (?,?,?,?,?,?,?,?)",
                                (sel["id"],sel["name"],analyzer,sel["part"],
                                 int(o_qty),o_date.isoformat(),o_po.strip(),o_st)
                            )
                            oid=cur.lastrowid
                        audit("CREATE_ORDER","orders",oid,
                              f"{sel['name']} | Qty:{o_qty} | PO:{o_po}")
                        st.success("✅ Order saved.")
                        st.session_state[f"show_order_{analyzer}"]=False; st.rerun()
                    if ocan: st.session_state[f"show_order_{analyzer}"]=False; st.rerun()

# ══════════════════════════════════════════════════════════════════════════════
# TAB 0 — SCAN MODE
# ══════════════════════════════════════════════════════════════════════════════
with tabs[0]:
    st.markdown("""
    <div class="scan-box">
      <div class="scan-box-title">📡 Scanner Ready</div>
      <div class="scan-box-sub">Tap the field below, then scan any Beckman Coulter GS1-128 barcode</div>
    </div>
    """, unsafe_allow_html=True)

    raw_scan = st.text_input("Scan barcode",key="scan_input",
        placeholder="Tap here and scan, or type a part/lot # and press Enter",
        label_visibility="collapsed")

    c1,c2 = st.columns(2)
    scan_mode = c1.selectbox("Action",["Log Usage (deduct)","Receive Stock (add)","Look Up Only"],
                             key="scan_mode",label_visibility="collapsed")
    scan_qty  = c2.number_input("Qty",min_value=1,value=1,key="scan_qty",label_visibility="collapsed")

    if raw_scan and raw_scan.strip():
        parsed  = parse_gs1(raw_scan.strip())
        matched = lookup_by_barcode(parsed)

        fields_html = ""
        for lbl,val in [("Part #",parsed["part"] or parsed["gtin"] or "—"),
                        ("Lot #", parsed["lot"] or "—"),
                        ("Expiry",parsed["exp_date"] or "—")]:
            fields_html += f'<div class="scan-field-item"><div class="scan-field-label">{lbl}</div><div class="scan-field-value">{val}</div></div>'

        if matched:
            s = get_status(matched["stock"],matched["threshold"],matched["exp_date"])
            st.markdown(f"""
            <div class="scan-result match">
              <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:8px">
                <div>
                  <div style="font-size:1rem;font-weight:700;color:#0F172A">{matched['name']}</div>
                  <div style="margin-top:4px">{analyzer_badge(matched['analyzer'])} &nbsp; {status_badge(s)}</div>
                </div>
                <div style="font-size:0.8rem;color:#64748B;text-align:right">
                  Stock: <strong style="color:#0F172A;font-size:1.1rem">{matched['stock']}</strong>
                  &nbsp;·&nbsp; Reorder at {matched['threshold']}<br>
                  Exp: {exp_display(matched['exp_date'])}
                </div>
              </div>
              <div class="scan-field" style="margin-top:10px">{fields_html}</div>
            </div>
            """, unsafe_allow_html=True)

            # Offer lot/expiry update
            updates={}
            if parsed["lot"] and parsed["lot"]!=matched["lot"]: updates["lot"]=parsed["lot"]
            if parsed["exp_date"] and parsed["exp_date"]!=matched["exp_date"]: updates["exp_date"]=parsed["exp_date"]
            if updates:
                st.info(f"ℹ️ Scan has newer **{', '.join(updates.keys())}**. Update record?")
                if st.button("✅ Update from scan",key="apply_updates"):
                    clause=", ".join(f"{k}=?" for k in updates)
                    with get_conn() as conn:
                        conn.execute(f"UPDATE reagents SET {clause} WHERE id=?",(*updates.values(),matched["id"]))
                    audit("SCAN_UPDATE","reagents",matched["id"],f"Updated: {updates}")
                    st.success("Updated."); st.rerun()

            b1,b2 = st.columns(2)
            with b1:
                if scan_mode=="Log Usage (deduct)":
                    if st.button(f"✅ Deduct {scan_qty} from {matched['name']}",
                                 type="primary",use_container_width=True,key="do_deduct"):
                        new=max(0,matched["stock"]-int(scan_qty))
                        with get_conn() as conn:
                            conn.execute(
                                "INSERT INTO usage_log (reagent_id,reagent_name,analyzer,qty,log_date,notes,scan_raw) VALUES (?,?,?,?,?,?,?)",
                                (matched["id"],matched["name"],matched["analyzer"],int(scan_qty),
                                 date.today().isoformat(),"via scan",raw_scan)
                            )
                            conn.execute("UPDATE reagents SET stock=? WHERE id=?",(new,matched["id"]))
                        record_stock_change(matched["id"],matched["name"],matched["analyzer"],
                                            matched["part"],matched["stock"],new,"scan","Barcode scan")
                        audit("SCAN_USAGE","usage_log",matched["id"],
                              f"{matched['name']} | -{scan_qty} | Stock:{matched['stock']}→{new}")
                        st.success(f"✅ New stock: **{new}**"); st.rerun()
                elif scan_mode=="Receive Stock (add)":
                    if st.button(f"✅ Add {scan_qty} to {matched['name']}",
                                 type="primary",use_container_width=True,key="do_add"):
                        new=matched["stock"]+int(scan_qty)
                        with get_conn() as conn:
                            conn.execute("UPDATE reagents SET stock=? WHERE id=?",(new,matched["id"]))
                            if parsed["lot"]:     conn.execute("UPDATE reagents SET lot=? WHERE id=?",(parsed["lot"],matched["id"]))
                            if parsed["exp_date"]:conn.execute("UPDATE reagents SET exp_date=? WHERE id=?",(parsed["exp_date"],matched["id"]))
                        record_stock_change(matched["id"],matched["name"],matched["analyzer"],
                                            matched["part"],matched["stock"],new,"receive","Barcode receive")
                        audit("SCAN_RECEIVE","reagents",matched["id"],
                              f"{matched['name']} | +{scan_qty} | Stock:{matched['stock']}→{new}")
                        st.success(f"✅ New stock: **{new}**"); st.rerun()
                else:
                    st.info("Look-up only — no changes made.")
            with b2:
                if st.button("🔄 Clear",use_container_width=True,key="clear_scan"): st.rerun()
        else:
            st.markdown(f"""
            <div class="scan-result nomatch">
              <div style="font-weight:600;color:#92400E">⚠️ No match found in inventory</div>
              <div style="font-size:0.78rem;color:#64748B;margin-top:4px">
                Barcode decoded but did not match any Part # or Lot # in your database.
              </div>
              <div class="scan-field" style="margin-top:10px">{fields_html}</div>
            </div>
            """, unsafe_allow_html=True)
            with st.expander("➕ Add this reagent",expanded=True):
                with st.form("add_from_scan"):
                    name   = st.text_input("Reagent name *")
                    c1,c2  = st.columns(2)
                    f_an   = c1.selectbox("Analyzer",ANALYZERS)
                    f_part = c2.text_input("Part #",value=parsed["part"] or parsed["gtin"])
                    c3,c4  = st.columns(2)
                    f_lot  = c3.text_input("Lot #",value=parsed["lot"])
                    try:    def_exp=datetime.strptime(parsed["exp_date"],"%Y-%m-%d").date() if parsed["exp_date"] else date.today()+timedelta(days=365)
                    except: def_exp=date.today()+timedelta(days=365)
                    f_exp  = c4.date_input("Expiration",value=def_exp)
                    c5,c6  = st.columns(2)
                    f_stock=c5.number_input("Stock",min_value=0,value=int(scan_qty))
                    f_size =c6.text_input("Unit size",placeholder="10 L / EA")
                    if st.form_submit_button("Add Reagent",type="primary",use_container_width=True):
                        if not name.strip(): st.error("Name required.")
                        else:
                            with get_conn() as conn:
                                cur=conn.execute(
                                    "INSERT INTO reagents (name,analyzer,part,lot,exp_date,stock,threshold,unit_size) VALUES (?,?,?,?,?,?,?,?)",
                                    (name.strip(),f_an,f_part.strip(),f_lot.strip(),
                                     f_exp.isoformat(),int(f_stock),2,f_size.strip())
                                )
                                rid=cur.lastrowid
                            record_stock_change(rid,name.strip(),f_an,f_part.strip(),0,int(f_stock),"scan","Added via scan")
                            audit("ADD_REAGENT_SCAN","reagents",rid,f"{name} added via scan")
                            st.success(f"✅ {name} added."); st.rerun()
    else:
        st.markdown("""
        <div class="empty-state">
          <div class="empty-icon">📡</div>
          <div>Tap the field above and scan a barcode.</div>
          <div style="margin-top:6px;font-size:0.72rem;color:#CBD5E1">
            GS1-128 · GS1-DataMatrix · Beckman Coulter reagent labels
          </div>
        </div>
        """, unsafe_allow_html=True)

    # Recent scan activity
    st.markdown('<hr class="hdivider"><p class="section-label">Recent scans</p>',unsafe_allow_html=True)
    with get_conn() as conn:
        sh=conn.execute(
            "SELECT logged_at,reagent_name,analyzer,qty,notes FROM usage_log "
            "WHERE scan_raw IS NOT NULL AND scan_raw != '' ORDER BY logged_at DESC LIMIT 10"
        ).fetchall()
    if sh:
        st.dataframe(pd.DataFrame(sh,columns=["Time","Reagent","Analyzer","Qty","Notes"]),
                     use_container_width=True,hide_index=True)
    else:
        st.markdown('<div style="color:#94A3B8;font-size:0.82rem">No scan activity yet.</div>',unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# ANALYZER TABS
# ══════════════════════════════════════════════════════════════════════════════
with tabs[1]: render_analyzer_tab("DxH 690T")
with tabs[2]: render_analyzer_tab("DxI 600")
with tabs[3]: render_analyzer_tab("AU480")

# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — ALERTS
# ══════════════════════════════════════════════════════════════════════════════
with tabs[4]:
    alerts=[r for r in all_reagents if get_status(r["stock"],r["threshold"],r["exp_date"])!="ok"]
    alerts.sort(key=lambda r: 0 if get_status(r["stock"],r["threshold"],r["exp_date"])=="critical" else 1)
    if not alerts:
        st.success("✅ All reagents are in good standing.")
    else:
        for r in alerts:
            s=get_status(r["stock"],r["threshold"],r["exp_date"])
            d=_days_left(r["exp_date"]); msgs=[]
            if r["stock"]<=r["threshold"]: msgs.append(f"Stock ({r['stock']}) at or below reorder threshold ({r['threshold']})")
            if d is not None and d<0:  msgs.append(f"Expired {abs(d)} days ago")
            elif d is not None and d<30: msgs.append(f"Expires in {d} days")
            st.markdown(f"""
            <div class="alert-card {'crit' if s=='critical' else 'low'}">
              <div style="flex:1">
                <div class="alert-name">{r['name']} &nbsp; {analyzer_badge(r['analyzer'])}</div>
                <div class="alert-detail">{"  ·  ".join(msgs)}</div>
                <div class="alert-detail">Part: {r['part']} · Lot: {r['lot']}</div>
              </div>
              <div>{status_badge(s)}</div>
            </div>
            """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 5 — USAGE LOG
# ══════════════════════════════════════════════════════════════════════════════
with tabs[5]:
    uf = st.selectbox("Filter",["All"]+ANALYZERS,key="ul_filter",label_visibility="collapsed")
    usage=load_usage(analyzer=uf if uf!="All" else None)
    if not usage:
        st.markdown('<div class="empty-state"><div class="empty-icon">📋</div>No usage logged yet.</div>',unsafe_allow_html=True)
    else:
        df_u=pd.DataFrame(usage)[["log_date","reagent_name","analyzer","qty","notes"]]
        df_u.columns=["Date","Reagent","Analyzer","Used","Notes"]
        st.dataframe(df_u,use_container_width=True,hide_index=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 6 — ORDERS
# ══════════════════════════════════════════════════════════════════════════════
with tabs[6]:
    of = st.selectbox("Filter",["All"]+ANALYZERS,key="ord_filter",label_visibility="collapsed")
    orders=load_orders(analyzer=of if of!="All" else None)
    if not orders:
        st.markdown('<div class="empty-state"><div class="empty-icon">🛒</div>No orders yet.</div>',unsafe_allow_html=True)
    else:
        df_o=pd.DataFrame(orders)[["order_date","reagent_name","analyzer","part","qty","po_number","status"]]
        df_o.columns=["Date","Reagent","Analyzer","Part #","Qty","PO #","Status"]
        st.dataframe(df_o,use_container_width=True,hide_index=True)
    if orders:
        st.markdown('<hr class="hdivider"><p class="section-label">Update order status</p>',unsafe_allow_html=True)
        with st.form("update_order"):
            opts={f"{o['order_date']} — {o['reagent_name']} ({o['po_number']})":o["id"] for o in orders}
            sel_o=st.selectbox("Order",list(opts.keys()))
            new_st=st.selectbox("New status",ORDER_STATUSES)
            if st.form_submit_button("Update",type="primary",use_container_width=True):
                with get_conn() as conn:
                    conn.execute("UPDATE orders SET status=? WHERE id=?",(new_st,opts[sel_o]))
                audit("UPDATE_ORDER_STATUS","orders",opts[sel_o],f"Status → {new_st}")
                st.success("✅ Updated."); st.rerun()

# ══════════════════════════════════════════════════════════════════════════════
# TAB 7 — STOCK HISTORY
# ══════════════════════════════════════════════════════════════════════════════
with tabs[7]:
    st.markdown('<p class="section-label">Stock movements — search by date range</p>',unsafe_allow_html=True)
    c1,c2 = st.columns(2)
    h_start=c1.date_input("From",value=date.today()-timedelta(days=30),key="h_start",label_visibility="collapsed")
    h_end  =c2.date_input("To",  value=date.today(),                   key="h_end",  label_visibility="collapsed")
    c3,c4  = st.columns(2)
    h_an   =c3.selectbox("Analyzer",["All"]+ANALYZERS,key="h_an",label_visibility="collapsed")
    h_type =c4.selectbox("Type",["All","usage","receive","edit","scan"],key="h_type",label_visibility="collapsed")
    h_name =st.text_input("Reagent name",placeholder="Filter by name…",key="h_name",label_visibility="collapsed")

    q="""SELECT ts, reagent_name, analyzer, part, stock_before, stock_after,
                (stock_after-stock_before) AS change, change_type, notes
         FROM stock_history WHERE DATE(ts)>=? AND DATE(ts)<=?"""
    p=[h_start.isoformat(),h_end.isoformat()]
    if h_an!="All":   q+=" AND analyzer=?";      p.append(h_an)
    if h_type!="All": q+=" AND change_type=?";   p.append(h_type)
    if h_name:        q+=" AND reagent_name LIKE ?"; p.append(f"%{h_name}%")
    q+=" ORDER BY ts DESC LIMIT 1000"

    with get_conn() as conn: hist=conn.execute(q,p).fetchall()

    if not hist:
        st.markdown('<div class="empty-state"><div class="empty-icon">📈</div>No stock movements found.</div>',unsafe_allow_html=True)
    else:
        df_h=pd.DataFrame(hist,columns=["Time","Reagent","Analyzer","Part #","Before","After","Change","Type","Notes"])
        st.dataframe(df_h,use_container_width=True,hide_index=True,
                     column_config={"Before":st.column_config.NumberColumn(format="%d"),
                                    "After": st.column_config.NumberColumn(format="%d"),
                                    "Change":st.column_config.NumberColumn(format="%+d")})
        st.caption(f"{len(hist)} record(s)")
        st.download_button("📥 Download CSV",df_h.to_csv(index=False).encode(),
                           f"stock-history-{date.today()}.csv","text/csv",use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 8 — AUDIT LOG
# ══════════════════════════════════════════════════════════════════════════════
with tabs[8]:
    st.markdown('<p class="section-label">Full activity log</p>',unsafe_allow_html=True)
    c1,c2 = st.columns(2)
    a_start=c1.date_input("From",value=date.today()-timedelta(days=7),key="a_start",label_visibility="collapsed")
    a_end  =c2.date_input("To",  value=date.today(),                  key="a_end",  label_visibility="collapsed")
    a_action=st.text_input("Filter by action",placeholder="e.g. LOG_USAGE, EDIT…",key="a_act",label_visibility="collapsed")

    aq="SELECT ts,action,table_name,record_id,detail FROM audit_log WHERE DATE(ts)>=? AND DATE(ts)<=?"
    ap=[a_start.isoformat(),a_end.isoformat()]
    if a_action: aq+=" AND action LIKE ?"; ap.append(f"%{a_action.upper()}%")
    aq+=" ORDER BY ts DESC LIMIT 500"

    with get_conn() as conn: arows=conn.execute(aq,ap).fetchall()

    if not arows:
        st.markdown('<div class="empty-state"><div class="empty-icon">🔎</div>No entries found.</div>',unsafe_allow_html=True)
    else:
        for row in arows:
            ts,action,tbl,rid,detail=row
            st.markdown(f"""
            <div class="audit-row">
              <div class="audit-ts">{ts[:16]}</div>
              <div class="audit-action">{action}
                {f'<span style="color:#CBD5E1;font-size:0.7rem"> · {tbl} #{rid}</span>' if tbl else ''}
              </div>
              <div class="audit-detail">{detail}</div>
            </div>
            """, unsafe_allow_html=True)
        st.caption(f"{len(arows)} entries")
        df_a=pd.DataFrame(arows,columns=["Timestamp","Action","Table","Record ID","Detail"])
        st.download_button("📥 Download Audit CSV",df_a.to_csv(index=False).encode(),
                           f"audit-{date.today()}.csv","text/csv",use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 9 — BACKUP
# ══════════════════════════════════════════════════════════════════════════════
with tabs[9]:
    st.markdown('<p class="section-label">Export</p>',unsafe_allow_html=True)
    b1,b2 = st.columns(2)
    with b1:
        r_df=pd.DataFrame(load_all_reagents())
        if not r_df.empty:
            st.download_button("📊 Inventory CSV",r_df.to_csv(index=False).encode(),
                               f"inventory-{date.today()}.csv","text/csv",use_container_width=True)
    with b2:
        u_all=load_usage()
        if u_all:
            st.download_button("📋 Usage Log CSV",pd.DataFrame(u_all).to_csv(index=False).encode(),
                               f"usage-{date.today()}.csv","text/csv",use_container_width=True)
    b3,b4 = st.columns(2)
    with b3:
        o_all=load_orders()
        if o_all:
            st.download_button("🛒 Orders CSV",pd.DataFrame(o_all).to_csv(index=False).encode(),
                               f"orders-{date.today()}.csv","text/csv",use_container_width=True)
    with b4:
        with get_conn() as conn:
            sh_all=[dict(r) for r in conn.execute("SELECT * FROM stock_history ORDER BY ts DESC").fetchall()]
        if sh_all:
            st.download_button("📈 Stock History CSV",pd.DataFrame(sh_all).to_csv(index=False).encode(),
                               f"stock-history-{date.today()}.csv","text/csv",use_container_width=True)

    st.markdown('<hr class="hdivider"><p class="section-label">Full backup (JSON)</p>',unsafe_allow_html=True)
    with get_conn() as conn:
        a_all=[dict(r) for r in conn.execute("SELECT * FROM audit_log ORDER BY ts DESC").fetchall()]
    backup={
        "exported_at":datetime.now().isoformat(),"version":3,
        "reagents":load_all_reagents(),"usage_log":load_usage(),
        "orders":o_all,"stock_history":sh_all,"audit_log":a_all,
    }
    st.download_button("💾 Full Backup (JSON)",
                       json.dumps(backup,indent=2,default=str).encode(),
                       f"lab-backup-{date.today()}.json","application/json",
                       type="primary",use_container_width=True)

    st.markdown('<hr class="hdivider"><p class="section-label">Restore from backup</p>',unsafe_allow_html=True)
    st.info("Restoring replaces all reagents, usage, and orders. Audit and stock history are preserved.")
    uploaded=st.file_uploader("Upload JSON backup",type=["json"])
    if uploaded:
        try:
            data=json.load(uploaded)
            st.warning(f"This will replace all current inventory data. Backup from: {data.get('exported_at','?')[:10]}")
            if st.button("⚠️ Restore now",type="primary",use_container_width=True):
                ri=data.get("reagents",[]); ui=data.get("usage_log",[]); oi=data.get("orders",[])
                with get_conn() as conn:
                    conn.execute("DELETE FROM reagents")
                    conn.execute("DELETE FROM usage_log")
                    conn.execute("DELETE FROM orders")
                    for r in ri:
                        conn.execute("INSERT INTO reagents (id,name,analyzer,part,lot,exp_date,stock,threshold,unit_size) VALUES (?,?,?,?,?,?,?,?,?)",
                                     (r.get("id"),r.get("name"),r.get("analyzer"),r.get("part",""),
                                      r.get("lot",""),r.get("exp_date",""),r.get("stock",0),r.get("threshold",2),r.get("unit_size","")))
                    for e in ui:
                        conn.execute("INSERT INTO usage_log (id,reagent_id,reagent_name,analyzer,qty,log_date,notes) VALUES (?,?,?,?,?,?,?)",
                                     (e.get("id"),e.get("reagent_id"),e.get("reagent_name"),e.get("analyzer"),
                                      e.get("qty",1),e.get("log_date",""),e.get("notes","")))
                    for o in oi:
                        conn.execute("INSERT INTO orders (id,reagent_id,reagent_name,analyzer,part,qty,order_date,po_number,status) VALUES (?,?,?,?,?,?,?,?,?)",
                                     (o.get("id"),o.get("reagent_id"),o.get("reagent_name"),o.get("analyzer"),
                                      o.get("part",""),o.get("qty",1),o.get("order_date",""),o.get("po_number",""),o.get("status","Pending")))
                audit("RESTORE_BACKUP",detail=f"Restored from {data.get('exported_at','?')[:10]}")
                st.success("✅ Restored."); st.rerun()
        except Exception as ex:
            st.error(f"Could not read file: {ex}")

    st.markdown('<hr class="hdivider"><p class="section-label">Run on your phone</p>',unsafe_allow_html=True)
    st.markdown("""
**Option 1 — Share on local network (same WiFi)**
```
streamlit run app.py --server.address 0.0.0.0
```
Open `http://YOUR-COMPUTER-IP:8501` on any phone on the same WiFi.
Find your IP: **Windows** → `ipconfig` · **Mac** → `ifconfig`

**Option 2 — Free public URL (Streamlit Cloud)**
Push to GitHub → deploy at [share.streamlit.io](https://share.streamlit.io) — accessible from anywhere, free.

**Option 3 — ngrok (instant public URL, no GitHub needed)**
```
pip install pyngrok
streamlit run app.py &
ngrok http 8501
```
Paste the `https://` URL into any phone browser.
""")