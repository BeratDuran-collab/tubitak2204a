import streamlit as st

def apply_theme():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@300;400;500;600&family=Cormorant+Garamond:wght@300;400;500&display=swap');
    :root{--bg:#08090a;--panel:#151719;--panel2:#202326;--line:#454b52;--silver:#d8dde3;--muted:#9299a3}
    html,body,[class*="css"]{font-family:'Manrope',sans-serif;font-weight:300;letter-spacing:.012em}
    .stApp{background:radial-gradient(ellipse at 48% -18%,#292d32 0%,#141719 34%,#08090a 78%);color:#e7e9ed}
    .block-container{max-width:1660px;padding-top:1.25rem;padding-bottom:3rem}
    [data-testid="stSidebar"]{background:linear-gradient(180deg,#171a1d,#0b0d0f 80%);border-right:1px solid #515860}
    [data-testid="stSidebar"] *{font-weight:300}
    [data-testid="stSidebar"] [data-testid="stRadio"] label{padding:10px 12px;border-radius:6px;border:1px solid transparent;margin:3px 0}
    [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked){background:linear-gradient(110deg,#cbd0d6,#858d97);color:#101214;border-color:#eef1f4;box-shadow:inset 0 1px 0 #fff9,0 4px 16px #0008}
    .sn-banner{display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap;border:1px solid #626a73;border-radius:7px;padding:22px 26px;margin-bottom:18px;background:linear-gradient(135deg,#292e33 0%,#111416 48%,#252a30 100%);box-shadow:inset 0 1px 0 #ffffff25,0 14px 42px #0009}
    .sn-title{font-family:'Cormorant Garamond',serif;font-size:2.15rem;font-weight:300;letter-spacing:.12em;margin:0;color:#f0f2f4}
    .sn-desc{color:#b0b7c0;margin:5px 0 0;font-weight:300;letter-spacing:.035em}
    [data-testid="stVerticalBlockBorderWrapper"],[data-testid="stPopover"]{border:1px solid #454b52!important;border-radius:7px;background:linear-gradient(145deg,#1c2024,#111416)}
    div[data-testid="stMetric"]{background:linear-gradient(145deg,#252a2f,#121518);border:1px solid #555d66;padding:13px;border-radius:6px;box-shadow:inset 0 1px 0 #ffffff12}
    .stButton>button,.stDownloadButton>button,[data-testid="stLinkButton"] a{background:linear-gradient(145deg,#e0e4e9,#8a929d);color:#101316;border:1px solid #f1f3f6;border-radius:5px;font-weight:500;letter-spacing:.035em}
    .stButton>button:hover,.stDownloadButton>button:hover{border-color:#fff;background:linear-gradient(145deg,#fff,#b7bec7);color:#050607}
    .stTextInput input,.stNumberInput input,.stSelectbox>div>div,.stTextArea textarea{background:linear-gradient(145deg,#1c2024,#101316);color:#eceff2;border:1px solid #515963;border-radius:5px}
    [data-testid="stToggle"] [data-checked="true"]{background:#c5cbd2!important}
    hr{border-color:#41474e}
    h1,h2,h3{font-family:'Cormorant Garamond',serif!important;font-weight:400!important;letter-spacing:.045em}
    p,small{font-weight:300}
    [data-testid="stHeader"]{background:transparent}
    .auth-shell{text-align:center;margin:4vh auto 1.1rem;max-width:520px}
    .auth-kicker{font-size:10px;letter-spacing:.35em;color:#c3cad2}
    .auth-heading{font-family:'Cormorant Garamond',serif;font-size:2.6rem;color:#f0f2f4;margin-top:9px;font-weight:300}
    .auth-sub{font-size:12px;color:#9da5af;letter-spacing:.035em}
    .auth-card{background:linear-gradient(145deg,#252a2f,#111416 70%);border:1px solid #626a73;border-radius:10px;padding:20px 20px 12px;box-shadow:inset 0 1px 0 #ffffff20,0 18px 55px #000b}
    .auth-or{text-align:center;color:#8f98a3;font-size:11px;margin:13px 0}
    .auth-or:before,.auth-or:after{content:"";display:inline-block;width:35%;height:1px;background:#424950;vertical-align:middle;margin:0 10px}
    </style>""", unsafe_allow_html=True)
