import streamlit as st

from src.build_kg import ALERTS, ASSETS, ONTOLOGY, TECHNIQUES
from src.reasoner import ontology_metrics, reason
from src.sparql_queries import QUERIES, run


st.set_page_config(page_title="Cybersecurity Incident Reasoning", layout="wide")
st.title("Cybersecurity Incident Reasoning System")
st.caption(
    "Educational KRR prototype. Alerts, assets, campaigns, and attributions "
    "are synthetic; do not enter real incident or personal data."
)

if "injected_alerts" not in st.session_state:
    st.session_state.injected_alerts = []
if "graph" not in st.session_state:
    st.session_state.graph, st.session_state.incidents = reason()

reasoning_tab, queries_tab, ontology_tab = st.tabs(
    ["Incident reasoning", "SPARQL queries", "Ontology"]
)

with reasoning_tab:
    controls, incident_results = st.columns([1, 2])
    with controls:
        st.subheader("Alert controls")
        technique = st.selectbox("Technique", sorted(TECHNIQUES))
        asset = st.selectbox("Asset", sorted(ASSETS))
        at_limit = len(st.session_state.injected_alerts) >= 100
        if st.button("Inject alert", disabled=at_limit):
            alert_id = f"I{len(st.session_state.injected_alerts) + 1}"
            st.session_state.injected_alerts.append((alert_id, technique, asset))
            st.session_state.graph, st.session_state.incidents = reason(
                st.session_state.injected_alerts
            )
        if at_limit:
            st.warning("Alert limit reached. Reset the scenario before adding more.")
        if st.button("Reset alerts"):
            st.session_state.injected_alerts = []
            st.session_state.graph, st.session_state.incidents = reason()
            st.session_state.pop("query_results", None)
            st.session_state.pop("last_query", None)

        st.markdown("**Active alerts**")
        for alert in [*ALERTS, *st.session_state.injected_alerts]:
            st.text(" · ".join(alert))

    with incident_results:
        st.subheader("Inferred incidents")
        if not st.session_state.incidents:
            st.info("No multi-tactic incidents match the current alerts.")
        for incident in st.session_state.incidents:
            with st.expander(
                f"{incident['campaign']} — {incident['severity']}",
                expanded=False,
            ):
                st.write(f"**Attributed actor:** {', '.join(incident['actors'])}")
                st.write(f"**Evidence alerts:** {', '.join(incident['evidence'])}")
                st.write(f"**Compromised assets:** {', '.join(incident['compromised'])}")
                st.write(f"**Blast radius:** {', '.join(incident['blast_radius']) or 'None'}")
                st.write(f"**Containment actions:** {', '.join(incident['actions']) or 'None'}")
                st.markdown("**Ordered reasoning proof**")
                for step in incident["proof_trace"]:
                    st.markdown(
                        f"{step['step']}. **{step['rule']}**  \n"
                        f"Given: {'; '.join(step['premises'])}  \n"
                        f"Therefore: {step['conclusion']}"
                    )

with queries_tab:
    st.subheader("Saved SPARQL queries")
    query_key = st.selectbox("Choose a query", list(QUERIES))
    st.code(QUERIES[query_key], language="sparql")
    if st.button("Run selected query"):
        st.session_state.query_results = run(st.session_state.graph, query_key)
        st.session_state.last_query = query_key
    if "query_results" in st.session_state:
        st.caption(f"Results from: {st.session_state.last_query}")
        if st.session_state.query_results:
            st.dataframe(st.session_state.query_results, use_container_width=True)
        else:
            st.info("The query returned no rows.")

with ontology_tab:
    st.subheader("Knowledge representation")
    st.json(ontology_metrics())
    st.caption("OWL ontology in Turtle format")
    st.code(ONTOLOGY.read_text(encoding="utf-8"), language="turtle")
