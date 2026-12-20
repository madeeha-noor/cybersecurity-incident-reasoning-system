import html

import streamlit as st

from src.build_kg import ALERTS, ASSETS, ONTOLOGY, TECHNIQUES
from src.reasoner import ontology_metrics, reason
from src.sparql_queries import QUERIES, run


st.set_page_config(
    page_title="NIGHTWATCH | KRR Operations",
    page_icon="◉",
    layout="wide",
    initial_sidebar_state="expanded",
)

light_mode = st.sidebar.toggle(
    "LIGHT MODE",
    value=False,
    help="Switch between the NIGHTWATCH dark and light color palettes.",
)

st.markdown(
    """
    <style>
    :root {
      --ink: #e8f7ff; --muted: #8299ac; --cyan: #52eaff;
      --aqua: #41f0ca; --line: rgba(67,205,232,.23);
      --panel: rgba(5,20,34,.88); --red: #ff617b; --amber: #ffcb68;
    }
    .stApp {
      background:
        radial-gradient(ellipse at 51% 0%, rgba(0,132,180,.14), transparent 34%),
        radial-gradient(ellipse at 82% 65%,rgba(0,255,194,.055),transparent 38%),
        linear-gradient(180deg,#040b14 0%,#06111c 55%,#040a12 100%);
      background-size:180% 180%,160% 160%,auto;
      background-position:0% 15%,100% 85%,0 0;
      animation:aurora-drift 16s ease-in-out infinite alternate
    }
    .block-container {max-width: 1680px; padding: 1.15rem 2rem 2.8rem}
    [data-testid="stSidebar"] {
      background: linear-gradient(180deg,#071421,#08101b);
      border-right: 1px solid var(--line)
    }
    [data-testid="stSidebar"] > div:first-child {padding-top: 1.35rem}
    [data-testid="stMetric"] {
      background: linear-gradient(145deg,rgba(8,31,49,.95),rgba(5,19,32,.98));
      border: 1px solid var(--line); border-radius: 10px;
      padding: 12px 16px; min-height: 89px;
      box-shadow: inset 0 1px rgba(100,235,255,.035)
    }
    [data-testid="stMetricLabel"] p {
      color: #85a9bc; font-size: .69rem; text-transform: uppercase;
      letter-spacing: .12em
    }
    [data-testid="stMetricValue"] {color: var(--ink); font-weight: 700}
    .topbar {
      display:flex; align-items:center; justify-content:space-between;
      gap:1rem; border-bottom:1px solid var(--line); padding:.1rem 0 .85rem;
      margin-bottom:1.15rem
    }
    .brand {color:var(--ink); font-weight:800; letter-spacing:.2em; font-size:.92rem}
    .brand small {color:var(--cyan); font-size:.65rem; letter-spacing:.13em;
      margin-left:.55rem}
    .sys-state {color:var(--aqua); font-size:.69rem; letter-spacing:.12em;
      border:1px solid rgba(65,240,202,.28); border-radius:20px;
      padding:.35rem .7rem; white-space:nowrap}
    .hero {
      position:relative; overflow:hidden; min-height:145px;
      display:flex; align-items:center; justify-content:space-between;
      gap:1rem; padding:1.6rem 2rem; margin-bottom:1.1rem;
      background:
        radial-gradient(ellipse at 78% 45%,rgba(0,213,255,.13),transparent 30%),
        linear-gradient(105deg,rgba(7,28,47,.98),rgba(4,17,30,.97));
      border:1px solid rgba(55,214,244,.3); border-radius:12px;
      box-shadow:0 0 32px rgba(0,192,255,.07),inset 0 0 24px rgba(30,145,185,.04)
    }
    .hero:after {content:"";position:absolute;inset:0;pointer-events:none;
      background:linear-gradient(90deg,transparent 0%,rgba(64,230,255,.09) 50%,transparent 100%);
      background-size:200% 100%;animation:hero-scan 5.5s ease-in-out infinite}
    .hero-kicker {color:var(--aqua);font-size:.65rem;font-weight:800;
      letter-spacing:.2em;text-transform:uppercase;margin-bottom:.55rem}
    .hero h1 {font-size:clamp(1.55rem,2.7vw,2.25rem);letter-spacing:.045em;
      color:#f1fbff;margin:0;text-shadow:0 0 20px rgba(64,222,255,.19)}
    .hero p {color:#93adbf;font-size:.86rem;margin:.5rem 0 0;max-width:690px}
    .hero-mark {width:86px;height:86px;flex:0 0 86px;display:grid;place-items:center;
      border:1px solid rgba(77,226,255,.35);border-radius:50%;
      color:var(--cyan);font-size:2rem;
      box-shadow:0 0 22px rgba(58,220,255,.13),inset 0 0 20px rgba(58,220,255,.1);
      animation:mark-breathe 4s ease-in-out infinite}
    .disclaimer {color:#71889b;font-size:.72rem;margin:.15rem 0 .9rem}
    .panel-title {font-size:.89rem;font-weight:750;letter-spacing:.13em;
      color:#d9f6ff;text-transform:uppercase;margin:.2rem 0 .65rem}
    .panel-subtitle {font-size:.72rem;color:var(--muted);margin:0 0 .8rem}
    .panel {
      transition:transform .28s ease,border-color .28s ease,box-shadow .28s ease;
      background:linear-gradient(145deg,rgba(7,24,39,.94),rgba(4,15,26,.96));
      border:1px solid var(--line);border-radius:10px;padding:1rem 1.05rem;
      box-shadow:inset 0 1px rgba(118,232,255,.025)
    }
    .panel:hover {transform:translateY(-2px);border-color:rgba(67,205,232,.4);
      box-shadow:0 10px 32px rgba(0,0,0,.14),inset 0 1px rgba(118,232,255,.06)}
    .radar-wrap {background:radial-gradient(ellipse at center,rgba(0,116,157,.12),transparent 65%);
      position:relative;border:1px solid rgba(67,205,232,.16);border-radius:9px;overflow:hidden}
    .radar-wrap:after {content:"";position:absolute;inset:0 auto 0 -42%;width:32%;
      pointer-events:none;background:linear-gradient(90deg,transparent,rgba(70,225,255,.045),transparent);
      transform:skewX(-18deg);animation:radar-glint 6.5s ease-in-out infinite}
    .radar-svg {display:block;width:100%;height:auto}
    .radar-ring {fill:none;stroke:rgba(70,220,255,.2);stroke-width:1}
    .radar-spoke {stroke:rgba(70,220,255,.13);stroke-width:1}
    .radar-link {stroke:rgba(68,232,247,.48);stroke-width:1.4;stroke-dasharray:5 6;
      animation:signal-flow 1.8s linear infinite}
    .radar-orbit {transform-box:view-box;transform-origin:50% 49.4%;
      animation:orbit-pulse 5s ease-in-out infinite}
    .radar-orbit-2 {animation-delay:1.2s}
    .radar-orbit-3 {animation-delay:2.4s}
    .radar-sweep {transform-box:view-box;transform-origin:50% 49.4%;
      animation:radar-rotate 9s linear infinite}
    .radar-core {fill:#062337;stroke:#4feaff;stroke-width:2;
      filter:drop-shadow(0 0 8px rgba(49,222,255,.8));
      transform-box:view-box;transform-origin:50% 49.4%;
      animation:core-breathe 2.8s ease-in-out infinite}
    .radar-node {fill:#0a2b3d;stroke:#56ecff;stroke-width:1.5;
      filter:drop-shadow(0 0 5px rgba(49,222,255,.55));
      animation:node-ping 3s ease-in-out infinite}
    .radar-node-critical {stroke:#ff647e;filter:drop-shadow(0 0 6px rgba(255,73,112,.7))}
    .radar-text {fill:#d7f6ff;font:700 11px sans-serif;letter-spacing:.6px}
    .radar-small {fill:#83a8ba;font:9px sans-serif}
    .radar-center {fill:#65f0ff;font:700 10px sans-serif;letter-spacing:1px}
    .incident-row {display:flex;justify-content:space-between;align-items:center;
      gap:.4rem;padding:.58rem .65rem;margin:.38rem 0;
      background:rgba(10,31,47,.7);border:1px solid rgba(67,205,232,.15);
      border-radius:7px;transition:transform .22s ease,border-color .22s ease,background .22s ease}
    .incident-row:hover {transform:translateX(3px);border-color:rgba(67,205,232,.42);
      background:rgba(12,40,58,.82)}
    .incident-name {color:#e6f7ff;font-size:.78rem;font-weight:700}
    .incident-meta {color:#849eb1;font-size:.67rem}
    .badge-critical {color:#ff8797;border:1px solid rgba(255,97,123,.35);
      background:rgba(255,67,91,.08);border-radius:20px;padding:.2rem .48rem;
      font-size:.62rem;font-weight:800;white-space:nowrap}
    .badge-high {color:var(--amber);border:1px solid rgba(255,203,104,.3);
      border-radius:20px;padding:.2rem .48rem;font-size:.62rem;font-weight:800}
    .feed-row {display:grid;grid-template-columns:45px 1fr auto;gap:.45rem;
      align-items:center;padding:.5rem .1rem;border-bottom:1px solid rgba(91,151,178,.12)}
    .feed-id {color:var(--cyan);font:700 .68rem monospace}
    .feed-main {color:#d8eaf3;font-size:.69rem;line-height:1.35}
    .feed-sub {display:block;color:#718a9d;font-size:.62rem;margin-top:.14rem}
    .feed-tag {color:#84dce9;font-size:.57rem;border:1px solid rgba(79,222,239,.22);
      padding:.16rem .32rem;border-radius:4px;white-space:nowrap}
    .fact-label {color:#70a2b8;font-size:.64rem;text-transform:uppercase;
      letter-spacing:.13em;margin:.55rem 0 .22rem}
    .fact-value {font-size:.83rem;color:#e3f3fb;line-height:1.5;overflow-wrap:anywhere}
    .proof-step {border-left:2px solid #35d7d0;padding:2px 0 8px 12px;margin:4px 0 9px}
    .proof-rule {color:#66e8df;font-weight:750;font-size:.78rem}
    .proof-copy {color:#a6bbc9;font-size:.73rem;line-height:1.5}
    div[data-testid="stExpander"] {border:1px solid rgba(67,205,232,.2);
      border-radius:8px;background:rgba(6,22,36,.72)}
    div[data-testid="stButton"] > button,
    div[data-testid="stFormSubmitButton"] > button {border-radius:7px;
      font-weight:700;letter-spacing:.025em;min-height:2.55rem;
      transition:transform .2s ease,box-shadow .2s ease,filter .2s ease}
    div[data-testid="stButton"] > button:hover,
    div[data-testid="stFormSubmitButton"] > button:hover {
      transform:translateY(-2px);filter:brightness(1.08);
      box-shadow:0 7px 22px rgba(20,190,210,.16)}
    div[data-testid="stButton"] > button[kind="primary"],
    div[data-testid="stFormSubmitButton"] > button[kind="primary"] {
      background:linear-gradient(100deg,#087e9d,#0caeaa);border:1px solid #45dced;
      color:#f3feff;box-shadow:0 0 14px rgba(24,192,211,.13)}
    div[data-testid="stTabs"] button {font-size:.77rem;letter-spacing:.035em}
    @keyframes pulse {0%,100%{opacity:.55}50%{opacity:1}}
    @keyframes aurora-drift {
      0% {background-position:0% 15%,100% 85%,0 0}
      50% {background-position:75% 65%,15% 30%,0 0}
      100% {background-position:30% 95%,85% 5%,0 0}
    }
    @keyframes radar-glint {0%,15%{left:-42%;opacity:0}35%{opacity:1}65%,100%{left:112%;opacity:0}}
    @keyframes hero-scan {0%,15%{background-position:150% 0}75%,100%{background-position:-50% 0}}
    @keyframes mark-breathe {0%,100%{box-shadow:0 0 18px rgba(58,220,255,.12),inset 0 0 16px rgba(58,220,255,.08)}
      50%{box-shadow:0 0 32px rgba(58,220,255,.28),inset 0 0 22px rgba(58,220,255,.16)}}
    @keyframes signal-flow {to{stroke-dashoffset:-22}}
    @keyframes radar-rotate {to{transform:rotate(360deg)}}
    @keyframes orbit-pulse {0%,100%{opacity:.52;transform:scale(.985)}50%{opacity:1;transform:scale(1.015)}}
    @keyframes core-breathe {0%,100%{filter:drop-shadow(0 0 7px rgba(49,222,255,.55))}
      50%{filter:drop-shadow(0 0 16px rgba(49,222,255,.95))}}
    @keyframes node-ping {0%,100%{opacity:.86}50%{opacity:1}}
    
    @keyframes fadeSlideIn {
      from { opacity: 0; transform: translateY(10px); }
      to { opacity: 1; transform: translateY(0); }
    }
    .hero, [data-testid="stMetric"], .panel {
      animation: fadeSlideIn .45s ease-out both;
    }

    .live-dot {color:#46efc2;animation:pulse 1.7s infinite}
    @media(prefers-reduced-motion:reduce) {
      *,*::before,*::after {animation-duration:.01ms!important;animation-iteration-count:1!important}
      .panel,.incident-row,div[data-testid="stButton"] > button,
      div[data-testid="stFormSubmitButton"] > button {transition:none!important}
    }
    @media(max-width:850px) {
      .block-container {padding:1rem .85rem 2rem}
      .hero {padding:1.15rem;min-height:unset}
      .hero-mark {width:58px;height:58px;flex-basis:58px;font-size:1.4rem}
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if light_mode:
    st.markdown(
        """
        <style>
        :root {
          --ink:#10263b;--muted:#506a80;--cyan:#087b9e;--aqua:#087f69;
          --line:rgba(18,103,133,.25);--panel:rgba(255,255,255,.92);
          --text-color:#10263b;--background-color:#edf4f8;
          --secondary-background-color:#fff;--primary-color:#087f91
        }
        .stApp {
          color:#10263b;
          background:
            radial-gradient(ellipse at 16% 12%,rgba(0,177,205,.12),transparent 34%),
            radial-gradient(ellipse at 88% 62%,rgba(24,181,144,.08),transparent 36%),
            linear-gradient(145deg,#f3f8fb 0%,#e8f1f6 54%,#f6fafc 100%);
          background-size:170% 170%,160% 160%,100% 100%
        }
        [data-testid="stSidebar"] {
          color:#10263b;background:linear-gradient(180deg,#e5eff5,#f4f8fb);
          border-right-color:rgba(18,103,133,.2)
        }
        [data-testid="stHeader"] {background:rgba(243,248,251,.94)!important}
        [data-testid="stHeader"] button {color:#17364b!important}
        .stApp p,.stApp label,.stApp h1,.stApp h2,.stApp h3,
        [data-testid="stSidebar"] p,[data-testid="stSidebar"] label {color:#18364d}
        [data-testid="stMetric"] {
          background:linear-gradient(145deg,rgba(255,255,255,.98),rgba(239,247,251,.98));
          border-color:rgba(18,103,133,.24);
          box-shadow:0 5px 18px rgba(23,66,88,.045),inset 0 1px #fff
        }
        [data-testid="stMetricLabel"] p {color:#55748a}
        [data-testid="stMetricValue"] {color:#10263b}
        .topbar {border-bottom-color:rgba(18,103,133,.2)}
        .brand,.hero h1,.panel-title {color:#12334a}
        .brand small,.hero-kicker {color:#087f69}
        .sys-state {color:#087b64;border-color:rgba(8,127,105,.3);background:rgba(8,127,105,.045)}
        .hero {
          background:
            radial-gradient(ellipse at 78% 45%,rgba(0,177,205,.12),transparent 34%),
            linear-gradient(110deg,rgba(255,255,255,.98),rgba(231,243,248,.97));
          border-color:rgba(8,123,158,.28);
          box-shadow:0 8px 28px rgba(18,91,117,.07),inset 0 0 24px rgba(30,145,185,.035)
        }
        .hero:after {background-image:linear-gradient(90deg,transparent,rgba(8,123,158,.055),transparent)}
        .hero p,.disclaimer,.panel-subtitle {color:#58748a}
        .hero-mark {color:#087b9e;border-color:rgba(8,123,158,.34);
          box-shadow:0 0 20px rgba(8,123,158,.1),inset 0 0 20px rgba(8,123,158,.07)}
        .panel {background:linear-gradient(145deg,rgba(255,255,255,.95),rgba(240,247,250,.97));
          border-color:rgba(18,103,133,.2);box-shadow:0 4px 16px rgba(23,66,88,.04)}
        .panel:hover {border-color:rgba(8,123,158,.42);box-shadow:0 10px 28px rgba(23,66,88,.09)}
        .radar-wrap {background:radial-gradient(ellipse at center,rgba(0,143,173,.075),transparent 68%),#f7fbfd;
          border-color:rgba(18,103,133,.2)}
        .radar-ring {stroke:rgba(8,123,158,.23)}
        .radar-spoke {stroke:rgba(8,123,158,.16)}
        .radar-link {stroke:rgba(0,132,158,.62)}
        .radar-core {fill:#e2f5fa;stroke:#0584a5}
        .radar-node {fill:#e5f7fb;stroke:#087f9d}
        .radar-node-critical {stroke:#d83c5b}
        .radar-text {fill:#14344a}
        .radar-small {fill:#496a80}
        .radar-center {fill:#066f8c}
        .radar-wrap:after {background:linear-gradient(90deg,transparent,rgba(8,123,158,.06),transparent)}
        .incident-row {background:rgba(255,255,255,.8);border-color:rgba(18,103,133,.18)}
        .incident-row:hover {background:#fff;border-color:rgba(8,123,158,.38)}
        .incident-name,.feed-main,.fact-value {color:#17364b}
        .incident-meta,.feed-sub {color:#58748a}
        .badge-critical {color:#b72f4d;background:rgba(216,60,91,.07)}
        .badge-high {color:#865400}
        .feed-row {border-bottom-color:rgba(18,103,133,.13)}
        .feed-id,.feed-tag {color:#08748e}
        .feed-tag {border-color:rgba(8,123,158,.24)}
        .fact-label {color:#386c82}
        .proof-step {border-left-color:#119b88}
        .proof-rule {color:#087f69}
        .proof-copy {color:#3f5b70}
        div[data-testid="stExpander"] {border-color:rgba(18,103,133,.22);background:rgba(255,255,255,.75)}
        div[data-testid="stExpander"] summary,div[data-testid="stExpander"] summary p {color:#17364b!important}
        div[data-testid="stTabs"] button {color:#34556a}
        div[data-testid="stTabs"] button[aria-selected="true"] {color:#087f69}
        [data-testid="stSelectbox"] [role="group"],
        [data-testid="stMultiSelect"] [role="group"],
        [data-testid="stTextInput"] [role="group"],
        [data-testid="stNumberInput"] [role="group"] {
          color:#17364b!important;background:#fff!important;border:1px solid rgba(18,103,133,.28)!important
        }
        [data-testid="stSelectbox"] input,[data-testid="stMultiSelect"] input,
        [data-testid="stTextInput"] input,[data-testid="stNumberInput"] input {color:#17364b!important}
        [data-baseweb="popover"],[data-baseweb="menu"] {color:#17364b!important;background:#fff!important}
        div[data-testid="stButton"] > button,div[data-testid="stFormSubmitButton"] > button {
          color:#17364b;background:#fff;border-color:rgba(18,103,133,.25)
        }
        div[data-testid="stButton"] > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button[kind="primaryFormSubmit"] {
          color:#fff;background:linear-gradient(100deg,#087e9d,#0caeaa);border-color:#168fa0
        }
        .live-dot {color:#07866b}
        @media(prefers-reduced-motion:reduce) {.stApp {animation:none!important}}
        </style>
        """,
        unsafe_allow_html=True,
    )

if "injected_alerts" not in st.session_state:
    st.session_state.injected_alerts = []
if "graph" not in st.session_state:
    st.session_state.graph, st.session_state.incidents = reason()

incidents = st.session_state.incidents
active_alerts = [*ALERTS, *st.session_state.injected_alerts]
critical_count = sum(i["severity"] == "Critical" for i in incidents)
compromised_assets = {
    asset for incident in incidents for asset in incident["compromised"]
}

with st.sidebar:
    st.markdown("### ◉  NIGHTWATCH")
    st.caption("KRR INCIDENT CONSOLE  ·  SYNTHETIC SCENARIO")
    st.markdown("---")
    st.markdown("#### SCENARIO INPUT")
    st.caption("Inject an alert to recalculate campaign evidence and reasoning.")
    at_limit = len(st.session_state.injected_alerts) >= 100
    with st.form("alert_form", clear_on_submit=False):
        technique = st.selectbox("ATT&CK technique", sorted(TECHNIQUES))
        asset = st.selectbox("Affected asset", sorted(ASSETS))
        inject = st.form_submit_button(
            "＋  INJECT ALERT",
            type="primary",
            width="stretch",
            disabled=at_limit,
        )
    if inject:
        alert_id = f"I{len(st.session_state.injected_alerts) + 1}"
        st.session_state.injected_alerts.append((alert_id, technique, asset))
        st.session_state.graph, st.session_state.incidents = reason(
            st.session_state.injected_alerts
        )
        st.rerun()
    if at_limit:
        st.warning("Alert limit reached. Reset the scenario before adding more.")
    if st.button("↺  RESET SCENARIO", width="stretch"):
        st.session_state.injected_alerts = []
        st.session_state.graph, st.session_state.incidents = reason()
        st.session_state.pop("query_results", None)
        st.session_state.pop("last_query", None)
        st.rerun()
    st.markdown("---")
    with st.expander(f"ALERT STREAM  ·  {len(active_alerts)}", expanded=False):
        for alert_id, tech, alert_asset in active_alerts:
            st.markdown(f"`{alert_id}`  ·  `{tech}`  ·  {alert_asset}")

st.markdown(
    """
    <div class="topbar">
      <div class="brand">NIGHTWATCH <small>KNOWLEDGE REASONING SYSTEM</small></div>
      <div class="sys-state"><span class="live-dot">●</span>&nbsp; INFERENCE ENGINE READY</div>
    </div>
    <div class="hero">
      <div>
        <div class="hero-kicker">CYBER DEFENSE · OWL-RL · RULE-BASED CORRELATION</div>
        <h1>INCIDENT COMMAND CENTER</h1>
        <p>Correlate synthetic security alerts, map multi-stage campaigns, and inspect
        the evidence and reasoning behind every inferred incident.</p>
      </div>
      <div class="hero-mark" aria-hidden="true">⌁</div>
    </div>
    <div class="disclaimer">
      EDUCATIONAL SIMULATION · All campaigns, alerts, assets and actor attributions are synthetic.
      Never enter real incident or personal data.
    </div>
    """,
    unsafe_allow_html=True,
)

metrics = st.columns(4)
for column, label, value, help_text in (
    (metrics[0], "INCIDENTS", len(incidents), "Campaigns meeting the multi-tactic rule"),
    (metrics[1], "CRITICAL", critical_count, "Incidents with Critical severity"),
    (metrics[2], "COMPROMISED ASSETS", len(compromised_assets), "Distinct evidence-linked assets"),
    (metrics[3], "ACTIVE ALERTS", len(active_alerts), "Baseline and injected synthetic alerts"),
):
    column.metric(label, value, help=help_text)

reasoning_tab, queries_tab, ontology_tab = st.tabs(
    ["◈  COMMAND CENTER", "⌕  SPARQL / QUERIES", "◎  KNOWLEDGE MODEL"]
)

with reasoning_tab:
    radar_column, feed_column = st.columns([1.65, 1], gap="medium")
    with radar_column:
        st.markdown('<div class="panel-title">CORRELATION RADAR</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="panel-subtitle">Campaign-to-evidence overview · derived from the current knowledge graph</div>',
            unsafe_allow_html=True,
        )
        positions = [(112, 72), (590, 72), (112, 226), (590, 226)]
        svg_parts = [
            '<div class="radar-wrap"><svg class="radar-svg" viewBox="0 0 700 345" role="img" aria-label="Campaign correlation graph">',
            '<circle class="radar-ring radar-orbit" cx="350" cy="158" r="52"/>',
            '<circle class="radar-ring radar-orbit radar-orbit-2" cx="350" cy="158" r="94"/>',
            '<circle class="radar-ring radar-orbit radar-orbit-3" cx="350" cy="158" r="137"/>',
            '<line class="radar-spoke" x1="350" y1="15" x2="350" y2="301"/>',
            '<line class="radar-spoke" x1="15" y1="158" x2="685" y2="158"/>',
            '<defs><linearGradient id="radar-beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#52eaff" stop-opacity=".02"/><stop offset="100%" stop-color="#52eaff" stop-opacity=".24"/></linearGradient></defs>',
            '<g class="radar-sweep"><path d="M350 158 L350 21 A137 137 0 0 1 397 29 Z" fill="url(#radar-beam)"/><line x1="350" y1="158" x2="350" y2="21" stroke="#52eaff" stroke-opacity=".62" stroke-width="1"/></g>',
        ]
        displayed_incidents = incidents[:4]
        for index, incident in enumerate(displayed_incidents):
            x, y = positions[index]
            campaign = html.escape(incident["campaign"])
            severity = html.escape(incident["severity"].upper())
            svg_parts.append(
                f'<line class="radar-link" x1="350" y1="158" x2="{x}" y2="{y}"/>'
                f'<circle class="radar-node {"radar-node-critical" if incident["severity"] == "Critical" else ""}" cx="{x}" cy="{y}" r="15"/>'
                f'<circle class="radar-node" cx="{x}" cy="{y}" r="4"/>'
                f'<text class="radar-text" text-anchor="middle" x="{x}" y="{y + 31}">{campaign}</text>'
                f'<text class="radar-small" text-anchor="middle" x="{x}" y="{y + 44}">{severity} · {len(incident["evidence"])} EVIDENCE</text>'
            )
        svg_parts.extend(
            [
                '<circle class="radar-core" cx="350" cy="158" r="31"/>',
                '<circle class="radar-ring" cx="350" cy="158" r="39"/>',
                '<text class="radar-center" text-anchor="middle" x="350" y="155">OWL-RL</text>',
                '<text class="radar-small" text-anchor="middle" x="350" y="170">REASONER</text>',
                '</svg></div>',
            ]
        )
        st.markdown("".join(svg_parts), unsafe_allow_html=True)
        st.markdown(
            '<div class="panel-subtitle" style="margin-top:.55rem">Center: OWL-RL reasoning engine · nodes: inferred campaigns · links: campaign-correlation overview</div>',
            unsafe_allow_html=True,
        )

    with feed_column:
        st.markdown('<div class="panel-title">INCIDENT QUEUE</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="panel-subtitle"><span class="live-dot">●</span> &nbsp;{len(incidents)} correlated campaigns in this synthetic run</div>',
            unsafe_allow_html=True,
        )
        if not incidents:
            st.info("No campaign currently meets the multi-tactic evidence threshold.")
        for incident in incidents:
            severity_class = (
                "badge-critical" if incident["severity"] == "Critical" else "badge-high"
            )
            st.markdown(
                f"""
                <div class="incident-row">
                  <div><div class="incident-name">{html.escape(incident['campaign'])}</div>
                  <div class="incident-meta">{len(incident['evidence'])} evidence alerts · {len(incident['compromised'])} affected assets</div></div>
                  <span class="{severity_class}">{html.escape(incident['severity'].upper())}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown('<div class="panel-title" style="margin-top:1.2rem">RECENT SYNTHETIC SIGNALS</div>', unsafe_allow_html=True)
        for alert_id, tech, alert_asset in active_alerts[-5:][::-1]:
            st.markdown(
                f"""
                <div class="feed-row">
                  <span class="feed-id">{html.escape(alert_id)}</span>
                  <span class="feed-main">{html.escape(alert_asset)}
                    <span class="feed-sub">ATT&CK technique {html.escape(tech)}</span></span>
                  <span class="feed-tag">SIMULATED</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("---")
    st.markdown('<div class="panel-title">EVIDENCE & REASONING TRACE</div>', unsafe_allow_html=True)
    if incidents:
        selected_campaign = st.selectbox(
            "Select campaign",
            [incident["campaign"] for incident in incidents],
            format_func=lambda campaign: next(
                f"{campaign}  //  {incident['severity'].upper()}"
                for incident in incidents
                if incident["campaign"] == campaign
            ),
            label_visibility="collapsed",
        )
        incident = next(i for i in incidents if i["campaign"] == selected_campaign)
        details, proof = st.columns([1, 1.25], gap="large")
        with details:
            with st.container(border=True):
                for label, value in (
                    ("ATTRIBUTED ACTOR · SYNTHETIC PROFILE", ", ".join(incident["actors"]) or "Unknown"),
                    ("MATCHED ALERTS", ", ".join(incident["evidence"]) or "None"),
                    ("COMPROMISED ASSETS", ", ".join(incident["compromised"]) or "None"),
                    ("BLAST RADIUS · CONNECTED ASSETS", ", ".join(incident["blast_radius"]) or "None"),
                    ("RECOMMENDED CONTAINMENT", ", ".join(incident["actions"]) or "None"),
                ):
                    st.markdown(
                        f'<div class="fact-label">{html.escape(label)}</div><div class="fact-value">{html.escape(value)}</div>',
                        unsafe_allow_html=True,
                    )
        with proof:
            with st.expander("VIEW ORDERED RULE PROOF", expanded=True):
                for step in incident["proof_trace"]:
                    st.markdown(
                        f"""
                        <div class="proof-step">
                          <div class="proof-rule">{step['step']:02d} · {html.escape(step['rule'])}</div>
                          <div class="proof-copy"><b>PREMISES</b> · {html.escape('; '.join(step['premises']))}</div>
                          <div class="proof-copy"><b>INFERENCE</b> · {html.escape(step['conclusion'])}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
    else:
        st.info("There is no reasoning trace until alerts match a campaign across at least two tactics.")

with queries_tab:
    st.markdown('<div class="panel-title">SPARQL QUERY WORKBENCH</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="panel-subtitle">Inspect and run the six read-only competency queries against the inferred graph.</div>',
        unsafe_allow_html=True,
    )
    query_key = st.selectbox("Competency question", list(QUERIES))
    st.code(QUERIES[query_key], language="sparql")
    if st.button("▶  EXECUTE QUERY", type="primary"):
        st.session_state.query_results = run(st.session_state.graph, query_key)
        st.session_state.last_query = query_key
    if "query_results" in st.session_state:
        st.markdown(f"#### QUERY OUTPUT · `{st.session_state.last_query}`")
        if st.session_state.query_results:
            st.dataframe(st.session_state.query_results, width="stretch")
        else:
            st.info("Query completed; no matching rows.")

with ontology_tab:
    st.markdown('<div class="panel-title">OWL KNOWLEDGE MODEL</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="panel-subtitle">Ontology structure and RDF graph metrics for this project.</div>',
        unsafe_allow_html=True,
    )
    ontology_summary = ontology_metrics()
    ontology_columns = st.columns(4)
    for column, key in zip(
        ontology_columns,
        ("classes", "object_properties", "datatype_properties", "asserted_triples"),
    ):
        column.metric(key.replace("_", " ").upper(), ontology_summary[key])
    with st.expander("FULL ONTOLOGY METRICS"):
        st.json(ontology_summary)
    with st.expander("OWL SOURCE · TURTLE"):
        st.code(ONTOLOGY.read_text(encoding="utf-8"), language="turtle")
