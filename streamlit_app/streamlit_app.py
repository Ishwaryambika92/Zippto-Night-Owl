"""Zippto Night Owl — Midnight–4 AM Analytics (Dual-Theme Enterprise SaaS App).

Presentation layer over ../public_dashboard/data/validated_dashboard_data.json.
- Complete Dark Mode (Midnight Navy) & Light Mode (Warm Neutral) theme switcher.
- Zero modifications to Power BI, SQL, CSVs, public_dashboard/, or validated JSON.
- Zero MySQL connections, zero credentials, zero hardcoded Windows paths.
- Preserves Formula 1 accounting, 42,000-user ITT denominator, zero-order store-nights,
  and the genuine 04:00–05:59 IST closed-hour gap (zero interpolation).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple

import plotly.graph_objects as go
import streamlit as st

PLOT_CFG: Dict[str, object] = {
    "displaylogo": False,
    "responsive": True,
    "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d", "toggleSpikelines"],
}

# ---------------------------------------------------------------------------
# Dual Theme Palettes (Exact Spec)
# ---------------------------------------------------------------------------
THEMES: Dict[str, Dict[str, str]] = {
    "Dark": {
        "bg": "#0B1220",
        "sidebar": "#101A2B",
        "card": "#17243A",
        "surface": "#1D2C43",
        "chart": "#17243A",
        "text": "#F8FAFC",
        "muted": "#A8B5C8",
        "cyan": "#19CBE0",
        "orange": "#FF812D",
        "green": "#16C79A",
        "red": "#F05268",
        "border": "#293950",
        "grid": "rgba(168, 181, 200, 0.14)",
        "hover_bg": "#101A2B",
        "shadow": "0 10px 24px rgba(3, 8, 18, 0.36)",
        "shadow_hover": "0 16px 32px rgba(3, 8, 18, 0.48)",
        "bevel": "rgba(255, 255, 255, 0.08)",
        "tbl_head_bg": "rgba(255, 129, 45, 0.12)",
        "tbl_row_sep": "rgba(168, 181, 200, 0.12)",
        "tbl_hover": "rgba(25, 203, 224, 0.07)",
        "closed_fill": "rgba(168, 181, 200, 0.11)",
        "closed_line": "rgba(168, 181, 200, 0.40)",
        "btn_hover": "rgba(255, 255, 255, 0.06)",
        "btn_active_bg": "rgba(255, 129, 45, 0.15)",
        "input_bg": "#17243A",
    },
    "Light": {
        "bg": "#E9EDF2",
        "sidebar": "#DCE3EB",
        "card": "#F8F9FB",
        "surface": "#EEF2F6",
        "chart": "#F5F7FA",
        "text": "#192A40",
        "muted": "#64748B",
        "cyan": "#087F98",
        "orange": "#E87528",
        "green": "#13865B",
        "red": "#D83D52",
        "border": "#D4DCE6",
        "grid": "rgba(25, 42, 64, 0.09)",
        "hover_bg": "#F8F9FB",
        "shadow": "0 6px 18px rgba(25, 42, 64, 0.08)",
        "shadow_hover": "0 12px 26px rgba(25, 42, 64, 0.13)",
        "bevel": "rgba(255, 255, 255, 0.90)",
        "tbl_head_bg": "rgba(232, 117, 40, 0.10)",
        "tbl_row_sep": "#DCE3EB",
        "tbl_hover": "rgba(8, 127, 152, 0.06)",
        "closed_fill": "rgba(100, 116, 139, 0.10)",
        "closed_line": "rgba(100, 116, 139, 0.42)",
        "btn_hover": "rgba(25, 42, 64, 0.06)",
        "btn_active_bg": "rgba(232, 117, 40, 0.14)",
        "input_bg": "#F8F9FB",
    },
}

CITIES = ("Bengaluru", "Gurugram", "Hyderabad", "Mumbai")
KEYS = ("ord", "gmv", "ref", "rcnt", "disc", "fee", "rider", "ot", "del_min", "prom_min")
PAGES = (
    "Executive Overview",
    "Unit Economics & City Profitability",
    "Operations & Customer Retention",
    "Experiment & Data Quality",
)
PAGE_META = {
    PAGES[0]: ("◈", "Is midnight–4 AM delivery creating sustainable growth across Zippto’s four cities?"),
    PAGES[1]: ("₹", "Where does every rupee of midnight revenue go — and which cities lose the most?"),
    PAGES[2]: ("◷", "How do SLA attainment, delivery speed, refunds & repeat loyalty compare?"),
    PAGES[3]: ("⚗", "Did blanket free midnight delivery create profitable growth — and can we trust the data?"),
}

st.set_page_config(
    page_title="Zippto Night Owl — Midnight–4 AM Analytics",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Session State (preserved across theme switches & page navigation)
# ---------------------------------------------------------------------------
for k, v in {
    "theme_mode": "Dark",
    "active_page": PAGES[0],
    "s_p1_period": "All",
    "s_p2_period": "All",
    "s_p3_period": "Since Launch (Wk 9-16)",
    "s_city": "All",
    "s_week": "All",
    "s_band": "All",
    "s_group": "All",
}.items():
    if k not in st.session_state:
        st.session_state[k] = v

T = THEMES[st.session_state["theme_mode"]]

# ---------------------------------------------------------------------------
# Dynamic Theme-Aware CSS (Cached per theme — zero rebuild on filter clicks)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def build_css(theme_mode: str) -> str:
    T = THEMES[theme_mode]
    return f"""
    <style>
      .stApp {{
        background-color: {T['bg']};
        color: {T['text']};
        font-family: "Segoe UI", "Inter", system-ui, -apple-system, sans-serif;
      }}
      header[data-testid="stHeader"] {{
        background: transparent;
        height: 2.8rem;
        z-index: 999;
      }}
      [data-testid="stToolbar"] {{ right: 0.9rem; top: 0.35rem; }}
      /* Hide unnecessary Deploy button, 3-dots menu, decoration bar & footer */
      [data-testid="stAppDeployButton"],
      [data-testid="stMainMenu"],
      [data-testid="stToolbarActions"],
      [data-testid="stDecoration"],
      [data-testid="stStatusWidget"],
      #MainMenu,
      footer {{
        display: none !important;
        visibility: hidden !important;
      }}
      /* Always keep sidebar reopen (>>) and collapse (<<) buttons clearly visible */
      [data-testid="stExpandSidebarButton"],
      [data-testid="collapsedControl"] {{
        display: flex !important;
        visibility: visible !important;
        opacity: 1 !important;
        align-items: center !important;
        justify-content: center !important;
        position: fixed !important;
        top: 0.55rem !important;
        left: 0.65rem !important;
        z-index: 100001 !important;
        width: 36px !important;
        height: 36px !important;
        border-radius: 10px !important;
        background-color: {T['card']} !important;
        border: 1.5px solid {T['cyan']} !important;
        box-shadow: {T['shadow']} !important;
        color: {T['text']} !important;
        transition: border-color 0.16s ease, background-color 0.16s ease, transform 0.16s ease !important;
      }}
      [data-testid="stExpandSidebarButton"]:hover,
      [data-testid="collapsedControl"]:hover {{
        border-color: {T['orange']} !important;
        background-color: {T['btn_active_bg']} !important;
        transform: scale(1.05);
      }}
      [data-testid="stExpandSidebarButton"] svg,
      [data-testid="stExpandSidebarButton"] span,
      [data-testid="collapsedControl"] svg,
      [data-testid="collapsedControl"] span {{
        color: {T['text']} !important;
        fill: {T['text']} !important;
        opacity: 1 !important;
      }}
      [data-testid="stSidebarCollapseButton"] button {{
        background-color: {T['surface']} !important;
        border: 1px solid {T['border']} !important;
        border-radius: 8px !important;
        color: {T['text']} !important;
        opacity: 1 !important;
      }}
      [data-testid="stSidebarCollapseButton"] button:hover {{
        border-color: {T['orange']} !important;
      }}
      [data-testid="stSidebarCollapseButton"] svg,
      [data-testid="stSidebarCollapseButton"] span {{
        color: {T['text']} !important;
        fill: {T['text']} !important;
      }}
      [data-testid="stSidebar"] {{
        background-color: {T['sidebar']};
        border-right: 1px solid {T['border']};
      }}
      [data-testid="stSidebar"] * {{ color: {T['text']}; }}
      [data-testid="stSidebarContent"] {{ padding-top: 0.9rem; }}
      .block-container {{
        padding: 2.35rem 1.45rem 1.6rem !important;
        max-width: 1680px;
      }}
      div[data-testid="stVerticalBlock"] {{ gap: 1.25rem !important; }}
      div[data-testid="stHorizontalBlock"] {{ gap: 1.25rem !important; }}
      /* Keep leaderboard card + its BLR/MUM/GUR/HYD pill strip tightly paired */
      div[data-testid="stColumn"]:has(.z-lb-card) > div[data-testid="stVerticalBlock"] {{
        gap: 0.6rem !important;
      }}
      /* Keep sidebar nav rhythm balanced & breathable */
      [data-testid="stSidebar"] div[data-testid="stVerticalBlock"] {{
        gap: 0.55rem !important;
      }}

      /* Sidebar Brand */
      .z-brand {{
        display: flex; align-items: center; gap: 11px;
        padding: 6px 4px 16px; border-bottom: 1px solid {T['border']}; margin-bottom: 12px;
      }}
      .z-logo {{
        width: 38px; height: 38px; border-radius: 10px;
        background: {T['orange']}; color: #FFFFFF;
        font-weight: 800; font-size: 20px;
        display: flex; align-items: center; justify-content: center;
        box-shadow: 0 6px 14px rgba(232,117,40,0.28);
        flex-shrink: 0;
      }}
      .z-bname {{ font-size: 1.0rem; font-weight: 800; color: {T['text']}; line-height: 1.15; }}
      .z-bname span {{ color: {T['orange']}; }}
      .z-bsub {{ font-size: 0.69rem; color: {T['muted']}; margin-top: 2px; }}

      .z-nav-lbl {{
        font-size: 0.63rem; font-weight: 700; letter-spacing: 0.10em;
        color: {T['muted']}; padding: 6px 10px 6px; margin: 2px 0 4px;
        text-transform: uppercase; line-height: 1.2;
      }}
      [data-testid="stSidebar"] .stButton > button {{
        width: 100% !important;
        min-height: 40px !important;
        display: flex !important;
        justify-content: flex-start !important;
        align-items: center !important;
        text-align: left !important;
        background: transparent !important;
        border: 1px solid transparent !important;
        border-left: 3px solid transparent !important;
        border-radius: 10px !important;
        padding: 0.56rem 0.85rem !important;
        font-size: 0.81rem !important;
        font-weight: 600 !important;
        color: {T['muted']} !important;
        transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease !important;
      }}
      [data-testid="stSidebar"] .stButton > button > div,
      [data-testid="stSidebar"] .stButton > button p {{
        width: 100% !important;
        text-align: left !important;
        justify-content: flex-start !important;
        margin: 0 !important;
        color: inherit !important;
        font-size: 0.81rem !important;
        font-weight: 600 !important;
        line-height: 1.25 !important;
      }}
      [data-testid="stSidebar"] .stButton > button:hover {{
        background: {T['btn_hover']} !important;
        color: {T['text']} !important;
        border-color: {T['border']} !important;
        border-left-color: {T['cyan']} !important;
      }}
      [data-testid="stSidebar"] .stButton > button[kind="primary"],
      [data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {{
        background: {T['btn_active_bg']} !important;
        color: {T['text']} !important;
        border: 1px solid {T['orange']} !important;
        border-left: 3.5px solid {T['orange']} !important;
        box-shadow: {T['shadow']} !important;
      }}

      .z-dq-card {{
        background: {T['card']}; border: 1px solid {T['border']}; border-radius: 12px;
        padding: 13px 14px; margin-top: 16px; margin-bottom: 10px; box-shadow: {T['shadow']};
        font-size: 0.73rem; color: {T['muted']};
      }}
      .z-dq-ok {{ color: {T['green']}; font-weight: 700; font-size: 0.75rem; margin-bottom: 6px; display: flex; align-items: center; gap: 6px; }}
      .z-dot {{ width: 7px; height: 7px; border-radius: 50%; background: {T['green']}; display: inline-block; }}
      .z-dq-row {{ display: flex; justify-content: space-between; padding: 2px 0; }}
      .z-dq-row strong {{ color: {T['text']}; font-weight: 600; }}

      /* Expander & Caption Theme Compatibility */
      div[data-testid="stExpander"] {{
        background: {T['card']}; border: 1px solid {T['border']}; border-radius: 10px;
      }}
      div[data-testid="stExpander"] summary, div[data-testid="stExpander"] p, div[data-testid="stExpander"] span {{
        color: {T['text']} !important;
      }}
      .stCaption, [data-testid="stCaptionContainer"] * {{ color: {T['muted']} !important; }}

      /* Compact, Bold Website Hero Banner */
      .z-hero {{
        background: linear-gradient(135deg, {T['card']} 0%, {T['surface']} 100%);
        border: 1px solid {T['border']}; border-left: 4px solid {T['orange']};
        border-radius: 12px; padding: 11px 20px; box-shadow: {T['shadow']};
        display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
        box-sizing: border-box; width: 100%; margin: 0;
      }}
      .z-hero h1 {{
        margin: 0; font-size: 2.05rem; font-weight: 800; color: {T['text']};
        letter-spacing: -0.025em; line-height: 1.12;
      }}
      .z-hero h1 span {{ color: {T['orange']}; }}
      .z-hero p {{
        margin: 3px 0 0; font-size: 0.84rem; color: {T['muted']}; line-height: 1.3;
      }}
      .z-pills {{ display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }}
      .z-pill {{
        font-size: 0.67rem; font-weight: 700; padding: 3px 10px; border-radius: 99px;
        background: {T['card']}; border: 1px solid {T['cyan']}; color: {T['cyan']};
        white-space: nowrap;
      }}
      .z-pill.ok {{ border-color: {T['green']}; color: {T['green']}; }}
      .z-pill.warn {{ border-color: {T['red']}; color: {T['red']}; }}

      /* Premium Selectboxes & Dropdown Popover Menu (works with Streamlit 1.65+ & both themes) */
      div[data-testid="stSelectbox"] > label {{
        font-size: 0.66rem !important; font-weight: 700 !important;
        color: {T['cyan']} !important; text-transform: uppercase !important; letter-spacing: 0.06em !important;
        margin-bottom: 3px !important;
      }}
      div[data-testid="stSelectbox"] > div {{
        background: {T['card']} !important;
        background-color: {T['card']} !important;
        border: 1px solid {T['border']} !important;
        border-radius: 10px !important;
        min-height: 36px !important;
        box-shadow: {T['shadow']} !important;
        transition: border-color 0.16s ease, box-shadow 0.16s ease, background-color 0.16s ease !important;
        overflow: hidden !important;
      }}
      div[data-testid="stSelectbox"] > div:hover {{
        border-color: {T['cyan']} !important;
        background: {T['surface']} !important;
        background-color: {T['surface']} !important;
      }}
      div[data-testid="stSelectbox"] > div:focus-within {{
        border-color: {T['orange']} !important;
        box-shadow: 0 0 0 1px {T['orange']} !important;
      }}
      /* Force ALL nested wrappers transparent so zero white background leaks through */
      div[data-testid="stSelectbox"] > div *,
      div[data-testid="stSelectbox"] > div input {{
        background: transparent !important;
        background-color: transparent !important;
        border-color: transparent !important;
        box-shadow: none !important;
        color: {T['text']} !important;
        font-size: 0.82rem !important;
        font-weight: 600 !important;
      }}
      div[data-testid="stSelectbox"] svg {{
        color: {T['cyan']} !important;
        fill: {T['cyan']} !important;
      }}
      /* Open dropdown menu portal (covers Streamlit 1.65+ virtual dropdown & BaseWeb) */
      div[data-baseweb="popover"],
      div[data-baseweb="popover"] > div,
      div[data-baseweb="popover"] > div > div,
      div[data-baseweb="menu"],
      ul[data-baseweb="menu"],
      ul[role="listbox"],
      div[role="listbox"],
      div[data-testid="stSelectboxVirtualDropdown"],
      div[data-testid="stVirtualDropdown"],
      [data-testid="stPopoverBody"] {{
        background: {T['card']} !important;
        background-color: {T['card']} !important;
        border: 1px solid {T['border']} !important;
        border-radius: 10px !important;
        box-shadow: {T['shadow_hover']} !important;
        color: {T['text']} !important;
      }}
      div[data-baseweb="popover"] *,
      ul[role="listbox"] li,
      div[role="listbox"] > div,
      li[role="option"],
      div[role="option"] {{
        background-color: {T['card']} !important;
        color: {T['text']} !important;
        font-size: 0.82rem !important;
        font-weight: 500 !important;
      }}
      li[role="option"]:hover,
      div[role="option"]:hover,
      li[role="option"][aria-selected="true"],
      div[role="option"][aria-selected="true"] {{
        background-color: {T['btn_active_bg']} !important;
        color: {T['text']} !important;
      }}
      .stMainBlockContainer .stButton > button,
      [data-testid="stMainBlockContainer"] button[data-testid="stBaseButton-secondary"] {{
        border-radius: 9px !important; font-weight: 700 !important; font-size: 0.74rem !important;
        border: 1px solid {T['border']} !important;
        background-color: {T['surface']} !important;
        color: {T['text']} !important;
        padding: 0.30rem 0.50rem !important;
        min-height: 30px !important;
        line-height: 1.15 !important;
        transition: all 0.15s ease !important;
      }}
      .stMainBlockContainer .stButton > button:hover,
      [data-testid="stMainBlockContainer"] button[data-testid="stBaseButton-secondary"]:hover {{
        border-color: {T['cyan']} !important;
        background-color: {T['tbl_hover']} !important;
        color: {T['text']} !important;
      }}
      .stMainBlockContainer .stButton > button[kind="primary"],
      [data-testid="stMainBlockContainer"] button[data-testid="stBaseButton-primary"] {{
        background-color: {T['orange']} !important;
        color: #FFFFFF !important;
        border: 1px solid {T['orange']} !important;
        padding: 0.30rem 0.50rem !important;
        min-height: 30px !important;
        line-height: 1.15 !important;
      }}
      .stMainBlockContainer .stButton > button[kind="primary"]:hover,
      [data-testid="stMainBlockContainer"] button[data-testid="stBaseButton-primary"]:hover {{
        background-color: {T['orange']} !important;
        filter: brightness(1.06);
        color: #FFFFFF !important;
        border-color: {T['orange']} !important;
      }}

      /* Uniform Pure CSS Grid for KPI Cards — guaranteed equal height & 16px gap */
      .z-kpi-grid {{
        display: grid;
        gap: 18px;
        width: 100%;
        box-sizing: border-box;
        margin: 2px 0;
      }}
      .z-kpi-grid.cols-7 {{ grid-template-columns: repeat(7, minmax(0, 1fr)); }}
      .z-kpi-grid.cols-6 {{ grid-template-columns: repeat(6, minmax(0, 1fr)); }}
      @media (max-width: 1520px) {{
        .z-kpi-grid.cols-7 {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }}
        .z-kpi-grid.cols-6 {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
      }}
      @media (max-width: 980px) {{
        .z-kpi-grid.cols-7, .z-kpi-grid.cols-6 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      }}

      /* KPI Cards — identical size, zero overlap, crisp 3D depth */
      .z-kpi {{
        position: relative; overflow: hidden; box-sizing: border-box;
        background: {T['card']};
        border: 1px solid {T['border']}; border-top: 1px solid {T['bevel']};
        border-radius: 14px; padding: 16px 18px; min-height: 124px; height: 100%;
        display: flex; flex-direction: column; justify-content: space-between;
        box-shadow: {T['shadow']};
        transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
      }}
      .z-kpi:hover {{
        transform: translateY(-3px);
        box-shadow: {T['shadow_hover']};
        border-color: {T['orange']};
      }}
      .z-kpi-accent {{ position: absolute; top: 0; left: 0; right: 0; height: 3px; }}
      .z-kpi-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }}
      .z-kpi-label {{
        font-size: 0.67rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em;
        color: {T['muted']}; line-height: 1.28; white-space: normal;
      }}
      .z-kpi-orb {{
        width: 24px; height: 24px; border-radius: 7px; flex-shrink: 0;
        display: flex; align-items: center; justify-content: center;
        font-size: 0.78rem; font-weight: 700;
        background: {T['surface']}; border: 1px solid {T['border']};
      }}
      .z-kpi-val {{ font-size: 1.52rem; font-weight: 800; line-height: 1.15; letter-spacing: -0.02em; margin-top: 8px; white-space: nowrap; }}
      .z-kpi-foot {{ font-size: 0.68rem; color: {T['muted']}; margin-top: 5px; line-height: 1.25; }}

      /* Spotlight & Leaderboard Cards */
      .z-spotlight {{
        background: {T['card']}; border: 1px solid {T['border']}; border-top: 3px solid {T['cyan']};
        border-radius: 14px; padding: 18px 20px; min-height: 252px;
        display: flex; flex-direction: column; justify-content: space-between;
        box-shadow: {T['shadow']};
      }}
      .z-spot-kicker {{ font-size: 0.68rem; font-weight: 700; letter-spacing: 0.07em; color: {T['cyan']}; text-transform: uppercase; }}
      .z-spot-big {{ font-size: 2.35rem; font-weight: 800; color: {T['text']}; letter-spacing: -0.03em; line-height: 1.05; margin-top: 6px; }}
      .z-spot-sub {{ font-size: 0.78rem; color: {T['muted']}; margin-top: 4px; }}
      .z-spot-div {{ height: 1px; background: {T['border']}; margin: 12px 0; }}
      .z-spot-row {{ display: flex; justify-content: space-between; font-size: 0.81rem; margin: 4px 0; color: {T['muted']}; }}

      /* City Net GMV Leaderboard — zero clipping, balanced with pill strip below */
      .z-lb-card {{
        background: {T['card']}; border: 1px solid {T['border']}; border-radius: 14px;
        padding: 12px 14px 10px; height: auto; min-height: 242px; overflow: visible; box-sizing: border-box;
        display: flex; flex-direction: column; justify-content: space-between;
        box-shadow: {T['shadow']};
        transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
      }}
      .z-lb-card:hover {{
        transform: translateY(-2px); box-shadow: {T['shadow_hover']}; border-color: {T['cyan']};
      }}
      .z-lb-title {{ font-size: 0.87rem; font-weight: 700; color: {T['text']}; margin: 0 0 6px; }}
      .z-lb-list {{ display: flex; flex-direction: column; justify-content: space-between; flex: 1; gap: 4px; }}
      .z-lb-item {{
        margin: 0; padding: 4px 8px; border-radius: 8px;
        border: 1px solid transparent; border-left: 3px solid transparent;
        transition: background 0.15s ease, border-color 0.15s ease, transform 0.15s ease;
        cursor: pointer;
      }}
      .z-lb-item:hover {{
        background: {T['tbl_hover']};
        border-color: {T['border']};
        border-left-color: {T['cyan']};
        transform: translateX(2px);
      }}
      .z-lb-item.active {{
        background: {T['btn_active_bg']};
        border-color: {T['orange']};
        border-left: 3px solid {T['orange']};
      }}
      .z-lb-top {{ display: flex; justify-content: space-between; font-size: 0.78rem; color: {T['text']}; margin-bottom: 3px; line-height: 1.2; }}
      .z-lb-rank {{ color: {T['orange']}; font-weight: 800; margin-right: 6px; }}
      .z-lb-bar-bg {{ height: 6px; border-radius: 99px; background: {T['surface']}; overflow: hidden; }}
      .z-lb-bar-fill {{ height: 100%; border-radius: 99px; }}
      .z-lb-sub {{ font-size: 0.66rem; color: {T['muted']}; margin-top: 2px; line-height: 1.15; }}

      /* Verdict & Insight Strips */
      .z-verdict {{
        background: {T['card']}; border: 1px solid {T['border']}; border-radius: 12px;
        padding: 14px 16px; min-height: 92px; font-size: 0.8rem; line-height: 1.45;
        color: {T['text']}; box-shadow: {T['shadow']};
      }}
      .z-vk {{ font-size: 0.65rem; font-weight: 800; letter-spacing: 0.08em; margin-bottom: 5px; }}
      .z-insight {{
        background: {T['card']}; border: 1px solid {T['border']}; border-left: 4px solid {T['orange']};
        border-radius: 12px; padding: 13px 18px; font-size: 0.83rem; line-height: 1.48;
        color: {T['text']}; box-shadow: {T['shadow']};
      }}
      .z-insight.red {{ border-left-color: {T['red']}; }}
      /* Subtle scope indicator shown only when non-default filters are active */
      .z-scope-note {{
        background: {T['surface']}; border: 1px solid {T['border']}; border-left: 3px solid {T['cyan']};
        border-radius: 9px; padding: 7px 13px; font-size: 0.74rem; line-height: 1.35;
        color: {T['muted']}; box-sizing: border-box; width: 100%;
      }}
      .z-scope-note strong {{ color: {T['text']}; font-weight: 700; }}

      /* Plotly Chart Containers */
      .stPlotlyChart {{
        background: {T['card']}; border: 1px solid {T['border']}; border-radius: 14px;
        padding: 6px 8px 4px; overflow: hidden; box-shadow: {T['shadow']};
        transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
      }}
      .stPlotlyChart:hover {{
        transform: translateY(-2px); box-shadow: {T['shadow_hover']}; border-color: {T['cyan']};
      }}

      /* Theme-Aware Data Tables */
      .z-tbl-card {{
        background: {T['card']}; border: 1px solid {T['border']}; border-radius: 14px;
        padding: 14px 16px; box-shadow: {T['shadow']}; box-sizing: border-box;
        width: 100%; max-width: 100%; overflow: hidden;
      }}
      .z-tbl-scroll {{
        width: 100%; max-width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch;
      }}
      .z-tbl-title {{ font-size: 0.88rem; font-weight: 700; color: {T['text']}; margin: 0 0 10px; }}
      .z-tbl {{ width: 100%; border-collapse: collapse; font-size: 0.79rem; font-variant-numeric: tabular-nums; }}
      .z-tbl thead th {{
        background: {T['tbl_head_bg']}; color: {T['orange']}; font-weight: 700;
        text-transform: uppercase; letter-spacing: 0.04em; font-size: 0.68rem;
        padding: 9px 10px; border-bottom: 1px solid {T['orange']}; text-align: left; white-space: nowrap;
      }}
      .z-tbl tbody td {{
        color: {T['text']}; padding: 8px 10px; border-bottom: 1px solid {T['tbl_row_sep']}; white-space: nowrap;
      }}
      .z-tbl tbody tr:last-child td {{ border-bottom: none; }}
      .z-tbl tbody tr:hover td {{ background: {T['tbl_hover']}; }}
      .z-tbl .num {{ text-align: right; }}
      .z-tbl-status {{
        color: {T['green']}; font-weight: 700; font-size: 0.68rem;
        background: {T['surface']}; border: 1px solid {T['green']}; padding: 2px 8px; border-radius: 99px;
      }}
      .z-tbl-note {{ font-size: 0.71rem; color: {T['muted']}; margin-top: 9px; padding-top: 7px; border-top: 1px dashed {T['border']}; }}

      /* Premium Custom Floating Toast Notification (100% visible on Desktop + Tablet + Mobile) */
      @keyframes zToastLife {{
        0%   {{ opacity: 0; transform: translateY(18px) scale(0.97); }}
        10%  {{ opacity: 1; transform: translateY(0) scale(1); }}
        82%  {{ opacity: 1; transform: translateY(0) scale(1); }}
        100% {{ opacity: 0; transform: translateY(12px) scale(0.98); visibility: hidden; pointer-events: none; }}
      }}
      .z-toast {{
        position: fixed !important;
        right: 22px;
        bottom: 22px;
        z-index: 999999 !important;
        display: flex;
        align-items: center;
        gap: 12px;
        min-width: 260px;
        max-width: min(360px, calc(100vw - 24px));
        background: {T['card']};
        border: 1px solid {T['border']};
        border-left: 4px solid {T['green']};
        border-radius: 12px;
        padding: 12px 16px;
        box-shadow: {T['shadow_hover']};
        box-sizing: border-box;
        pointer-events: none;
        animation: zToastLife 3.6s ease forwards;
      }}
      .z-toast-icon {{
        width: 28px;
        height: 28px;
        border-radius: 99px;
        background: {T['surface']};
        border: 1.5px solid {T['green']};
        color: {T['green']};
        font-size: 0.85rem;
        font-weight: 800;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
      }}
      .z-toast-body {{ display: flex; flex-direction: column; gap: 2px; }}
      .z-toast-title {{ font-size: 0.84rem; font-weight: 700; color: {T['text']}; line-height: 1.25; }}
      .z-toast-sub {{ font-size: 0.72rem; color: {T['muted']}; line-height: 1.2; }}
      @media (max-width: 640px) {{
        .z-toast {{
          left: 12px !important;
          right: 12px !important;
          bottom: 16px !important;
          min-width: 0 !important;
          width: calc(100vw - 24px) !important;
          max-width: calc(100vw - 24px) !important;
          padding: 11px 14px !important;
        }}
      }}

      /* Mobile-only Night Profit Bridge readable step card (hidden on desktop/tablet > 640px) */
      .z-wf-mobile {{ display: none; }}

      /* Global overflow guard for responsive viewports */
      .stPlotlyChart {{
        max-width: 100% !important;
        box-sizing: border-box !important;
        overflow: hidden !important;
      }}
      /* Never let Plotly's floating toolbar icons overlap chart titles on touch/narrow screens */
      @media (max-width: 1024px) {{
        .stPlotlyChart .modebar-container,
        .stPlotlyChart .modebar {{
          display: none !important;
          visibility: hidden !important;
        }}
        .stPlotlyChart .gtitle {{
          font-size: 11.5px !important;
        }}
      }}

      /* Tablet Layout (≤ 1024px) — Desktop (> 1024px) stays untouched */
      @media (max-width: 1024px) {{
        .block-container {{
          padding: 2.55rem 0.95rem 1.4rem !important;
        }}
        .z-hero {{ padding: 10px 16px; gap: 10px; }}
        .z-hero h1 {{ font-size: 1.50rem; line-height: 1.15; }}
        .z-hero p {{ font-size: 0.80rem; }}
        .z-kpi-grid.cols-7, .z-kpi-grid.cols-6 {{
          grid-template-columns: repeat(2, minmax(0, 1fr));
          gap: 12px;
        }}
        .z-kpi {{ min-height: 112px; padding: 14px 15px; }}
        div[data-testid="stHorizontalBlock"] {{
          flex-wrap: wrap !important;
          gap: 0.85rem !important;
        }}
        div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {{
          flex: 1 1 calc(50% - 0.5rem) !important;
          min-width: min(300px, 100%) !important;
        }}
        .z-tbl-card {{ padding: 12px; }}
        .z-tbl {{ font-size: 0.75rem; }}
        .z-tbl thead th {{ padding: 7px 8px; font-size: 0.64rem; }}
        .z-tbl tbody td {{ padding: 7px 8px; }}
      }}

      /* Mobile Layout (≤ 640px) — Uniform card spacing, zero overlap, touch-safe */
      @media (max-width: 640px) {{
        .block-container {{
          padding: 3.6rem 0.75rem 1.75rem !important;
        }}
        [data-testid="stExpandSidebarButton"],
        [data-testid="collapsedControl"] {{
          top: 0.50rem !important;
          left: 0.55rem !important;
          width: 34px !important;
          height: 34px !important;
        }}
        div[data-testid="stVerticalBlock"] {{
          gap: 16px !important;
        }}
        div[data-testid="stElementContainer"],
        div[data-testid="stMarkdownContainer"] {{
          margin-top: 0 !important;
          margin-bottom: 0 !important;
        }}
        div[data-testid="stColumn"]:has(.z-lb-card) > div[data-testid="stVerticalBlock"] {{
          gap: 8px !important;
        }}
        .z-hero, .z-kpi, .z-lb-card, .z-tbl-card, .z-wf-mobile, .z-verdict, .z-insight, .stPlotlyChart {{
          border-radius: 12px !important;
          width: 100% !important;
          box-sizing: border-box !important;
          margin: 0 !important;
          box-shadow: 0 2px 6px rgba(15, 23, 42, 0.10) !important;
        }}
        .z-hero {{ padding: 13px 14px !important; gap: 8px; }}
        .z-hero h1 {{ font-size: 1.28rem; line-height: 1.2; letter-spacing: -0.015em; }}
        .z-hero p {{ font-size: 0.76rem; }}
        .z-pill {{ font-size: 0.62rem; padding: 2px 8px; }}
        .z-kpi-grid.cols-7, .z-kpi-grid.cols-6 {{
          grid-template-columns: repeat(2, minmax(0, 1fr));
          gap: 16px;
          margin: 0;
        }}
        .z-kpi {{ min-height: 98px; padding: 13px 14px !important; }}
        .z-kpi:hover {{ transform: none; }}
        .z-kpi-val {{ font-size: 1.32rem !important; }}
        .z-kpi-lbl {{ font-size: 0.62rem !important; }}
        .z-kpi-sub {{ font-size: 0.64rem !important; }}
        /* Stack all major rows cleanly at 100% width with uniform 16px gap */
        div[data-testid="stHorizontalBlock"] {{
          flex-wrap: wrap !important;
          gap: 16px !important;
        }}
        div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {{
          flex: 1 1 100% !important;
          min-width: 100% !important;
        }}
        .stPlotlyChart {{
          padding: 8px 8px 6px !important;
          margin: 0 !important;
        }}
        .stPlotlyChart:hover {{ transform: none; }}
        /* Keep Hero card full-width on top; never squeeze beside Dark/Light */
        div[data-testid="stHorizontalBlock"]:has(.z-hero) > div[data-testid="stColumn"] {{
          flex: 1 1 100% !important;
          min-width: 100% !important;
        }}
        /* Keep Filter dropdowns neat 2×2 on phones (381–640px) */
        div[data-testid="stHorizontalBlock"]:has([data-testid="stSelectbox"]) > div[data-testid="stColumn"] {{
          flex: 1 1 calc(50% - 0.35rem) !important;
          min-width: calc(50% - 0.35rem) !important;
        }}
        /* Keep Dark/Light toggle pair neat 50/50 and BLR/MUM/GUR/HYD pills on ONE crisp row even at 320px */
        div[data-testid="stHorizontalBlock"]:not(:has(.z-hero)):not(:has([data-testid="stSelectbox"])):not(:has(.z-lb-card)):not(:has(.stPlotlyChart)):not(:has(.z-verdict)):not(:has(.z-tbl-card)) {{
          gap: 8px !important;
        }}
        div[data-testid="stHorizontalBlock"]:not(:has(.z-hero)):not(:has([data-testid="stSelectbox"])):not(:has(.z-lb-card)):not(:has(.stPlotlyChart)):not(:has(.z-verdict)):not(:has(.z-tbl-card)) > div[data-testid="stColumn"] {{
          flex: 1 1 0% !important;
          min-width: 0 !important;
        }}
        .stMainBlockContainer .stButton > button {{
          min-height: 36px !important;
          font-size: 0.74rem !important;
        }}
        .z-verdict, .z-insight {{
          font-size: 0.76rem;
          padding: 13px 14px !important;
          min-height: auto;
        }}
        .z-lb-card {{ min-height: 228px; padding: 13px 14px !important; }}
        /* Responsive Mobile Stacked Card Tables — 0% clipping, 0% horizontal scroll on ALL 4 tables */
        .z-tbl-card {{ padding: 13px 14px !important; }}
        .z-tbl-scroll {{ overflow-x: visible; }}
        .z-tbl, .z-tbl tbody, .z-tbl tr, .z-tbl td {{
          display: block;
          width: 100%;
          box-sizing: border-box;
        }}
        .z-tbl thead {{ display: none; }}
        .z-tbl tbody tr {{
          background: {T['surface']};
          border: 1px solid {T['border']};
          border-radius: 10px;
          padding: 7px 10px;
          margin-bottom: 8px;
        }}
        .z-tbl tbody tr:last-child {{ margin-bottom: 0; }}
        .z-tbl tbody td {{
          display: flex;
          justify-content: space-between;
          align-items: center;
          gap: 10px;
          padding: 4px 0;
          border-bottom: 1px dashed {T['tbl_row_sep']};
          font-size: 0.76rem;
          text-align: right;
          white-space: normal;
          word-break: break-word;
        }}
        .z-tbl tbody td:last-child {{ border-bottom: none; }}
        .z-tbl tbody td::before {{
          content: attr(data-label);
          font-size: 0.63rem;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.04em;
          color: {T['orange']};
          text-align: left;
          flex-shrink: 0;
        }}
        .z-tbl .num {{ text-align: right; white-space: nowrap; }}
        .z-tbl-status {{ font-size: 0.62rem; padding: 1px 7px; white-space: nowrap; }}
        .z-tbl-note {{ font-size: 0.65rem; }}
        /* On phones (≤ 640px), show the crisp color-coded step breakdown card instead of cramped 8-bar labels */
        .st-key-p2_wf_chart, .st-key-p4_lift_chart {{ display: none !important; }}
        .z-wf-mobile {{
          display: flex;
          flex-direction: column;
          gap: 8px;
          background: {T['card']};
          border: 1px solid {T['border']};
          border-radius: 14px;
          padding: 13px 14px;
          box-shadow: {T['shadow']};
        }}
        .z-wf-mtitle {{
          font-size: 0.86rem;
          font-weight: 700;
          color: {T['text']};
          margin-bottom: 2px;
        }}
        .z-wf-mrow {{
          display: flex;
          flex-direction: column;
          gap: 4px;
        }}
        .z-wf-mrow.total {{
          padding-top: 8px;
          margin-top: 2px;
          border-top: 1px dashed {T['border']};
        }}
        .z-wf-mhead {{
          display: flex;
          justify-content: space-between;
          align-items: center;
          font-size: 0.78rem;
          color: {T['text']};
        }}
        .z-wf-mhead strong {{
          font-variant-numeric: tabular-nums;
          font-size: 0.82rem;
        }}
        .z-wf-mbar-bg {{
          height: 7px;
          border-radius: 99px;
          background: {T['surface']};
          overflow: hidden;
        }}
        .z-wf-mbar-fill {{
          height: 100%;
          border-radius: 99px;
        }}
      }}

      /* Ultra-narrow phones (≤ 380px) — 1-column KPIs & full-width filters */
      @media (max-width: 380px) {{
        .z-kpi-grid.cols-7, .z-kpi-grid.cols-6 {{
          grid-template-columns: 1fr;
        }}
        div[data-testid="stHorizontalBlock"]:has([data-testid="stSelectbox"]) > div[data-testid="stColumn"] {{
          flex: 1 1 100% !important;
          min-width: 100% !important;
        }}
      }}
    </style>
    """


st.markdown(build_css(st.session_state["theme_mode"]), unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Cached Data Loader & Exact Aggregators
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_data() -> dict:
    path = (
        Path(__file__).resolve().parent.parent
        / "public_dashboard"
        / "data"
        / "validated_dashboard_data.json"
    )
    if not path.exists():
        raise FileNotFoundError(f"Missing validated data: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


DATA = load_data()
PRE = DATA["meta"]["constants"]["PRE"]
POST = DATA["meta"]["constants"]["POST"]
NIGHT = DATA["meta"]["constants"]["NIGHT"]
DAY = DATA["meta"]["constants"]["DAY"]
GM = float(DATA["meta"]["gross_margin_rate"])
PKG = float(DATA["meta"]["packaging_cost_per_order"])
FIXED_SN = float(DATA["meta"]["fixed_cost_per_store_night"])
DATA_KEY = f"{DATA['data_quality_audit']['delivered']}-{DATA['experiment']['total_assigned_users']}"

fmt_int = lambda n: f"{int(round(n)):,}"
fmt_m = lambda n, dp=2: f"{'-' if n < 0 else ''}₹{abs(n)/1e6:.{dp}f}M"
fmt_k = lambda n, dp=2: f"{'-' if n < 0 else ''}₹{abs(n)/1e3:.{dp}f}K"
fmt_rs = lambda n: f"{'-' if n < 0 else ''}₹{abs(n):,.2f}"


def empty_b() -> Dict[str, float]:
    return {k: 0.0 for k in KEYS}


def add_b(acc: Dict[str, float], b: dict | None) -> None:
    if b:
        for k in KEYS:
            acc[k] += float(b.get(k, 0.0))


p_list = lambda p: (PRE, POST) if p == "All" else (p,)
c_list = lambda c: CITIES if c == "All" else (c,)
b_list = lambda b: (NIGHT, DAY) if b == "All" else (b,)


@st.cache_data(show_spinner=False)
def get_metrics(period: str, city: str, band: str, week: str = "All") -> Dict[str, float]:
    acc = empty_b()
    if week != "All":
        w = int(week)
        for c in c_list(city):
            for b in b_list(band):
                add_b(acc, DATA["cube_week"].get(f"{c}|{w}|{b}"))
        sn = 0 if (band == DAY or w < 9) else len(c_list(city)) * 4 * 7
    else:
        for p in p_list(period):
            for c in c_list(city):
                for b in b_list(band):
                    add_b(acc, DATA["cube_main"].get(f"{p}|{c}|{b}"))
        sn = 0 if band == DAY else sum(
            DATA["store_nights"].get(f"{p}|{c}", 0) for p in p_list(period) for c in c_list(city)
        )
    o = acc["ord"]
    net_gmv = acc["gmv"] + acc["ref"]
    net_rev = GM * (net_gmv - acc["disc"]) + acc["fee"]
    pkg = o * PKG
    fixed = sn * FIXED_SN
    total_cost = acc["rider"] + pkg + fixed
    var_cm = net_rev - acc["rider"] - pkg
    cm = net_rev - total_cost
    return {
        **acc, "sn": float(sn), "net_gmv": net_gmv, "net_rev": net_rev,
        "pkg": pkg, "fixed": fixed, "total_cost": total_cost, "var_cm": var_cm, "cm": cm,
        "gross_aov": acc["gmv"] / o if o else 0.0,
        "cm_ord": cm / o if o else 0.0,
        "var_cm_ord": var_cm / o if o else 0.0,
        "rider_ord": acc["rider"] / o if o else 0.0,
        "ontime_pct": (acc["ot"] / o) * 100 if o else 0.0,
        "late_pct": ((o - acc["ot"]) / o) * 100 if o else 0.0,
        "avg_del": acc["del_min"] / o if o else 0.0,
        "avg_prom": acc["prom_min"] / o if o else 0.0,
        "refund_gmv_pct": (abs(acc["ref"]) / acc["gmv"]) * 100 if acc["gmv"] else 0.0,
        "refund_ord_pct": (acc["rcnt"] / o) * 100 if o else 0.0,
        "breakeven_ord": float(int(-(-fixed // (var_cm / o)))) if (o and var_cm > 0) else 0.0,
    }


@st.cache_data(show_spinner=False)
def get_hourly_series(period: str, city: str) -> Dict[str, List[float | None]]:
    ord_nt, ord_dy, del_min, var_cm = [], [], [], []
    for h in range(24):
        hb = empty_b()
        for p in p_list(period):
            for c in c_list(city):
                add_b(hb, DATA["cube_hour"].get(f"{p}|{c}|{h}"))
        if hb["ord"] == 0:
            ord_nt.append(None); ord_dy.append(None); del_min.append(None); var_cm.append(None)
        else:
            ord_nt.append(hb["ord"] if h < 4 else None)
            ord_dy.append(hb["ord"] if h >= 6 else None)
            del_min.append(hb["del_min"] / hb["ord"])
            ng = hb["gmv"] + hb["ref"]
            nr = GM * (ng - hb["disc"]) + hb["fee"]
            var_cm.append(nr - hb["rider"] - hb["ord"] * PKG)
    return {"ord_nt": ord_nt, "ord_dy": ord_dy, "del_min": del_min, "var_cm": var_cm}


@st.cache_data(show_spinner=False)
def get_weekly_all(city: str) -> Dict[str, list]:
    wks = list(range(1, 17))
    dy_ord, nt_ord, dy_ot, nt_ot = [], [], [], []
    for w in wks:
        db, nb = empty_b(), empty_b()
        for c in c_list(city):
            add_b(db, DATA["cube_week"].get(f"{c}|{w}|{DAY}"))
            add_b(nb, DATA["cube_week"].get(f"{c}|{w}|{NIGHT}"))
        dy_ord.append(db["ord"])
        nt_ord.append(nb["ord"] if w >= 9 else None)
        dy_ot.append(100 * db["ot"] / db["ord"] if db["ord"] else None)
        nt_ot.append(100 * nb["ot"] / nb["ord"] if (w >= 9 and nb["ord"]) else None)
    return {"wks": wks, "dy_ord": dy_ord, "nt_ord": nt_ord, "dy_ot": dy_ot, "nt_ot": nt_ot}


@st.cache_data(show_spinner=False)
def get_static_tables(data_key: str) -> Tuple[List[Dict[str, str]], List[Dict[str, str]]]:
    _ = data_key
    sens_rows = [
        {"Hour Band": hb.replace(" IST", ""), "Formula 1": fmt_rs(v["f1"]), "Formula 1b": fmt_rs(v["f1b"]), "Formula 2": fmt_rs(v["f2"])}
        for hb, v in DATA["sensitivity_post_launch"].items()
    ]
    dq = DATA["data_quality_audit"]
    dq_rows = [
        {"Issue / Metric": "Total order rows", "Raw": fmt_int(dq["raw_rows"]), "Affected": f"-{fmt_int(dq['raw_rows']-dq['clean_total'])}", "Action": "Dedup + test quarantine", "Final": fmt_int(dq["clean_total"]), "Status": "VERIFIED"},
        {"Issue / Metric": "Duplicate rows (Q10)", "Raw": fmt_int(dq["duplicates_removed"]), "Affected": fmt_int(dq["duplicates_removed"]), "Action": "Removed & archived", "Final": "0", "Status": "VERIFIED"},
        {"Issue / Metric": "Test orders", "Raw": f"{fmt_int(dq['test_rows_raw'])} raw", "Affected": f"{fmt_int(dq['test_orders_unique'])} unique", "Action": "Quarantined (17 overlap dups)", "Final": "0", "Status": "VERIFIED"},
        {"Issue / Metric": "City spelling variants", "Raw": str(dq["city_variants_raw"]), "Affected": "9 merged", "Action": "Standardized canonical", "Final": str(dq["cities"]), "Status": "VERIFIED"},
        {"Issue / Metric": "UTC timestamps (Q11)", "Raw": fmt_int(dq["utc_rows_raw"]), "Affected": f"{dq['utc_pct']}%", "Action": "Converted UTC → IST", "Final": "0", "Status": "VERIFIED"},
        {"Issue / Metric": "Refunds (neg. GMV)", "Raw": "10,128", "Affected": "123 dups", "Action": "Linked parent_order_id", "Final": fmt_int(dq["refunded"]), "Status": "VERIFIED"},
        {"Issue / Metric": "Delivered / Cancelled", "Raw": "321,328 / 8,793", "Affected": "4,347 / 132", "Action": "Clean production split", "Final": f"{fmt_int(dq['delivered'])} / {fmt_int(dq['cancelled'])}", "Status": "VERIFIED"},
    ]
    return sens_rows, dq_rows


def sum_cust(period: str, city: str, band: str) -> Dict[str, int]:
    return DATA["cust_summary"].get(f"{POST if period == 'All' else period}|{city}|{band}", {"c1": 0, "c2": 0})


def kpi_card(label: str, value: str, color: str, icon: str, foot: str = "") -> str:
    return (
        f'<div class="z-kpi">'
        f'  <div class="z-kpi-accent" style="background:{color};"></div>'
        f'  <div class="z-kpi-head"><div class="z-kpi-label">{label}</div>'
        f'  <div class="z-kpi-orb" style="color:{color};">{icon}</div></div>'
        f'  <div class="z-kpi-val" style="color:{color};">{value}</div>'
        f'  <div class="z-kpi-foot">{foot}</div>'
        f'</div>'
    )


def kpi_grid(items: List[Tuple[str, str, str, str, str]], cols: int = 6) -> str:
    cards = "".join(kpi_card(*args) for args in items)
    return f'<div class="z-kpi-grid cols-{cols}">{cards}</div>'


def render_table(title: str, rows_data: List[Dict[str, str]], numeric_cols: Tuple[str, ...] = (), footnote: str = "") -> str:
    cols = list(rows_data[0].keys()) if rows_data else []
    ths = "".join(f'<th class="{"num" if c in numeric_cols else ""}">{c}</th>' for c in cols)
    rows = []
    for r in rows_data:
        tds = []
        for c in cols:
            val = r[c]
            cls = "num" if c in numeric_cols else ""
            dl = c.replace('"', "&quot;")
            if c == "Status" and str(val) == "VERIFIED":
                tds.append(f'<td class="{cls}" data-label="{dl}"><span class="z-tbl-status">✓ {val}</span></td>')
            else:
                tds.append(f'<td class="{cls}" data-label="{dl}">{val}</td>')
        rows.append(f"<tr>{''.join(tds)}</tr>")
    foot = f'<div class="z-tbl-note">{footnote}</div>' if footnote else ""
    return (
        f'<div class="z-tbl-card"><div class="z-tbl-title">{title}</div>'
        f'<div class="z-tbl-scroll"><table class="z-tbl"><thead><tr>{ths}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>{foot}</div>'
    )


def top_header(title: str, sub: str, period_pill: str, verdict_pill: str, v_cls: str = "warn") -> None:
    hc1, hc2 = st.columns([4.4, 1.0], vertical_alignment="center")
    with hc1:
        st.markdown(
            f'<div class="z-hero">'
            f'  <div><h1><span>ZIPPTO NIGHT OWL</span> · {title}</h1><p>{sub}</p></div>'
            f'  <div class="z-pills">'
            f'    <span class="z-pill">{period_pill}</span>'
            f'    <span class="z-pill ok">✓ Q1–Q12 Verified</span>'
            f'    <span class="z-pill {v_cls}">{verdict_pill}</span>'
            f'  </div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with hc2:
        t1, t2 = st.columns(2)
        if t1.button("☾ Dark", key="btn_theme_dark", type="primary" if st.session_state["theme_mode"] == "Dark" else "secondary", width="stretch"):
            st.session_state["theme_mode"] = "Dark"
            st.rerun()
        if t2.button("☀ Light", key="btn_theme_light", type="primary" if st.session_state["theme_mode"] == "Light" else "secondary", width="stretch"):
            st.session_state["theme_mode"] = "Light"
            st.rerun()


def base_fig(height: int = 264, **kw) -> go.Figure:
    fig = go.Figure()
    layout = dict(
        height=height,
        paper_bgcolor=T["chart"],
        plot_bgcolor=T["chart"],
        font=dict(family="Segoe UI, sans-serif", color=T["text"], size=11),
        margin=dict(l=48, r=18, t=42, b=36),
        legend=dict(orientation="h", y=-0.24, x=0, font=dict(color=T["muted"], size=10.5)),
        xaxis=dict(gridcolor=T["grid"], tickfont=dict(color=T["muted"], size=10.5), zerolinecolor=T["border"]),
        yaxis=dict(gridcolor=T["grid"], tickfont=dict(color=T["muted"], size=10.5), zerolinecolor=T["border"]),
        hoverlabel=dict(bgcolor=T["hover_bg"], bordercolor=T["orange"], font=dict(color=T["text"], size=12)),
    )
    layout.update(kw)
    fig.update_layout(**layout)
    return fig


def add_closed_band(fig: go.Figure, y_ann: float | None = None) -> None:
    fig.add_shape(
        type="rect", xref="x", yref="paper", x0=4, x1=6, y0=0, y1=1,
        fillcolor=T["closed_fill"],
        line=dict(color=T["closed_line"], width=1, dash="dot"),
        layer="below",
    )
    if y_ann is not None:
        fig.add_annotation(x=5, y=y_ann, text="Closed<br>(0 orders)", showarrow=False, font=dict(color=T["muted"], size=9.5))


def reset_all_filters() -> None:
    """Safely reset both persistent state keys AND live widget keys inside an on_click callback."""
    for sk in ("s_p1_period", "s_p2_period", "s_p3_period", "s_city", "s_week", "s_band", "s_group"):
        st.session_state[sk] = "All"
    for wk in ("p1_period", "p2_period", "p3_period", "city_flt", "week_flt", "band_flt", "group_flt"):
        if wk in st.session_state:
            st.session_state[wk] = "All"
    st.session_state["reset_flash"] = True


# ---------------------------------------------------------------------------
# Sidebar Navigation
# ---------------------------------------------------------------------------
if st.session_state.pop("reset_flash", False):
    st.markdown(
        '<div class="z-toast" role="status" aria-live="polite">'
        '  <div class="z-toast-icon">✓</div>'
        '  <div class="z-toast-body">'
        '    <div class="z-toast-title">All filters reset to All</div>'
        '    <div class="z-toast-sub">Dashboard restored to full view</div>'
        '  </div>'
        '</div>',
        unsafe_allow_html=True,
    )

with st.sidebar:
    st.markdown(
        '<div class="z-brand"><div class="z-logo">Z</div>'
        '<div><div class="z-bname">Zippto <span>Night Owl</span></div>'
        '<div class="z-bsub">Midnight–4 AM Analytics</div></div></div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="z-nav-lbl">Navigation</div>', unsafe_allow_html=True)
    for p in PAGES:
        ic, _ = PAGE_META[p]
        if st.button(f"{ic}   {p}", key=f"nav_{p}", type="primary" if st.session_state["active_page"] == p else "secondary", width="stretch"):
            st.session_state["active_page"] = p
            st.rerun()

    st.markdown(
        '<div class="z-dq-card">'
        '  <div class="z-dq-ok"><span class="z-dot"></span> Data Quality Verified</div>'
        '  <div class="z-dq-row"><span>Clean events</span><strong>335,647</strong></div>'
        '  <div class="z-dq-row"><span>Delivered</span><strong>316,981</strong></div>'
        '  <div class="z-dq-row"><span>ITT users</span><strong>42,000</strong></div>'
        '  <div class="z-dq-row"><span>Store-nights</span><strong>896</strong></div>'
        '  <div class="z-dq-row"><span>Duplicates cut</span><strong>3,702</strong></div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.write("")
    st.button("↺   Reset All Filters", key="reset_all_btn", on_click=reset_all_filters, width="stretch")

    with st.expander("Accounting & Data Source"):
        st.caption(
            "**Source:** `validated_dashboard_data.json` (read-only snapshot; no MySQL required).\n\n"
            "**Night:** `00:00–03:59 IST`. **Closed:** `04:00–05:59 IST` (`0` orders).\n\n"
            "**Formula 1:** `0.22 × (Net GMV − Discount) + Delivery Fee − Rider − ₹7/ord Pkg − ₹2,300/store-night`.\n\n"
            "**Experiment:** All `42,000` assigned users retained in ITT denominator."
        )

page = st.session_state["active_page"]

def persistent_select(col, label: str, options: list, state_key: str, widget_key: str) -> str:
    cur = st.session_state.get(state_key, options[0])
    if cur not in options:
        cur = options[0]
    if widget_key in st.session_state and st.session_state[widget_key] in options:
        val = col.selectbox(label, options, key=widget_key)
    else:
        val = col.selectbox(label, options, index=options.index(cur), key=widget_key)
    st.session_state[state_key] = val
    return val


# ---------------------------------------------------------------------------
# PAGE 1 — EXECUTIVE OVERVIEW
# ---------------------------------------------------------------------------
if page == PAGES[0]:
    f1, f2, f3, f4 = st.columns(4)
    period = persistent_select(f1, "Launch Period", DATA["meta"]["periods"], "s_p1_period", "p1_period")
    city = persistent_select(f2, "City", DATA["meta"]["cities"], "s_city", "city_flt")
    week = persistent_select(f3, "Week", ["All"] + [str(w) for w in range(1, 17)], "s_week", "week_flt")
    band = persistent_select(f4, "Hour Band", DATA["meta"]["bands"], "s_band", "band_flt")
    scope_lbl = f"Wk {week}" if week != "All" else ("All 16 Weeks" if period == "All" else ("Post-Launch" if period == POST else "Pre-Launch"))

    m_all = get_metrics(period, city, band, week)
    nt_post = get_metrics(POST, city, NIGHT)
    dy_post = get_metrics(POST, city, DAY)
    tot_post = nt_post["ord"] + dy_post["ord"]
    nt_share = (nt_post["ord"] / tot_post * 100) if tot_post else 0.0

    p1_pill = f"Night CM (Ref.): {fmt_rs(nt_post['cm_ord'])}/ord"
    top_header("Executive Overview", PAGE_META[page][1], scope_lbl, p1_pill, "warn")

    if period != "All" or city != "All" or week != "All" or band != "All":
        st.markdown(
            f'<div class="z-scope-note">ⓘ <strong>Active Filters:</strong> Period={scope_lbl} · City={city} · Week={week} · Hour Band={band}. '
            f'<strong>Dynamic:</strong> Total Orders, Net GMV, City Leaderboard, Night vs. Day CM & Hourly Chart. '
            f'<strong>Fixed Post-Launch Ref. (city-aware):</strong> Night/Day Orders, Share, AOV, CM/Ord & Donut. '
            f'<strong>All-Week Ref.:</strong> Weekly Trend (Wk 1–16).</div>',
            unsafe_allow_html=True,
        )

    # Uniform 7-card KPI Grid (all equal height, 16px gap, zero overlap)
    st.markdown(
        kpi_grid([
            ("Total Delivered Orders", fmt_int(m_all["ord"]), T["cyan"], "◈", f"Dynamic · {scope_lbl}"),
            ("Night Orders (00–03)", fmt_int(nt_post["ord"]), T["orange"], "☾", "Post-launch ref. (fixed)"),
            ("Day Orders (06–23)", fmt_int(dy_post["ord"]), T["cyan"], "☀", "Post-launch ref. (fixed)"),
            ("Night Order Share", f"{nt_share:.2f}%", T["orange"], "％", "Post-launch ref. (fixed)"),
            ("Net GMV", fmt_m(m_all["net_gmv"]), T["cyan"], "₹", f"Dynamic · {scope_lbl}"),
            ("Night Gross AOV", f"₹{nt_post['gross_aov']:.2f}", T["orange"], "⊕", "Post-launch ref. · vs ₹575.30 Day"),
            ("Night CM / Order", fmt_rs(nt_post["cm_ord"]), T["red"], "↘", "Post-launch ref. · F1 incl. fixed"),
        ], cols=7),
        unsafe_allow_html=True,
    )

    m1, m2, m3 = st.columns([1.0, 1.05, 1.05])
    with m1:
        fig = base_fig(
            height=286, title=dict(text="Night vs. Day Order Split (Post-Launch)", font=dict(size=12.5, color=T["text"])),
            margin=dict(l=14, r=14, t=40, b=36),
            annotations=[dict(text=f"<b>{int(round(tot_post/1000))}K</b>", x=0.5, y=0.5, showarrow=False, font=dict(size=22, color=T["text"]))],
        )
        fig.add_trace(go.Pie(labels=["Day (06–23)", "Night (00–03)"], values=[dy_post["ord"], nt_post["ord"]], hole=0.64, marker=dict(colors=[T["cyan"], T["orange"]], line=dict(color=T["card"], width=2)), texttemplate="%{value:,.0f} (%{percent})", textposition="outside", textfont=dict(color=T["text"], size=10.5), sort=False))
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)

    with m2:
        c_rows = sorted(((c, get_metrics(period, c, band, week)) for c in CITIES), key=lambda x: x[1]["net_gmv"], reverse=True)
        max_gmv = max([m["net_gmv"] for _, m in c_rows] + [1])
        lb = ['<div class="z-lb-card"><div class="z-lb-title">City Net GMV Leaderboard</div><div class="z-lb-list">']
        for i, (cn, cm) in enumerate(c_rows, 1):
            clr = T["orange"] if i == 1 else (T["cyan"] if i == 2 else "#4D7CD6")
            act_cls = " active" if city == cn else ""
            lb.append(
                f'<div class="z-lb-item{act_cls}"><div class="z-lb-top">'
                f'<span><span class="z-lb-rank">#{i}</span>{cn}</span><strong>{fmt_m(cm["net_gmv"])}</strong></div>'
                f'<div class="z-lb-bar-bg"><div class="z-lb-bar-fill" style="width:{cm["net_gmv"]/max_gmv*100:.1f}%;background:{clr};"></div></div>'
                f'<div class="z-lb-sub">{fmt_int(cm["ord"])} orders · Gross AOV ₹{cm["gross_aov"]:.2f}</div></div>'
            )
        lb.append("</div></div>")
        st.markdown("".join(lb), unsafe_allow_html=True)

        # Real interactive tap-to-filter & highlight pills directly synced with City slicer
        def _pick_city(chosen: str) -> None:
            nxt = "All" if st.session_state.get("s_city") == chosen else chosen
            st.session_state["s_city"] = nxt
            st.session_state["city_flt"] = nxt

        pcols = st.columns(4)
        for pc, (cn, _) in zip(pcols, c_rows):
            pc.button(
                cn[:3].upper() if cn != "Bengaluru" else "BLR",
                key=f"lb_tap_{cn}",
                type="primary" if city == cn else "secondary",
                on_click=_pick_city,
                args=(cn,),
                width="stretch",
            )

    with m3:
        cm_dy = get_metrics(period, city, DAY, week)
        cm_nt = get_metrics(period, city, NIGHT, week)
        x_lo = min(cm_nt["cm"] * 1.48, -max(abs(cm_dy["cm"]) * 0.32, 2.0e6))
        x_hi = max(cm_dy["cm"] * 1.38, 2.0e6)
        cm_title = "Day CM (Wk 1–16) vs. Night CM (Wk 9–16)" if (period == "All" and week == "All") else f"Night vs. Day CM ({scope_lbl})"
        fig = base_fig(
            height=286,
            title=dict(text=cm_title, font=dict(size=12.5, color=T["text"])),
            margin=dict(l=88, r=58, t=40, b=36),
            xaxis=dict(
                gridcolor=T["grid"], tickprefix="₹", tickformat="~s", nticks=4,
                zeroline=True, zerolinecolor=T["border"], zerolinewidth=1.4,
                tickfont=dict(color=T["muted"], size=10),
                range=[x_lo, x_hi],
            ),
        )
        fig.add_trace(go.Bar(
            orientation="h",
            y=["Night (00–03)", "Day (06–23)"],
            x=[cm_nt["cm"], cm_dy["cm"]],
            marker=dict(color=[T["red"] if cm_nt["cm"] < 0 else T["green"], T["green"]]),
            text=[fmt_k(cm_nt["cm"], 0), fmt_m(cm_dy["cm"], 1)],
            textposition="outside",
            constraintext="none",
            cliponaxis=False,
            textfont=dict(color=T["text"], size=10.2),
            hovertemplate="<b>%{y}</b><br>CM: ₹%{x:,.2f}<extra></extra>",
        ))
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)

    bt1, bt2 = st.columns([1.05, 1.3])
    wk_data = get_weekly_all(city)
    with bt1:
        fig = base_fig(height=258, title=dict(text="Weekly Delivered Orders (Wk 1–16)", font=dict(size=12.5, color=T["text"])), xaxis=dict(gridcolor=T["grid"], dtick=2, range=[0.5, 16.5], tickfont=dict(color=T["muted"], size=10.5)), yaxis=dict(gridcolor=T["grid"], tickformat="~s", tickfont=dict(color=T["muted"], size=10.5)))
        fig.add_trace(go.Scatter(x=wk_data["wks"], y=wk_data["dy_ord"], name="Day (06–23)", line=dict(color=T["cyan"], width=2.5)))
        fig.add_trace(go.Scatter(x=wk_data["wks"], y=wk_data["nt_ord"], name="Night (00–03)", line=dict(color=T["orange"], width=2.5)))
        fig.add_vline(x=9, line_dash="dash", line_color=T["orange"], opacity=0.55)
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)
    with bt2:
        hr_p = (POST if int(week) >= 9 else PRE) if week != "All" else period
        hr_lbl = f"Period-level ({'Post' if int(week) >= 9 else 'Pre'})" if week != "All" else scope_lbl
        hs = get_hourly_series(hr_p, city)
        hrs = list(range(24))
        fig = base_fig(height=258, title=dict(text=f"Hourly Order Distribution · {hr_lbl} (04–05 Closed)", font=dict(size=12.3, color=T["text"])), xaxis=dict(gridcolor=T["grid"], dtick=2, range=[-0.3, 23.3], tickfont=dict(color=T["muted"], size=10.5)), yaxis=dict(gridcolor=T["grid"], tickformat="~s", tickfont=dict(color=T["muted"], size=10.5)))
        fig.add_trace(go.Scatter(x=hrs, y=hs["ord_dy"], name="Day (06–23)", fill="tozeroy", connectgaps=False, line=dict(color=T["cyan"], width=2), fillcolor="rgba(25,203,224,0.18)"))
        fig.add_trace(go.Scatter(x=hrs, y=hs["ord_nt"], name="Night (00–03)", fill="tozeroy", connectgaps=False, line=dict(color=T["orange"], width=2), fillcolor="rgba(255,129,45,0.24)"))
        add_closed_band(fig, y_ann=max([v for v in hs["ord_dy"] if v] + [1]) * 0.88)
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)

    st.markdown(
        f'<div class="z-insight"><strong style="color:{T["orange"]};">EXECUTIVE SUMMARY:</strong> '
        f'Night generates <strong style="color:{T["orange"]};">29,343 orders (16.89% share, ₹13.56M Net GMV)</strong> '
        f'and 78% higher store-hour throughput (8.19 vs. 4.60 ord/store-hr), yet loses '
        f'<strong style="color:{T["red"]};">-₹714,893.05 (-₹24.36/ord)</strong> after ₹2,060,800.00 fixed night-store costs '
        f'— vs. Day’s <strong style="color:{T["green"]};">+₹13,699,481.55 (+₹94.88/ord)</strong>. Pre-store Variable CM is positive (+₹45.87/ord).</div>',
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# PAGE 2 — UNIT ECONOMICS & CITY PROFITABILITY
# ---------------------------------------------------------------------------
elif page == PAGES[1]:
    f1, f2 = st.columns(2)
    period = persistent_select(f1, "Launch Period", DATA["meta"]["periods"], "s_p2_period", "p2_period")
    city = persistent_select(f2, "City", DATA["meta"]["cities"], "s_city", "city_flt")
    scope_lbl = "All 16 Weeks" if period == "All" else ("Post-Launch" if period == POST else "Pre-Launch")
    nt = get_metrics(period, city, NIGHT)
    dy = get_metrics(period, city, DAY)
    top_header("Unit Economics & City Profitability", PAGE_META[page][1], scope_lbl, f"Fixed Cost: {fmt_m(nt['fixed'])}", "warn")

    if period != "All" or city != "All":
        st.markdown(
            f'<div class="z-scope-note">ⓘ <strong>Active Filters:</strong> Period={scope_lbl} · City={city}. '
            f'<strong>Dynamic:</strong> All 6 KPIs, Waterfall, Net Rev vs. Cost, Cost Mix & Hourly Variable CM. '
            f'<strong>All-Cities Ref.:</strong> City Night CM & Break-Even charts. '
            f'<strong>Fixed Post-Launch Ref.:</strong> Sensitivity Scenarios table.</div>',
            unsafe_allow_html=True,
        )

    st.markdown(kpi_grid([
        ("Night Net Revenue (F1)", fmt_m(nt["net_rev"]), T["orange"], "₹", "0.22×(Net−Disc)+Fee"),
        ("Night Contribution Margin", fmt_k(nt["cm"]), T["red"], "↘", "After fixed store cost"),
        ("Night CM / Order", fmt_rs(nt["cm_ord"]), T["red"], "−", f"Var CM: {fmt_rs(nt['var_cm_ord'])}"),
        ("Day CM / Order", fmt_rs(dy["cm_ord"]), T["green"], "↗", f"₹0 fixed · {scope_lbl}"),
        ("Night Rider Cost / Ord", fmt_rs(nt["rider_ord"]), T["cyan"], "◷", "vs. ₹34.81 Day"),
        ("Night Store Fixed Cost", fmt_m(nt["fixed"]), T["orange"], "⊞", f"{int(nt['sn'])} store-nights"),
    ], cols=6), unsafe_allow_html=True)

    adj = (GM - 1) * nt["net_gmv"] - GM * nt["disc"]
    wf_labels = ["Gross GMV", "Refunds", "COGS & Disc Adj", "Delivery Fee", "Rider Cost", "Packaging (₹7)", "Fixed Store", "Night CM"]
    wf_deltas = [nt["gmv"], nt["ref"], adj, nt["fee"], -nt["rider"], -nt["pkg"], -nt["fixed"], nt["cm"]]
    wf_bases, wf_heights, wf_colors, wf_texts, wf_custom = [], [], [], [], []
    running = 0.0
    low_pt = 0.0
    high_pt = nt["gmv"]
    for i, (lbl, val) in enumerate(zip(wf_labels, wf_deltas)):
        if i == 0:
            wf_bases.append(0.0)
            wf_heights.append(val)
            wf_colors.append(T["cyan"])
            wf_texts.append(fmt_m(val, 1))
            running = val
            wf_custom.append(f"Start: ₹{running:,.0f}")
        elif i == len(wf_labels) - 1:
            wf_bases.append(0.0)
            wf_heights.append(val)
            wf_colors.append(T["red"] if val < 0 else T["green"])
            wf_texts.append(fmt_k(val, 0))
            wf_custom.append(f"Final Night CM: ₹{val:,.2f}")
        else:
            prev = running
            running = prev + val
            low_pt = min(low_pt, running, prev)
            high_pt = max(high_pt, running, prev)
            wf_bases.append(min(prev, running))
            wf_heights.append(abs(val))
            if lbl == "Fixed Store":
                wf_colors.append(T["orange"])
            else:
                wf_colors.append(T["green"] if val >= 0 else T["red"])
            txt = (fmt_m(val, 1) if abs(val) >= 1e6 else fmt_k(val, 0))
            if val > 0 and not txt.startswith("+"):
                txt = "+" + txt
            wf_texts.append(txt)
            wf_custom.append(f"Running total: ₹{running:,.0f}")

    low_pt = min(low_pt, nt["cm"])
    y_pad_top = max(high_pt * 0.16, 1.2e6)
    y_pad_bot = max(abs(low_pt) * 0.95, 1.8e6)
    fig = base_fig(
        height=300,
        title=dict(text="Night Profit Bridge — Formula 1 Waterfall (GMV → CM)", font=dict(size=13, color=T["text"])),
        margin=dict(l=52, r=28, t=44, b=50),
        xaxis=dict(gridcolor="rgba(0,0,0,0)", tickfont=dict(color=T["muted"], size=10.5)),
        yaxis=dict(
            gridcolor=T["grid"], tickprefix="₹", tickformat="~s",
            range=[low_pt - y_pad_bot, high_pt + y_pad_top],
            zeroline=True, zerolinecolor=T["border"], zerolinewidth=1.6,
            tickfont=dict(color=T["muted"], size=10.5),
        ),
    )
    # Dashed step connectors linking running balance between bars
    run_conn = 0.0
    for i in range(len(wf_labels) - 1):
        run_conn = wf_deltas[0] if i == 0 else (run_conn + wf_deltas[i])
        fig.add_shape(
            type="line", x0=i + 0.32, x1=i + 0.68, y0=run_conn, y1=run_conn,
            line=dict(color=T["muted"], width=1.1, dash="dot"),
            opacity=0.65,
        )
    fig.add_trace(go.Bar(
        x=wf_labels,
        y=wf_heights,
        base=wf_bases,
        width=0.64,
        marker=dict(color=wf_colors, line=dict(color=T["card"], width=1)),
        text=wf_texts,
        textposition="outside",
        constraintext="none",
        textfont=dict(color=T["text"], size=10.5),
        customdata=wf_custom,
        hovertemplate="<b>%{x}</b><br>Step: %{text}<br>%{customdata}<extra></extra>",
        cliponaxis=False,
    ))
    st.plotly_chart(fig, width="stretch", config=PLOT_CFG, key="p2_wf_chart")
    wf_max = max([abs(v) for v in wf_deltas] + [1.0])
    wf_m_rows = []
    for i, (lbl, val, clr, txt) in enumerate(zip(wf_labels, wf_deltas, wf_colors, wf_texts)):
        pct = min(max(abs(val) / wf_max * 100.0, 2.5), 100.0)
        tot_cls = " total" if i == len(wf_labels) - 1 else ""
        wf_m_rows.append(
            f'<div class="z-wf-mrow{tot_cls}">'
            f'  <div class="z-wf-mhead"><span>{lbl}</span><strong style="color:{clr};">{txt}</strong></div>'
            f'  <div class="z-wf-mbar-bg"><div class="z-wf-mbar-fill" style="width:{pct:.1f}%;background:{clr};"></div></div>'
            f'</div>'
        )
    st.markdown(
        f'<div class="z-wf-mobile"><div class="z-wf-mtitle">Night Profit Bridge — Formula 1 (GMV → CM)</div>'
        f'{"".join(wf_m_rows)}</div>',
        unsafe_allow_html=True,
    )

    a1, a2, a3 = st.columns([1.25, 0.95, 0.9])
    with a1:
        c_rows = sorted(((c, get_metrics(period, c, NIGHT)) for c in CITIES), key=lambda x: x[1]["cm"], reverse=True)
        max_neg = min([m["cm"] for _, m in c_rows] + [-10000])
        fig = base_fig(
            height=252,
            title=dict(text="Total Night CM by City (All Cities)", font=dict(size=12.5, color=T["text"])),
            margin=dict(l=80, r=34, t=38, b=34),
            xaxis=dict(gridcolor=T["grid"], tickprefix="₹", tickformat="~s", nticks=4, tickfont=dict(color=T["muted"], size=10), range=[max_neg * 1.62, 0]),
        )
        fig.add_trace(go.Bar(
            orientation="h",
            y=[c for c, _ in c_rows],
            x=[m["cm"] for _, m in c_rows],
            marker=dict(color=T["red"]),
            text=[fmt_k(m["cm"], 1) for _, m in c_rows],
            textposition="outside",
            constraintext="none",
            cliponaxis=False,
            textfont=dict(color=T["text"], size=10.2),
        ))
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)
    with a2:
        fig = base_fig(height=252, barmode="group", title=dict(text="Net Revenue vs. Total Cost", font=dict(size=12.5, color=T["text"])), yaxis=dict(gridcolor=T["grid"], tickprefix="₹", tickformat="~s", tickfont=dict(color=T["muted"], size=10.5)))
        fig.add_trace(go.Bar(name="Net Rev", x=["Day", "Night"], y=[dy["net_rev"], nt["net_rev"]], marker=dict(color=T["orange"]), text=[fmt_m(dy["net_rev"], 1), fmt_m(nt["net_rev"], 1)], textposition="outside", textfont=dict(color=T["text"], size=10.5)))
        fig.add_trace(go.Bar(name="Total Cost", x=["Day", "Night"], y=[dy["total_cost"], nt["total_cost"]], marker=dict(color=T["cyan"]), text=[fmt_m(dy["total_cost"], 1), fmt_m(nt["total_cost"], 1)], textposition="outside", textfont=dict(color=T["text"], size=10.5)))
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)
    with a3:
        fig = base_fig(height=252, barmode="stack", title=dict(text="Cost Mix by Band", font=dict(size=12.5, color=T["text"])), yaxis=dict(gridcolor=T["grid"], tickprefix="₹", tickformat="~s", tickfont=dict(color=T["muted"], size=10.5)))
        fig.add_trace(go.Bar(name="Rider", x=["Day", "Night"], y=[dy["rider"], nt["rider"]], marker=dict(color=T["orange"])))
        fig.add_trace(go.Bar(name="Pkg", x=["Day", "Night"], y=[dy["pkg"], nt["pkg"]], marker=dict(color=T["cyan"])))
        fig.add_trace(go.Bar(name="Fixed", x=["Day", "Night"], y=[dy["fixed"], nt["fixed"]], marker=dict(color=T["red"])))
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)

    b1, b2, b3 = st.columns([1.15, 1.0, 1.0])
    with b1:
        hs = get_hourly_series(period, city)
        max_v = max([v for v in hs["var_cm"] if v is not None] + [100000.0])
        fig = base_fig(
            height=252,
            barmode="overlay",
            title=dict(text="Hourly Variable CM (Pre-Store, 04–05 Closed)", font=dict(size=12.2, color=T["text"])),
            margin=dict(l=46, r=14, t=38, b=40),
            xaxis=dict(gridcolor=T["grid"], dtick=4, range=[-0.6, 23.6], tickfont=dict(color=T["muted"], size=10)),
            yaxis=dict(gridcolor=T["grid"], tickprefix="₹", tickformat="~s", range=[0, max_v * 1.14], tickfont=dict(color=T["muted"], size=10)),
        )
        fig.add_trace(go.Bar(
            name="Night (00–03)",
            x=list(range(4)),
            y=[hs["var_cm"][h] for h in range(4)],
            marker=dict(color=T["orange"]),
            hovertemplate="<b>%{x:02d}:00 IST (Night)</b><br>Variable CM: ₹%{y:,.0f}<extra></extra>",
        ))
        fig.add_trace(go.Bar(
            name="Day (06–23)",
            x=list(range(6, 24)),
            y=[hs["var_cm"][h] for h in range(6, 24)],
            marker=dict(color=T["cyan"]),
            hovertemplate="<b>%{x:02d}:00 IST (Day)</b><br>Variable CM: ₹%{y:,.0f}<extra></extra>",
        ))
        add_closed_band(fig, y_ann=max_v * 0.94)
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)
    with b2:
        be_rows = sorted(((c, get_metrics(period, c, NIGHT)) for c in CITIES), key=lambda x: x[1]["breakeven_ord"])
        fig = base_fig(height=242, barmode="group", title=dict(text="Break-Even vs. Actual (All Cities)", font=dict(size=12.2, color=T["text"])), margin=dict(l=84, r=22, t=38, b=32), xaxis=dict(gridcolor=T["grid"], tickformat="~s", tickfont=dict(color=T["muted"], size=10.5), range=[0, 14800]))
        fig.add_trace(go.Bar(orientation="h", name="Actual", y=[c for c, _ in be_rows], x=[m["ord"] for _, m in be_rows], marker=dict(color=T["orange"]), text=[f"{m['ord']/1000:.1f}K" for _, m in be_rows], textposition="outside", textfont=dict(color=T["text"], size=10)))
        fig.add_trace(go.Bar(orientation="h", name="Break-Even", y=[c for c, _ in be_rows], x=[m["breakeven_ord"] for _, m in be_rows], marker=dict(color=T["cyan"]), text=[f"{m['breakeven_ord']/1000:.1f}K" for _, m in be_rows], textposition="outside", textfont=dict(color=T["text"], size=10)))
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)
    with b3:
        sens_df, _ = get_static_tables(DATA_KEY)
        st.markdown(render_table("Sensitivity Scenarios (Post-Launch)", sens_df, ("Formula 1", "Formula 1b", "Formula 2"), "<strong>Worst CM/ord:</strong> Hyderabad -₹54.67 &nbsp;•&nbsp; <strong>Largest loss:</strong> Gurugram -₹280,221.90"), unsafe_allow_html=True)

    st.markdown(
        f'<div class="z-insight red"><strong style="color:{T["red"]};">UNIT ECONOMICS VERDICT:</strong> '
        f'Positive Variable CM pre-store (<strong>+₹45.87/ord</strong>) turns into <strong style="color:{T["red"]};">-₹714,893.05 (-₹24.36/ord)</strong> '
        f'after ₹2,060,800.00 fixed night-store overhead. Fixed-cost break-even requires <strong>44,929 orders (+53.1% vs. 29,343 actual)</strong>.</div>',
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# PAGE 3 — OPERATIONS & CUSTOMER RETENTION
# ---------------------------------------------------------------------------
elif page == PAGES[2]:
    f1, f2 = st.columns(2)
    period = persistent_select(f1, "Launch Period", DATA["meta"]["periods"], "s_p3_period", "p3_period")
    city = persistent_select(f2, "City", DATA["meta"]["cities"], "s_city", "city_flt")
    scope_lbl = "All 16 Weeks" if period == "All" else ("Post-Launch" if period == POST else "Pre-Launch")
    nt = get_metrics(period, city, NIGHT)
    dy = get_metrics(period, city, DAY)
    nt_c = sum_cust(period, city, NIGHT)
    dy_c = sum_cust(period, city, DAY)
    nt_rep = (nt_c["c2"] / nt_c["c1"] * 100) if nt_c["c1"] else 0.0
    dy_rep = (dy_c["c2"] / dy_c["c1"] * 100) if dy_c["c1"] else 0.0
    top_header("Operations & Customer Retention", PAGE_META[page][1], scope_lbl, f"Night Repeat (Ref.): {nt_rep:.2f}%", "ok")

    if period != POST or city != "All":
        st.markdown(
            f'<div class="z-scope-note">ⓘ <strong>Active Filters:</strong> Period={scope_lbl} · City={city}. '
            f'<strong>Dynamic:</strong> On-Time %, Avg Delivery, Hourly Time & Refund Rate. '
            f'<strong>All-Week Ref.:</strong> Weekly Operational Trends (Wk 1–16). '
            f'<strong>All-Cities Ref.:</strong> City-Wise On-Time %. '
            f'<strong>Post-Launch Cohort (Ref.):</strong> Repeat Rates & Cohort Summary.</div>',
            unsafe_allow_html=True,
        )

    st.markdown(kpi_grid([
        ("Night On-Time %", f"{nt['ontime_pct']:.2f}%", T["cyan"], "✓", "15-min SLA · dynamic"),
        ("Day On-Time %", f"{dy['ontime_pct']:.2f}%", T["orange"], "✓", "10-min SLA · dynamic"),
        ("Night Avg Delivery", f"{nt['avg_del']:.2f} min", T["orange"], "◷", "+3.39 min vs Day"),
        ("Day Avg Delivery", f"{dy['avg_del']:.2f} min", T["cyan"], "◷", "Faster absolute"),
        ("Night Repeat Rate", f"{nt_rep:.2f}%", T["green"], "↻", "Post-launch cohort (ref.)"),
        ("Day Repeat Rate", f"{dy_rep:.2f}%", T["cyan"], "↻", "Post-launch cohort (ref.)"),
    ], cols=6), unsafe_allow_html=True)

    wk_ops = get_weekly_all(city)
    fig = base_fig(height=236, title=dict(text="Weekly Operational Trends — Night vs. Day On-Time % (Wk 1–16)", font=dict(size=12.8, color=T["text"])), xaxis=dict(gridcolor=T["grid"], dtick=1, range=[0.6, 16.4], tickfont=dict(color=T["muted"], size=10.5)), yaxis=dict(gridcolor=T["grid"], ticksuffix="%", range=[60, 86], tickfont=dict(color=T["muted"], size=10.5)))
    fig.add_trace(go.Scatter(x=wk_ops["wks"], y=wk_ops["nt_ot"], name="Night On-Time % (15m SLA)", mode="lines+markers", line=dict(color=T["cyan"], width=2.6)))
    fig.add_trace(go.Scatter(x=wk_ops["wks"], y=wk_ops["dy_ot"], name="Day On-Time % (10m SLA)", mode="lines+markers", line=dict(color=T["orange"], width=2.6)))
    fig.add_vline(x=9, line_dash="dash", line_color=T["orange"], opacity=0.55)
    st.plotly_chart(fig, width="stretch", config=PLOT_CFG)

    r1a, r1b, r1c = st.columns([1.05, 1.0, 1.1])
    with r1a:
        fig = base_fig(height=248, title=dict(text="Actual vs. Promised Delivery (Min)", font=dict(size=12.5, color=T["text"])), yaxis=dict(gridcolor=T["grid"], range=[0, 18.5], tickfont=dict(color=T["muted"], size=10.5)))
        fig.add_trace(go.Bar(name="Actual (min)", x=["Day (06–23)", "Night (00–03)"], y=[dy["avg_del"], nt["avg_del"]], marker=dict(color=T["orange"]), text=[f"{dy['avg_del']:.2f}", f"{nt['avg_del']:.2f}"], textposition="inside", insidetextanchor="end", textfont=dict(color="#FFFFFF", size=11)))
        fig.add_trace(go.Scatter(name="Promised SLA", mode="lines+markers+text", x=["Day (06–23)", "Night (00–03)"], y=[dy["avg_prom"], nt["avg_prom"]], line=dict(color=T["cyan"], width=2.5), marker=dict(color=T["cyan"], size=8), text=[f"{dy['avg_prom']:.2f}", f"{nt['avg_prom']:.2f}"], textposition="top center", textfont=dict(color=T["cyan"], size=11)))
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)
    with r1b:
        fig = base_fig(height=248, barmode="stack", title=dict(text="On-Time vs. Late %", font=dict(size=12.5, color=T["text"])), yaxis=dict(gridcolor=T["grid"], ticksuffix="%", range=[0, 102], tickfont=dict(color=T["muted"], size=10.5)))
        fig.add_trace(go.Bar(name="On-Time", x=["Day", "Night"], y=[dy["ontime_pct"], nt["ontime_pct"]], marker=dict(color=T["cyan"]), text=[f"{dy['ontime_pct']:.2f}%", f"{nt['ontime_pct']:.2f}%"], textposition="inside", textfont=dict(color="#FFFFFF", size=11)))
        fig.add_trace(go.Bar(name="Late", x=["Day", "Night"], y=[dy["late_pct"], nt["late_pct"]], marker=dict(color=T["red"]), text=[f"{dy['late_pct']:.2f}%", f"{nt['late_pct']:.2f}%"], textposition="inside", textfont=dict(color="#FFFFFF", size=11)))
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)
    with r1c:
        dy_cty = [get_metrics(period, c, DAY)["ontime_pct"] for c in CITIES]
        nt_cty = [get_metrics(period, c, NIGHT)["ontime_pct"] for c in CITIES]
        fig = base_fig(height=248, title=dict(text="City-Wise On-Time %", font=dict(size=12.5, color=T["text"])), yaxis=dict(gridcolor=T["grid"], ticksuffix="%", range=[62, 86], tickfont=dict(color=T["muted"], size=10.5)))
        fig.add_trace(go.Scatter(name="Day", mode="lines+markers+text", x=CITIES, y=dy_cty, line=dict(color=T["orange"], width=2.4), text=[f"{v:.1f}%" for v in dy_cty], textposition="top center", textfont=dict(color=T["text"], size=10)))
        fig.add_trace(go.Scatter(name="Night", mode="lines+markers+text", x=CITIES, y=nt_cty, line=dict(color=T["cyan"], width=2.4), text=[f"{v:.1f}%" for v in nt_cty], textposition="top center", textfont=dict(color=T["text"], size=10)))
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)

    r2a, r2b, r2c = st.columns([1.2, 0.85, 1.15])
    with r2a:
        hs = get_hourly_series(period, city)
        fig = base_fig(height=242, title=dict(text="Hourly Delivery Time (04–05 Closed)", font=dict(size=12.5, color=T["text"])), xaxis=dict(gridcolor=T["grid"], dtick=4, range=[-0.4, 23.4], tickfont=dict(color=T["muted"], size=10.5)), yaxis=dict(gridcolor=T["grid"], range=[8.5, 13.5], tickfont=dict(color=T["muted"], size=10.5)))
        fig.add_trace(go.Scatter(x=list(range(24)), y=hs["del_min"], mode="lines+markers", connectgaps=False, line=dict(color=T["orange"], width=2.5), marker=dict(color=T["orange"], size=4)))
        add_closed_band(fig, y_ann=12.95)
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)
    with r2b:
        fig = base_fig(height=242, barmode="group", title=dict(text="Refund Rate: GMV % vs. Ord %", font=dict(size=12.5, color=T["text"])), yaxis=dict(gridcolor=T["grid"], ticksuffix="%", range=[0, 6], tickfont=dict(color=T["muted"], size=10.5)))
        fig.add_trace(go.Bar(name="GMV %", x=["Day", "Night"], y=[dy["refund_gmv_pct"], nt["refund_gmv_pct"]], marker=dict(color=T["red"]), text=[f"{dy['refund_gmv_pct']:.2f}%", f"{nt['refund_gmv_pct']:.2f}%"], textposition="outside", textfont=dict(color=T["text"], size=10.5)))
        fig.add_trace(go.Bar(name="Ord %", x=["Day", "Night"], y=[dy["refund_ord_pct"], nt["refund_ord_pct"]], marker=dict(color=T["orange"]), text=[f"{dy['refund_ord_pct']:.2f}%", f"{nt['refund_ord_pct']:.2f}%"], textposition="outside", textfont=dict(color=T["text"], size=10.5)))
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)
    with r2c:
        nt_avg_ord = (nt["ord"] / nt_c["c1"]) if nt_c["c1"] else 0.0
        ret_df = [{"Night 1+": fmt_int(nt_c["c1"]), "Repeat 2+": fmt_int(nt_c["c2"]), "One-Time": fmt_int(nt_c["c1"]-nt_c["c2"]), "Night Rep %": f"{nt_rep:.2f}%", "Ord/Cust": f"{nt_avg_ord:.2f}", "Day Rep %": f"{dy_rep:.2f}%"}]
        st.markdown(render_table("Retention Cohort Summary (Post-Launch)", ret_df, ("Night 1+", "Repeat 2+", "One-Time", "Night Rep %", "Ord/Cust", "Day Rep %"), "Distinct post-launch customers with ≥1 order (repeat = ≥2 orders in window)."), unsafe_allow_html=True)

    st.markdown(
        f'<div class="z-insight"><strong style="color:{T["orange"]};">SLA &amp; LOYALTY INSIGHT:</strong> '
        f'Night appears stronger on-time (<strong style="color:{T["green"]};">80.31% vs. 66.58%</strong>) due to a looser 15-min SLA vs. 10-min Day — '
        f'actual delivery is slower (<strong style="color:{T["orange"]};">12.51 vs. 9.12 min</strong>). Yet night repeat loyalty leads (<strong style="color:{T["green"]};">85.72% vs. 80.20%</strong>).</div>',
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# PAGE 4 — EXPERIMENT & DATA QUALITY (Separate Honest Units!)
# ---------------------------------------------------------------------------
else:
    grp = persistent_select(st, "Experiment Group", DATA["meta"]["exp_groups"], "s_group", "group_flt")
    top_header("Experiment & Data Quality", PAGE_META[page][1], "Pooled ITT: 42,000 Users", "Do Not Scale Free Delivery", "warn")

    exp = DATA["experiment"]
    fd, ct = exp["arms"]["free_delivery"], exp["arms"]["control"]
    sv = exp["stats_verified"]

    if grp != "All":
        st.markdown(
            f'<div class="z-scope-note">ⓘ <strong>Active Filter:</strong> Experiment Group=<strong>{grp}</strong>. '
            f'<strong>Dynamic:</strong> Orders/User, Variable CM/User, Weekly Novelty & ITT Arm Breakdown table. '
            f'<strong>Pooled ITT Ref. (fixed, 42,000 users):</strong> All 6 top KPI cards, Verdicts, Lift Decay, Randomisation & Data Quality Audit.</div>',
            unsafe_allow_html=True,
        )

    st.markdown(kpi_grid([
        ("Free Delivery Ord / User", f"{fd['orders_per_user']:.4f}", T["orange"], "★", "Pooled ITT ref. · 15,754 / 21,098"),
        ("Control Ord / User", f"{ct['orders_per_user']:.4f}", T["cyan"], "◎", "Pooled ITT ref. · 13,589 / 20,902"),
        ("Relative Lift (ITT)", f"+{exp['relative_lift_pbi_display_pct']:.2f}%", T["green"], "↗", "Pooled ref. · Exact +14.86%"),
        ("Overall Activation (1+)", f"{exp['overall_activation_pct']:.2f}%", T["cyan"], "◐", f"Pooled ref. · p={sv['activation_p']} (NS)"),
        ("Var CM Diff / User*", fmt_rs(exp["var_cm_diff_per_user"]), T["red"], "↘", "Pooled ref. · Pre-store CM"),
        ("Adjusted Arm Impact*", fmt_rs(exp["adjusted_arm_impact_pbi"]), T["red"], "₹", "Pooled ref. · Exact -₹268,664.30"),
    ], cols=6), unsafe_allow_html=True)

    v1, v2, v3 = st.columns(3)
    v1.markdown(f'<div class="z-verdict" style="border-left:4px solid {T["green"]};"><div class="z-vk" style="color:{T["green"]};">1. STATISTICAL SIGNIFICANCE</div>Order-frequency lift IS real: +0.0966 ord/user (+14.86%), Welch t = {sv["welch_t"]}, p = {sv["p_value_itt"]}, 95% CI {sv["rel_ci_95"]}. Activation is NOT significant (p = {sv["activation_p"]}).</div>', unsafe_allow_html=True)
    v2.markdown(f'<div class="z-verdict" style="border-left:4px solid {T["orange"]};"><div class="z-vk" style="color:{T["orange"]};">2. BUSINESS SIGNIFICANCE</div>Novelty decay: weekly lift fell from <strong>+36.57% (W9)</strong> to <strong>-0.03% (W16)</strong>. Driven by active repeat buyers ({sv["active_freq_treat"]} vs. {sv["active_freq_ctrl"]} ord).</div>', unsafe_allow_html=True)
    v3.markdown(f'<div class="z-verdict" style="border-left:4px solid {T["red"]};"><div class="z-vk" style="color:{T["red"]};">3. FINANCIAL IMPACT</div>Waiving ₹25 delivery fee loses <strong style="color:{T["red"]};">-₹12.73/user (-₹268,664.30 exact)</strong> before fixed costs — far below +{exp["breakeven_lift_pct"]}% break-even lift.</div>', unsafe_allow_html=True)

    active = ["control", "free_delivery"] if grp == "All" else [grp]
    wks = [r["week"] for r in exp["weekly"]]
    lifts = [r["lift_pct"] for r in exp["weekly"]]

    # Separate honest single-unit charts (NO misleading shared scale!)
    m1, m2, m3, m4 = st.columns([0.9, 0.95, 1.15, 1.0])
    with m1:
        fig = base_fig(height=236, title=dict(text="Orders / Assigned User", font=dict(size=12, color=T["text"])), yaxis=dict(gridcolor=T["grid"], range=[0, 0.92], tickfont=dict(color=T["muted"], size=10.5)))
        fig.add_trace(go.Bar(x=active, y=[exp["arms"][a]["orders_per_user"] for a in active], marker=dict(color=[T["orange"] if a == "free_delivery" else T["cyan"] for a in active]), text=[f"{exp['arms'][a]['orders_per_user']:.4f}" for a in active], textposition="outside", textfont=dict(color=T["text"], size=10.5)))
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)
    with m2:
        fig = base_fig(height=236, title=dict(text="Variable CM / User (₹)*", font=dict(size=12, color=T["text"])), margin=dict(l=84, r=42, t=38, b=32), xaxis=dict(gridcolor=T["grid"], tickprefix="₹", range=[0, 48], tickfont=dict(color=T["muted"], size=10.5)))
        fig.add_trace(go.Bar(orientation="h", y=active, x=[exp["arms"][a]["var_cm_per_user"] for a in active], marker=dict(color=[T["orange"] if a == "free_delivery" else T["cyan"] for a in active]), text=[f"₹{exp['arms'][a]['var_cm_per_user']:.2f}" for a in active], textposition="outside", textfont=dict(color=T["text"], size=10.5)))
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)
    with m3:
        fig = base_fig(height=236, title=dict(text="Weekly Orders / User (Novelty)", font=dict(size=12, color=T["text"])), xaxis=dict(gridcolor=T["grid"], dtick=1, tickfont=dict(color=T["muted"], size=10.5)), yaxis=dict(gridcolor=T["grid"], range=[0.072, 0.115], tickfont=dict(color=T["muted"], size=10.5)))
        if grp in ("All", "control"):
            fig.add_trace(go.Scatter(name="control", x=wks, y=[r["control_ord_per_user"] for r in exp["weekly"]], mode="lines+markers", line=dict(color=T["cyan"], width=2.5)))
        if grp in ("All", "free_delivery"):
            fig.add_trace(go.Scatter(name="free_delivery", x=wks, y=[r["free_delivery_ord_per_user"] for r in exp["weekly"]], mode="lines+markers", line=dict(color=T["orange"], width=2.5)))
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)
    with m4:
        lift_labels = [f"{v:+.2f}%" if abs(v) < 1 else f"{v:+.1f}%" for v in lifts]
        lift_colors = [T["red"] if v < 0 else (T["green"] if v > 20 else T["orange"]) for v in lifts]
        fig = base_fig(
            height=236,
            title=dict(text="Weekly Lift % Decay", font=dict(size=12, color=T["text"])),
            margin=dict(l=42, r=28, t=38, b=34),
            yaxis=dict(gridcolor=T["grid"], ticksuffix="%", range=[-9, 45], zeroline=True, zerolinecolor=T["border"], zerolinewidth=1.5, tickfont=dict(color=T["muted"], size=10)),
        )
        fig.add_trace(go.Bar(
            x=[f"W{w}" for w in wks],
            y=lifts,
            marker=dict(color=lift_colors),
            text=lift_labels,
            textposition="outside",
            constraintext="none",
            cliponaxis=False,
            textfont=dict(color=T["text"], size=9.2),
            hovertemplate="<b>%{x}</b><br>Lift: %{y:+.2f}%<extra></extra>",
        ))
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG, key="p4_lift_chart")
        lift_max = max([abs(v) for v in lifts] + [1.0])
        lift_m_rows = []
        for w, v, clr in zip(wks, lifts, lift_colors):
            pct = min(max(abs(v) / lift_max * 100.0, 2.5), 100.0)
            tot_cls = " total" if w == wks[-1] else ""
            lift_m_rows.append(
                f'<div class="z-wf-mrow{tot_cls}">'
                f'  <div class="z-wf-mhead"><span>Week {w}</span><strong style="color:{clr};">{v:+.2f}%</strong></div>'
                f'  <div class="z-wf-mbar-bg"><div class="z-wf-mbar-fill" style="width:{pct:.1f}%;background:{clr};"></div></div>'
                f'</div>'
            )
        st.markdown(
            f'<div class="z-wf-mobile"><div class="z-wf-mtitle">Weekly Lift % Decay (W9 → W16)</div>'
            f'{"".join(lift_m_rows)}</div>',
            unsafe_allow_html=True,
        )

    t1, t2 = st.columns([1.2, 0.9])
    with t1:
        itt_df = [{"Group": a, "Assigned": fmt_int(exp["arms"][a]["assigned_users"]), "1+ Ord": fmt_int(exp["arms"][a]["users_1plus"]), "Zero-Ord": fmt_int(exp["arms"][a]["zero_order_users"]), "Orders": fmt_int(exp["arms"][a]["night_orders"]), "AOV": f"₹{exp['arms'][a]['gross_aov']:.2f}"} for a in active]
        st.markdown(render_table("ITT Arm Breakdown (42,000 Users)", itt_df, ("Assigned", "1+ Ord", "Zero-Ord", "Orders", "AOV"), "All zero-order assigned users retained • Gross AOV excludes delivery fee & refunds."), unsafe_allow_html=True)
    with t2:
        checks = [("SRM (50/50 split)", sv["srm_p"]), ("City χ² Balance", sv["city_chi2_p"]), ("Pre-Launch Orders", sv["pre_launch_p"])]
        fig = base_fig(
            height=228,
            title=dict(text="Randomisation Checks (p > 0.05 = Pass)", font=dict(size=12, color=T["text"])),
            margin=dict(l=122, r=36, t=52, b=30),
            xaxis=dict(gridcolor=T["grid"], range=[0, 1.08], tickvals=[0, 0.2, 0.4, 0.6, 0.8, 1.0], tickfont=dict(color=T["muted"], size=10)),
        )
        fig.add_trace(go.Bar(
            orientation="h",
            y=[c for c, _ in checks],
            x=[p for _, p in checks],
            marker=dict(color=[T["green"] if p > 0.05 else T["red"] for _, p in checks]),
            text=[f"p = {p:.4f}" for _, p in checks],
            textposition="outside",
            textfont=dict(color=T["text"], size=10),
            hovertemplate="<b>%{y}</b><br>p = %{x:.4f} (Pass > 0.05)<extra></extra>",
        ))
        fig.add_vline(x=0.05, line_dash="dash", line_color=T["red"], line_width=1.6)
        fig.add_annotation(x=0.05, y=1.05, yref="paper", yanchor="bottom", text="α = 0.05", showarrow=False, font=dict(size=9.5, color=T["red"]), xanchor="left", xshift=4)
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)

    _, dq_df = get_static_tables(DATA_KEY)
    st.markdown(render_table("Data Quality & Cleaning Audit (Before vs. After)", dq_df, ("Raw", "Affected", "Final"), "Source: data/audit/before_after_report.csv (Q10–Q11 verified pipeline)."), unsafe_allow_html=True)

    st.markdown(
        f'<div class="z-insight red"><strong style="color:{T["orange"]};">CFO DECISION:</strong> '
        f'<strong style="color:{T["red"]};">DO NOT SCALE blanket free midnight delivery.</strong> '
        f'+14.86% lift is statistically significant (p = {sv["p_value_itt"]}) yet loses '
        f'<strong style="color:{T["red"]};">-₹268,664.30 variable CM</strong> and faded to <strong style="color:{T["red"]};">-0.03% by W16</strong>. '
        f'<strong style="color:{T["green"]};">RECOMMEND: MODIFY</strong> — test MOV-gated or first-night offers while optimizing fixed night-store hours.</div>',
        unsafe_allow_html=True,
    )
