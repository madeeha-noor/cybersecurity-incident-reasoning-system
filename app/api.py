import re
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from rdflib.plugins.sparql import prepareQuery

from src.build_kg import ALERTS, ASSETS, ONTOLOGY, TECHNIQUES
from src.reasoner import ontology_metrics, reason
from src.sparql_queries import QUERIES, rows

app = FastAPI(title="Cybersecurity Incident Reasoning System")
INDEX = Path(__file__).parent / "static" / "index.html"
lock = Lock()
injected = []
graph, incidents = reason()


class Alert(BaseModel):
    technique: str
    asset: str


class Query(BaseModel):
    query: str


@app.get("/")
def index():
    return FileResponse(INDEX)


@app.get("/api/ontology")
def ontology():
    return {"metrics": ontology_metrics(), "turtle": ONTOLOGY.read_text()}


@app.get("/api/state")
def state():
    return {"incidents": incidents, "alerts": [*ALERTS, *injected], "techniques": sorted(TECHNIQUES),
            "assets": sorted(ASSETS), "queries": QUERIES}


@app.post("/api/alerts")
def inject(alert: Alert):
    global graph, incidents
    if alert.technique not in TECHNIQUES or alert.asset not in ASSETS:
        raise HTTPException(422, "Unknown technique or asset")
    with lock:
        if len(injected) >= 100:
            raise HTTPException(429, "Alert limit reached; reset first")
        injected.append((f"I{len(injected) + 1}", alert.technique, alert.asset))
        graph, incidents = reason(injected)
    return state()


@app.post("/api/reset")
def reset():
    global graph, incidents
    with lock:
        injected.clear()
        graph, incidents = reason()
    return state()


@app.post("/api/sparql")
def sparql(body: Query):
    try:
        algebra = prepareQuery(body.query).algebra
    except Exception as exc:
        raise HTTPException(400, f"Invalid query: {exc}")
    if (algebra.name not in ("SelectQuery", "AskQuery") or "ServiceGraphPattern" in str(algebra)
            or re.search(r"\bFROM\b", body.query, re.I)):
        raise HTTPException(400, "Only local SELECT and ASK queries are allowed")
    return {"rows": rows(graph, body.query)}
