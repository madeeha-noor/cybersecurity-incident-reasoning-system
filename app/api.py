import logging
import re
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from rdflib.plugins.sparql import prepareQuery

from src.build_kg import ALERTS, ASSETS, ONTOLOGY, TECHNIQUES
from src.reasoner import consistency_errors, ontology_metrics, reason
from src.sparql_queries import QUERIES, rows

app = FastAPI(title="Cybersecurity Incident Reasoning System")
logger = logging.getLogger(__name__)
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
    errors = consistency_errors(graph)
    return {
        "incidents": incidents,
        "alerts": [*ALERTS, *injected],
        "techniques": sorted(TECHNIQUES),
        "assets": sorted(ASSETS),
        "queries": QUERIES,
        "consistency_errors": errors,
        "consistency_status": "conflict" if errors else "ok",
    }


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
        injection_errors = consistency_errors(graph)
        if injection_errors:
            logger.warning("Injection introduced ontology conflicts: %s", injection_errors)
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
