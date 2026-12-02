import streamlit as st


def apply_design():
    """Set page layout and apply a polished OnboardTrack visual theme."""
    st.set_page_config(
        page_title="OnboardTrack | Operations Intelligence",
        page_icon="📈",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
        :root { --ot-ink:#17243b; --ot-muted:#718096; --ot-blue:#4263eb; --ot-teal:#14b8a6; }
        html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
        .stApp { background:linear-gradient(180deg,#f5f8ff 0%,#f8fafc 36%,#f7f9fc 100%); }
        [data-testid="stHeader"] { background:rgba(248,250,252,.82); }
        .block-container { padding-top:1.45rem; padding-bottom:3rem; max-width:1500px; }
        section[data-testid="stSidebar"] { background:linear-gradient(180deg,#17243b 0%,#202f4b 100%); border-right:0; }
        section[data-testid="stSidebar"] * { color:#edf3ff !important; }
        section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color:#d4deef !important; }
        section[data-testid="stSidebar"] button { border:1px solid rgba(255,255,255,.18); border-radius:12px; }
        .ot-brand { display:flex; align-items:center; gap:13px; padding:20px 22px; border-radius:22px;
          background:linear-gradient(115deg,#17243b 0%,#263e68 55%,#4263eb 100%); color:white;
          box-shadow:0 14px 34px rgba(37,70,140,.18); margin-bottom:22px; }
        .ot-brand-icon { width:48px; height:48px; border-radius:15px; display:flex; align-items:center;
          justify-content:center; font-size:25px; background:rgba(255,255,255,.16); }
        .ot-brand-title { font-size:26px; line-height:1.15; font-weight:800; letter-spacing:-.7px; }
        .ot-brand-sub { color:#d8e4ff; font-size:12px; margin-top:4px; }
        .ot-eyebrow { color:#4263eb; font-size:11px; font-weight:800; letter-spacing:1.5px; text-transform:uppercase; }
        .ot-section-title { color:#17243b; font-size:24px; font-weight:800; letter-spacing:-.6px; margin:2px 0 3px; }
        .ot-section-sub { color:#718096; font-size:13px; margin-bottom:14px; }
        div[data-testid="stMetric"] { background:white; border:1px solid #e7edf6; border-radius:17px;
          padding:17px 18px; box-shadow:0 5px 18px rgba(32,54,94,.045); }
        div[data-testid="stMetricLabel"] { color:#718096; font-weight:600; }
        div[data-testid="stMetricValue"] { color:#17243b; font-weight:800; }
        div[data-testid="stVerticalBlockBorderWrapper"] { border-radius:18px; border-color:#e7edf6; background:rgba(255,255,255,.82); }
        .stTabs [data-baseweb="tab-list"] { gap:8px; }
        .stTabs [data-baseweb="tab"] { border-radius:10px 10px 0 0; padding:10px 16px; }
        div.stButton > button, div.stFormSubmitButton > button { border-radius:11px; font-weight:700; min-height:42px; }
        .stDownloadButton button { border-radius:11px; }
        div[data-testid="stFileUploader"] { background:#fff; border:1px dashed #c7d2e4; border-radius:15px; padding:8px; }
        div[data-testid="stAlert"] { border-radius:14px; }
        h1,h2,h3 { color:#17243b; letter-spacing:-.45px; }
        hr { border-color:#e7edf6; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def show_header():
    st.markdown(
        '<div class="ot-brand"><div class="ot-brand-icon">📈</div>'
        '<div><div class="ot-brand-title">OnboardTrack</div>'
        '<div class="ot-brand-sub">Employee Call Activity &amp; Customer Onboarding Intelligence</div></div></div>',
        unsafe_allow_html=True,
    )


def section_heading(title, subtitle=None):
    st.markdown(f'<div class="ot-section-title">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="ot-section-sub">{subtitle}</div>', unsafe_allow_html=True)


def show_login():
    left, center, right = st.columns([1, 1.15, 1])
    with center:
        with st.container(border=True):
            st.markdown("### Welcome back")
            st.caption("Sign in to your secure OnboardTrack workspace.")
            with st.form("login_form"):
                username = st.text_input("Username", placeholder="Enter your username")
                password = st.text_input("Password", type="password", placeholder="Enter your password")
                submitted = st.form_submit_button("Sign in to workspace", type="primary", use_container_width=True)
            return submitted, username, password
