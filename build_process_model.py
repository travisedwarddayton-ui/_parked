#!/usr/bin/env python3
"""PFG process decomposition, built the way an enterprise architect has to build it.

Decomposed by OPERATIONAL VALUE STREAM, not by org chart. That distinction is the
finding rather than a stylistic preference: the AI programme was decomposed by
department, twelve audits producing twenty eight scattered use cases, and a single
pilot then had to be chosen by scoring because nothing showed which ones served the
same flow of value. A value stream view shows that the flagship costing use case and
the chosen concierge pilot sit in DIFFERENT streams, so picking between them was never
a scoring question. It was a decision about which stream to instrument first.

Levels, in SAFe terms:
  L0  operational value stream, trigger to outcome
  L1  process group inside the stream
  L2  the processes themselves, taken verbatim from the twelve departmental audits

The transversal defects run as a band beneath every stream, because that is literally
how they behave: five irritants confirmed in all twelve audits. A per department fix
cannot reach them, which is why two prior audits produced documents and no action.

    /home/deathstar/reversing/bri/.venv/bin/python build_process_model.py
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from build_scenes import Scene, NAVY, GOLD, GREY, RED   # noqa: E402

# L0 stream, trigger to outcome, [(L1 group, [L2 processes], tone)]
STREAMS = [
    ("VS1  Acquire and win", "lead  to  signed contract", [
        ("Demand generation", ["creation de contenu", "gestion des plateformes et engagement",
                               "pilotage de l'acquisition", "suivi de la performance"], "n"),
        ("Commercial pilotage", ["pilotage commercial marque Les Mills",
                                 "gestion de la relation client", "gestion des offres partenaires",
                                 "pilotage et animation de la performance"], "n"),
        ("Contracting", ["processus de redaction", "gestion des contrats",
                         "gestion des documents commerciaux", "suivi des paiements"], "n"),
    ]),
    ("VS2  Equip the club", "order  to  installed asset", [
        ("Demand and planning", ["prevision de la demande", "gestion des risques",
                                 "gestion des revenus"], "n"),
        ("Source and cost", ["sourcing fournisseurs Pologne, Chine, France",
                             "COSTING TRANSPORT ET INSTALLATION",
                             "production de devis"], "r"),
        ("Deliver and install", ["gestion des commandes", "livraison et installation",
                                 "SAV, non structure",
                                 "suivi des relations clients strategiques"], "a"),
    ]),
    ("VS3  Train and certify", "enrolment  to  certification", [
        ("Programme design", ["creation de contenu pedagogique",
                              "certification Qualiopi"], "n"),
        ("Scheduling", ["planification des sessions",
                        "remplacement d'instructeurs certifies",
                        "gestion des annulations de formations",
                        "gestion des no shows"], "a"),
        ("Certification", ["suivi de dossiers individuels",
                           "suivi des certifications et echeances",
                           "gestion des partenariats"], "n"),
    ]),
    ("VS4  Operate programmes", "subscription  to  renewal", [
        ("Programme pilotage", ["pilotage des programmes aquatiques",
                                "processus d'acquisition de licences",
                                "gestion des plannings et des donnees"], "n"),
        ("Content production", ["pilotage des tournages video",
                                "montage, etalonnage, mixage, motion design",
                                "diffusion et validation des livrables"], "a"),
        ("Support and renewal", ["support B2B et B2I, non industrialise",
                                 "AGENT CONCIERGE CLUBS, pilote 90 jours",
                                 "suivi proactif des annulations de clubs"], "r"),
    ]),
]

ENABLE = [
    ("Finance and DAF", ["processus d'achats et factures fournisseurs",
                         "facturation et recouvrement", "rapprochement bancaire",
                         "cloture comptable", "prevision budgetaire", "suivi des creances"]),
    ("Legal and risk", ["gestion du RGPD", "pilotage des assurances et du contentieux",
                        "recouvrement contentieux", "gestion des impayes",
                        "traitement des donnees clients"]),
    ("Information systems", ["gestion des donnees fiable et securisee",
                             "cycle de vie des informations", "pilotage de projets majeurs",
                             "gestion de la relation client, planification des ressources"]),
    ("Marketing operations", ["gestion de projets sous Wrike", "suivi des taches",
                              "planification des delais et allocation des ressources"]),
]

DEFECTS = [
    "1  Doubles saisies systematiques.  Salesforce, Sage, Excel, SharePoint",
    "2  Aucune couche de persistance.  Rien n'atterrit et n'est conserve",
    "3  Latence des indicateurs.  Rapports a J+10 a J+15",
    "4  Shadow spreadsheets.  Aucun referentiel unique",
    "5  Usage IA non gouverne.  Risque RGPD",
    "6  Ni catalogue, ni lignage, ni qualite des donnees",
]

CW, GAP = 430, 40


def build():
    s = Scene()
    s.text(0, -132, "Planet Fitness Group  ·  process decomposition", 32, NAVY)
    s.text(0, -86, "Decomposed by operational value stream, not by org chart. "
                   "L2 processes are taken verbatim from the twelve departmental audits.",
           14, GREY)
    s.text(0, -58, "Red marks the process the programme was hired to fix.  "
                   "Amber marks a process the audits record as manual or unstructured.",
           13, GREY)

    y_after = 0
    for i, (name, flow, groups) in enumerate(STREAMS):
        x = i * (CW + GAP)
        s.box(x, 0, CW, 74, f"{name}\n{flow}", "w", 16)
        y = 94
        for gname, procs, tone in groups:
            body = gname + "\n" + "\n".join(f"   ·  {p}" for p in procs)
            h = 30 + len(procs) * 22 + 10
            s.box(x, y, CW, h, body, tone, 13)
            y += h + 16
        y_after = max(y_after, y)

    # enabling stream spans the operational ones, because it serves all of them
    total_w = len(STREAMS) * CW + (len(STREAMS) - 1) * GAP
    ey = y_after + 30
    s.box(0, ey, total_w, 60,
          "VS5  Enable the enterprise        supporting, spans every operational stream",
          "w", 16)
    ey += 78
    ew = (total_w - 3 * GAP) / 4
    for j, (gname, procs) in enumerate(ENABLE):
        body = gname + "\n" + "\n".join(f"   ·  {p}" for p in procs)
        s.box(j * (ew + GAP), ey, ew, 30 + len(procs) * 22 + 10, body, "n", 13)

    # the defects are a band because they cut every stream at once
    dy = ey + 30 + 6 * 22 + 60
    s.text(0, dy - 34, "TRANSVERSAL DEFECTS  ·  confirmed in all twelve audits, "
                       "which is why no departmental fix reaches them", 15, RED)
    bw = (total_w - 2 * GAP) / 3
    for k, d in enumerate(DEFECTS):
        s.box((k % 3) * (bw + GAP), dy + (k // 3) * 74, bw, 58, d, "r", 13)

    ay = dy + 2 * 74 + 40
    s.box(0, ay, total_w, 150,
          "What the decomposition shows that twelve departmental audits could not.\n\n"
          "The flagship costing use case sits in VS2, Equip the club. The chosen 90 day "
          "pilot sits in VS4, Operate programmes. They are different value streams, so "
          "the choice between them was never a scoring question.\n"
          "Defect 2 is upstream of defects 1, 3 and 4. Every stream reads its own "
          "numbers late because nothing lands and is kept between the systems of record "
          "and the reporting layer.", "a", 15)
    return s


if __name__ == "__main__":
    p = build().save("pfg-process-model")
    n = len(json.loads(p.read_text())["elements"])
    print(f"  {p.name}  {n} elements")
