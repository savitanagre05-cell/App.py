import streamlit as st
import pandas as pd
import hashlib
from datetime import datetime, timezone, timedelta
import urllib.parse
import sqlite3
import re
from pathlib import Path
import uuid

# ============================================================
# BALAJI LOGISTICS & TOURS AND TRAVELS
# Complete Working Streamlit App (Nashik - Pathardi Phata / Ambad)
# ============================================================

IST = timezone(timedelta(hours=5, minutes=30))

WA_LINK_NO = "919767981986"
ALT_CONTACT_NO = "9767981986"
ADMIN_PASS = "12345"
UPI_ID = "9309146504-2@ybl"
DB_NAME = "balaji_logistics.db"
UPLOAD_DIR = Path("uploads")
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB

RATES = {
    "WagonR": 11,
    "Swift Dzire": 13,
    "Ertiga": 14,
    "Innova": 19,
    "Tempo Traveller": 35,
}

VEHICLE_INFO = {
    "WagonR": {"seats": "4 Seater", "tag": "Budget City & Outstation"},
    "Swift Dzire": {"seats": "4 Seater", "tag": "Comfort Sedan"},
    "Ertiga": {"seats": "6-7 Seater", "tag": "Family MPV"},
    "Innova": {"seats": "7 Seater", "tag": "Premium SUV"},
    "Tempo Traveller": {"seats": "12-17 Seater", "tag": "Group Tours"},
}

ROUTE_PRESETS = {
    "Custom Distance (Enter KM)": None,
    "Nashik ⇄ Shirdi (~90 km)": 90.0,
    "Nashik ⇄ Trimbakeshwar (~30 km)": 30.0,
    "Nashik ⇄ Mumbai (~170 km)": 170.0,
    "Nashik ⇄ Pune (~210 km)": 210.0,
}

st.set_page_config(
    page_title="Balaji Logistics & Tours",
    layout="centered",
    page_icon="🚩",
    initial_sidebar_state="collapsed",
)

@st.cache_resource
def get_db():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL,
            mobile TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            booking_id TEXT PRIMARY KEY,
            username TEXT NOT NULL,
            date TEXT NOT NULL,
            travel_date TEXT DEFAULT '',
            pickup_time TEXT DEFAULT '',
            from_loc TEXT NOT NULL,
            to_loc TEXT NOT NULL,
            vehicle TEXT NOT NULL,
            fare REAL NOT NULL,
            payment TEXT NOT NULL,
            mobile TEXT NOT NULL,
            screenshot TEXT,
            status TEXT NOT NULL,
            trip_type TEXT NOT NULL,
            driver_name TEXT DEFAULT 'Not Assigned',
            driver_mobile TEXT DEFAULT 'Not Assigned'
        )
    """)
    # Safe column migration if upgrading an older database
    existing_cols = {
        row[1] for row in cur.execute("PRAGMA table_info(bookings)").fetchall()
    }
    if "travel_date" not in existing_cols:
        cur.execute("ALTER TABLE bookings ADD COLUMN travel_date TEXT DEFAULT ''")
    if "pickup_time" not in existing_cols:
        cur.execute("ALTER TABLE bookings ADD COLUMN pickup_time TEXT DEFAULT ''")
    conn.commit()

init_db()

st.markdown("""
<style>
#MainMenu {visibility:hidden;}
footer {visibility:hidden;}
.stApp {
    background:#0e0e0e;
    color:#ffffff;
    max-width:100% !important;
    overflow-x:hidden;
}
.block-container {
    padding-top:1.2rem;
    padding-bottom:4rem;
    max-width:740px;
}
.stButton > button {
    background:linear-gradient(135deg,#FFBB00,#e6a800);
    color:#000000;
    font-weight:700;
    border-radius:10px;
    border:none;
    padding:10px 18px;
    width:100%;
}
.stButton > button:hover {
    background:linear-gradient(135deg,#ffcc33,#FFBB00);
}
input, textarea {
    background-color:#1a1a1a !important;
    color:#ffffff !important;
    border-radius:8px !important;
    border:1px solid #333 !important;
}
[data-baseweb="select"] > div {
    background-color:#1a1a1a !important;
    color:#ffffff !important;
}
.balaji-card {
    background:linear-gradient(180deg,#161616,#101010);
    padding:22px 18px;
    border-radius:18px;
    box-shadow:0 0 22px rgba(255,187,0,.18);
    text-align:center;
    border:1px solid #2b2b2b;
}
.brand-title {
    color:#FFBB00;
    font-size:28px;
    font-weight:900;
    letter-spacing:1px;
    margin:0;
}
.brand-sub {
    color:#ffffff;
    font-size:20px;
    font-weight:700;
    margin:8px 0 2px;
}
.brand-small {
    color:#b5b5b5;
    font-size:13px;
    margin:0;
}
.booking-card {
    background:#171717;
    padding:14px 16px;
    border-radius:12px;
    margin-bottom:12px;
    border:1px solid #2b2b2b;
    border-left:5px solid #FFBB00;
}
.fleet-card {
    background:#171717;
    padding:12px 14px;
    border-radius:12px;
    border:1px solid #2b2b2b;
    margin-bottom:10px;
}
.extra-note {
    background:#171717;
    border:1px solid #3a3a3a;
    border-radius:10px;
    padding:10px 12px;
    color:#dddddd;
    font-size:13px;
}
</style>
""", unsafe_allow_html=True)

def hash_pw(password: str) -> str:
    return hashlib.sha256(str(password).encode("utf-8")).hexdigest()

def check_pw(password: str, stored_hash: str) -> bool:
    return hash_pw(password) == stored_hash

def valid_mobile(mobile: str) -> bool:
    digits = re.sub(r"\D", "", str(mobile))
    return 10 <= len(digits) <= 13

def safe_filename(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", str(name))

def new_booking_id() -> str:
    stamp = datetime.now(IST).strftime("%y%m%d%H%M")
    rand_part = uuid.uuid4().hex[:5].upper()
    return f"BL{stamp}{rand_part}"

def create_upi_url(amount: float) -> str:
    params = urllib.parse.urlencode({
        "pa": UPI_ID,
        "pn": "Balaji Logistics",
        "am": f"{float(amount):.2f}",
        "cu": "INR",
    })
    return "upi://pay?" + params

def whatsapp_url(message: str) -> str:
    return "https://wa.me/" + WA_LINK_NO + "?text=" + urllib.parse.quote(message)

def get_user_mobile(username: str) -> str:
    conn = get_db()
    row = conn.execute(
        "SELECT mobile FROM users WHERE username=?",
        (username,)
    ).fetchone()
    return row[0] if row else ""

def build_booking_message(
    booking_id: str,
    booking_time: str,
    travel_date: str,
    pickup_time: str,
    customer_name: str,
    mobile: str,
    pickup: str,
    drop: str,
    vehicle: str,
    trip_type: str,
    fare: float,
    payment: str,
    lang: str,
) -> str:
    if lang == "मराठी":
        return (
            "🚩 बालाजी लॉजिस्टिक्स अँड टूर्स अँड ट्रॅव्हल्स 🚩\n"
            "━━━━━━━━━━━━━━━━━━\n"
            f"🆔 बुकिंग आयडी: {booking_id}\n"
            f"🕒 नोंदणी वेळ: {booking_time}\n"
            f"📅 प्रवासाची तारीख: {travel_date} ({pickup_time})\n"
            f"👤 प्रवासी: {customer_name}\n"
            f"📞 मोबाईल: {mobile}\n"
            f"📍 पिकअप: {pickup}\n"
            f"🏁 ड्रॉप: {drop}\n"
            f"🚗 गाडी: {vehicle} ({trip_type})\n"
            f"💰 अंदाजे भाडे: ₹{fare:.2f}\n"
            f"💳 पेमेंट: {payment}\n"
            "🛣️ टोल, पार्किंग व इतर अतिरिक्त खर्च प्रवाशाकडून स्वतंत्र घेतले जातील.\n"
            "\n"
            "🌍 ऑल इंडिया सर्व्हिस | नाशिक\n"
            "━━━━━━━━━━━━━━━━━━"
        )
    if lang == "हिंदी":
        return (
            "🚩 बालाजी लॉजिस्टिक्स एंड टूर्स एंड ट्रैवल्स 🚩\n"
            "━━━━━━━━━━━━━━━━━━\n"
            f"🆔 बुकिंग आईडी: {booking_id}\n"
            f"🕒 समय: {booking_time}\n"
            f"📅 यात्रा तिथि: {travel_date} ({pickup_time})\n"
            f"👤 ग्राहक: {customer_name}\n"
            f"📞 मोबाइल: {mobile}\n"
            f"📍 पिकअप: {pickup}\n"
            f"🏁 ड्रॉप: {drop}\n"
            f"🚗 वाहन: {vehicle} ({trip_type})\n"
            f"💰 अनुमानित किराया: ₹{fare:.2f}\n"
            f"💳 भुगतान: {payment}\n"
            "🛣️ टोल, पार्किंग और अन्य अतिरिक्त शुल्क ग्राहक द्वारा देय होंगे।\n"
            "\n"
            "🌍 ऑल इंडिया सर्विस | नासिक\n"
            "━━━━━━━━━━━━━━━━━━"
        )
    return (
        "🚩 BALAJI LOGISTICS & TOURS AND TRAVELS 🚩\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"🆔 Booking ID: {booking_id}\n"
        f"🕒 Booked At: {booking_time}\n"
        f"📅 Travel Date: {travel_date} ({pickup_time})\n"
        f"👤 Customer: {customer_name}\n"
        f"📞 Mobile: {mobile}\n"
        f"📍 Pickup: {pickup}\n"
        f"🏁 Drop: {drop}\n"
        f"🚗 Vehicle: {vehicle} ({trip_type})\n"
        f"💰 Estimated Fare: ₹{fare:.2f}\n"
        f"💳 Payment: {payment}\n"
        "🛣️ Toll, parking and other applicable extra charges: Extra (customer payable).\n"
        "\n"
        "🌍 All India Service | Nashik\n"
        "⚡ Safe & Comfortable Ride\n"
        "━━━━━━━━━━━━━━━━━━"
    )

def brand_card(lang: str = "English"):
    service_text = {
        "मराठी": "🌍 ऑल इंडिया सर्व्हिस • नाशिक (पाथर्डी फाटा / अंबड)",
        "हिंदी": "🌍 ऑल इंडिया सर्विस • नासिक (पाथर्डी फाटा / अंबड)",
        "English": "🌍 All India Service • Nashik (Pathardi Phata / Ambad)",
    }.get(lang, "🌍 All India Service • Nashik")

    st.markdown(f"""
    <div class="balaji-card">
        <p class="brand-title">🚩 BALAJI</p>
        <p class="brand-sub">LOGISTICS</p>
        <p class="brand-small">&amp; TOURS &amp; TRAVELS</p>
        <p class="brand-small" style="margin-top:12px;color:#FFBB00;">{service_text}</p>
    </div>
    """, unsafe_allow_html=True)

# Session defaults
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user" not in st.session_state:
    st.session_state.user = ""
if "page" not in st.session_state:
    st.session_state.page = "Home"
if "language" not in st.session_state:
    st.session_state.language = "मराठी"
if "admin_auth" not in st.session_state:
    st.session_state.admin_auth = False

# ============================================================
# AUTH SCREEN (LOGIN / REGISTER)
# ============================================================
if not st.session_state.logged_in:
    lang = st.selectbox(
        "🌐 Language / भाषा",
        ["मराठी", "English", "हिंदी"],
        index=["मराठी", "English", "हिंदी"].index(st.session_state.language),
        key="pre_language"
    )
    st.session_state.language = lang
    st.write("")
    brand_card(lang)
    st.write("")

    if lang == "मराठी":
        login_label, register_label, option_label = "लॉगिन", "नवीन खाते (Register)", "पर्याय निवडा"
    elif lang == "हिंदी":
        login_label, register_label, option_label = "लॉगिन", "नया खाता (Register)", "विकल्प चुनें"
    else:
        login_label, register_label, option_label = "Login", "Register", "Select Option"

    mode = st.radio(option_label, [login_label, register_label], horizontal=True)
    is_login = mode == login_label

    if is_login:
        username = st.text_input("Username / वापरकर्ता नाव", key="login_username")
        password = st.text_input("Password / पासवर्ड", type="password", key="login_password")

        if st.button("Login / लॉगिन करा", use_container_width=True):
            username = username.strip()
            if not username or not password:
                st.warning("कृपया Username आणि Password भरा.")
            else:
                conn = get_db()
                row = conn.execute(
                    "SELECT password FROM users WHERE username=?",
                    (username,)
                ).fetchone()
                if row and check_pw(password, row[0]):
                    st.session_state.logged_in = True
                    st.session_state.user = username
                    st.session_state.page = "Home"
                    st.rerun()
                else:
                    st.error("Username किंवा Password चुकीचा आहे!")
    else:
        new_username = st.text_input("Choose Username / नवीन नाव", key="register_username")
        new_mobile = st.text_input("Mobile Number / मोबाईल नंबर", key="register_mobile")
        new_password = st.text_input("Create Password / पासवर्ड तयार करा", type="password", key="register_password")

        if st.button("Register & Open App / खाते उघडा", use_container_width=True):
            new_username = new_username.strip()
            new_mobile = new_mobile.strip()

            if not new_username or not new_mobile or not new_password:
                st.warning("कृपया सर्व माहिती भरा.")
            elif len(new_username) < 3:
                st.warning("Username किमान ३ अक्षरांचा असावा.")
            elif not valid_mobile(new_mobile):
                st.warning("कृपया वैध मोबाईल नंबर टाका (१० ते १३ अंक).")
            elif len(new_password) < 4:
                st.warning("Password किमान ४ अक्षरांचा असावा.")
            else:
                conn = get_db()
                exists = conn.execute(
                    "SELECT username FROM users WHERE username=?",
                    (new_username,)
                ).fetchone()

                if exists:
                    st.error("हा Username आधीच वापरात आहे!")
                else:
                    conn.execute(
                        "INSERT INTO users(username,password,mobile) VALUES(?,?,?)",
                        (new_username, hash_pw(new_password), new_mobile)
                    )
                    conn.commit()
                    st.session_state.logged_in = True
                    st.session_state.user = new_username
                    st.session_state.page = "Home"
                    st.success("खाते तयार झाले! ॲप उघडत आहे...")
                    st.rerun()

# ============================================================
# LOGGED-IN APP SHELL
# ============================================================
else:
    top_col1, top_col2 = st.columns([2.2, 1.3])
    with top_col1:
        st.caption(f"👤 **{st.session_state.user}**")
    with top_col2:
        st.session_state.language = st.selectbox(
            "🌐 भाषा",
            ["मराठी", "English", "हिंदी"],
            index=["मराठी", "English", "हिंदी"].index(st.session_state.language),
            key="main_language",
            label_visibility="collapsed",
        )

    lang = st.session_state.language

    menu_options = [
        "🏠 Home",
        "🚗 Book",
        "📜 History",
        "👤 Profile",
        "🛠 Admin",
        "🚪 Logout",
    ]
    page_mapping = {
        "🏠 Home": "Home",
        "🚗 Book": "Book",
        "📜 History": "History",
        "👤 Profile": "Profile",
        "🛠 Admin": "Admin",
        "🚪 Logout": "Logout",
    }
    inverse = {v: k for k, v in page_mapping.items()}
    default_menu = inverse.get(st.session_state.page, "🏠 Home")

    selected_menu = st.pills(
        "Navigation",
        menu_options,
        default=default_menu,
        label_visibility="collapsed",
    )
    if not selected_menu:
        selected_menu = default_menu

    if selected_menu == "🚪 Logout":
        st.session_state.logged_in = False
        st.session_state.user = ""
        st.session_state.admin_auth = False
        st.session_state.page = "Home"
        st.rerun()

    st.session_state.page = page_mapping[selected_menu]
    st.markdown("---")

    # --------------------------------------------------------
    # 1. HOME PAGE
    # --------------------------------------------------------
    if st.session_state.page == "Home":
        brand_card(lang)
        st.write("")

        c1, c2 = st.columns(2)
        with c1:
            if st.button("🚗 Book Ride Now", use_container_width=True):
                st.session_state.page = "Book"
                st.rerun()
        with c2:
            if st.button("📜 My Bookings", use_container_width=True):
                st.session_state.page = "History"
                st.rerun()

        st.subheader("🚘 उपलब्ध गाड्या व दर / Fleet & Rates")
        for veh, rate in RATES.items():
            info = VEHICLE_INFO[veh]
            st.markdown(
                f"""
                <div class="fleet-card">
                    <b>🚗 {veh}</b> • <span style="color:#FFBB00;"><b>₹{rate}/km</b></span><br>
                    <span style="color:#cccccc;font-size:13px;">{info['seats']} — {info['tag']}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.subheader("📍 Service Hub — Nashik")
        map_df = pd.DataFrame({"lat": [19.9975], "lon": [73.7898]})
        st.map(map_df, zoom=11)

        st.markdown(
            f"""
            <div style="text-align:center;margin-top:14px;">
                <a href="tel:{WA_LINK_NO}"
                   style="background:#25D366;color:#ffffff;padding:10px 22px;
                   border-radius:10px;text-decoration:none;font-weight:700;display:inline-block;">
                    📞 Call Support (+{WA_LINK_NO})
                </a>
                <p style="color:#999999;font-size:12px;margin-top:6px;">
                    Alt Contact: {ALT_CONTACT_NO} | UPI: {UPI_ID}
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # --------------------------------------------------------
    # 2. BOOK RIDE PAGE
    # --------------------------------------------------------
    elif st.session_state.page == "Book":
        mob = get_user_mobile(st.session_state.user)

        st.markdown("""
        <div class="balaji-card">
            <h3 style="color:#FFBB00;margin:0;">🚗 Book Your Ride / राईड बुक करा</h3>
        </div>
        """, unsafe_allow_html=True)
        st.write("")

        if not mob:
            st.warning("तुमचा मोबाईल नंबर प्रोफाईलमध्ये नोंदवलेला नाही. कृपया खाली नंबर भरा.")
            mob = st.text_input("Customer Mobile Number", key="book_mob_input")

        col_d1, col_d2 = st.columns(2)
        with col_d1:
            travel_date = st.date_input(
                "📅 Travel Date / प्रवासाची तारीख",
                value=datetime.now(IST).date(),
                min_value=datetime.now(IST).date(),
            )
        with col_d2:
            pickup_time = st.time_input(
                "⏰ Pickup Time / पिकअप वेळ",
                value=datetime.now(IST).time().replace(second=0, microsecond=0),
            )

        pickup = st.text_input("📍 Pickup Location / पिकअप ठिकाण", placeholder="उदा. पाथर्डी फाटा, नाशिक")
        drop = st.text_input("🏁 Drop Location / ड्रॉप ठिकाण", placeholder="उदा. पुणे / मुंबई / शिर्डी")
        vehicle = st.selectbox("🚗 Select Vehicle / गाडी निवडा", list(RATES.keys()))
        trip_type = st.radio("🔁 Trip Type / प्रवास प्रकार", ["One-Way", "Round Trip"], horizontal=True)

        preset_choice = st.selectbox("🛣️ Popular Route Preset / रूट निवडा", list(ROUTE_PRESETS.keys()))
        default_km = ROUTE_PRESETS[preset_choice] if ROUTE_PRESETS[preset_choice] is not None else 50.0
        km = st.number_input("📏 Estimated Distance (KM)", min_value=1.0, value=float(default_km), step=1.0)

        payment = st.radio("💳 Payment Method / पेमेंट पद्धत", ["Cash", "Online"], horizontal=True)

        st.markdown("""
        <div class="extra-note">
        🛣️ <b>Toll, parking and other applicable extra charges are extra
        and will be paid by the customer.</b> (टोल व पार्किंग खर्च प्रवाशाकडून वेगळा घेतला जाईल.)
        </div>
        """, unsafe_allow_html=True)

        base_fare = km * RATES[vehicle]
        fare = base_fare * 2 if trip_type == "Round Trip" else base_fare
        fare = round(fare, 2)

        st.info(f"💰 Estimated Ride Fare: **₹{fare:.2f}** ({vehicle} @ ₹{RATES[vehicle]}/km × {km} km{' × 2 Round Trip' if trip_type == 'Round Trip' else ''}) | Toll/Parking: Extra")

        payment_file = None
        if payment == "Online":
            st.markdown("### 💳 UPI / QR Payment")
            upi_url = create_upi_url(fare)
            encoded_qr_data = urllib.parse.quote(upi_url, safe="")

            st.markdown(
                f"""
                <div style="background:#181818;padding:15px;border-radius:15px;
                text-align:center;border:2px solid #5f259f;">
                    <h3 style="color:#b37feb;margin:0;">PhonePe / UPI</h3>
                    <p style="color:#