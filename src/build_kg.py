from pathlib import Path

from rdflib import Graph, Literal, Namespace, RDF, XSD

EX = Namespace("http://example.org/cyber#")
ONTOLOGY = Path(__file__).resolve().parent.parent / "ontology" / "cyber_incident.owl"

TECHNIQUES = {
    "T1566": ("InitialAccess", None, "BlockSenderAndPurgeMail"),
    "T1190": ("InitialAccess", ["CVE-2021-44228", "CVE-2023-4966"], "IsolateInternetFacingHost"),
    "T1078": ("InitialAccess", None, "ResetCredentials"),
    "T1059": ("Execution", None, "RestrictScriptExecution"),
    "T1068": ("PrivilegeEscalation", ["CVE-2021-34527"], "IsolateHost"),
    "T1003": ("CredentialAccess", None, "RotatePrivilegedCredentials"),
    "T1046": ("Discovery", None, "TightenSegmentation"),
    "T1021": ("LateralMovement", None, "DisableRemoteServices"),
    "T1041": ("Exfiltration", None, "BlockEgressTraffic"),
    "T1486": ("Impact", None, "RestoreFromOfflineBackup"),
}
VULNS = {
    "CVE-2021-34527": (8.8, "PatchPrintSpooler"),
    "CVE-2021-44228": (10.0, "UpgradeLog4j"),
    "CVE-2023-4966": (9.4, "PatchGatewayAndKillSessions"),
}
ASSETS = {
    "HRWorkstation": (False, [], ["DomainController"]),
    "DomainController": (True, ["CVE-2021-34527"], ["BackupServer"]),
    "BackupServer": (True, [], []),
    "WebServer": (False, ["CVE-2021-44228"], ["FileServer"]),
    "FileServer": (False, [], ["CustomerDB"]),
    "CustomerDB": (True, [], []),
    "VPNGateway": (False, ["CVE-2023-4966"], ["PaymentServer"]),
    "PaymentServer": (True, [], ["LedgerDB"]),
    "LedgerDB": (True, [], []),
    "DevLaptop": (False, [], []),
    "PublicKiosk": (False, [], []),
}
CAMPAIGNS = {
    "NightHarbor": ("APT29", ["T1566", "T1068", "T1003"], ["HRWorkstation", "DomainController"]),
    "IronLedger": ("FIN7", ["T1190", "T1021", "T1486"], ["WebServer", "FileServer", "CustomerDB"]),
    "ColdSettlement": ("LazarusGroup", ["T1078", "T1190", "T1041"], ["VPNGateway", "PaymentServer"]),
}
ALERTS = [
    ("A1", "T1566", "HRWorkstation"), ("A2", "T1068", "DomainController"),
    ("A3", "T1190", "WebServer"), ("A4", "T1021", "FileServer"),
    ("A5", "T1190", "VPNGateway"), ("A6", "T1041", "PaymentServer"),
    ("B1", "T1046", "PublicKiosk"), ("B2", "T1059", "DevLaptop"),
    ("B3", "T1003", "PublicKiosk"),
]


TACTIC_IDS = {
    "InitialAccess": "TA0001", "Execution": "TA0002", "PrivilegeEscalation": "TA0004",
    "CredentialAccess": "TA0006", "Discovery": "TA0007", "LateralMovement": "TA0008",
    "Exfiltration": "TA0010", "Impact": "TA0040",
}


def add_alert(g, alert_id, technique, asset):
    alert = EX[alert_id]
    g.add((alert, RDF.type, EX.SecurityAlert))
    g.add((alert, EX.onAsset, EX[asset]))
    g.add((EX[technique], EX.triggersAlert, alert))


def build_graph(extra_alerts=()):
    g = Graph()
    g.parse(ONTOLOGY, format="turtle")
    g.bind("", EX)
    for tech, (tactic, vulns, action) in TECHNIQUES.items():
        g.add((EX[tech], RDF.type, EX.AttackTechnique))
        g.add((EX[tactic], RDF.type, EX.Tactic))
        g.add((EX[tech], EX.belongsToTactic, EX[tactic]))
        g.add((EX[tech], EX.mitigatedBy, EX[action]))
        g.add((EX[tech], EX.mitreId, Literal(tech)))
        g.add((EX[tactic], EX.mitreId, Literal(TACTIC_IDS[tactic])))
        for v in vulns or []:
            g.add((EX[tech], EX.exploits, EX[v]))
    for v, (score, action) in VULNS.items():
        g.add((EX[v], RDF.type, EX.Vulnerability))
        g.add((EX[v], EX.cvssScore, Literal(str(score), datatype=XSD.decimal)))
        g.add((EX[v], EX.mitigatedBy, EX[action]))
    for name, (critical, vulns, links) in ASSETS.items():
        g.add((EX[name], RDF.type, EX.CriticalAsset if critical else EX.Asset))
        for v in vulns:
            g.add((EX[name], EX.hasVulnerability, EX[v]))
        for other in links:
            g.add((EX[name], EX.connectsTo, EX[other]))
    for name, (actor, techs, targets) in CAMPAIGNS.items():
        g.add((EX[actor], RDF.type, EX.ThreatActor))
        g.add((EX[name], RDF.type, EX.Campaign))
        g.add((EX[name], EX.attributedTo, EX[actor]))
        for t in techs:
            g.add((EX[name], EX.usesTechnique, EX[t]))
        for a in targets:
            g.add((EX[name], EX.targetsAsset, EX[a]))
    for alert in [*ALERTS, *extra_alerts]:
        add_alert(g, *alert)
    return g


if __name__ == "__main__":
    print(build_graph().serialize(format="turtle"))
