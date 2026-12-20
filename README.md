# Cybersecurity Incident Reasoning System

An ontology-driven system that correlates security alerts into multi-stage incidents, aligned with MITRE ATT&CK technique and tactic IDs. All scenarios, assets and actor attributions are synthetic.

## Problem statement

Given a knowledge base K = (T, A), where T is the OWL 2 ontology and A holds assets, vulnerabilities, campaign profiles and alerts, find for each campaign c the evidence set E(c) = {alerts whose technique c uses, on an asset c targets}. Declare an incident when E(c) spans at least two ATT&CK tactics, and derive its compromised assets, blast radius, severity, containment actions and an ordered proof. Alerts outside every E(c) must create no incident.

## Intended users and objectives

This educational prototype is intended for KRR students and instructors who
want to inspect how structured security knowledge, OWL entailment, explicit
rules, and SPARQL queries work together. Its objectives are to correlate
synthetic alerts into multi-tactic incidents, show the inferred impact and
containment recommendations, and explain each conclusion with a proof trace.
It is not a production security monitoring or automated response system.

## Knowledge-base scope

The reproducible synthetic scenario contains 3 campaign profiles, 10 ATT&CK
techniques, 8 tactics, 11 assets, 3 vulnerabilities, and 9 baseline alerts.
It also includes OWL class/property definitions and connected-asset facts.
Campaign and actor names are scenario labels, not verified real-world
attributions; no real security telemetry or personal data is included.

## STIX 2.1 and ATT&CK alignment

Classes and relationships carry `:stixType` annotations, and techniques and tactics carry ATT&CK IDs in `:mitreId`. This is a vocabulary mapping; the project does not import or export STIX bundles.

## Ontology

```mermaid
classDiagram
    Asset <|-- CriticalAsset
    Campaign --> ThreatActor : attributedTo
    Campaign --> AttackTechnique : usesTechnique
    Campaign --> Asset : targetsAsset
    AttackTechnique --> Tactic : belongsToTactic
    AttackTechnique --> Vulnerability : exploits
    AttackTechnique --> SecurityAlert : triggersAlert
    AttackTechnique --> ContainmentAction : mitigatedBy
    Vulnerability --> ContainmentAction : mitigatedBy
    Asset --> Vulnerability : hasVulnerability
    Asset --> Asset : connectsTo
    SecurityAlert --> Asset : onAsset
    InferredIncident --> Campaign : attributedCampaign
    InferredIncident --> SecurityAlert : hasEvidence
    InferredIncident --> Asset : compromisesAsset / atRiskAsset
    InferredIncident --> ContainmentAction : recommendsAction
    class Vulnerability { decimal cvssScore }
    class InferredIncident { string hasSeverity }
```

## Ontology metrics

| Metric | Value |
|---|---|
| classes | 10 |
| object properties | 15 |
| datatype properties | 3 |
| disjoint classes | 9 |
| domain axioms | 17 |
| range axioms | 18 |
| asserted triples | 246 |
| triples after closure | 735 |

## Competency questions

| Question | Query key |
|---|---|
| Which incidents exist, who is behind them and how severe are they? | `incidents` |
| Which critical assets are compromised? | `compromised_critical_assets` |
| How many tactics does each campaign cover, with which techniques? | `campaign_tactics` |
| Which targeted assets expose an exploitable CVSS 9.0+ vulnerability? | `high_cvss_exposure` |
| What containment actions apply to each incident, and what do they address? | `containment_plan` |
| Which assets are reachable next, and are they critical? | `blast_radius` |

## Reasoning

OWL-RL closure runs first, then forward-chaining rules:

1. An alert is evidence when a campaign uses its technique and targets its asset.
2. Evidence spanning at least two tactics creates an incident.
3. Assets with evidence alerts are treated as compromised.
4. A technique exploiting a vulnerability present on the asset records likely exploitation.
5. Severity is Critical for a critical asset or CVSS of 9.0 or higher, otherwise High.
6. Blast radius is every asset reachable through `connectsTo`.
7. Containment comes from `mitigatedBy`.

The graph is rebuilt on every alert injection, so no stale inferences remain.


## Setup and run

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -v
python -m src.cli_demo
python -m src.evaluation
uvicorn app.api:app --host 127.0.0.1 --port 8000
# Alternatively, run the Streamlit dashboard:
streamlit run streamlit_app.py
```

The evaluation command prints each test scenario's input, expected result,
actual result, and pass status as JSON. Open `http://127.0.0.1:8000/` to use
the web application.

The evaluation summary reports results on this small, predefined synthetic
test suite; it is not a measured real-world detection-accuracy score.

## Online demo from GitHub

The repository includes both the FastAPI app (`app/api.py`) and a Streamlit
entrypoint (`streamlit_app.py`). For a hosted dashboard without installing
anything on your laptop, deploy the Streamlit app through Streamlit Community
Cloud:

1. Sign in to Streamlit Community Cloud with GitHub.
2. Create an app and select this repository, the `main` branch, and
   `streamlit_app.py` as the entrypoint.
3. Deploy and open the `streamlit.app` URL provided by the service.

All dependencies, including Streamlit, are listed in `requirements.txt`. The
FastAPI app can still be run locally using the commands above. The hosted app
is an unauthenticated classroom demo with synthetic data only. Do not add real
incident data, credentials, or personal information. Injected alerts are held
in session memory and are not persistent.

## Limitations

Correlation ignores alert timing and order. Blast radius is plain network reachability.
