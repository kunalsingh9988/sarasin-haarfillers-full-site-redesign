"""Compact layouts and route-specific content for the December desktop review."""

from html import escape
from pathlib import Path

from bs4 import BeautifulSoup

from editorial_pages import icon
from women_page import MEN_RESULTS

ROOT = Path(__file__).resolve().parents[1]
GUIDE = "/haarfiller-behandeling/"
RESULTS = "/voor-en-na/"
JOURNEY = (
    ("wat-je-merkt", "Herkennen van de signalen", "Je haar wordt dunner, je scheiding wordt breder of je verliest meer haar."),
    ("het-haarconsult", "Haarconsult", "Ons team onderzoekt je hoofdhuid en bespreekt de mogelijke oorzaken van je haaruitval."),
    ("eerste-behandeling", "Starttraject", "Een standaard Hairfiller-traject bestaat uit minimaal drie sessies met een tussenpoos van twee weken. Afhankelijk van je behoefte kunnen tot zes sessies nodig zijn."),
    ("opvolging", "Onderhoud", "De meeste mannen komen elke vier maanden terug voor één onderhoudssessie om hun resultaat te behouden. Voor vrouwen kunnen één of twee sessies per jaar voldoende zijn."),
)
TOPICS = (
    ("overbehandeling", "Doel en geschiktheid", "#voor-wie", "Wat Hairfiller voor bestaand haar kan betekenen."),
    ("voorzorg-hair-filler", "Voorbereiding en nazorg", "#nazorg-hairfiller", "Advies voor thuis en uitleg over de opvolging."),
    ("prijs", "Prijzen per zone", "/prijzen/", "De prijs per sessie en de drie behandelzones."),
    ("resultaten", "Voor en na", RESULTS, "Bekijk voorbeelden en vergelijk foto’s."),
    ("videoshaarfiller", "Behandelvideo’s", "/videos/", "Bekijk uitleg en resultaten in beeld."),
    ("veelgesteldevragen", "Veelgestelde vragen", "/faq/#vragen-haarverlies", "Antwoorden over haarverlies en behandelopties."),
    ("klant", "Ervaringen", "/reviews/", "Lees hoe patiënten hun bezoek hebben ervaren."),
    ("hairfiller-vs-reyu", "Andere behandelopties", "/faq/haaruitval-behandeling/", "Lees welke behandelopties je met je arts kunt bespreken."),
)


def fragment(html):
    return BeautifulSoup(html, "html.parser")


def clear_menu_links(soup, root, mapping):
    for link in soup.main.select('a[href^="#"]'):
        if link.find_parent(class_="hair-reference"):
            continue
        ident = link["href"][1:]
        if ident in mapping:
            link["href"] = mapping[ident]
        elif root.find(id=ident):
            link["href"] = "#pagina-informatie"


def mens_results(soup):
    slides = "".join(
        f'<img src="/assets/source/{file}" alt="{escape(label)} voor en na Hairfiller" '
        f'width="{width}" height="{height}" {"hidden" if i else "fetchpriority=high"} decoding="async">'
        for i, (file, width, height, label) in enumerate(MEN_RESULTS)
    )
    dots = '<span class="transformation-dot is-current"></span>' + '<span class="transformation-dot"></span>' * (len(MEN_RESULTS) - 1)
    soup.select_one(".wf-hero .wf-photo").replace_with(fragment(f'''
      <figure class="home-transformation men-transformation" aria-label="Voor en na Hairfiller bij mannen">
        <div class="transformation-photo">
          <div class="transformation-labels" aria-hidden="true"><span>Voor</span><span>Na</span></div>
          <div class="transformation-images">{slides}</div>
        </div>
        <div class="transformation-controls" hidden>
          <button class="transformation-prev" type="button" aria-label="Vorig resultaat">{icon("arrow-right")}</button>
          <span class="transformation-dots" aria-hidden="true">{dots}</span>
          <div class="transformation-actions">
            <button class="transformation-pause" type="button" aria-label="Pauzeer automatische wisseling">{icon("pause")}</button>
            <button class="transformation-next" type="button" aria-label="Volgend resultaat">{icon("arrow-right")}</button>
          </div>
        </div>
        <figcaption>Resultaten verschillen per persoon.</figcaption>
      </figure>''').figure)


def link_to_results(soup):
    comparison = soup.select_one("main > .wf-results")
    if not comparison:
        return
    comparison.replace_with(fragment(f'''<section class="wf-section wf-wrap audience-price" id="resultaten">
      <h2 id="wf-results-title">Meer voor-en-nafoto’s</h2>
      <a class="wf-link" href="{RESULTS}#nieuwe-resultaten">Vergelijk alle resultaten {icon("arrow-right")}</a>
    </section>''').section)


def condense_audience(soup):
    prices = soup.select_one(".wf-pricing")
    # Keep the pricing jump and the links into this section while routing visitors to the canonical list.
    anchors = "".join(f'<span id="{escape(node["id"])}"></span>' for node in prices.select("[id]"))
    prices.clear()
    prices.append(fragment(f'''<div class="wf-wrap audience-price">
       <div>{anchors}<h2>Prijzen per behandelzone</h2><p>Vanaf €210 per sessie. De prijs hangt af van de zone.</p></div>
       <a class="wf-link" href="/prijzen/">Bekijk alle zones en prijzen {icon("arrow-right")}</a></div>'''))
    for details in soup.select("main > .client-archive"):
        section = details.find(recursive=False, class_=True)
        if not section or not section.get("id"):
            continue
        destination = {
            "wf-journey": GUIDE + "#haarfiller-traject",
            "wf-science": GUIDE + "#haaruitval-uitgelegd",
            "wf-clinical": GUIDE + "#eerste-behandeling",
            "wf-benefits": GUIDE + "#voor-wie",
            "wf-understanding": "/blog/waarom-valt-mijn-haar-uit/",
        }
        link = next((url for cls, url in destination.items() if cls in section["class"]), None)
        if link:
            label = details.summary.get_text(" ", strip=True)
            anchors = "".join(f'<span id="{escape(node["id"])}"></span>' for node in section.select("[id]"))
            details.replace_with(fragment(f'<div class="wf-wrap audience-link" id="{escape(section["id"])}">'
                                          f'{anchors}<a class="wf-link" href="{link}">{escape(label)} {icon("arrow-right")}</a></div>').div)


def pricing(soup):
    hero = soup.select_one(".editorial-hero")
    module = soup.select_one(".price-module")
    book = hero.select_one(".button-primary")
    module.select_one(".module-heading").replace_with(fragment('''
      <header class="price-page-heading"><h1>Hairfiller prijzen per zone</h1>
      <p>Bekijk de prijs per sessie. Tijdens je consult bespreken we welke behandelzone bij je past.</p></header>
    ''').header)
    for title in module.select(".price-card h3"):
        title.name = "h2"
    module.append(book.extract())
    hero.decompose()
    if jumps := soup.select_one("main > .scope-jumps"):
        jumps.decompose()


def treatment(soup):
    hero = soup.select_one("main > .editorial-hero")
    journey = soup.select_one("#haarfiller-traject")
    for a in hero.select('.hero-actions a:not(.button-primary)'):
        a["href"] = "#nazorg-hairfiller"
        a.clear()
        a.append("Bekijk de nazorg")
        a.append(fragment(icon("arrow-right")))
    if lead := hero.select_one(".hero-intro"):
        lead.string = ("Bij haarverlies bespreek je met je behandelaar of Hairfiller bij je past. "
                       "Bekijk hoe het traject verloopt, van je eerste vraag tot de nazorg.")
    hero.select_one(".editorial-hero-media").decompose()
    hero["class"].append("journey-hero")
    stages = "".join(f'<li id="{ident}"><span aria-hidden="true">{index:02d}</span><h3>{title}</h3><p>{copy}</p></li>'
                     for index, (ident, title, copy) in enumerate(JOURNEY, 1))
    hero.append(fragment(f'<div id="haarfiller-traject" class="journey-overview"><h2>Jouw behandeltraject</h2>'
                         f'<ol role="list">{stages}</ol><a class="inline-link" href="#nazorg-hairfiller">Naar nazorg en opvolging {icon("arrow-right")}</a></div>'))
    journey.decompose()

    education = soup.select_one(".hair-education")
    education.select_one(".hair-feedback-copy > p").string = (
        "Elk haarzakje doorloopt zijn eigen cyclus. De overgang naar rust hoort bij die normale cyclus. "
        "Bij erfelijke haaruitval kunnen opeenvolgende haren uit hetzelfde haarzakje geleidelijk fijner worden."
    )
    cycle = education.select_one("#haargroeicyclus-beschrijving")
    cycle.string = "Bekijk hoe het haar groeit, stopt met groeien en in rust gaat voordat de cyclus opnieuw begint."
    cycle.insert_after(fragment('''<ol class="cycle-phases" role="list">
      <li><strong>Groei</strong> Het haar wordt langer.</li>
      <li><strong>Overgang</strong> De groei stopt en het haarzakje krimpt.</li>
      <li><strong>Rust</strong> Het haar groeit tijdelijk niet. Daarna kan een nieuwe cyclus starten.</li>
    </ol>'''))
    education.select_one("#folliculaire-miniaturisatie-beschrijving").string = (
        "Vergelijk nieuwe haren uit hetzelfde haarzakje over meerdere cycli. Bij erfelijke haaruitval kunnen ze korter en fijner worden."
    )

    aftercare = soup.select_one(".client-aftercare")
    video = aftercare.select_one(".clinic-clip-play")
    video.append(fragment('<span class="watch-client-video">Bekijk de video</span>'))
    product = soup.select_one("#sarasin-webshop")
    aftercare.insert_after(product.extract())
    aftercare.select_one(".hair-feedback-wrap").append(fragment(
        f'<div class="hair-feedback-actions"><a class="button-primary" href="{escape(hero.select_one(".button-primary")["href"])}">Plan een haarconsult</a>'
        '<a class="inline-link" href="/prijzen/">Bekijk prijzen per zone</a></div>'))

    reference = soup.select_one("main > .hair-reference")
    mapping = {ident: href for ident, _, href, _ in TOPICS}
    clear_menu_links(soup, reference, mapping)
    past_ids = [node["id"] for node in reference.select("[id]")]
    aliases = "".join(f'<span id="{escape(ident)}"></span>' for ident in past_ids if ident not in mapping and ident != "pagina-informatie")
    topics = "".join(f'<a class="guide-topic" id="{ident}" href="{url}"><h3>{label}</h3><p>{copy}</p></a>'
                     for ident, label, url, copy in TOPICS)
    reference.replace_with(fragment(f'<section class="hair-guide-section guide-topic-section" id="pagina-informatie">'
                                    f'<div class="hair-feedback-wrap">{aliases}<h2>Meer over jouw behandeling</h2>'
                                    f'<div class="guide-topic-grid">{topics}</div></div></section>').section)
    if next_steps := soup.select_one("main > .next-steps"):
        next_steps.decompose()


def results(soup):
    library = soup.select_one(".result-library")
    grid = library.select_one(".result-photo-grid")
    shown = soup.new_tag("div", attrs={"class": "result-photo-grid result-library-preview"})
    cards = grid.find_all("a", recursive=False)
    library.details.insert_before(shown)
    seen = {x["src"] for x in soup.select(".wf-case img, .result-photo-grid img")}
    for file, width, height, label in MEN_RESULTS[1:]:
        src = "/assets/source/" + file
        if src not in seen:
            grid.append(fragment(f'<a href="{src}"><img alt="{escape(label)} voor en na Hairfiller" src="{src}"'
                                 f' width="{width}" height="{height}" loading="lazy" decoding="async"></a>').a)
    for tile in cards[:12]:
        shown.append(tile.extract())
    remaining = len(grid.find_all("a", recursive=False))
    library.details.summary.span.string = f"Bekijk nog {remaining} foto’s"


def blog(soup):
    if index := soup.select_one(".blog-index"):
        grid = soup.new_tag("div", attrs={"class": "blog-grid blog-compact-grid"})
        featured = index.select_one(".blog-feature")
        grid.append(featured.a.extract())
        for group in index.select(".blog-topic"):
            cards = group.select(".blog-card")
            if cards:
                cards[0]["id"] = group["id"]
            for card in cards:
                grid.append(card.extract())
            group.decompose()
        for card in grid.select(".blog-card"):
            card.find(["h2", "h3"]).name = "h2"
        featured.replace_with(grid)
    elif entry := soup.select_one(".blog-entry"):
        body = entry.select_one(".blog-entry-body")
        topics = []
        for i, title in enumerate(body.select(".support-panel-copy > h2"), 1):
            title["id"] = title.get("id", f"artikel-{i}")
            topics.append(f'<a href="#{title["id"]}">{escape(title.get_text(" ", strip=True))}</a>')
        intro = entry.select_one(".blog-entry-intro")
        summary = intro.p.extract()
        word_count = len(body.get_text(" ", strip=True).split()) + len(summary.get_text(" ", strip=True).split())
        intro.append(fragment(f'<p class="blog-read-time">{max(1, (word_count + 199) // 200)} min leestijd</p>'))
        entry.select_one(".blog-cover").insert_after(fragment('<div class="blog-article-summary"><strong>In het kort</strong></div>').div)
        entry.select_one(".blog-article-summary").append(summary)
        if topics:
            body.insert_before(fragment(f'<nav class="blog-article-contents" aria-label="In dit artikel">'
                                        f'<strong>In dit artikel</strong><div>{"".join(topics)}</div></nav>').nav)


def fold_reference(soup, label):
    archive = soup.select_one("main > .article-shell")
    panel = soup.new_tag("details", attrs={"class": "compact-reference"})
    title = soup.new_tag("summary")
    title.string = label
    archive.wrap(panel)
    panel.insert(0, title)


def apply_desktop_revision(target):
    soup = fragment(target.read_text(encoding="utf-8"))
    if not soup.main or soup.main.has_attr("data-desktop-revision"):
        return
    route = target.relative_to(ROOT).as_posix()
    if route in {"mannen/index.html", "vrouwen/index.html"}:
        if route.startswith("mannen/"):
            mens_results(soup)
            link_to_results(soup)
        condense_audience(soup)
    elif route == "prijzen/index.html":
        pricing(soup)
    elif route == "voor-en-na/index.html":
        results(soup)
    elif route == "haarfiller-behandeling/index.html":
        treatment(soup)
    elif route == "faq/index.html":
        fold_reference(soup, "Lees extra informatie over haaruitval")
    elif route == "sarasin-clinic/index.html":
        fold_reference(soup, "Lees meer over Sarasin Clinic")
    elif route.startswith("blog/"):
        blog(soup)
    soup.head.append(soup.new_tag("link", rel="stylesheet", href="/assets/desktop-revision.css"))
    soup.main["data-desktop-revision"] = ""
    target.write_text(str(soup), encoding="utf-8")


if __name__ == "__main__":
    for page in sorted(ROOT.glob("**/index.html")):
        apply_desktop_revision(page)
