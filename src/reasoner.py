from owlrl import DeductiveClosure, OWLRL_Semantics
from rdflib import Graph, Literal, OWL, RDF, RDFS, URIRef
from rdflib.collection import Collection

from src.build_kg import EX, ONTOLOGY, build_graph


def name(node):
    return str(node).split("#")[-1]


def apply_closure(g):
    DeductiveClosure(OWLRL_Semantics, axiomatic_triples=False, datatype_axioms=False).expand(g)
    return g


def consistency_errors(g):
    errors = []

    for s, p, o in g:
        pred = str(p)
        local = pred.rsplit("#", 1)[-1].rsplit("/", 1)[-1].lower()

        if pred.endswith("agent-ont#error"):
            errors.append(str(o))
        elif local in {"error", "inconsistency", "inconsistent", "contradiction"}:
            errors.append(f"Reasoning error on {name(s)} via {name(p)}: {o}")

    for inst in g.subjects(RDF.type, OWL.Nothing):
        errors.append(f"{name(inst)} inferred as owl:Nothing")

    disjoint_sets = []

    for node in g.subjects(RDF.type, OWL.AllDisjointClasses):
        members = next(g.objects(node, OWL.members), None)
        if members is not None:
            disjoint_sets.append(list(Collection(g, members)))

    for a, b in g.subject_objects(OWL.disjointWith):
        disjoint_sets.append([a, b])

    seen_pairs = set()

    for group in disjoint_sets:
        for i, c1 in enumerate(group):
            for c2 in group[i + 1:]:
                pair = tuple(sorted((str(c1), str(c2))))
                if pair in seen_pairs:
                    continue
                seen_pairs.add(pair)

                overlap = sorted({
                    name(s)
                    for s in g.subjects(RDF.type, c1)
                    if (s, RDF.type, c2) in g
                })

                if overlap:
                    errors.append(
                        f"Disjoint class conflict ({name(c1)} vs {name(c2)}): {', '.join(overlap)}"
                    )

    return sorted(set(errors))


def ontology_metrics():
    base = Graph().parse(ONTOLOGY, format="turtle")
    full = build_graph()
    asserted = len(full)
    apply_closure(full)

    def count(kind):
        return len({s for s in base.subjects(RDF.type, kind) if isinstance(s, URIRef)})

    return {
        "classes": count(OWL.Class),
        "object_properties": count(OWL.ObjectProperty),
        "datatype_properties": count(OWL.DatatypeProperty),
        "disjoint_classes": len(list(Collection(base, next(base.objects(None, OWL.members))))),
        "domain_axioms": len(list(base.triples((None, RDFS.domain, None)))),
        "range_axioms": len(list(base.triples((None, RDFS.range, None)))),
        "asserted_triples": asserted,
        "triples_after_closure": len(full),
    }


def objects(g, s, p):
    return sorted((o for o in g.objects(s, p) if isinstance(o, URIRef)), key=str)


def reachable(g, start):
    seen, stack = set(), list(start)
    while stack:
        for nxt in objects(g, stack.pop(), EX.connectsTo):
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return seen - set(start)


def infer_incident(g, campaign):
    techniques = set(objects(g, campaign, EX.usesTechnique))
    targets = set(objects(g, campaign, EX.targetsAsset))
    evidence = sorted(
        (alert, tech, asset)
        for tech in techniques
        for alert in objects(g, tech, EX.triggersAlert)
        for asset in objects(g, alert, EX.onAsset)
        if asset in targets
    )
    tactics = {t for _, tech, _ in evidence for t in objects(g, tech, EX.belongsToTactic)}
    if len(tactics) < 2:
        return None

    trace = []

    def step(rule, premises, conclusion):
        trace.append({"step": len(trace) + 1, "rule": rule, "premises": premises, "conclusion": conclusion})

    for alert, tech, asset in evidence:
        step("R1 Alert match",
             [f"{name(tech)} triggersAlert {name(alert)}", f"{name(alert)} onAsset {name(asset)}",
              f"{name(campaign)} usesTechnique {name(tech)}", f"{name(campaign)} targetsAsset {name(asset)}"],
             f"{name(alert)} is evidence for {name(campaign)}")

    incident = EX[f"Incident_{name(campaign)}"]
    step("R2 Multi-stage correlation",
         [f"distinct tactics: {', '.join(sorted(map(name, tactics)))}", "threshold: 2"],
         f"{name(incident)} is an InferredIncident")

    compromised = sorted({asset for _, _, asset in evidence}, key=str)
    actions = set()
    scores = [0.0]
    for _, tech, asset in evidence:
        step("R3 Compromise", [f"evidence alert on {name(asset)}"],
             f"{name(incident)} compromisesAsset {name(asset)}")
        actions.update(objects(g, tech, EX.mitigatedBy))
        for vuln in set(objects(g, tech, EX.exploits)) & set(objects(g, asset, EX.hasVulnerability)):
            score = min(float(v) for v in g.objects(vuln, EX.cvssScore))
            scores.append(score)
            actions.update(objects(g, vuln, EX.mitigatedBy))
            step("R4 Exploitation",
                 [f"{name(tech)} exploits {name(vuln)}", f"{name(asset)} hasVulnerability {name(vuln)}",
                  f"cvssScore {score}"],
                 f"{name(vuln)} was likely exploited on {name(asset)}")

    critical = [a for a in compromised if (a, RDF.type, EX.CriticalAsset) in g]
    severity = "Critical" if critical or max(scores) >= 9 else "High"
    step("R5 Severity",
         [f"critical assets compromised: {', '.join(map(name, critical)) or 'none'}",
          f"max exploited CVSS: {max(scores)}"],
         f"{name(incident)} hasSeverity {severity}")

    at_risk = sorted(reachable(g, compromised), key=str)
    if at_risk:
        step("R6 Blast radius", [f"connectsTo paths from {', '.join(map(name, compromised))}"],
             f"at risk: {', '.join(map(name, at_risk))}")
    actions = sorted(actions, key=str)
    step("R7 Containment", ["mitigatedBy on observed techniques and exploited vulnerabilities"],
         f"recommend: {', '.join(map(name, actions))}")

    g.add((incident, RDF.type, EX.InferredIncident))
    g.add((incident, EX.attributedCampaign, campaign))
    g.add((incident, EX.hasSeverity, Literal(severity)))
    for prop, values in ((EX.hasEvidence, [e[0] for e in evidence]), (EX.compromisesAsset, compromised),
                         (EX.atRiskAsset, at_risk), (EX.recommendsAction, actions)):
        for value in values:
            g.add((incident, prop, value))

    return {
        "incident": name(incident), "campaign": name(campaign), "severity": severity,
        "actors": [name(a) for a in objects(g, campaign, EX.attributedTo)],
        "evidence": sorted({name(e[0]) for e in evidence}),
        "compromised": [name(a) for a in compromised],
        "blast_radius": [name(a) for a in at_risk],
        "actions": [name(a) for a in actions],
        "proof_trace": trace,
    }


def reason(extra_alerts=()):
    g = apply_closure(build_graph(extra_alerts))
    campaigns = sorted(g.subjects(RDF.type, EX.Campaign), key=str)
    incidents = [i for c in campaigns if (i := infer_incident(g, c))]
    return g, incidents


if __name__ == "__main__":
    import json
    print(json.dumps(reason()[1], indent=2))
