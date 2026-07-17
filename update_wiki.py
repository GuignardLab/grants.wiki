#!/usr/bin/env python3
"""Regenerate the grants wiki pages from https://www.appelsprojetsrecherche.fr/

Usage:
    python3 update_wiki.py [path/to/export.csv]

Without an argument, the current database is downloaded from the portal's
CSV export endpoint. The script rewrites Home.md, All-Grants.md,
Open-Calls.md, Closed-Calls.md, Grants-by-Funder.md and _Sidebar.md.
The hand-curated fellowship pages (Postdoc-Fellowships.md,
PhD-Fellowships.md) are never touched.
"""

import csv
import io
import re
import sys
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

EXPORT_URL = "https://www.appelsprojetsrecherche.fr/export-csv"
WIKI_DIR = Path(__file__).resolve().parent
NOW = datetime.now()


def load_rows(csv_path=None):
    if csv_path:
        text = Path(csv_path).read_text(encoding="utf-8-sig")
    else:
        with urllib.request.urlopen(EXPORT_URL) as resp:
            text = resp.read().decode("utf-8-sig")
    # Some fields start with a stray BOM character
    text = text.replace("﻿", "")
    return list(csv.DictReader(io.StringIO(text), delimiter=";"))


def parse_date(value):
    value = value.strip()
    if not value:
        return None
    return datetime.strptime(value, "%d/%m/%Y %H:%M")


def status_of(opening, closing):
    if closing and closing < NOW:
        return "closed"
    if opening and opening > NOW:
        return "upcoming"
    if closing:  # open now with a known deadline
        return "open"
    return "announced"  # pre-announcement, no dates yet


STATUS_LABEL = {
    "open": "🟢 Open",
    "upcoming": "🟠 Upcoming",
    "announced": "🔵 Announced",
    "closed": "🔴 Closed",
}


class Grant:
    def __init__(self, row):
        self.partner = row["Partenaire"].strip()
        self.title = row["Titre"].strip()
        self.description = row["Description"].strip()
        self.link = row["Lien de l'appel à projets"].strip()
        self.published = parse_date(row["Date de publication"])
        self.opening = parse_date(row["Date d'ouverture"])
        self.closing = parse_date(row["Date de clôture"])
        self.updated = parse_date(row["Date de mise à jour sur le portail"])
        self.status = status_of(self.opening, self.closing)


def md_escape(text):
    return text.replace("|", "\\|").replace("\n", " ")


def fmt(dt, with_time=False):
    if dt is None:
        return "—"
    return dt.strftime("%d %b %Y %H:%M") if with_time else dt.strftime("%d %b %Y")


def title_cell(g, max_len=110):
    title = md_escape(g.title)
    if len(title) > max_len:
        title = title[: max_len - 1].rstrip() + "…"
    return f"[{title}]({g.link})"


def table(grants, with_status=True, with_partner=True):
    header = []
    if with_status:
        header.append("Status")
    if with_partner:
        header.append("Funder")
    header += ["Call", "Opens", "Deadline"]
    lines = [
        "| " + " | ".join(header) + " |",
        "|" + "---|" * len(header),
    ]
    for g in grants:
        cells = []
        if with_status:
            cells.append(STATUS_LABEL[g.status])
        if with_partner:
            cells.append(md_escape(g.partner))
        cells += [title_cell(g), fmt(g.opening), fmt(g.closing, with_time=True)]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def sort_key(g):
    return (g.closing or datetime.max, g.opening or datetime.max, g.title)


def write(name, content):
    (WIKI_DIR / name).write_text(content.rstrip() + "\n", encoding="utf-8")
    print(f"wrote {name}")


def main():
    grants = [Grant(r) for r in load_rows(sys.argv[1] if len(sys.argv) > 1 else None)]
    by_status = defaultdict(list)
    for g in grants:
        by_status[g.status].append(g)
    for lst in by_status.values():
        lst.sort(key=sort_key)

    stamp = NOW.strftime("%d %b %Y")
    counts = Counter(g.partner for g in grants)
    active = by_status["open"] + by_status["upcoming"] + by_status["announced"]
    active.sort(key=sort_key)

    footer = (
        f"\n\n---\n*Data source: [appelsprojetsrecherche.fr]"
        f"(https://www.appelsprojetsrecherche.fr/) — last refreshed on {stamp}. "
        f"Regenerate with `python3 update_wiki.py`.*"
    )

    # --- Home ---
    home = [
        "# Grants wiki",
        "",
        "Quick tabular view of research funding opportunities, in three "
        "categories:",
        "",
        "| Category | Pages | Source |",
        "|---|---|---|",
        f"| 📋 **Grants** ({len(grants)} calls, "
        f"{len(by_status['open'])} open) | [Open & upcoming](Open-Calls) · "
        "[All grants](All-Grants) · [By funder](Grants-by-Funder) · "
        "[Closed](Closed-Calls) | auto-generated from "
        "[appelsprojetsrecherche.fr](https://www.appelsprojetsrecherche.fr/) |",
        "| 🧑‍🔬 **Postdoc fellowships** | [Postdoc-Fellowships]"
        "(Postdoc-Fellowships) | curated from [Eurodoc]"
        "(https://eurodoc.net/mobility-wg/individual-fellowships-in-europe-"
        "and-abroad) + French additions |",
        "| 🎓 **PhD fellowships** | [PhD-Fellowships](PhD-Fellowships) | "
        "curated from [Eurodoc]"
        "(https://eurodoc.net/mobility-wg/individual-fellowships-in-europe-"
        "and-abroad) + French additions |",
        "",
        f"**Grants:** {len(grants)} calls from {len(counts)} funders — "
        f"{len(by_status['open'])} open, {len(by_status['upcoming'])} upcoming, "
        f"{len(by_status['announced'])} announced (no dates yet), "
        f"{len(by_status['closed'])} closed.",
        "",
        "## Open calls (sorted by deadline)",
        "",
        table(by_status["open"]) if by_status["open"] else "*None at the moment.*",
        "",
        "## Upcoming & announced calls",
        "",
        table(by_status["upcoming"] + by_status["announced"])
        if (by_status["upcoming"] or by_status["announced"])
        else "*None at the moment.*",
        footer,
    ]
    write("Home.md", "\n".join(home))

    # --- Open calls (active only) ---
    write(
        "Open-Calls.md",
        "\n".join(
            [
                "# Open & upcoming calls",
                "",
                f"{len(active)} calls currently open, upcoming or announced, "
                "sorted by deadline.",
                "",
                table(active),
                footer,
            ]
        ),
    )

    # --- All grants ---
    all_sorted = sorted(grants, key=sort_key)
    write(
        "All-Grants.md",
        "\n".join(
            [
                "# All grants",
                "",
                f"All {len(grants)} calls in the database, sorted by deadline.",
                "",
                table(all_sorted),
                footer,
            ]
        ),
    )

    # --- Closed calls ---
    closed = sorted(by_status["closed"], key=sort_key, reverse=True)
    write(
        "Closed-Calls.md",
        "\n".join(
            [
                "# Closed calls",
                "",
                f"{len(closed)} closed calls, most recently closed first. "
                "Useful to spot recurring annual calls.",
                "",
                table(closed),
                footer,
            ]
        ),
    )

    # --- By funder ---
    by_partner = defaultdict(list)
    for g in grants:
        by_partner[g.partner].append(g)
    sections = [
        "# Grants by funder",
        "",
        "| Funder | Calls | Open/Upcoming |",
        "|---|---|---|",
    ]
    ordered = sorted(by_partner.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    for partner, lst in ordered:
        n_active = sum(1 for g in lst if g.status != "closed")
        anchor = re.sub(r"[^a-z0-9à-ÿ\- ]", "", partner.lower()).replace(" ", "-")
        sections.append(
            f"| [{md_escape(partner)}](#{anchor}) | {len(lst)} | {n_active} |"
        )
    for partner, lst in ordered:
        lst.sort(key=lambda g: (g.status == "closed", *sort_key(g)))
        sections += ["", f"## {partner}", "", table(lst, with_partner=False)]
    sections.append(footer)
    write("Grants-by-Funder.md", "\n".join(sections))

    # --- Sidebar ---
    write(
        "_Sidebar.md",
        "\n".join(
            [
                "**[Home](Home)**",
                "",
                "**📋 Grants**",
                "- [Open & upcoming calls](Open-Calls)",
                "- [All grants](All-Grants)",
                "- [Grants by funder](Grants-by-Funder)",
                "- [Closed calls](Closed-Calls)",
                "",
                "**🎓 Fellowships**",
                "- [Postdoc fellowships](Postdoc-Fellowships)",
                "- [PhD fellowships](PhD-Fellowships)",
                "",
                f"*Updated {stamp}*",
            ]
        ),
    )


if __name__ == "__main__":
    main()
