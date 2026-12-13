from src.build_kg import EX

P = f"PREFIX : <{EX}>\n"

QUERIES = {
    "incidents": P + """SELECT ?incident ?actor ?severity (COUNT(DISTINCT ?tactic) AS ?stages) WHERE {
  ?incident a :InferredIncident ; :attributedCampaign ?c ; :hasSeverity ?severity ; :hasEvidence ?alert .
  ?c :attributedTo ?actor . ?t :triggersAlert ?alert ; :belongsToTactic ?tactic .
} GROUP BY ?incident ?actor ?severity ORDER BY ?incident""",
    "compromised_critical_assets": P + """SELECT DISTINCT ?asset ?incident ?exploited WHERE {
  ?incident :compromisesAsset ?asset . ?asset a :CriticalAsset .
  OPTIONAL { ?incident :hasEvidence ?al . ?al :onAsset ?asset . ?t :triggersAlert ?al ;
             :exploits ?exploited . ?asset :hasVulnerability ?exploited . }
} ORDER BY ?asset""",
    "campaign_tactics": P + """SELECT ?campaign (COUNT(DISTINCT ?tactic) AS ?tactics)
  (GROUP_CONCAT(DISTINCT ?id; separator=", ") AS ?techniques) WHERE {
  ?campaign :usesTechnique ?t . ?t :mitreId ?id ; :belongsToTactic ?tactic .
} GROUP BY ?campaign ORDER BY ?campaign""",
    "high_cvss_exposure": P + """SELECT DISTINCT ?asset ?vuln ?score ?campaign WHERE {
  ?asset :hasVulnerability ?vuln . ?vuln :cvssScore ?score .
  ?campaign :targetsAsset ?asset ; :usesTechnique ?t . ?t :exploits ?vuln .
  FILTER(?score >= 9.0) } ORDER BY DESC(?score)""",
    "containment_plan": P + """SELECT DISTINCT ?incident ?action ?addresses ?severity WHERE {
  ?incident :recommendsAction ?action ; :hasSeverity ?severity . ?addresses :mitigatedBy ?action .
} ORDER BY ?incident ?action""",
    "blast_radius": P + """SELECT DISTINCT ?incident ?asset ?critical WHERE {
  ?incident :compromisesAsset/:connectsTo+ ?asset .
  FILTER NOT EXISTS { ?incident :compromisesAsset ?asset }
  BIND(EXISTS { ?asset a :CriticalAsset } AS ?critical)
} ORDER BY ?incident ?asset""",
}

def rows(g, query):
    result = g.query(query)
    if result.type == "ASK":
        return [{"answer": str(result.askAnswer)}]
    return [{str(v): str(r[v]).split("#")[-1] for v in result.vars if r[v] is not None} for r in result]


def run(g, key):
    return rows(g, QUERIES[key])
