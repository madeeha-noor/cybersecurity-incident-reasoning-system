import json

from fastapi import HTTPException
from rdflib import RDF

from app import api
from src.build_kg import EX, add_alert, build_graph
from src.reasoner import apply_closure, consistency_errors, infer_incident, reason
from src.sparql_queries import run


def _record(case, input_value, expected, actual):
    return {
        "case": case,
        "input": input_value,
        "expected": expected,
        "actual": actual,
        "passed": actual == expected,
    }


def evaluate():
    graph, incidents = reason()
    campaign_names = sorted(incident["campaign"] for incident in incidents)
    evidence = sorted({alert for incident in incidents for alert in incident["evidence"]})

    single_tactic_graph = build_graph()
    single_tactic_graph.remove((EX.A2, None, None))
    single_tactic_graph.remove((None, EX.triggersAlert, EX.A2))
    apply_closure(single_tactic_graph)
    single_tactic_result = infer_incident(single_tactic_graph, EX.NightHarbor)

    same_tactic_graph = build_graph()
    same_tactic_graph.remove((EX.A2, None, None))
    same_tactic_graph.remove((None, EX.triggersAlert, EX.A2))
    add_alert(same_tactic_graph, "I1", "T1078", "HRWorkstation")
    apply_closure(same_tactic_graph)
    same_tactic_result = infer_incident(same_tactic_graph, EX.NightHarbor)

    injected_incidents = reason([("I1", "T1486", "CustomerDB")])[1]
    injected_iron_ledger = next(i for i in injected_incidents if i["campaign"] == "IronLedger")

    conflict_graph = build_graph()
    conflict_graph.add((EX.WebServer, RDF.type, EX.ThreatActor))
    conflicts = consistency_errors(apply_closure(conflict_graph))

    checks = [
        _record(
            "Baseline campaign correlation",
            "Run the supplied alerts against all campaigns",
            ["ColdSettlement", "IronLedger", "NightHarbor"],
            campaign_names,
        ),
        _record(
            "Unmatched alerts excluded",
            "Check evidence used by baseline incidents",
            ["A1", "A2", "A3", "A4", "A5", "A6"],
            evidence,
        ),
        _record(
            "Single tactic does not create an incident",
            "Remove A2 from NightHarbor evidence",
            "No incident",
            "Incident" if single_tactic_result else "No incident",
        ),
        _record(
            "Two alerts from one tactic do not create an incident",
            "Replace A2 with T1078 on HRWorkstation",
            "No incident",
            "Incident" if same_tactic_result else "No incident",
        ),
        _record(
            "Matching injected alert updates compromise result",
            "Inject T1486 on CustomerDB",
            True,
            "CustomerDB" in injected_iron_ledger["compromised"],
        ),
        _record(
            "Saved incident query returns all incidents",
            "Run the incidents SPARQL query",
            3,
            len(run(graph, "incidents")),
        ),
        _record(
            "Contradictory ontology types are detected",
            "Assert WebServer as both Asset and ThreatActor",
            True,
            bool(conflicts),
        ),
    ]

    for label, technique, asset in (
        ("Unknown asset is rejected", "T1190", "UnknownAsset"),
        ("Unknown technique is rejected", "UnknownTechnique", "WebServer"),
    ):
        try:
            api.inject(api.Alert(technique=technique, asset=asset))
        except HTTPException as exc:
            actual_status = exc.status_code
        else:
            actual_status = 200
        checks.append(
            _record(label, f"POST /api/alerts: {technique}, {asset}", 422, actual_status)
        )

    try:
        api.sparql(api.Query(query="not sparql"))
    except HTTPException as exc:
        actual_status = exc.status_code
    else:
        actual_status = 200
    checks.append(
        _record(
            "Invalid SPARQL is rejected",
            "POST /api/sparql: not sparql",
            400,
            actual_status,
        )
    )
    return checks


def main():
    results = evaluate()
    print(json.dumps(results, indent=2))
    passed = sum(result["passed"] for result in results)
    print(f"\nEvaluation: {passed}/{len(results)} passed")
    if passed != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
