#!/usr/bin/env python3
"""Regenerate the grants wiki pages from https://www.appelsprojetsrecherche.fr/

Usage:
    python3 update_wiki.py [path/to/export.csv]

Without an argument, the current database is downloaded from the portal's
CSV export endpoint. The script rewrites Home.md, All-Grants.md,
Open-Calls.md, Closed-Calls.md, Grants-by-Funder.md and _Sidebar.md.
The hand-curated pages (Postdoc-Fellowships.md, PhD-Fellowships.md,
Applications-Tracker.md, and the Grant-*.md pages from
build_grant_pages.py) are never touched.
"""

import csv
import io
import re
import sys
import unicodedata
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from build_grant_pages import GRANTS, page_name

EXPORT_URL = "https://www.appelsprojetsrecherche.fr/export-csv"
WIKI_DIR = Path(__file__).resolve().parent
NOW = datetime.now()

# Maps a CSV "Partenaire" (short funder name) to the "funder" string used in
# build_grant_pages.py's GRANTS dataset, so open calls can link back to the
# matching curated Grant-*.md page (only funders with an on_portal grant page
# are worth matching; everything else is left unlinked).
PARTNER_ALIASES = {
    "ANR": "Agence Nationale de la Recherche",
    "INCa": "Institut National du Cancer",
    "ADEME": "Agence de la transition écologique",
    "Inserm": "Inserm",
    "Fondation Pour l'Audition": "Fondation Pour l'Audition",
    "Fondation de France": "Fondation de France",
    "Fondation ARC": "Fondation ARC pour la recherche sur le cancer",
    "Ligue contre le Cancer": "Ligue nationale contre le cancer",
    "Ligue Nationale Contre le Cancer": "Ligue nationale contre le cancer",
    "FRM": "Fondation pour la Recherche Médicale",
}


def _normalize(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def curated_link_for(g):
    """Return the Grant-*.md page slug matching this call's funder, if any."""
    funder_name = PARTNER_ALIASES.get(g.partner)
    if not funder_name:
        return None
    candidates = [cg for cg in GRANTS if cg.get("on_portal") and cg["funder"] == funder_name]
    if not candidates:
        return None
    if len(candidates) == 1:
        return page_name(candidates[0])
    # Ambiguous (e.g. several ANR programme pages) — disambiguate on keywords,
    # falling back to whichever candidate looks like the generic catch-all.
    text = _normalize(g.title + " " + g.description)
    for cg in candidates:
        if "aapg" in _normalize(cg["name"]) and ("aapg" in text or "generique" in text):
            return page_name(cg)
    fallback = next((cg for cg in candidates if "other" in cg["name"].lower()), candidates[0])
    return page_name(fallback)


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


def html_attr_escape(text):
    return (
        text.replace("&", "&amp;")
        .replace('"', "&quot;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def fmt(dt, with_time=False):
    if dt is None:
        return "—"
    return dt.strftime("%d %b %Y %H:%M") if with_time else dt.strftime("%d %b %Y")


def title_cell(g, max_len=110):
    title = md_escape(g.title)
    if len(title) > max_len:
        short = title[: max_len - 1].rstrip() + "…"
        # Plain markdown links can't carry a tooltip, so truncated titles use
        # an HTML anchor with the full title as its `title` attribute instead.
        cell = f'<a href="{g.link}" title="{html_attr_escape(g.title)}">{short}</a>'
    else:
        cell = f"[{title}]({g.link})"
    curated = curated_link_for(g)
    if curated:
        cell += f" ([programme info]({curated}))"
    return cell


def table(grants, with_status=True, with_partner=True):
    header = []
    if with_status:
        header.append("Status")
    if with_partner:
        header.append("Funder")
    header += ["Call", "Opens", "Deadline"]
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(["---"] * len(header)) + " |",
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


LINK_RE = re.compile(
    r'\((https://www\.appelsprojetsrecherche\.fr/appel/[^)]+)\)'
    r'|href="(https://www\.appelsprojetsrecherche\.fr/appel/[^"]+)"'
)


def extract_links(text):
    return {a or b for a, b in LINK_RE.findall(text)}


def main():
    grants = [Grant(r) for r in load_rows(sys.argv[1] if len(sys.argv) > 1 else None)]
    by_status = defaultdict(list)
    for g in grants:
        by_status[g.status].append(g)
    for lst in by_status.values():
        lst.sort(key=sort_key)

    # Snapshot the links already known before this run, to spot new calls.
    all_grants_path = WIKI_DIR / "All-Grants.md"
    previous_links = (
        extract_links(all_grants_path.read_text(encoding="utf-8"))
        if all_grants_path.exists()
        else None
    )

    stamp = NOW.strftime("%d %b %Y")
    counts = Counter(g.partner for g in grants)
    active = by_status["open"] + by_status["upcoming"] + by_status["announced"]
    active.sort(key=sort_key)
    dated = sorted(by_status["open"] + by_status["upcoming"], key=sort_key)
    announced = sorted(by_status["announced"], key=lambda g: (g.partner, g.title))
    new_calls = (
        sorted((g for g in active if g.link not in previous_links), key=sort_key)
        if previous_links is not None
        else []
    )

    footer = (
        f"\n\n---\n*Data source: [appelsprojetsrecherche.fr]"
        f"(https://www.appelsprojetsrecherche.fr/) — last refreshed on {stamp}. "
        f"Regenerate with `python3 update_wiki.py`.*"
    )

    # --- Home (landing page: only links to the 3 categories) ---
    home = [
        "# Grants wiki",
        "",
        "Funding opportunities for a research lab based in **France**, in three "
        "categories. Pick one:",
        "",
        "## 📋 [Grants](Grant-Programmes)",
        "",
        "Project & team funding (agencies, foundations, EU).",
        "",
        "- [Major grant programmes & databases](Grant-Programmes) — curated "
        "starting points (ERC, ANR, Horizon Europe, HFSP, foundations, "
        "aggregators)",
        f"- [Open & upcoming calls](Open-Calls) — {len(active)} live calls, "
        "auto-updated",
        f"- [All grants](All-Grants) — full list of {len(grants)} calls",
        "- [Grants by funder](Grants-by-Funder) — grouped by the "
        f"{len(counts)} funders",
        "- [Closed calls](Closed-Calls) — past calls, to anticipate recurring "
        "ones",
        "- [Applications tracker](Applications-Tracker) — what the lab has "
        "applied to, and outcomes",
        "",
        "## 🧑‍🔬 [Postdoc fellowships](Postdoc-Fellowships)",
        "",
        "Individual fellowships to host a postdoc in France or to go abroad.",
        "",
        "- [Postdoc fellowships](Postdoc-Fellowships)",
        "",
        "## 🎓 [PhD fellowships](PhD-Fellowships)",
        "",
        "Doctoral funding to do a PhD in France or a doctoral stay abroad.",
        "",
        "- [PhD fellowships](PhD-Fellowships)",
        "",
        "---",
        f"*The **Grants** call lists are auto-generated from "
        f"[appelsprojetsrecherche.fr](https://www.appelsprojetsrecherche.fr/) "
        f"({len(grants)} calls, {len(active)} active — refreshed {stamp}). "
        f"The programme, postdoc, PhD and tracker pages are hand-curated. "
        f"Regenerate the call lists with `python3 update_wiki.py`.*",
    ]
    write("Home.md", "\n".join(home))

    # --- Open calls (dated calls first, undated pre-announcements below) ---
    open_calls = [
        "# Open & upcoming calls",
        "",
        f"{len(active)} calls currently open, upcoming or announced "
        f"({len(dated)} with a known deadline, {len(announced)} pre-announced "
        "without dates yet). Each call that matches one of our curated grant "
        "pages links to its **programme info** for eligibility/amount context.",
        "",
    ]
    if previous_links is not None and new_calls:
        open_calls += [
            f"## 🆕 New since last refresh ({len(new_calls)})",
            "",
            table(new_calls),
            "",
        ]
    open_calls += [
        f"## 📅 Dated calls ({len(dated)})",
        "",
        "Sorted by deadline, soonest first.",
        "",
        table(dated),
        "",
        f"## 🔵 Announced — no dates yet ({len(announced)})",
        "",
        "Pre-announced by the funder but without a published opening/deadline "
        "date yet — not actionable, just here so nothing falls off the radar.",
        "",
        table(announced),
        footer,
    ]
    write("Open-Calls.md", "\n".join(open_calls))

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
        "| --- | --- | --- |",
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
                "- [Programmes & databases](Grant-Programmes)",
                "- [Open & upcoming calls](Open-Calls)",
                "- [All grants](All-Grants)",
                "- [Grants by funder](Grants-by-Funder)",
                "- [Closed calls](Closed-Calls)",
                "- [Applications tracker](Applications-Tracker)",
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
