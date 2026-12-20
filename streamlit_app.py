import html

import streamlit as st

from src.build_kg import ALERTS, ASSETS, ONTOLOGY, TECHNIQUES
from src.reasoner import ontology_metrics, reason
from src.sparql_queries import QUERIES, run


st.set_page_config(
    page_title="Sentinel | Incident Reasoning",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container {max-width: 1540px; padding-top: 2rem; padding-bottom: 3rem}
    [data-testid="stSidebar"] {border-right: 1px solid rgba(148,163,184,.15)}
    [data-testid="stMetric"] {
      background: linear-gradient(145deg, rgba(20,35,54,.96), rgba(13,25,41,.96));
      border: 1px solid rgba(148,163,184,.16); border-radius: 14px;
      padding: 18px 20px; min-height: 112px
    }
    [data-testid="stMetricLabel"] p {
      color: #9db0c7; font-size: .79rem; text-transform: uppercase;
      letter-spacing: .09em
    }
    [data-testid="stMetricValue"] {color: #f0f6fc; font-weight: 700}
    .hero {
      background: radial-gradient(ellipse at 85% 0%, rgba(35,183,170,.18), transparent 38%),
                  linear-gradient(115deg, #10243a 0%, #0b1626 72%);
      border: 1px solid rgba(80,210,195,.24); border-radius: 20px;
      padding: 27px 32px; margin: 0 0 23px
    }
    .eyebrow {
      color: #59d8c6; font-size: .76rem; font-weight: 700;
      letter-spacing: .16em; text-transform: uppercase; margin-bottom: 9px
    }
    .hero h1 {font-size: clamp(1.7rem, 3vw, 2.45rem); margin: 0; color: #f2f7fc}
    .hero p {color: #a9bacb; margin: 9px 0 0; max-width: 780px}
    .section-heading {margin: 1.15rem 0 .25rem; font-weight: 650}
    .muted {color: #94a8bd; font-size: .9rem}
    .risk-critical {color: #ff8291; font-weight: 700}
    .risk-high {color: #ffcc78; font-weight: 700}
    .fact-label {color: #91a7bd; font-size: .76rem; text-transform: uppercase;
      letter-spacing: .08em; margin-bottom: .28rem}
    .fact-value {font-size: .96rem; color: #e8f0f8; line-height: 1.55;
      overflow-wrap: anywhere}
    .proof-step {border-left: 2px solid #35c7b5; padding: 2px 0 8px 13px;
      margin: 4px 0 9px}
    .proof-rule {color: #6de0ce; font-weight: 700}
    .proof-copy {color: #b7c5d4; font-size: .88rem; line-height: 1.5}
    div[data-testid="stExpander"] {
      border: 1px solid rgba(148,163,184,.2); border-radius: 13px;
      background: rgba(15,27,43,.62)
    }
    div[data-testid="stButton"] > button,
    div[data-testid="stFormSubmitButton"] > button {
      border-radius: 9px; font-weight: 650; min-height: 2.8rem
    }
    div[data-testid="stButton"] > button[kind="primary"],
    div[data-testid="stFormSubmitButton"] > button[kind="primary"] {
      background: linear-gradient(100deg, #18a999, #0d8c9a);
      border: 0; color: #f5fffe
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
      <div class="eyebrow">Knowledge graph · OWL-RL · Explainable inference</div>
      <h1>Cybersecurity Incident Reasoning</h1>
      <p>Correlate synthetic alerts into multi-stage incidents and inspect the
      evidence, blast radius, containment guidance, and reasoning behind each result.</p>
    </div>
    """,
    unsafe_allow_html=True,
)
st.caption(
    "Classroom prototype only. Campaigns, assets, alerts, and actor attributions "
    "are synthetic. Do not enter real incident or personal data."
)

if "injected_alerts" not in st.session_state:
    st.session_state.injected_alerts = []
if "graph" not in st.session_state:
    st.session_state.graph, st.session_state.incidents = reason()

with st.sidebar:
    st.markdown("### 🛡️ Scenario controls")
    st.caption("Add a synthetic alert and rerun the reasoning rules.")
    at_limit = len(st.session_state.injected_alerts) >= 100
    with st.form("alert_form", clear_on_submit=False):
        technique = st.selectbox("ATT&CK technique", sorted(TECHNIQUES))
        asset = st.selectbox("Affected asset", sorted(ASSETS))
        inject = st.form_submit_button(
            "＋  Inject alert",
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
    if st.button("↺  Reset to baseline", width="stretch"):
        st.session_state.injected_alerts = []
        st.session_state.graph, st.session_state.incidents = reason()
        st.session_state.pop("query_results", None)
        st.session_state.pop("last_query", None)
        st.rerun()

    active_alerts = [*ALERTS, *st.session_state.injected_alerts]
    with st.expander(f"Active alerts · {len(active_alerts)}", expanded=False):
        for alert_id, tech, alert_asset in active_alerts:
            st.markdown(f"`{alert_id}` · `{tech}` · {alert_asset}")

incidents = st.session_state.incidents
critical_count = sum(i["severity"] == "Critical" for i in incidents)
compromised_assets = {
    asset for incident in incidents for asset in incident["compromised"]
}

metric_columns = st.columns(4)
for column, label, value, help_text in (
    (metric_columns[0], "Inferred incidents", len(incidents), "Campaigns meeting the two-tactic rule"),
    (metric_columns[1], "Critical severity", critical_count, "Incidents marked Critical"),
    (metric_columns[2], "Compromised assets", len(compromised_assets), "Distinct assets with matching evidence"),
    (metric_columns[3], "Alerts in scenario", len(active_alerts), "Baseline plus injected synthetic alerts"),
):
    column.metric(label, value, help=help_text)

reasoning_tab, queries_tab, ontology_tab = st.tabs(
    ["◈  Incident analysis", "⌕  SPARQL workbench", "◎  Knowledge model"]
)

with reasoning_tab:
    left, right = st.columns([1.2, 2.1], gap="large")
    with left:
        st.markdown("### Incident overview")
        st.markdown(
            '<p class="muted">Each incident requires evidence across at least two distinct ATT&CK tactics.</p>',
            unsafe_allow_html=True,
        )
        if not incidents:
            st.info("No incidents match the current alerts. Try a different synthetic alert.")
        for incident in incidents:
            severity_class = (
                "risk-critical" if incident["severity"] == "Critical" else "risk-high"
            )
            st.markdown(
                f"**{incident['campaign']}**  ·  "
                f"<span class='{severity_class}'>{incident['severity']}</span>",
                unsafe_allow_html=True,
            )
            st.caption(
                f"{len(incident['evidence'])} evidence alerts · "
                f"{len(incident['compromised'])} compromised assets"
            )

    with right:
        st.markdown("### Evidence & reasoning")
        if incidents:
            selected_campaign = st.selectbox(
                "Select an incident",
                [i["campaign"] for i in incidents],
                format_func=lambda campaign: next(
                    f"{campaign}  ·  {next(i['severity'] for i in incidents if i['campaign'] == campaign)}"
                    for i in incidents
                    if i["campaign"] == campaign
                ),
                label_visibility="collapsed",
            )
            incident = next(i for i in incidents if i["campaign"] == selected_campaign)

            actor_text = html.escape(", ".join(incident["actors"]) or "Unknown")
            evidence_text = html.escape(", ".join(incident["evidence"]) or "None")
            compromised_text = html.escape(", ".join(incident["compromised"]) or "None")
            radius_text = html.escape(", ".join(incident["blast_radius"]) or "None")
            action_text = html.escape(", ".join(incident["actions"]) or "None")
            st.markdown(
                f"""
                <div class="fact-label">Attributed actor</div>
                <div class="fact-value">{actor_text}</div>
                <br>
                <div class="fact-label">Evidence alerts</div>
                <div class="fact-value">{evidence_text}</div>
                <br>
                <div class="fact-label">Compromised assets</div>
                <div class="fact-value">{compromised_text}</div>
                <br>
                <div class="fact-label">Blast radius · reachable assets</div>
                <div class="fact-value">{radius_text}</div>
                <br>
                <div class="fact-label">Recommended containment</div>
                <div class="fact-value">{action_text}</div>
                """,
                unsafe_allow_html=True,
            )
            with st.expander("Show ordered proof trace", expanded=True):
                for step in incident["proof_trace"]:
                    rule = html.escape(step["rule"])
                    premises = html.escape("; ".join(step["premises"]))
                    conclusion = html.escape(step["conclusion"])
                    st.markdown(
                        f"""
                        <div class="proof-step">
                          <div class="proof-rule">{step['step']:02d} · {rule}</div>
                          <div class="proof-copy"><b>Given:</b> {premises}</div>
                          <div class="proof-copy"><b>Therefore:</b> {conclusion}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

with queries_tab:
    st.markdown("### SPARQL workbench")
    st.markdown(
        '<p class="muted">Run one of the six read-only competency queries against the inferred knowledge graph.</p>',
        unsafe_allow_html=True,
    )
    query_key = st.selectbox("Competency query", list(QUERIES))
    st.code(QUERIES[query_key], language="sparql")
    if st.button("▶  Run query", type="primary"):
        st.session_state.query_results = run(st.session_state.graph, query_key)
        st.session_state.last_query = query_key
    if "query_results" in st.session_state:
        st.markdown(f"#### Results · `{st.session_state.last_query}`")
        if st.session_state.query_results:
            st.dataframe(st.session_state.query_results, width="stretch")
        else:
            st.info("The query returned no rows.")

with ontology_tab:
    st.markdown("### OWL knowledge model")
    st.markdown(
        '<p class="muted">Ontology metrics and the Turtle source used to build the graph.</p>',
        unsafe_allow_html=True,
    )
    metrics = ontology_metrics()
    metric_columns = st.columns(4)
    for column, key in zip(
        metric_columns,
        ("classes", "object_properties", "datatype_properties", "asserted_triples"),
    ):
        column.metric(key.replace("_", " ").title(), metrics[key])
    with st.expander("All ontology metrics"):
        st.json(metrics)
    with st.expander("View ontology source (Turtle)"):
        st.code(ONTOLOGY.read_text(encoding="utf-8"), language="turtle")
