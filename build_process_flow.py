#!/usr/bin/env python3
"""PFG process model, corrected after an architect's review of the previous version.

Five defects were found in the earlier diagram and all five are addressed here.

  COVERAGE      it showed 27 of 58 processes and claimed to show all of them. VS5 was
                Finance only, so Legal, Information systems and Marketing operations
                were absent. The flow now runs between L1 process GROUPS and every one
                of the 58 L2 processes is listed inside its group, so nothing is lost
                and the graph stays readable.
  WHAT FLOWS    every edge now names the information object it carries. Without that
                this model cannot be joined to the systems model.
  WHO CARRIES   edge colour is the system of record that moves the object. An edge with
                NO system is drawn red, which puts the missing persistence layer in the
                process model rather than only in the architecture one.
  DEV STREAM    the AI programme is a development value stream and was absent. It is
                now a row, with each deliverable attached to the operational processes
                it touches. That reframes the pilot choice as sequencing rather than
                scoring.
  ACTORS        the 2 500 clubs, the customer the whole thing serves, appeared nowhere.
                External actors now bound the diagram.

One claim in the previous version was invented and is now marked: whether a signed
contract triggers equipment AND training, or one or the other, is not stated anywhere
in the corpus. It is drawn as an unverified gateway rather than asserted.

    /home/deathstar/reversing/bri/.venv/bin/python build_process_flow.py
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from build_scenes import Scene, NAVY, GOLD, GREY, RED   # noqa: E402

BW, COLW, ROWH = 300, 372, 300

SF, SAGE, M365, WRIKE, NONE = "#2a78d6", "#2f7d4f", "#6b7280", "#7c3aed", RED
CARRIER = [("Salesforce", SF), ("Sage 100C", SAGE), ("Microsoft 365", M365),
           ("Wrike", WRIKE), ("no system, manual or Excel", NONE)]

# key: (row, col, group title, [L2 processes], tone)
G = {
 "DG":  (0, 0, "Demand generation", ["creation de contenu", "gestion des plateformes",
         "pilotage de l'acquisition", "suivi de la performance"], "n"),
 "CP":  (0, 1, "Commercial pilotage", ["pilotage marque Les Mills",
         "gestion de la relation client", "gestion des offres partenaires",
         "animation de la performance"], "n"),
 "CT":  (0, 2, "Contracting", ["processus de redaction", "gestion des contrats",
         "gestion des documents commerciaux", "suivi des paiements"], "n"),

 "DP":  (1, 3, "Demand and planning", ["prevision de la demande", "gestion des risques",
         "gestion des revenus"], "n"),
 "SC":  (1, 4, "Source and cost", ["sourcing fournisseurs",
         "COSTING transport et installation", "production de devis"], "r"),
 "DI":  (1, 5, "Deliver and install", ["gestion des commandes", "livraison, installation",
         "SAV non structure", "suivi clients strategiques"], "a"),

 "PD":  (2, 0, "Programme design", ["creation de contenu pedagogique",
         "certification Qualiopi"], "n"),
 "SK":  (2, 3, "Scheduling", ["planification des sessions", "remplacement d'instructeurs",
         "gestion des annulations", "gestion des no shows"], "a"),
 "CE":  (2, 4, "Certification", ["suivi de dossiers individuels",
         "suivi des certifications", "gestion des partenariats"], "n"),

 "CN":  (3, 0, "Content production", ["pilotage des tournages", "montage, etalonnage",
         "diffusion et validation"], "a"),
 "PP":  (3, 4, "Programme pilotage", ["programmes aquatiques",
         "acquisition de licences", "gestion des plannings"], "n"),
 "SR":  (3, 5, "Support and renewal", ["support B2B et B2I", "AGENT CONCIERGE, pilote",
         "suivi des annulations de clubs"], "r"),

 "FI":  (4, 6, "Finance and DAF", ["achats et factures fournisseurs",
         "facturation et recouvrement", "rapprochement bancaire", "cloture comptable",
         "prevision budgetaire", "suivi des creances"], "n"),
 "LG":  (4, 7, "Legal and risk", ["gestion du RGPD", "assurances et contentieux",
         "recouvrement contentieux", "gestion des impayes",
         "traitement des donnees clients"], "n"),
 "IS":  (4, 2, "Information systems", ["gestion des donnees", "cycle de vie des infos",
         "pilotage de projets majeurs", "CRM et ERP"], "n"),
 "MO":  (4, 0, "Marketing operations", ["gestion de projets Wrike", "suivi des taches",
         "planification des delais"], "n"),
}

ACTORS = [(1, -1, "SUPPLIERS\nPologne, Chine, France"),
          (2, -1, "INSTRUCTORS\ncertified network"),
          (3, 6, "2 500 CLUBS\n48 countries, the customer"),
          (0, 6, "INVESTORS\nturnkey projects")]

# a, b, object carried, carrier colour, kind
EDGE = [
 ("DG", "CP", "lead", SF, "seq"),
 ("CP", "CT", "opportunity", SF, "seq"),
 ("CT", "DP", "contrat signe", SF, "trigger"),
 ("CT", "SK", "inscription", NONE, "trigger"),
 ("DP", "SC", "besoin equipement", NONE, "seq"),
 ("SC", "DI", "devis", NONE, "seq"),
 ("DI", "SR", "club equipe", NONE, "trigger"),
 ("PD", "SK", "programme", M365, "seq"),
 ("SK", "CE", "session", NONE, "seq"),
 ("CE", "SR", "instructeur certifie", NONE, "pre"),
 ("CN", "PD", "contenu Les Mills", M365, "supply"),
 ("PP", "SR", "licence", SAGE, "pre"),
 ("DI", "FI", "facture", SAGE, "trigger"),
 ("SR", "FI", "abonnement", SAGE, "trigger"),
 ("FI", "LG", "impaye", SAGE, "trigger"),
 ("MO", "DG", "campagne", WRIKE, "supply"),
]
BROKEN = [
 ("CP", "DI", False, "BYPASS   sales reaches Delivery direct, skipping Demand and "
                     "planning and Source and cost.  Compliance check skipped with them"),
 ("DI", "DP", True, "MISSING   no return from SAV into demand forecasting"),
 ("SR", "DG", True, "MISSING   no feedback from outcome to demand generation"),
]

DVS = [(2, "01 Awareness\nJ0 to J15, all staff and Comex", []),
       (3, "02 Recommendations\nJ15 to J45, prioritised plan", ["SC", "SR"]),
       (4, "03 Into production\nJ30 to J85, one to two automations", ["SC", "SR"]),
       (5, "04 Target architecture\nJ45 to J90, data and tooling", ["IS"])]


def build():
    s = Scene()
    s.text(0, -250, "PFG process model  ·  operational and development value streams",
           36, NAVY)
    s.text(0, -196, "All 58 processes from the twelve departmental audits, grouped. "
                    "Edge colour is the system that carries the object. A red edge means "
                    "NO system carries it.", 15, GREY)
    lx = 0
    for name, col in CARRIER:
        s.box(lx, -158, 232, 34, name, "w", 12)
        s.els[-2]["strokeColor"] = col
        s.els[-2]["strokeWidth"] = 4
        lx += 246

    lanes = [(0, "VS1  Acquire and win"), (1, "VS2  Equip the club"),
             (2, "VS3  Train and certify"), (3, "VS4  Operate programmes"),
             (4, "VS5  Enable the enterprise")]
    for r, name in lanes:
        s.text(-700, r * ROWH + 26, name, 16, GOLD)

    ids = {}
    for k, (r, c, title, procs, tone) in G.items():
        body = title + "\n" + "\n".join(f"  ·  {p}" for p in procs)
        ids[k] = s.box(c * COLW, r * ROWH, BW, 60, body, tone, 13)
    for r, c, label in ACTORS:
        s.box(c * COLW, r * ROWH + 20, BW - 40, 56, label, "w", 13)

    for a, b, obj, col, kind in EDGE:
        s.ortho(ids[a], ids[b], col, kind == "pre", 2)
        ra, ca = G[a][0], G[a][1]
        rb, cb = G[b][0], G[b][1]
        s.text(min(ca, cb) * COLW + 24, (max(ra, rb) * ROWH) - 30 if ra != rb
               else ra * ROWH - 26, obj, 12, col)

    for a, b, dashed, cap in BROKEN:
        if dashed:
            s.under(ids[a], ids[b], RED, True, 3, drop=126)
            s.text(min(G[a][1], G[b][1]) * COLW,
                   max(G[a][0], G[b][0]) * ROWH + 210, cap, 13, RED)
        else:
            s.ortho(ids[a], ids[b], RED, False, 4, drop=-70)
            s.text(G[a][1] * COLW + 20, G[a][0] * ROWH + 196, cap, 13, RED)

    dy = 5 * ROWH
    s.text(-700, dy + 26, "DVS\nthe AI programme", 16, "#7c3aed")
    s.text(0, dy - 44, "DEVELOPMENT VALUE STREAM   ·   absent from the previous version, "
                       "and the reason 28 use cases read as a flat list", 15, "#7c3aed")
    tagged = {}
    for c, label, targets in DVS:
        num = label.split()[0]
        tag = f"  touches: {', '.join(G[t][2] for t in targets)}" if targets else \
              "  touches: every process"
        d = s.box(c * COLW, dy, BW, 60, label + "\n" + tag, "w", 12)
        s.els[-2]["strokeColor"] = "#7c3aed"
        for t in targets:
            tagged.setdefault(t, []).append(num)
    # the badge sits on the process, so the attachment is visible without a line
    for t, nums in tagged.items():
        r, c = G[t][0], G[t][1]
        s.box(c * COLW + BW - 96, r * ROWH - 26, 96, 26,
              "DVS " + " ".join(nums), "w", 11)
        s.els[-2]["strokeColor"] = "#7c3aed"
        s.els[-2]["backgroundColor"] = "#f3eeff"

    y = dy + 220
    s.box(0, y, COLW * 3 - 40, 40,
          "UNVERIFIED   Does a signed contract trigger equipment AND training, or one "
          "or the other?\nNothing in the corpus states it. Drawn as two edges, which "
          "asserts AND. Confirm before relying on it.", "a", 13)
    s.box(COLW * 3, y, COLW * 3 - 40, 40,
          "THE SEQUENCING ARGUMENT\nDeliverable 03 points at Source and cost and at "
          "Support and renewal. Those sit in different value streams, so choosing "
          "between them is a decision about which stream to instrument first, not a "
          "scoring exercise.", "r", 13)
    return s


if __name__ == "__main__":
    p = build().save("pfg-process-flow")
    n = sum(len(v[3]) for v in G.values())
    print(f"  {p.name}  {len(json.loads(p.read_text())['elements'])} elements, "
          f"{len(G)} groups, {n} processes, {len(EDGE) + len(BROKEN)} edges")
