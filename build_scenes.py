#!/usr/bin/env python3
"""Generate Excalidraw scenes for the Bartholdi projects from the lakehouse baseline.

The scene format is plain JSON, so this needs no API, no token and no vendor. Files are
written to ./scenes and served over HTTP, and Excalidraw loads one with #url=. Anyone
with the link opens it, edits it, and can start a live session from the Share button.

Bound text: labels are children of their box (containerId plus a reciprocal
boundElements entry), so dragging a box carries its label. Arrows are bound at both
ends, so re routing survives a move. That is the whole reason for generating a scene
rather than an image: the team can rearrange it and it stays coherent.

Colour carries state, the same convention used in the debrief: green settled, amber in
motion, red needs a decision, grey context.

    /home/deathstar/reversing/bri/.venv/bin/python build_scenes.py
"""
from __future__ import annotations

import json
import pathlib
import random

OUT = pathlib.Path(__file__).parent / "scenes"
OUT.mkdir(exist_ok=True)

NAVY, GOLD, GREY, RED = "#1b2a4a", "#b8860b", "#6b7280", "#b3392f"
FILL = {"g": "#e7f5ec", "a": "#fdf6e3", "r": "#fdecea", "n": "#f4f6fb", "w": "#ffffff"}
EDGE = {"g": "#2f7d4f", "a": "#b8860b", "r": "#b3392f", "n": "#8fa0bd", "w": "#c9d3e6"}


class Scene:
    def __init__(self):
        self.els: list[dict] = []
        self.n = 0

    def _id(self) -> str:
        self.n += 1
        return f"el{self.n:04d}"

    def _base(self, **kw) -> dict:
        d = dict(id=self._id(), angle=0, strokeColor=NAVY, backgroundColor="transparent",
                 fillStyle="solid", strokeWidth=1, strokeStyle="solid", roughness=0,
                 opacity=100, groupIds=[], frameId=None, roundness=None,
                 seed=random.randint(1, 2 ** 30), version=1,
                 versionNonce=random.randint(1, 2 ** 30), isDeleted=False,
                 boundElements=[], updated=1, link=None, locked=False)
        d.update(kw)
        return d

    def text(self, x, y, s, size=16, colour=NAVY, w=None, align="left") -> str:
        lines = s.split("\n")
        el = self._base(type="text", x=x, y=y,
                        width=w or max(60, int(max(len(l) for l in lines) * size * 0.64)),
                        height=int(len(lines) * size * 1.25), strokeColor=colour,
                        text=s, fontSize=size, fontFamily=2, textAlign=align,
                        verticalAlign="top", containerId=None, originalText=s,
                        autoResize=True, lineHeight=1.25)
        self.els.append(el)
        return el["id"]

    @staticmethod
    def fit(label, w, size=14):
        """Height that actually holds the text at this width, wrapping included."""
        per = max(8, int((w - 28) / (size * 0.62)))
        rows = 0
        for line in label.split("\n"):
            rows += max(1, -(-len(line) // per))
        return int(rows * size * 1.42) + 30

    def box(self, x, y, w, h, label, tone="n", size=14) -> str:
        h = max(h, self.fit(label, w, size))
        rid, tid = self._id(), self._id()
        rect = self._base(type="rectangle", x=x, y=y, width=w, height=h,
                          strokeColor=EDGE[tone], backgroundColor=FILL[tone],
                          roundness={"type": 3}, strokeWidth=2,
                          boundElements=[{"id": tid, "type": "text"}])
        rect["id"] = rid
        lines = label.split("\n")
        txt = self._base(type="text", x=x + 12, y=y + 8, width=w - 24,
                         height=h - 16, strokeColor=NAVY,
                         text=label, fontSize=size, fontFamily=2, textAlign="left",
                         verticalAlign="middle", containerId=rid, originalText=label,
                         autoResize=False, lineHeight=1.25)
        txt["id"] = tid
        self.els += [rect, txt]
        return rid

    def ortho(self, a, b, colour="#8fa0bd", dashed=False, width=2, drop=0) -> str:
        """Right angled route with explicit points. Excalidraw honours the geometry as
        given, so the shape is ours rather than something it re computes on load."""
        ea = next(e for e in self.els if e["id"] == a)
        eb = next(e for e in self.els if e["id"] == b)
        if abs((ea["y"] + ea["height"] / 2) - (eb["y"] + eb["height"] / 2)) < 6:
            x1, y1 = ea["x"] + ea["width"], ea["y"] + ea["height"] / 2
            x2, y2 = eb["x"], eb["y"] + eb["height"] / 2
            pts = [[0, 0], [x2 - x1, y2 - y1]]
        else:
            x1, y1 = ea["x"] + ea["width"] / 2, ea["y"] + ea["height"]
            x2, y2 = eb["x"] + eb["width"] / 2, eb["y"]
            mid = (y2 - y1) / 2 + drop
            pts = [[0, 0], [0, mid], [x2 - x1, mid], [x2 - x1, y2 - y1]]
        aid = self._id()
        arr = self._base(type="arrow", x=x1, y=y1,
                         width=abs(x2 - x1), height=abs(y2 - y1),
                         strokeColor=colour, strokeWidth=width,
                         strokeStyle="dashed" if dashed else "solid", points=pts,
                         startBinding=None, endBinding=None,
                         startArrowhead=None, endArrowhead="arrow",
                         roundness={"type": 2}, elbowed=False)
        arr["id"] = aid
        self.els.append(arr)
        return aid

    def under(self, a, b, colour="#8fa0bd", dashed=True, width=3, drop=150) -> str:
        """Backward edge routed beneath the lane so it never crosses a box."""
        ea = next(e for e in self.els if e["id"] == a)
        eb = next(e for e in self.els if e["id"] == b)
        x1, y1 = ea["x"] + ea["width"] / 2, ea["y"] + ea["height"]
        x2, y2 = eb["x"] + eb["width"] / 2, eb["y"] + eb["height"]
        aid = self._id()
        arr = self._base(type="arrow", x=x1, y=y1, width=abs(x2 - x1), height=drop,
                         strokeColor=colour, strokeWidth=width,
                         strokeStyle="dashed" if dashed else "solid",
                         points=[[0, 0], [0, drop], [x2 - x1, drop], [x2 - x1, y2 - y1]],
                         startBinding=None, endBinding=None, startArrowhead=None,
                         endArrowhead="arrow", roundness={"type": 2}, elbowed=False)
        arr["id"] = aid
        self.els.append(arr)
        return aid

    def elbow(self, a, b, colour="#8fa0bd", dashed=False, width=2) -> str:
        """Bound, right angled. Excalidraw reroutes it when a box moves."""
        ea = next(e for e in self.els if e["id"] == a)
        eb = next(e for e in self.els if e["id"] == b)
        x1, y1 = ea["x"] + ea["width"] / 2, ea["y"] + ea["height"] / 2
        x2, y2 = eb["x"] + eb["width"] / 2, eb["y"] + eb["height"] / 2
        aid = self._id()
        arr = self._base(type="arrow", x=x1, y=y1, width=abs(x2 - x1), height=abs(y2 - y1),
                         strokeColor=colour, strokeWidth=width,
                         strokeStyle="dashed" if dashed else "solid",
                         points=[[0, 0], [x2 - x1, y2 - y1]],
                         startBinding={"elementId": a, "focus": 0, "gap": 8},
                         endBinding={"elementId": b, "focus": 0, "gap": 8},
                         startArrowhead=None, endArrowhead="arrow",
                         roundness=None, elbowed=True)
        arr["id"] = aid
        ea["boundElements"].append({"id": aid, "type": "arrow"})
        eb["boundElements"].append({"id": aid, "type": "arrow"})
        self.els.append(arr)
        return aid

    def arrow(self, a, b, label="", dashed=False) -> None:
        ea = next(e for e in self.els if e["id"] == a)
        eb = next(e for e in self.els if e["id"] == b)
        x1, y1 = ea["x"] + ea["width"] / 2, ea["y"] + ea["height"]
        x2, y2 = eb["x"] + eb["width"] / 2, eb["y"]
        aid = self._id()
        arr = self._base(type="arrow", x=x1, y=y1, width=abs(x2 - x1),
                         height=abs(y2 - y1), strokeColor="#8fa0bd", strokeWidth=2,
                         strokeStyle="dashed" if dashed else "solid",
                         points=[[0, 0], [x2 - x1, y2 - y1]],
                         startBinding={"elementId": a, "focus": 0, "gap": 6},
                         endBinding={"elementId": b, "focus": 0, "gap": 6},
                         startArrowhead=None, endArrowhead="arrow",
                         roundness={"type": 2}, elbowed=False)
        arr["id"] = aid
        ea["boundElements"].append({"id": aid, "type": "arrow"})
        eb["boundElements"].append({"id": aid, "type": "arrow"})
        self.els.append(arr)
        if label:
            self.text((x1 + x2) / 2 - len(label) * 3, (y1 + y2) / 2 - 8, label, 11, GREY)

    def save(self, name: str) -> pathlib.Path:
        p = OUT / f"{name}.excalidraw"
        p.write_text(json.dumps({
            "type": "excalidraw", "version": 2,
            "source": "bartholdi lakehouse baseline",
            "elements": self.els,
            "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None},
            "files": {}}, indent=1))
        return p


# ------------------------------------------------------------------ project states
PROJECTS = {
    "pfg": ("PFG · Planet Fitness Group", [
        ("Snapshot", [
            ("g", "Client: Planet Fitness Group\nVanessa Jodar CEO\nChristophe Andanson President"),
            ("g", "Letztec, Luxembourg\nReverse charge VAT to France"),
            ("g", "Fee 60 000 EUR HT fixed\nExpenses capped 5%"),
            ("n", "Yves, Rafael, Francois,\nPascal, Thomas"),
            ("n", "Partners: Oreus.ai, Dev-ID,\nDigicode")]),
        ("Committed", [
            ("r", "12 weeks firm\nStart 4 May, ENDED 27 July"),
            ("r", "Extension window closed 12 July\nNo avenant found"),
            ("a", "01 Awareness, J0 to J15"),
            ("a", "02 Recommendations, J15 to J45"),
            ("r", "03 One to two automations\nIN PRODUCTION, J30 to J85"),
            ("a", "04 Target architecture, J45 to J90"),
            ("n", "Extra days 1 500 and 1 200 EUR\nNon solicit 24 months")]),
        ("State", [
            ("g", "12 departmental audits\nplus DSI audit and review"),
            ("g", "28 AI use cases mapped"),
            ("g", "Pareto: 6 initiatives\ncarry 80% of impact"),
            ("g", "Pilot: Agent Concierge Clubs\n2 500 clubs, 48 countries"),
            ("r", "Workstreams confirmed 23 July,\nfour days before term ended"),
            ("r", "Nothing evidenced in production"),
            ("a", "Steering committee unscheduled\nsince 24 July")]),
        ("Risk and open decisions", [
            ("r", "Contract position unknown"),
            ("r", "CTO validation gate unmanned"),
            ("a", "Oreus or Claude?\nTwo questions treated as one"),
            ("a", "Client IT lead had no access\non 23 July"),
            ("r", "Supply Chain zero maturity.\nQuick and dirty agreed"),
            ("a", "No persistence layer.\nReports at J+10 to J+15")]),
        ("Next", [
            ("r", "1. Establish contract position"),
            ("r", "2. Reconcile the production\ncommitment"),
            ("a", "3. Take the validation gate"),
            ("n", "Upsell: CRM data quality")]),
        ("Not known", [
            ("n", "No invoices anywhere.\nCollection unknown"),
            ("n", "No signed extension found"),
            ("n", "Supply chain doc is an image,\nunread")]),
    ]),
    "bcn": ("BCN · Barcelona real estate intelligence", [
        ("Snapshot", [
            ("g", "Private investor via YPO forum"),
            ("g", "Individual TENANTED residential\nplus some offices"),
            ("g", "Barcelona only, no need to extend"),
            ("a", "Lunch 10 August, Costa Brava")]),
        ("Committed", [
            ("a", "Two or three solutions that exist"),
            ("a", "Two or three builds that could be done"),
            ("n", "Credibility, not a proposal.\nClose is a September session")]),
        ("State", [
            ("g", "App built and running\nbri.realtimedata.ai"),
            ("g", "Live lakehouse: listings,\ntransactions, certificates"),
            ("g", "Investment scoring with verdicts"),
            ("g", "Local LLM analyst on the same numbers"),
            ("a", "Differentiator: pre listing registers")]),
        ("Risk", [
            ("a", "Name spelling unverified"),
            ("a", "Portals prohibit scraping"),
            ("r", "No closing prices, no rent,\nso no yield"),
            ("n", "Budget and vehicle unknown")]),
        ("Next", [
            ("r", "Confirm spelling with Arnaud"),
            ("a", "Demo the app at the lunch"),
            ("a", "Tourist licence layer unused")]),
    ]),
    "qytos": ("QYTOS · India transition", [
        ("Snapshot", [
            ("g", "Group cybersecurity platform"),
            ("r", "India subcontract terminating"),
            ("a", "Replacement hiring, Albania")]),
        ("Risk", [
            ("r", "Why is it ending?\nSovereignty, quality or commercial"),
            ("r", "Sovereign cyber built outside the EU\nfails procurement"),
            ("a", "Subprocessor and transfer control\nis the real problem"),
            ("n", "Transition cost not established")]),
        ("Next", [
            ("r", "Establish the motive"),
            ("a", "Name who owns the subprocessor chain")]),
    ]),
    "tech": ("TECH · Bartholdi Tech build out", [
        ("Snapshot", [
            ("g", "HQ Albania, Durana Park"),
            ("g", "Across the whole portfolio,\nowns its P&L over time"),
            ("n", "Sourced via a Barcelona headhunter")]),
        ("State", [
            ("g", "Round one Yves and Rafael\nRound two Travis and Thomas"),
            ("a", "Three interviewed,\n5 500 to 6 000 EUR per month"),
            ("a", "One cleared round one")]),
        ("Risk", [
            ("r", "No agentic or LangGraph experience\nin any candidate"),
            ("r", "None is data native"),
            ("a", "Is the role delivery,\nor trusted with the analysis?")]),
        ("Next", [
            ("a", "Settle what the role is\nbefore an offer"),
            ("n", "Feedback in the shared channel")]),
    ]),
}


def project_scene(title, cols):
    s = Scene()
    s.text(0, -90, title, 30, NAVY)
    s.text(0, -46, "Generated from Bartholdi.project_documents. "
                   "Green settled, amber in motion, red needs a decision.", 13, GREY)
    x = 0
    for name, notes in cols:
        s.text(x, 0, name.upper(), 15, GOLD)
        y = 36
        for tone, txt in notes:
            h = 34 + txt.count("\n") * 22
            s.box(x, y, 330, h, txt, tone)
            y += h + 16
        x += 370
    return s


# ------------------------------------------------------- PFG current state architecture
STAGES = [("01 Origination", "where data is created"),
          ("02 Systems of record", "where it is kept"),
          ("03 Integration", "how it moves"),
          ("04 Aggregation", "where it is joined"),
          ("05 Consumption", "who decides on it")]
NODES = [
    ("web", 0, 0, 1, "Public sites\nplanetfitnessgroup.com, lesmills, jobifit", "n"),
    ("space", 0, 1, 1, "Client space\nplanet-fitness.com, mon-compte", "n"),
    ("fitex", 0, 2, 1, "FITEX events\nfitex-event.com, Eventmaker", "n"),
    ("dark", 0, 3, 1, "Field and inbox\nquotes in chats and PDFs.\nNever enters a system", "r"),
    ("sf", 1, 0, 1, "Salesforce\nSales and Marketing Cloud.\nCentre of the SI", "n"),
    ("sage", 1, 1, 1, "Sage 100C\naccounting, gestion co., ACS\ninternal RDS", "n"),
    ("appli", 1, 2, 1, "APPLI PFG\nHBX 3.0, PLANET CAMPUS, ACS", "n"),
    ("m365", 1, 3, 1, "Microsoft 365\nSharePoint, Teams, Wrike,\nZoho Books", "n"),
    ("conn", 2, 0, 2, "Connector 4CAD and OTDRM\nSage to Salesforce, no manual re entry", "n"),
    ("hub", 2, 2, 2, "HUB, four named flows\nArticles, Clients, Commandes, Abonnements", "n"),
    ("pbi", 3, 0, 2, "Power BI\nthe de facto warehouse.\nAggregation a posteriori, not a store", "r"),
    ("xls", 3, 2, 2, "Shadow spreadsheets\nExcel outside the CRM.\nNo single reference", "r"),
    ("comex", 4, 0, 1, "Executive committee\nreports at J+10 to J+15", "r"),
    ("depts", 4, 1, 2, "Twelve departments\nirritants in every audit", "n"),
    ("shad", 4, 3, 1, "Individual AI use\npersonal ChatGPT, GDPR exposure", "r"),
]
EDGES = [("web", "sf", "leads", 0), ("space", "sf", "accounts", 0),
         ("space", "appli", "subscriptions", 0), ("fitex", "sf", "contacts", 0),
         ("fitex", "m365", "", 0), ("sf", "conn", "", 0), ("sage", "conn", "", 0),
         ("appli", "hub", "", 0), ("m365", "hub", "", 0),
         ("conn", "pbi", "batch", 1), ("hub", "pbi", "batch", 1),
         ("sf", "xls", "export", 1), ("sage", "xls", "export", 1),
         ("dark", "xls", "by hand", 1), ("pbi", "comex", "J+10 to J+15", 1),
         ("pbi", "depts", "", 1), ("xls", "depts", "", 1), ("depts", "shad", "", 1)]
DEFECTS = [("1", "Double entry, systematically", 1),
           ("2", "No persistence layer. Nothing lands and is kept", 3),
           ("3", "Latency of indicators, J+10 to J+15", 4),
           ("4", "Shadow spreadsheets, no single reference", 3),
           ("5", "Dark data. The flagship input is in no system", 0),
           ("6", "No catalog, no lineage, no quality management", 2),
           ("7", "Ungoverned AI, GDPR exposure", 4),
           ("8", "No data engineer and no data scientist", 2)]

CW, RH = 330, 240


def architecture_scene():
    s = Scene()
    s.text(0, -100, "PFG current state data architecture", 30, NAVY)
    s.text(0, -56, "Solid lines are moved by an application. Dashed are batch or manual. "
                   "Red is a component doing a job it was not built for.", 13, GREY)
    ids = {}
    for r, (name, sub) in enumerate(STAGES):
        s.text(-300, 20 + r * RH, f"{name}\n{sub}", 14, GOLD)
    for key, row, col, span, label, tone in NODES:
        w = CW * span - 30
        ids[key] = s.box(col * CW, row * RH, w, 96, label, tone, 13)
    for a, b, lab, dash in EDGES:
        s.arrow(ids[a], ids[b], lab, bool(dash))
    y = 0
    s.text(CW * 4 + 60, -20, "DEFECTS", 15, RED)
    for n, t, row in DEFECTS:
        s.box(CW * 4 + 60, y, 400, 46, f"{n}.  {t}", "r", 13)
        y += 58
    s.box(CW * 4 + 60, y + 26, 400, 132,
          "Defect 2 causes four of the others.\nDouble entry, latency, shadow "
          "spreadsheets and\nthe missing catalogue are one problem: nowhere\nthat data "
          "lands and is kept before it is read.", "a", 13)
    return s


if __name__ == "__main__":
    for key, (title, cols) in PROJECTS.items():
        p = project_scene(title, cols).save(key)
        print(f"  {p.name:<34} {len(json.loads(p.read_text())['elements']):>4} elements")
    p = architecture_scene().save("pfg-architecture")
    print(f"  {p.name:<34} {len(json.loads(p.read_text())['elements']):>4} elements")
