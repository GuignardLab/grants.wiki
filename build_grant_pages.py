#!/usr/bin/env python3
"""Generate one dedicated wiki page per curated grant programme, plus the
Grant-Programmes.md index that links to them.

This is separate from update_wiki.py (which auto-generates the dated call lists
from appelsprojetsrecherche.fr). Here the data is hand-curated below: to update
a grant, edit its entry in GRANTS and re-run:

    python3 build_grant_pages.py

Each grant becomes a page named  Grant-<Slug>.md.
"""

import re
import unicodedata
from datetime import datetime
from pathlib import Path

WIKI_DIR = Path(__file__).resolve().parent
STAMP = datetime.now().strftime("%d %b %Y")

# Everything from this marker to the end of a grant page is human-owned: the
# generator preserves it verbatim on every rebuild. This is the "comments"
# area that anyone can edit by hand in the wiki.
COMMENTS_START = (
    "<!-- LAB-COMMENTS:START — do not remove this line. Everything below it is "
    "preserved when the page is regenerated (build_grant_pages.py); edit freely. -->"
)


def seed_comments():
    """Default comments block used the first time a page gains the section."""
    return "\n".join([
        COMMENTS_START,
        "",
        "---",
        "",
        "## 💬 Comments & lab notes",
        "",
        "_For the lab: applying tips, internal deadlines, useful contacts, past "
        "experience (funded? rejected? reviewer feedback?), links to previous "
        "proposals… Everything below the marker above is **preserved** when the "
        "page is regenerated, so edit it freely._",
        "",
        "- _No comments yet — click **Edit** on this wiki page to add some._",
    ]) + "\n"


def merge_comments(auto_text, existing_path):
    """Append the human comments section to freshly generated auto content.

    If the page already exists and has a comments section, that section is kept
    exactly as-is; otherwise a fresh placeholder section is seeded.
    """
    comments = seed_comments()
    if existing_path.exists():
        old = existing_path.read_text(encoding="utf-8")
        idx = old.find(COMMENTS_START)
        if idx != -1:
            comments = old[idx:]
            if not comments.endswith("\n"):
                comments += "\n"
    return auto_text + "\n" + comments

# Category labels (order defines the index sections)
CATEGORIES = [
    ("eu", "🇪🇺 European & international programmes"),
    ("fr-agency", "🇫🇷 French agencies & national programmes"),
    ("fr-foundation", "🏛️ French foundations & charities"),
    ("intl-foundation", "🌍 International private foundations"),
]

# on_portal = also appears in appelsprojetsrecherche.fr (-> our auto call lists)
GRANTS = [
    # ---------------- European & international ----------------
    {
        "cat": "eu", "name": "ERC Starting Grant", "funder": "European Research Council (ERC)",
        "url": "https://erc.europa.eu/apply-grant/starting-grant",
        "amount": "up to €1.5M (+ up to €1M for eligible extra costs)", "duration": "5 years",
        "eligibility": "PI 2–7 years after PhD, any nationality, host in EU / associated country",
        "fields": "All fields (bottom-up)", "timing": "One call per year, deadline usually early autumn",
        "what": "Frontier, high-risk/high-gain research led by an emerging independent PI. Funds the PI, team and running costs to establish a first independent research group.",
        "how": "Submit via the [EU Funding & Tenders Portal](https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/home). Single evaluation on scientific excellence.",
        "notes": "Portability across Europe is a key feature — you can move the grant with you.",
    },
    {
        "cat": "eu", "name": "ERC Consolidator Grant", "funder": "European Research Council (ERC)",
        "url": "https://erc.europa.eu/apply-grant/consolidator-grant",
        "amount": "up to €2M (+ up to €1M extra)", "duration": "5 years",
        "eligibility": "PI 7–12 years after PhD", "fields": "All fields",
        "timing": "Annual call", "what": "Consolidating an independent research team and an ambitious programme in mid-career.",
        "how": "Via the EU Funding & Tenders Portal; excellence-only evaluation.",
        "notes": "",
    },
    {
        "cat": "eu", "name": "ERC Advanced Grant", "funder": "European Research Council (ERC)",
        "url": "https://erc.europa.eu/apply-grant/advanced-grant",
        "amount": "up to €2.5M (+ up to €1M extra)", "duration": "5 years",
        "eligibility": "Established research leaders with a significant track record", "fields": "All fields",
        "timing": "Annual call", "what": "Ambitious, ground-breaking projects from established PIs.",
        "how": "Via the EU Funding & Tenders Portal.", "notes": "",
    },
    {
        "cat": "eu", "name": "ERC Synergy Grant", "funder": "European Research Council (ERC)",
        "url": "https://erc.europa.eu/apply-grant/synergy-grant",
        "amount": "up to €10M (+ up to €4M extra)", "duration": "6 years",
        "eligibility": "Groups of 2–4 PIs bringing complementary skills", "fields": "All fields",
        "timing": "Annual call", "what": "Problems that can only be tackled by the synergy of several PIs and their groups.",
        "how": "Via the EU Funding & Tenders Portal.", "notes": "",
    },
    {
        "cat": "eu", "name": "Horizon Europe (Pillar II)", "funder": "European Commission",
        "url": "https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/programmes/horizon",
        "amount": "Varies by topic (often €2–10M per consortium)", "duration": "3–5 years typically",
        "eligibility": "Consortia (usually ≥3 partners from different countries)", "fields": "Health, Climate, Digital, Food, Security… (thematic clusters)",
        "timing": "Rolling topic-based calls with fixed cut-offs (see the work programmes)",
        "what": "Collaborative, application-driven research answering the EU's global challenges, organised in thematic clusters.",
        "how": "Find topics and apply on the [EU Funding & Tenders Portal](https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/home).",
        "notes": "Your institution's European office usually helps build the consortium and budget.",
    },
    {
        "cat": "eu", "name": "MSCA (team-level actions)", "funder": "European Commission",
        "url": "https://marie-sklodowska-curie-actions.ec.europa.eu/",
        "amount": "Varies (Doctoral Networks, Staff Exchanges, COFUND)", "duration": "Varies",
        "eligibility": "Networks / institutions (not the individual, for these actions)", "fields": "All fields",
        "timing": "Annual calls per action", "what": "Structuring and mobility funding at the team/network level — Doctoral Networks (train PhDs), Staff Exchanges (secondments), COFUND (co-fund fellowship programmes).",
        "how": "Via the EU Funding & Tenders Portal.",
        "notes": "For individual MSCA Postdoctoral Fellowships see [Postdoc fellowships](Postdoc-Fellowships); for Doctoral Networks positions see [PhD fellowships](PhD-Fellowships).",
    },
    {
        "cat": "eu", "name": "HFSP Research Grants", "funder": "Human Frontier Science Program (Strasbourg)",
        "url": "https://www.hfsp.org/funding/hfsp-funding/research-grants",
        "amount": "up to ~$400k per team per year", "duration": "3 years",
        "eligibility": "Intercontinental teams of 2–4 PIs; each PI with an independent lab in an HFSP member country (France qualifies)", "fields": "Life sciences, incl. interdisciplinary with physics/maths/CS/engineering",
        "timing": "Annual cycle — letter of intent ~spring", "what": "Novel, interdisciplinary, frontier collaborations in the life sciences by teams that must span countries and, ideally, continents.",
        "how": "Register the letter of intent on the [HFSP portal](https://www.hfsp.org/). Program Grants (any career stage) and Early Career Grants.",
        "notes": "Collaboration across borders is mandatory; preliminary results are not required.",
    },
    {
        "cat": "eu", "name": "ERA-NET & European partnership calls", "funder": "European partnerships (via ANR & others)",
        "url": "https://www.appelsprojetsrecherche.fr/", "on_portal": True,
        "amount": "Varies", "duration": "Varies",
        "eligibility": "Transnational consortia", "fields": "Thematic (biodiversity, water, health…)",
        "timing": "Regular transnational joint calls", "what": "Co-funded transnational calls (Biodiversa+, Water4All, JPIs, partnerships) where several national agencies fund a joint consortium.",
        "how": "Surfaced in our [Open & upcoming calls](Open-Calls); apply via the lead agency (often ANR for French partners).",
        "notes": "",
    },
    # ---------------- French agencies ----------------
    {
        "cat": "fr-agency", "name": "ANR – AAPG (Appel à projets générique)", "funder": "Agence Nationale de la Recherche",
        "url": "https://anr.fr/en/", "on_portal": True,
        "amount": "Varies by instrument (JCJC, PRC, PRCE)", "duration": "up to 4 years",
        "eligibility": "Researchers in French labs; JCJC targets young researchers", "fields": "All fields",
        "timing": "Main annual French call — pre-proposals usually in autumn, full proposals in spring",
        "what": "The flagship French project-funding call. JCJC (Jeunes Chercheuses et Jeunes Chercheurs) for young PIs, PRC for collaborative projects, PRCE with a company partner.",
        "how": "Two-stage submission on the [ANR site](https://anr.fr/en/).",
        "notes": "Winning an ANR JCJC/PRC also unlocks eligibility for several foundation grants (e.g. Fyssen).",
    },
    {
        "cat": "fr-agency", "name": "ANR – other instruments", "funder": "Agence Nationale de la Recherche",
        "url": "https://anr.fr/en/anrs-role-in-research/values-and-commitments/funding-instruments/", "on_portal": True,
        "amount": "Varies", "duration": "Varies",
        "eligibility": "French labs and consortia", "fields": "Programme-specific",
        "timing": "Throughout the year", "what": "France 2030 PEPR programmes, MRSEI (setting up EU/international networks), ASTRID (dual-use), LabCom (joint labs with SMEs), AI Chairs and more.",
        "how": "See the individual calls on the ANR site; many appear in our [Open & upcoming calls](Open-Calls).",
        "notes": "",
    },
    {
        "cat": "fr-agency", "name": "ATIP-Avenir", "funder": "CNRS & Inserm (with Fondation Bettencourt Schueller)",
        "url": "https://www.fondationbs.org/en/what-we-do/life-sciences/atip-avenir-program",
        "amount": "€300k over 3 years (+ CNRS/Inserm support)", "duration": "3 years (renewable)",
        "eligibility": "Young researchers wishing to set up / move / return a team to France", "fields": "Life sciences",
        "timing": "Annual call (typically autumn)", "what": "A team-creation package letting a young PI start an independent group in a French host lab, with salary, running costs and a starting grant.",
        "how": "Apply through the [ATIP-Avenir programme](https://www.fondationbs.org/en/what-we-do/life-sciences/atip-avenir-program).",
        "notes": "Often a stepping stone toward an ERC Starting Grant.",
    },
    {
        "cat": "fr-agency", "name": "Inserm – calls", "funder": "Inserm",
        "url": "https://www.inserm.fr/", "on_portal": True,
        "amount": "Varies", "duration": "Varies",
        "eligibility": "Biomedical researchers in France", "fields": "Biomedical & health",
        "timing": "Several calls per year", "what": "Programmes across international, translational and thematic biomedical research.",
        "how": "See [Inserm calls](https://contrats-recherche.go.inserm.fr/informations-appels-a-projets/) and our [call lists](Open-Calls).",
        "notes": "",
    },
    {
        "cat": "fr-agency", "name": "INCa", "funder": "Institut National du Cancer",
        "url": "https://www.e-cancer.fr/", "on_portal": True,
        "amount": "Varies", "duration": "Varies",
        "eligibility": "Cancer researchers in France", "fields": "Cancer research (basic, clinical, SHS)",
        "timing": "Multiple annual calls", "what": "France's national cancer institute funds a broad portfolio of cancer research calls (PLBIO, PRT-K, high-risk/high-gain, paediatric…).",
        "how": "Apply via the [INCa site](https://www.e-cancer.fr/); many calls appear in our [Open & upcoming calls](Open-Calls).",
        "notes": "",
    },
    {
        "cat": "fr-agency", "name": "ADEME", "funder": "Agence de la transition écologique",
        "url": "https://www.ademe.fr/", "on_portal": True,
        "amount": "Varies", "duration": "Varies",
        "eligibility": "Research & innovation actors in France", "fields": "Energy, environment, ecological transition",
        "timing": "Regular calls", "what": "Research and innovation funding on the ecological and energy transition.",
        "how": "See the [ADEME site](https://www.ademe.fr/) and our [call lists](Open-Calls).",
        "notes": "",
    },
    {
        "cat": "fr-agency", "name": "A*Midex (Aix-Marseille IDEX)", "funder": "Fondation universitaire A*Midex — Aix-Marseille Université",
        "url": "https://amidex.univ-amu.fr/en/about-the-foundation",
        "apply_url": "https://www.univ-amu.fr/en/public/calls-projects-progress-amidex",
        "amount": "~€286k average per project (foundation runs ~€26M/year)", "duration": "Varies",
        "eligibility": "Researchers within the Aix-Marseille University perimeter and its partners (CNRS, Inserm, IRD, CEA, AP-HM…)", "fields": "All fields — emergent, interdisciplinary, innovative",
        "timing": "5–10 calls per year", "what": "The Aix-Marseille Initiative of Excellence funds top-level, interdisciplinary research and training projects, international recruitments and emerging teams in the AMU cluster.",
        "how": "See the [current A*Midex calls](https://www.univ-amu.fr/en/public/calls-projects-progress-amidex).",
        "notes": "Local to Aix-Marseille; relevant if you are (or partner with) an AMU-perimeter lab. Since 2013, 400+ projects funded.",
    },
    {
        "cat": "fr-agency", "name": "Académie des sciences – subventions & prix", "funder": "Académie des sciences (Institut de France)",
        "url": "https://www.academie-sciences.fr/fr/Subventions-et-prix/",
        "apply_url": "https://prix.academie-sciences.fr/public.aspx",
        "amount": "Varies by prize/subvention (research portions up to ~€200k for major Del Duca prizes)", "duration": "Varies",
        "eligibility": "French and, for some, European researchers; several schemes target young team leaders (e.g. Del Duca subventions, PI < 45)", "fields": "All sciences",
        "timing": "Annual calls for applications", "what": "Beyond honorific prizes, the Académie (and hosted foundations such as Simone & Cino Del Duca) awards research subsidies — grants with a substantial 'research portion' funding the laureate's team.",
        "how": "Browse and apply on the [Académie's calls portal](https://prix.academie-sciences.fr/public.aspx).",
        "notes": "The Grand Prix scientifique (Fondation Del Duca) funds an ambitious project (~€200k research portion); the Del Duca subventions support young French teams (~€75k).",
    },
    # ---------------- French foundations & charities ----------------
    {
        "cat": "fr-foundation", "name": "FRM – Équipes & Amorçage de jeunes équipes", "funder": "Fondation pour la Recherche Médicale",
        "url": "https://www.frm.org/en/programmes", "on_portal": True,
        "amount": "Varies (team labels are substantial multi-year)", "duration": "up to 3–4 years",
        "eligibility": "Established teams (Équipes FRM) and young PIs starting a group in France (Amorçage)", "fields": "Biology & health",
        "timing": "Annual calls", "what": "The FRM funds ~400 projects a year: the 'Équipes FRM' label for recognised teams and 'Amorçage de jeunes équipes' to help a young PI set up a new group in France.",
        "how": "Apply via the [FRM programmes](https://www.frm.org/en/programmes).",
        "notes": "FRM also funds PhD 4th-year and postdoc fellowships — see the fellowship pages.",
    },
    {
        "cat": "fr-foundation", "name": "Fondation Bettencourt Schueller – Impulscience", "funder": "Fondation Bettencourt Schueller",
        "url": "https://www.fondationbs.org/en/what-we-do/life-sciences/impulscience",
        "amount": "Substantial long-term support (≈€2.3M reported)", "duration": "Long-term (multi-year)",
        "eligibility": "Mid-career life-science PIs", "fields": "Life sciences",
        "timing": "Annual call", "what": "Long-term, flexible funding to protect the freedom of innovation of mid-career life-science group leaders.",
        "how": "Apply via [Impulscience](https://www.fondationbs.org/en/what-we-do/life-sciences/impulscience).",
        "notes": "The foundation also co-funds ATIP-Avenir and other life-science programmes.",
    },
    {
        "cat": "fr-foundation", "name": "Fondation Fyssen – Research Grants", "funder": "Fondation Fyssen",
        "url": "https://www.fondationfyssen.fr/en/our-actions/research-grants/",
        "amount": "up to €100k", "duration": "1 year",
        "eligibility": "PI 3–10 years after PhD building an autonomous team in a French institution", "fields": "Mechanisms of behaviour & cognition — neuroscience, ethology, psychology, anthropology, palaeontology, archaeology",
        "timing": "Annual call", "what": "Supports setting up and running an autonomous research team on the logical/ontogenetic/phylogenetic mechanisms of behaviour.",
        "how": "Apply via the [Fyssen research grants page](https://www.fondationfyssen.fr/en/our-actions/research-grants/).",
        "notes": "Recipients of ATIP-Avenir or ANR JCJC are eligible. Fyssen also runs postdoctoral fellowships.",
    },
    {
        "cat": "fr-foundation", "name": "Fondation ARC", "funder": "Fondation ARC pour la recherche sur le cancer",
        "url": "https://www.fondation-arc.org/espace-chercheur", "on_portal": True,
        "amount": "Varies", "duration": "Varies",
        "eligibility": "Cancer researchers in French labs", "fields": "Cancer research",
        "timing": "Annual calls", "what": "Projects, team support and fellowships across fundamental, translational and clinical cancer research.",
        "how": "See the [ARC researcher area](https://www.fondation-arc.org/espace-chercheur).",
        "notes": "",
    },
    {
        "cat": "fr-foundation", "name": "Ligue contre le Cancer", "funder": "Ligue nationale contre le cancer",
        "url": "https://www.ligue-cancer.net/chercheurs", "on_portal": True,
        "amount": "Varies", "duration": "Varies",
        "eligibility": "Cancer researchers in French labs", "fields": "Cancer research",
        "timing": "Annual calls", "what": "Projects, equipment, team labels ('Équipe labellisée') and fellowships in cancer research.",
        "how": "See the [Ligue researcher page](https://www.ligue-cancer.net/chercheurs).",
        "notes": "",
    },
    {
        "cat": "fr-foundation", "name": "Fondation de France", "funder": "Fondation de France",
        "url": "https://www.fondationdefrance.org/fr/trouver-une-aide", "on_portal": True,
        "amount": "Varies by sub-foundation", "duration": "Varies",
        "eligibility": "Depends on the theme/sub-foundation", "fields": "Many (health, environment, research…)",
        "timing": "Multiple calls year-round", "what": "An umbrella hosting hundreds of sheltered foundations, many of which fund research calls in specific areas.",
        "how": "Search the [Fondation de France aid directory](https://www.fondationdefrance.org/fr/trouver-une-aide).",
        "notes": "",
    },
    {
        "cat": "fr-foundation", "name": "Fondation Pour l'Audition", "funder": "Fondation Pour l'Audition",
        "url": "https://www.fondationpourlaudition.org/", "on_portal": True,
        "amount": "Varies", "duration": "Varies",
        "eligibility": "Hearing-science researchers", "fields": "Hearing / audition research",
        "timing": "Annual calls", "what": "Projects, laboratory support and fellowships dedicated to hearing research.",
        "how": "See the [Fondation Pour l'Audition site](https://www.fondationpourlaudition.org/).",
        "notes": "",
    },
    {
        "cat": "fr-foundation", "name": "Fondation Maladies Rares", "funder": "Fondation Maladies Rares",
        "url": "https://fondation-maladiesrares.org/le-financement-des-projets-scientifiques/",
        "amount": "Varies (e.g. SHS call up to €200k)", "duration": "12–36 months",
        "eligibility": "Researchers working on rare diseases (incl. partnerships with DGOS, health-care networks, companies)", "fields": "Rare diseases — genomics/OMICS, SHS, models, screening",
        "timing": "4–6 calls per year", "what": "Supports research into the causes, mechanisms and treatment of rare diseases, and gives access to technology platforms (next-gen sequencing, animal models, high-throughput screening).",
        "how": "See [funding of scientific projects](https://fondation-maladiesrares.org/le-financement-des-projets-scientifiques/).",
        "notes": "Not currently listed on appelsprojetsrecherche.fr — check the foundation site directly.",
    },
    {
        "cat": "fr-foundation", "name": "Fondation pour la Recherche sur le Cerveau (FRC)", "funder": "Fondation pour la Recherche sur le Cerveau — FRC / Neurodon",
        "url": "https://www.frcneurodon.org/chercheur/",
        "apply_url": "https://www.frcneurodon.org/informer-sur-la-recherche/appels-a-projet-en-cours/",
        "amount": "Varies; Espoir en Tête funds costly shared equipment", "duration": "Varies",
        "eligibility": "Brain-research teams in French labs/hospitals", "fields": "Neuroscience — all brain pathologies (cross-disciplinary)",
        "timing": "Annual call with a rotating theme (2026–2029: 'The Brain in Balance')", "what": "Funds cross-disciplinary brain research on an annual collective theme, plus the Rotary 'Espoir en Tête' programme that buys expensive shared equipment (MRI, confocal/electron/light-sheet microscopes…).",
        "how": "See [procedure & application](https://www.frcneurodon.org/informer-sur-la-recherche/appels-a-projet-en-cours/candidater/).",
        "notes": "Recognised of public interest since 2025. Not currently on appelsprojetsrecherche.fr.",
    },
    # ---------------- International private foundations ----------------
    {
        "cat": "intl-foundation", "name": "Chan Zuckerberg Initiative (CZI)", "funder": "Chan Zuckerberg Initiative",
        "url": "https://chanzuckerberg.com/science/programs-resources/",
        "amount": "Varies by RFA", "duration": "Varies",
        "eligibility": "Many RFAs are international and open to non-US institutions", "fields": "Life science & open-science tools",
        "timing": "Rolling RFAs", "what": "Funds imaging, single-cell biology, open-source software, and disease-network science, often in collaboration with Wellcome and the Kavli Foundation.",
        "how": "Browse current [CZI grants](https://chanzuckerberg.com/grants-ventures/grants/).",
        "notes": "Check each RFA's eligibility — some are US-only, many are global.",
    },
    {
        "cat": "intl-foundation", "name": "Wellcome Trust", "funder": "Wellcome",
        "url": "https://wellcome.org/grant-funding/schemes",
        "amount": "Varies (Discovery Awards, Early-Career Awards…)", "duration": "up to 8 years for some schemes",
        "eligibility": "Several schemes are open to eligible organisations outside the UK", "fields": "Health, discovery research, climate & health, infectious disease, mental health",
        "timing": "Scheme-dependent, mostly annual/biannual", "what": "Major charitable funder of discovery and health research; flagship Discovery Awards and Early-Career Awards support individuals and teams.",
        "how": "Check scheme eligibility on the [Wellcome funding pages](https://wellcome.org/grant-funding/schemes).",
        "notes": "Confirm your organisation's eligibility — some schemes require an approved non-UK host.",
    },
    {
        "cat": "intl-foundation", "name": "Volkswagen Foundation", "funder": "VolkswagenStiftung",
        "url": "https://www.volkswagenstiftung.de/en",
        "amount": "Varies by initiative", "duration": "Varies",
        "eligibility": "Several initiatives open to researchers outside Germany", "fields": "Interdisciplinary, high-risk, 'Momentum', 'Freigeist', challenge-led calls",
        "timing": "Initiative-dependent", "what": "Germany's largest private research funder; backs unconventional, interdisciplinary and high-risk projects, several with international eligibility.",
        "how": "See the [current initiatives](https://www.volkswagenstiftung.de/en/funding).",
        "notes": "",
    },
    {
        "cat": "intl-foundation", "name": "Simons Foundation", "funder": "Simons Foundation (USA)",
        "url": "https://www.simonsfoundation.org/funding-opportunities/",
        "amount": "Varies (Targeted/Collaboration grants; up to 5 years)", "duration": "up to 5 years",
        "eligibility": "Supports domestic and international research; non-US PIs can request part of their calendar-year salary", "fields": "Mathematics & Physical Sciences, Life Sciences, autism (SFARI), Education & Outreach",
        "timing": "Rolling letters of intent for several programmes", "what": "US private funder of basic science. Targeted Grants (high-risk maths/physics/CS), Collaborations, and division-specific life-science programmes.",
        "how": "Browse [Simons funding opportunities](https://www.simonsfoundation.org/funding-opportunities/); many start with a letter of intent.",
        "notes": "Explicitly open to non-US institutions — relevant for French labs. Not on appelsprojetsrecherche.fr.",
    },
    {
        "cat": "intl-foundation", "name": "NOMIS Foundation", "funder": "NOMIS Foundation (Switzerland)",
        "url": "https://nomisfoundation.ch/research/",
        "amount": "Multi-year support", "duration": "Typically 3–5 years",
        "eligibility": "Established PIs with an outstanding track record in high-risk basic research", "fields": "All disciplines (insight-driven, pioneering science)",
        "timing": "No open call", "what": "Backs pioneering researchers pursuing bold, unconventional, insight-driven basic research across all fields.",
        "how": "⚠️ **By nomination only** — NOMIS does **not** accept unsolicited applications. Candidates are identified through its network of senior-scientist nominators, then interviewed and site-visited.",
        "notes": "Also runs the NOMIS fellowships (e.g. NOMIS-ISTA). Not on appelsprojetsrecherche.fr.",
    },
]

DATABASES = [
    ("[appelsprojetsrecherche.fr](https://www.appelsprojetsrecherche.fr/)", "French agencies & foundations", "Powers this wiki's [auto-generated call lists](Open-Calls) — CSV export available"),
    ("[EU Funding & Tenders Portal](https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/home)", "All EU funding (ERC, Horizon, MSCA…)", "Official submission portal for European calls"),
    ("[EURAXESS funding search](https://euraxess.ec.europa.eu/funding/search)", "Europe-wide fellowships & grants", "Best single search across countries"),
    ("[fund•it (fundit.fr)](https://fundit.fr/en/calls)", "Funding & mobility, esp. SSH", "Every call guaranteed open to French-affiliated scholars"),
    ("[scientifyRESEARCH](https://www.scientifyresearch.org/grants/)", "Worldwide, all disciplines", "Curated, updated daily; free tier + email alerts"),
    ("[Inserm – appels à projets](https://contrats-recherche.go.inserm.fr/informations-appels-a-projets/)", "Agencies, associations & foundations", "Well-maintained list incl. charity calls"),
    ("[CNRS Biologie (INSB) – appels d'offres](https://www.insb.cnrs.fr/fr/appels-offres)", "Life-science calls relevant in France", "Aggregates foundation & agency calls"),
]


def slug(name):
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    name = re.sub(r"[^\w\s-]", "", name).strip()
    return re.sub(r"[\s_]+", "-", name)


def page_name(g):
    return "Grant-" + slug(g["name"])


def render_page(g):
    rows = [
        ("Funder", g["funder"]),
        ("What it funds", g["what"]),
        ("Who can apply", g["eligibility"]),
        ("Fields", g["fields"]),
        ("Amount", g["amount"]),
        ("Duration", g["duration"]),
        ("Typical timing", g["timing"]),
    ]
    lines = [
        f"# {g['name']}",
        "",
        f"> **{g['funder']}** — see also the [grant index](Grant-Programmes) and, "
        "for dated open calls, [Open & upcoming calls](Open-Calls).",
        "",
        "| | |",
        "| --- | --- |",
    ]
    for k, v in rows:
        lines.append(f"| **{k}** | {v} |")
    lines += [
        "",
        "## How to apply",
        "",
        g["how"],
    ]
    if g.get("notes"):
        lines += ["", "## Notes", "", g["notes"]]
    lines += [
        "",
        "## Links",
        "",
        f"- Official page: <{g['url']}>",
    ]
    if g.get("apply_url"):
        lines.append(f"- Current calls: <{g['apply_url']}>")
    if g.get("on_portal"):
        lines.append("- Live dated calls from this funder often appear in "
                     "[Open & upcoming calls](Open-Calls) and [Grants by funder](Grants-by-Funder).")
    lines += [
        "",
        "---",
        "> ⚠️ Amounts, durations and dates are indicative and change every year — "
        "always confirm on the official page before applying.",
        "",
        f"*Facts above are auto-generated by `build_grant_pages.py` (last reviewed "
        f"{STAMP}) — edit the dataset there to change them. Free-form notes go in "
        f"the comments section below, which survives regeneration.*",
    ]
    return "\n".join(lines) + "\n"


def render_index():
    lines = [
        "# Grant programmes & databases",
        "",
        "Curated **project & team funding** for a lab based in **France** — each "
        "programme links to its own page with eligibility, amounts, timing and how "
        "to apply. For the live, dated list of calls, see "
        "[Open & upcoming calls](Open-Calls) and [All grants](All-Grants) "
        "(auto-generated from "
        "[appelsprojetsrecherche.fr](https://www.appelsprojetsrecherche.fr/)).",
        "",
        "> ⚠️ Deadlines shift every year — always confirm on the official page.",
        "",
    ]
    for cat, label in CATEGORIES:
        items = [g for g in GRANTS if g["cat"] == cat]
        if not items:
            continue
        lines += [f"## {label}", "", "| Programme | Funder | Amount | Timing |",
                  "| --- | --- | --- | --- |"]
        for g in items:
            lines.append(
                f"| [{g['name']}]({page_name(g)}) | {g['funder']} | "
                f"{g['amount']} | {g['timing']} |"
            )
        lines.append("")
    lines += ["## 🔎 Databases & aggregators (where new calls appear)", "",
              "| Source | Coverage | Why use it |", "| --- | --- | --- |"]
    for src, cov, why in DATABASES:
        lines.append(f"| {src} | {cov} | {why} |")
    lines += [
        "",
        "---",
        f"*Hand-curated index — {len(GRANTS)} programmes, last reviewed {STAMP}. "
        f"Edit the dataset in `build_grant_pages.py` and re-run it to update. "
        f"The weekly `update_wiki.py` job does not touch these pages.*",
    ]
    return "\n".join(lines) + "\n"


def main():
    seen = {}
    for g in GRANTS:
        name = page_name(g)
        if name in seen:
            raise SystemExit(f"Duplicate page slug: {name} ({g['name']} vs {seen[name]})")
        seen[name] = g["name"]
        path = WIKI_DIR / f"{name}.md"
        path.write_text(merge_comments(render_page(g), path), encoding="utf-8")
    (WIKI_DIR / "Grant-Programmes.md").write_text(render_index(), encoding="utf-8")
    print(f"wrote {len(GRANTS)} grant pages + Grant-Programmes.md")


if __name__ == "__main__":
    main()
