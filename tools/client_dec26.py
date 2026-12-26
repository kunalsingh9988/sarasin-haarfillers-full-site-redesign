"""Apply the clinic's FAQ, article and treatment-page review."""
from html import escape

from bs4 import BeautifulSoup

from clinic_content import ANSWERS, CONCERNS

GUIDE = "/haarfiller-behandeling/"
TEAM_URL = "https://sarasinclinic.com/over-ons/team/"
CONSULT = ("We bekijken waar je haar dunner wordt, de conditie van je hoofdhuid en wanneer de uitval begon. "
           "We bespreken ook je medische voorgeschiedenis, eerdere behandelingen en verwachtingen.")
PLAN = ("Als Hairfiller geschikt is, bepalen we welke zones we behandelen op basis van het patroon en de omvang "
        "van de verdunning. Je reactie op de eerste sessies bepaalt of extra sessies zinvol zijn.")
START = "Het starttraject telt minimaal drie sessies, telkens met twee weken ertussen."
EVALUATION = "Afhankelijk van je reactie kan het traject tot zes sessies duren."
FOLLOW_UP = ("Bij maximale respons zijn extra startsessies meestal overbodig. We bespreken welk onderhoud bij je past.")
MAINTENANCE = ("Veel mannen komen ongeveer om de vier maanden terug. Voor vrouwen kunnen één of twee sessies per jaar volstaan. Je behandelaar stemt de opvolging af op jouw reactie.")
PREPARATION = ("Kom met een schone hoofdhuid, zonder gel, haarlak of haarvezels. Meld eventuele allergieën "
               "en relevante gezondheidsinformatie vóór de behandeling.")

OTHER_DOCTORS = (
    ("Dr. Maarten Doornaert", "Plastisch en reconstructief chirurg", "1-36600-73-210", "dr-doornaert.jpeg", TEAM_URL),
    ("Dr. Frank Hauspy", "Gynaecoloog · Menopauzeklachten", "1-44166-73-340", "dr-hauspy.png", TEAM_URL),
    ("Dr. Magnus", "Arts · Esthetische behandelingen", "1-01456-04-004", "dr-magnus.png", TEAM_URL),
)


def node(html):
    return BeautifulSoup(html, "html.parser").find()


def update_team(soup):
    section = soup.select_one(".team-doctor-panel")
    if not section or section.select_one(".clinic-specialists"):
        return
    section.select_one("h2").string = "Ons medisch team"
    section.select_one("h2 + p").string = (
        "Maak kennis met de Hairfiller-artsen, onze andere specialisten en de patiëntcoördinatie."
    )
    profiles = section.select_one(".doctor-profiles")
    profiles.insert_before(node('<h3 class="clinic-roster-heading">Hairfiller-artsen</h3>'))
    for card in profiles.select(".doctor-profile:has(.team-practice-details)"):
        details = card.select_one(".team-practice-details")
        details.summary.string = "Ervaring, beschikbaarheid en specialisaties"
        for paragraph in card.select(":scope > div > p")[2:]:
            details.summary.insert_after(paragraph.extract())
    coordination = profiles.select_one(".coordinator-profile")
    if coordination:
        profiles.insert_after(coordination.extract())

    doctors = "".join(
        f'<article class="doctor-profile"><img src="/assets/clinic-media/{photo}" alt="" loading="lazy" decoding="async" width="400" height="400">'
        f'<div><h3>{name}</h3><p>{role}</p><p>RIZIV-nummer <span>{number}</span></p>'
        f'<a class="inline-link" href="{url}">Profiel bij Sarasin Clinic</a></div></article>'
        for name, role, number, photo, url in OTHER_DOCTORS
    )
    profiles.insert_after(node('<section class="clinic-specialists"><h3 class="clinic-roster-heading">Andere artsen bij Sarasin Clinic</h3>'
                               f'<div class="doctor-profiles">{doctors}</div></section>'))
    for image in soup.select(".places-grid > a > img"):
        wrapper = node('<div class="clinic-photo"></div>')
        if "gent-exterieur" in image["src"]:
            wrapper["class"].append("clinic-photo--latem")
        image.wrap(wrapper)
        image["loading"] = "lazy"


def update_guide(soup):
    if source := soup.select_one(".hair-secondary-source"):
        source.decompose()
    if cause_link := soup.select_one('.hair-causes a[href="/faq/#kennisbank"]'):
        cause_link["href"] = "/blog/"
        cause_link.string = "Lees verder over haarverlies"
    if guide_copy := soup.select_one(".hair-education .hair-feedback-copy > p"):
        guide_copy.string = ("Een haar groeit, gaat over in rust en valt uiteindelijk uit. Daarna kan uit hetzelfde haarzakje "
                             "een nieuw haar groeien. Bij erfelijke haaruitval kunnen opeenvolgende haren steeds korter en fijner worden.")
    journey = soup.select_one(".journey-overview")
    if not journey:
        return
    if link := journey.select_one('a[href="#nazorg-hairfiller"]'):
        link.clear()
        link.string = "Bekijk de nazorg"
    if soup.select_one(".guide-consult"):
        return
    steps = {
        "wat-je-merkt": "Je haar wordt dunner, je scheiding breder of je verliest meer haar dan gewoonlijk.",
        "het-haarconsult": "We beoordelen je hoofdhuid, het patroon van haarverlies en je medische voorgeschiedenis.",
        "eerste-behandeling": START,
        "opvolging": "We evalueren je reactie en stemmen het onderhoud op jouw situatie af.",
    }
    for identifier, copy in steps.items():
        if paragraph := journey.select_one(f"#{identifier} p"):
            paragraph.string = copy
    journey.find_parent("section").insert_after(node(f'''<section class="guide-consult" aria-labelledby="guide-consult-title">
      <div class="guide-consult-copy">
        <h2 id="guide-consult-title">Wat gebeurt er tijdens het haarconsult?</h2>
        <p>{CONSULT}</p><p>{PLAN}</p>
      </div>
      <div class="guide-protocol">
        <h2>Hoeveel behandelingen heb ik nodig?</h2>
        <ol class="pricing-protocol">
          <li><strong>Start · Minimaal 3 behandelingen</strong><p>Telkens met twee weken ertussen.</p></li>
          <li><strong>Evaluatie · Tot 6 behandelingen</strong><p>{EVALUATION}</p></li>
          <li><strong>Vervolg · Onderhoud op maat</strong><p>{FOLLOW_UP}</p></li>
        </ol>
        <a class="inline-link" href="#nazorg-hairfiller">Opvolging en onderhoud</a>
        <a class="inline-link" href="/voor-en-na/">Voor-en-nafoto’s</a>
      </div>
    </section>'''))
    if before := soup.select_one(".client-beforecare .care-card"):
        if before.h3:
            before.h3.decompose()
        before.p.string = PREPARATION
    if followup := soup.select_one(".client-aftercare .care-card:last-child p"):
        followup.string = START + " " + MAINTENANCE
        if link := followup.find_next_sibling("a"):
            link["href"] = "#guide-consult-title"


def update_faq(soup):
    main = soup.main
    if main.select_one(".faq-directory"):
        return
    intake = (
        ("wat-is-haarfiller", "Wat is Hairfiller?", "Hairfiller is een behandeling waarbij een product met hyaluronzuur en peptiden in de hoofdhuid wordt geïnjecteerd.", GUIDE, "Hoe Hairfiller werkt"),
        ANSWERS[0],
        ("consult", "Wat onderzoekt de behandelaar tijdens het haarconsult?", CONSULT, GUIDE + "#guide-consult-title", "Bekijk het haarconsult"),
        ("behandelplan", "Hoe wordt mijn behandelplan bepaald?", PLAN, GUIDE + "#guide-consult-title", "Van consult tot behandeling"),
        ("sessies", "Hoeveel Hairfiller-sessies heb ik nodig?", START + " " + EVALUATION, "/prijzen/#section-6", "Bekijk prijzen en sessies"),
        ("locaties", "Waar kan ik een Hairfillerbehandeling krijgen?", "Sarasin Clinic biedt Hairfiller aan in Sint-Martens-Latem en Beveren.", "/sarasin-clinic/#onze-locaties", "Bekijk beide locaties"),
        ANSWERS[-1],
    )
    care = (
        ("voorbereiding", "Hoe bereid ik me voor op Hairfiller?", PREPARATION, GUIDE + "#voorzorg-hair-filler", "Meer over voorbereiding"),
        ("nazorg", "Wanneer mag ik mijn haar weer wassen of sporten?", "Sla haar wassen, sporten en hoofdhuidmassage over op de behandeldag. De volgende dag kun je je gewone activiteiten hervatten. Volg het persoonlijke advies van je behandelaar.", GUIDE + "#nazorg-hairfiller", "Bekijk alle nazorg"),
        ("risicos", "Welke reacties kunnen optreden na Hairfiller?", "De hoofdhuid kan tijdelijk warm aanvoelen of licht jeuken. Er kunnen kleine bultjes op de prikplaatsen ontstaan. Neem bij aanhoudende of toenemende klachten contact op met de kliniek.", GUIDE + "#nazorg-hairfiller", "Lees de nazorg"),
        ANSWERS[3],
    )
    hair_loss = tuple((key, question, answer, href, label) for key, _, question, answer, href, label in CONCERNS)
    primary_links = {
        "geschikt": (GUIDE + "#voor-wie", "Bekijk wanneer Hairfiller geschikt kan zijn"),
    }
    groups = []
    for heading, identifier, questions in (
        ("Haaruitval", "vragen-haarverlies", hair_loss),
        ("Consult en behandeling", "consult-en-behandeling", intake),
        ("Voorbereiding en nazorg", "voorbereiding-en-nazorg", care),
    ):
        rows = []
        for key, question, answer, href, label in questions:
            href, label = primary_links.get(key, (href, label))
            rows.append(f'<details class="faq-entry" id="{key}"><summary>{escape(question)}</summary>'
                        f'<div class="faq-entry-copy"><p>{escape(answer)}</p>'
                        f'<a class="inline-link" href="{href}">{escape(label)}</a></div></details>')
        groups.append(f'<section aria-labelledby="{identifier}"><h2 id="{identifier}">{heading}</h2>{"".join(rows)}</section>')
    byline = main.select_one(".medical-byline")
    if byline:
        byline.extract()
    main.clear()
    main.append(node('''<div class="faq-directory"><header class="faq-directory-intro">
      <h1>Veelgestelde vragen over haaruitval en Hairfiller</h1>
      <p>Vind antwoorden over haarverlies, je consult, het aantal behandelingen en de nazorg.</p>
      </header><div class="faq-directory-groups">''' + "".join(groups) + '''</div>
      <p id="kennisbank" class="faq-directory-blog"><a class="inline-link" href="/blog/#kennisbank">Bekijk de artikels in de blog</a></p>
    </div>'''))
    # Keep one answer visible at entry and preserve legacy section links.
    if byline:
        main.h1.insert_after(byline)
    main.select_one(".faq-entry")["open"] = ""
    main.select_one(".faq-directory-groups")["id"] = "pagina-informatie"


def update_blog(root, soup):
    index = soup.select_one(".blog-index")
    if not index or index.select_one("#kennisbank"):
        return
    for link in index.select('a[href="/faq/#kennisbank"]'):
        link.parent.decompose()
    index.select_one(".blog-topics").append(node('<a href="#kennisbank">Kennisbank</a>'))
    library = node('<section class="blog-topic blog-library" id="kennisbank"><h2>Artikels uit de kennisbank</h2><div class="blog-grid"></div></section>')
    for article in sorted((root / "faq").glob("**/index.html")):
        if article.parent == root / "faq":
            continue
        detail = BeautifulSoup(article.read_text(), "html.parser")
        cover = detail.select_one(".blog-cover img")
        heading = detail.main.h1.get_text(" ", strip=True)
        href = f'/{article.parent.relative_to(root).as_posix()}/'
        source = cover["src"] if cover else "/assets/source/3f7fd8c9b4.jpg"
        library.div.append(node(f'<a class="blog-card" href="{href}"><img src="{escape(source, quote=True)}" '
                                'alt="" loading="lazy" decoding="async">'
                                f'<div class="blog-card-copy"><h3>{escape(heading)}</h3></div></a>'))
    index.append(library)


def update_audience(soup):
    answers = {
        "hoe vaak moet ik de behandeling herhalen": (START + " " + EVALUATION + " " + MAINTENANCE, "/prijzen/#section-6", "Bekijk het behandelschema"),
        "hoeveel sessies haarfillers": (START + " " + EVALUATION, "/prijzen/#section-6", "Bekijk het behandelschema"),
        "wat mag ik verwachten van de haarfiller": (CONSULT + " " + PLAN, GUIDE + "#guide-consult-title", "Lees over het haarconsult"),
        "waar kan ik een hairfillerbehandeling": ("Je kunt terecht bij Sarasin Clinic in Sint-Martens-Latem en Beveren.", "/sarasin-clinic/#onze-locaties", "Bekijk beide locaties"),
        "is de behandeling pijnlijk": ("Tijdens de injecties kun je een korte prikkel of druk voelen. Hoe gevoelig dit aanvoelt, verschilt per persoon.", GUIDE + "#nazorg-hairfiller", "Lees de nazorg"),
        "doen haarfillers pijn": ("Tijdens de injecties kun je een korte prikkel of druk voelen. Hoe gevoelig dit aanvoelt, verschilt per persoon.", GUIDE + "#nazorg-hairfiller", "Lees de nazorg"),
        "wat doet hyaluronzuur": ("Hyaluronzuur is een bestanddeel van het Hairfiller-product dat Sarasin Clinic beschrijft. Tijdens het consult bekijken we welke behandeling bij jouw type haaruitval past.", "/faq/#wat-is-haarfiller", "Wat is Hairfiller?"),
        "kan er weer haargroei ontstaan": ("Hairfiller is bedoeld voor plekken met levensvatbare haarzakjes. Als een haarzakje blijvend vernietigd is, kan Hairfiller het niet herstellen.", GUIDE + "#voor-wie", "Voor welke zones is Hairfiller bedoeld?"),
        "hoe kan ik mijn haargroei stimuleren": ("Een passende aanpak begint bij de oorzaak van de haaruitval. Laat plotseling, plaatselijk of aanhoudend haarverlies beoordelen voordat je een behandeling kiest.", "/blog/wanneer-haaruitval-laten-onderzoeken/", "Wanneer laat ik haaruitval onderzoeken?"),
        "zijn haarfillers een alternatief": ("Bij een haartransplantatie worden haarzakjes verplaatst. Hairfiller is gericht op zones waar al levensvatbare haarzakjes aanwezig zijn.", GUIDE + "#voor-wie", "Voor welke zones is Hairfiller bedoeld?"),
        "kies ik beter voor": (ANSWERS[-1][2], "/blog/haarfiller-of-prp/", "Lees het verschil tussen Hairfiller en PRP"),
    }
    for detail in soup.select(".wf-faq details"):
        question = detail.summary.get_text(" ", strip=True).casefold()
        for prefix, (copy, href, label) in answers.items():
            if question.startswith(prefix) and (body := detail.select_one(".wf-disclosure-body")):
                body.clear()
                body.append(node(f'<p>{escape(copy)}</p>'))
                body.append(node(f'<a href="{href}">{label}</a>'))
                break



ARTICLE_COPY = {
    "is-haarfiller-geschikt-voor-mij": (
        CONSULT + " " + PLAN,
        {
            "Wat gebeurt er bij het eerste consult?": CONSULT,
            "Welke vragen stel je voordat je beslist?": PLAN + " " + START,
        },
    ),
    "haarfiller-sessies-en-resultaat": (
        START + " " + EVALUATION + " Het moment waarop je verschil ziet, varieert per persoon.",
        {
            "Hoe wordt een behandelplan opgesteld?": PLAN,
            "Wanneer komt onderhoud ter sprake?": MAINTENANCE,
        },
    ),
    "haarfiller-nazorg": (
        "Sla haar wassen, sporten en hoofdhuidmassage over op de behandeldag. De volgende dag kun je je gewone activiteiten hervatten, volgens het advies van je behandelaar.",
        {
            "Welke afspraken maak je vooraf?": PREPARATION,
            "Wat vraag je over je gewone routine?": "Was je haar en sport weer vanaf de volgende dag. Bespreek apart wanneer kleuren of andere hoofdhuidbehandelingen voor jou passend zijn.",
            "Met wie neem je contact op bij klachten?": "Neem contact op met de kliniek als klachten aanhouden of toenemen, of als je twijfelt over een reactie na de behandeling.",
        },
    ),
}


def update_blog_answers(soup, slug):
    lead, sections = ARTICLE_COPY[slug]
    soup.select_one(".blog-article-summary p").string = lead
    for heading in soup.select(".blog-entry-body h2"):
        if copy := sections.get(heading.get_text(" ", strip=True)):
            if paragraph := heading.find_next_sibling("p"):
                paragraph.string = copy


def update_library_navigation(root):
    for path in (root / "faq").glob("*/**/index.html"):
        before = path.read_text()
        updated = before.replace('href="/faq/#kennisbank"', 'href="/blog/#kennisbank"')
        if 'class="hair-question-entry' in updated or 'hair-question-entry"' in updated:
            updated = updated.replace(
                '<nav class="blog-breadcrumb"><a href="/">Home</a>',
                '<nav aria-label="Broodkruimelpad" class="blog-breadcrumb"><a href="/">Home</a> '
                '<a href="/blog/#kennisbank">Blog</a>',
                1,
            )
        if updated != before:
            path.write_text(updated)


def apply_dec26(root):
    routes = ("faq", "blog", "sarasin-clinic", "haarfiller-behandeling", "mannen", "vrouwen", "prijzen")
    for route in (*routes, *(f"blog/{slug}" for slug in ARTICLE_COPY)):
        path = root / route / "index.html"
        source = path.read_text()
        soup = BeautifulSoup(source, "html.parser")
        if route == "faq":
            update_faq(soup)
        elif route == "blog":
            update_blog(root, soup)
        elif route == "sarasin-clinic":
            update_team(soup)
        elif route == "haarfiller-behandeling":
            update_guide(soup)
        elif route == "prijzen":
            if start := soup.select_one(".pricing-protocol li strong"):
                start.string = "Minimaal 3 behandelingen"
        elif route.startswith("blog/"):
            update_blog_answers(soup, route.split("/")[-1])
        else:
            update_audience(soup)
        if route != "faq":
            for link in soup.select('a[href="/faq/#kennisbank"]'):
                link["href"] = "/blog/#kennisbank"
        updated = str(soup)
        if updated != source:
            path.write_text(updated)
    update_library_navigation(root)


if __name__ == "__main__":
    from pathlib import Path

    apply_dec26(Path(__file__).resolve().parents[1])
