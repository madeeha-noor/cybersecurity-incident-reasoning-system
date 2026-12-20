import pytest
from fastapi import HTTPException
from rdflib import OWL, RDF

from app import api
from src.build_kg import EX, add_alert, build_graph
from src.reasoner import apply_closure, consistency_errors, reason
from src.sparql_queries import QUERIES, run
from src.evaluation import evaluate


@pytest.fixture(scope="module")
def result():
    return reason()


def by_campaign(incidents):
    return {i["campaign"]: i for i in incidents}


def test_ontology_classes_and_consistency(result):
    g = result[0]
    for cls in ("ThreatActor", "Campaign", "AttackTechnique", "Tactic", "Vulnerability", "Asset",
                "CriticalAsset", "SecurityAlert", "InferredIncident", "ContainmentAction"):
        assert (EX[cls], RDF.type, OWL.Class) in g
    assert consistency_errors(g) == []


def test_disjointness_violation_detected():
    g = build_graph()
    g.add((EX.WebServer, RDF.type, EX.ThreatActor))
    errors = consistency_errors(apply_closure(g))
    assert errors
    assert any("WebServer" in err and "Disjoint class conflict" in err for err in errors)


def test_critical_asset_inferred_as_asset(result):
    assert (EX.CustomerDB, RDF.type, EX.Asset) in result[0]


def test_three_incidents_with_blast_radius(result):
    incidents = by_campaign(result[1])
    assert set(incidents) == {"NightHarbor", "IronLedger", "ColdSettlement"}
    assert incidents["NightHarbor"]["blast_radius"] == ["BackupServer"]
    assert incidents["IronLedger"]["blast_radius"] == ["CustomerDB"]
    assert incidents["ColdSettlement"]["blast_radius"] == ["LedgerDB"]
    assert all(i["severity"] == "Critical" for i in incidents.values())


def test_proof_trace_is_ordered(result):
    for incident in result[1]:
        steps = incident["proof_trace"]
        assert [s["step"] for s in steps] == list(range(1, len(steps) + 1))
        assert any(s["rule"].startswith("R4") for s in steps)


def test_benign_alerts_excluded(result):
    used = {a for i in result[1] for a in i["evidence"]}
    assert used == {"A1", "A2", "A3", "A4", "A5", "A6"}


def test_single_stage_is_not_an_incident():
    g = apply_closure(build_graph())
    g.remove((EX.A2, None, None))
    g.remove((None, EX.triggersAlert, EX.A2))
    from src.reasoner import infer_incident
    assert infer_incident(g, EX.NightHarbor) is None


def test_two_alerts_from_the_same_tactic_are_not_an_incident():
    g = build_graph()
    g.remove((EX.A2, None, None))
    g.remove((None, EX.triggersAlert, EX.A2))
    add_alert(g, "I1", "T1078", "HRWorkstation")
    apply_closure(g)

    from src.reasoner import infer_incident
    assert infer_incident(g, EX.NightHarbor) is None


def test_injected_alert_extends_incident():
    incidents = by_campaign(reason([("I1", "T1486", "CustomerDB")])[1])
    assert "CustomerDB" in incidents["IronLedger"]["compromised"]


@pytest.mark.parametrize("key", QUERIES)
def test_queries_return_rows(result, key):
    assert run(result[0], key)


def test_query_answers(result):
    assert len(run(result[0], "incidents")) == 3
    assert {r["vuln"] for r in run(result[0], "high_cvss_exposure")} == {"CVE-2021-44228", "CVE-2023-4966"}


@pytest.mark.parametrize("query", [
    "SELECT * WHERE { SERVICE <http://example.com/s> { ?s ?p ?o } }",
    "SELECT * FROM <http://example.com/g> WHERE { ?s ?p ?o }",
    "CONSTRUCT WHERE { ?s ?p ?o }",
    "not sparql",
])
def test_unsafe_queries_rejected(query):
    with pytest.raises(HTTPException):
        api.sparql(api.Query(query=query))


@pytest.mark.parametrize("technique,asset", [
    ("T1190", "Nope"),
    ("Nope", "WebServer"),
])
def test_api_rejects_unknown_alert_values(technique, asset):
    with pytest.raises(HTTPException):
        api.inject(api.Alert(technique=technique, asset=asset))


def test_domain_range_entailments():
    g = build_graph()
    g.add((EX.X, EX.onAsset, EX.Y))
    apply_closure(g)
    assert (EX.X, RDF.type, EX.SecurityAlert) in g
    assert (EX.Y, RDF.type, EX.Asset) in g


def test_stix_and_attack_mapping():
    g = build_graph()
    assert str(g.value(EX.AttackTechnique, EX.stixType)) == "attack-pattern"
    assert str(g.value(EX.InitialAccess, EX.mitreId)) == "TA0001"


def test_blast_radius_query_matches_rules(result):
    from_query = {(r["incident"], r["asset"]) for r in run(result[0], "blast_radius")}
    from_rules = {(i["incident"], a) for i in result[1] for a in i["blast_radius"]}
    assert from_query == from_rules


def test_ontology_endpoint():
    assert api.ontology()["metrics"]["disjoint_classes"] == 9


def test_evaluation_report_has_only_passing_cases():
    results = evaluate()
    assert results
    assert all(result["passed"] for result in results)
