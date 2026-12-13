from src.reasoner import consistency_errors, ontology_metrics, reason
from src.sparql_queries import QUERIES, run


def heading(text):
    print(f"\n{text}\n{'=' * len(text)}")


def main():
    heading("Ontology metrics")
    for key, value in ontology_metrics().items():
        print(f"{key.replace('_', ' '):24}{value}")
    graph, incidents = reason()
    print(f"{'consistency errors':24}{len(consistency_errors(graph))}")

    for i in incidents:
        heading(f"{i['incident']} [{i['severity']}] - {', '.join(i['actors'])}")
        print("Compromised: ", ", ".join(i["compromised"]))
        print("Blast radius:", ", ".join(i["blast_radius"]) or "none")
        print("Containment: ", ", ".join(i["actions"]))
        print("Proof trace:")
        for s in i["proof_trace"]:
            print(f"  {s['step']:>2}. {s['rule']}: {s['conclusion']}")
            print(f"      given {'; '.join(s['premises'])}")

    for key in QUERIES:
        heading(f"SPARQL: {key}")
        for row in run(graph, key):
            print("  " + " | ".join(f"{k}={v}" for k, v in row.items()))


if __name__ == "__main__":
    main()
