"""Hair Filler revisions from the December client review."""
from html import escape
from urllib.parse import urlencode

from bs4 import BeautifulSoup

MEDIA = "/assets/hairfiller-dec4/"
GUIDE = "/haarfiller-behandeling/"
CARE = (
    ("Op de behandeldag", "Was je haar die dag niet. Volg voor sporten en het aanraken of masseren van je hoofdhuid de instructies van je behandelaar."),
    ("Hoe kan je hoofdhuid aanvoelen?", "Lichte warmte of jeuk kan voorkomen. Neem bij vragen of aanhoudende klachten contact op met de clinic."),
    ("Vervolgsessies", "De tweede sessie wordt doorgaans twee weken na de eerste gepland. Meestal start je met drie tot vier sessies. Meer dan zes sessies worden alleen overwogen als dat nodig is."),
    ("Onderhoud", "Onderhoud wordt vaak om de vier maanden besproken. Afhankelijk van de situatie kan het interval voor vrouwen vijf tot zes maanden zijn en voor mannen drieënhalf tot vier maanden. Je behandelaar stemt het schema op jou af."),
)
ZONES = ("/assets/source/da7bea1536.png", "/assets/source/849b45965c.png", "/assets/source/5b34bb13a8.png")
VIDEOS = {
    "/mannen/": (
        ("16.27.01", "Hoe de kruin verandert", "Vergelijkingsbeelden van de kruin van een man op verschillende momenten in zijn behandeltraject."),
        ("16.27.59", "Dunner haar bij de inhammen", "De behandelaar laat de haarlijn en inhammen van dichtbij zien en vergelijkt die met een eerdere opname."),
        ("16.36.20", "Hoe herken je verschillende types haaruitval?", "Aan de hand van beelden van de kruin legt Sarasin Clinic uit dat haaruitval er bij mannen verschillend kan uitzien."),
        ("16.36.52", "Een eerdere foto van de kruin vergelijken", "De behandelaar toont een eerdere foto van de kruin op een telefoon en vergelijkt die met de huidige opname."),
    ),
    "/vrouwen/": (
        ("16.16.14", "Haarscheiding in beeld", "Een korte vergelijking van een haarscheiding met een eerdere opname uit oktober 2023."),
        ("16.38.05", "De haarscheiding vergelijken met een voorfoto", "De behandelaar toont een voorfoto op een telefoon en bekijkt de haarscheiding van dezelfde patiënt."),
        ("16.39.16", "Hoe het haar bovenop eruitziet", "De behandelaar houdt het haar opzij om de hoofdhuid te bekijken en toont een eerdere opname ter vergelijking."),
        ("16.40.09", "Voor-en-nabeelden bij een patiënte", "Sarasin Clinic bespreekt beelden van de haarscheiding en hoofdhuid op verschillende momenten."),
    ),
}
AFTERCARE_VIDEO = (
    ("16.24.35", "Voorbereiding en nazorg in beeld", "Sarasin Clinic bespreekt voorbereiding, haar wassen en het hervatten van activiteiten. Volg het nazorgadvies dat je behandelaar persoonlijk meegeeft."),
)
REVIEWS = (
    ("Kathleen D.", "Vriendelijke ontvangst! Duidelijke en uitgebreide uitleg gekregen."),
    ("Deborah D.", "On my first visit, I was warmly welcomed and given extensive explanations about the treatments.", "en"),
    ("Heidi D.C.", "Luistert naar wat je wil en ik voel me altijd heel welkom bij hem."),
    ("Lisa V.S.", "Super tevreden met mijn behandeling. Professionele aanpak."),
)


def fragment(markup):
    return BeautifulSoup(markup, "html.parser")


def video_cards(records):
    return "".join(
        f'''<figure class="clinic-clip">
          <video controls playsinline preload="none" width="480" height="854" poster="{MEDIA}{stem}.webp"
                 aria-label="{escape(title)}" aria-describedby="clip-{stem.replace('.', '-')}-description">
            <source src="{MEDIA}{stem}.mp4" type="video/mp4">
            <a href="{MEDIA}{stem}.mp4">Bekijk de video</a>
          </video>
          <figcaption><strong>{escape(title)}</strong><p id="clip-{stem.replace('.', '-')}-description">{escape(description)}</p></figcaption>
        </figure>'''
        for stem, title, description in records
    )


def compact_archive(soup, section, label):
    details = soup.new_tag("details", attrs={"class": "client-archive"})
    summary = soup.new_tag("summary")
    summary.string = label
    section.wrap(details)
    details.insert(0, summary)


def update_aftercare(soup):
    target = soup.select_one("#nazorg-hairfiller")
    if not target:
        return
    rows = "".join(f"<div><dt>{escape(title)}</dt><dd>{escape(text)}</dd></div>" for title, text in CARE)
    new_section = fragment(f'''<section id="nazorg-hairfiller" class="hair-guide-section client-aftercare" aria-labelledby="client-care-title">
      <div class="hair-feedback-wrap">
        <h2 id="client-care-title">Nazorg en onderhoud</h2>
        <p>Je krijgt na de behandeling advies voor je eigen situatie.</p>
        <div class="client-care-grid"><dl>{rows}</dl>{video_cards(AFTERCARE_VIDEO)}</div>
      </div>
    </section>''')
    # Keep the original article and its inbound links, while retiring its outdated image and table.
    for image in soup.select('figure:has(img[src="/assets/source/0c3a05dfe6.png"])'):
        image.decompose()
    link = fragment('<p><a href="#nazorg-hairfiller">Bekijk de actuele nazorg en onderhoudsplanning</a></p>').p
    target.replace_with(link)
    soup.select_one("#sarasin-webshop").insert_before(new_section.section)
    for cell in soup.select(".source-content td"):
        if cell.get_text(strip=True) in (
            "Meestal 3–4 sessies met 2–4 weken interval; daarna onderhoud.",
            "Typisch om de 3–6 maanden (afhankelijk van doel en startpunt).",
        ):
            cell.clear()
            cell.append(fragment('<a href="#nazorg-hairfiller">Bekijk de opvolging en onderhoudsplanning</a>').a)
    if jumps := soup.select_one(".hair-guide-jumps div"):
        jumps.append(fragment('<a href="#nazorg-hairfiller">Nazorg</a>').a)


def update_audience(soup, route):
    sticky = soup.select_one(".wf-sticky")
    pricing = soup.select_one(".wf-pricing")
    results = soup.select_one(".wf-results")
    videos = soup.select_one(".wf-videos")
    if not all((sticky, pricing, results, videos)):
        return
    previous = sticky
    for section in (pricing, results, videos):
        previous.insert_after(section.extract())
        previous = section
    for item in videos.find_all(recursive=False):
        if "wf-section-head" not in item.get("class", []):
            item.decompose()
    videos.h2.string = "Haaruitval en behandelresultaten in beeld"
    videos.append(fragment('<div class="clinic-clip-grid">' + video_cards(VIDEOS[route]) + '</div>').div)
    if nav := sticky.select_one("div"):
        pricing_link = nav.find("a", href="#" + pricing["id"])
        if pricing_link:
            nav.insert(0, pricing_link.extract())
        if result_link := nav.find("a", href="#resultaten"):
            result_link.insert_after(fragment('<a href="#behandelvideos">Video’s</a>').a)
    for selector, label in (
        (".wf-understanding", "Meer over haaruitval"), (".wf-concerns", "Herken de signalen"),
        (".wf-clinical", "Hoe verloopt de behandeling?"), (".wf-science", "Hoe werken haarzakjes?"),
        (".wf-benefits", "Wat zijn de voordelen?"), (".wf-journey", "Het behandeltraject"),
    ):
        if section := soup.select_one(selector):
            compact_archive(soup, section, label)
    if review := soup.select_one(".wf-reviews"):
        review.replace_with(fragment(
            f'<section id="{escape(review["id"])}" class="wf-wrap client-review-link"><h2>Ervaringen bij Sarasin Clinic</h2>'
            '<a class="inline-link" href="/reviews/">Lees de beoordelingen</a></section>'
        ).section)
    if care := soup.select_one(".wf-care-grid details:nth-child(2) .wf-disclosure-body"):
        care.clear()
        care.append(fragment(
            f'<p>Je behandelaar geeft persoonlijk advies na je sessie.</p><a class="wf-link" href="{GUIDE}#nazorg-hairfiller">Lees de nazorg en onderhoudsplanning</a>'
        ))
    for image, src in zip(soup.select(".wf-price-grid li img"), ZONES):
        image.attrs.update(src=src, alt="", width="200", height="249")


def update_pricing(soup):
    if photo := soup.select_one(".editorial-hero-media img"):
        photo.attrs.update(src=MEDIA + "behandelstoel.webp", alt="Donkere behandelstoel in een behandelruimte van Sarasin Clinic",
                           width="800", height="1000")
        photo.attrs.pop("srcset", None)
        photo.attrs.pop("sizes", None)
        if caption := photo.parent.select_one("figcaption"):
            caption.string = "Behandelruimte van Sarasin Clinic"
    if archive := soup.select_one("main > .article-shell"):
        compact_archive(soup, archive, "Meer informatie over prijzen en behandelingen")


def update_reviews(soup):
    main = soup.select_one("main")
    old_review = main.select_one(".review-feature")
    archive = main.select_one(".article-shell")
    if not old_review or not archive:
        return
    image_gallery = fragment('<details class="client-archive" id="pagina-informatie"><summary>Meer reviewbeelden</summary><div class="review-mosaic"></div></details>').details
    images = archive.select(".source-content img")
    featured = {img.get("src") for img in old_review.select("img")}
    for image in images:
        if image.get("src") in featured:
            continue
        figure = soup.new_tag("figure")
        figure.append(image.extract())
        image_gallery.div.append(figure)
    locations = (
        ("Sint-Martens-Latem", "Sarasin Clinic Kortrijksesteenweg 20 9830 Sint-Martens-Latem"),
        ("Beveren", "Sarasin Clinic Gentseweg 436 9120 Beveren"),
    )
    links = "".join(
        f'<a class="inline-link" href="https://www.google.com/maps/search/?{escape(urlencode({"api": "1", "query": query}))}">{name} op Google Maps</a>'
        for name, query in locations
    )
    quotes = "".join(
        f'<figure><blockquote lang="{language[0] if language else "nl"}">{escape(text)}</blockquote><figcaption>{escape(name)}</figcaption></figure>'
        for name, text, *language in REVIEWS
    )
    old_review.replace_with(fragment(f'''<section class="feature-module review-feature" id="ervaringen-in-beeld">
      <div class="module-heading"><h2>Ervaringen van bezoekers</h2>
        <p>Een selectie uit de eerder gepubliceerde Google-reviewbeelden van Sarasin Clinic. De ervaringen gaan over verschillende bezoeken en behandelingen.</p>
        <div class="client-google-links">{links}</div>
      </div><div class="client-review-quotes">{quotes}</div>
    </section>''').section)
    archive.replace_with(image_gallery)
    if steps := main.select_one(".next-steps"):
        steps.decompose()
    if closing := main.select_one(".closing"):
        closing.decompose()
    if jump := main.select_one('.scope-jumps a[href="/voor-en-na/"]'):
        jump.decompose()


def update_archive_care(soup):
    heading = next((heading for heading in soup.select(".source-content h2")
                    if heading.get_text(strip=True) == "Nazorg na een Hairfiller-behandeling"), None)
    if not heading:
        return
    for sibling in list(heading.next_siblings):
        if sibling.name == "h2":
            break
        if sibling.name:
            sibling.decompose()
    heading.insert_after(fragment(
        f'<p><a href="{GUIDE}#nazorg-hairfiller">Bekijk de actuele nazorg en onderhoudsplanning</a>.</p>'
    ).p)


def apply_client_feedback(html, route):
    if route == "/faq/kennisbank/mannen/":
        soup = fragment(html)
        update_archive_care(soup)
        return str(soup)
    if route not in {"/", "/prijzen/", "/reviews/", "/sarasin-clinic/ons-team/", GUIDE, *VIDEOS}:
        return html
    soup = fragment(html)
    if soup.select_one('link[href="/assets/client-feedback.css"]'):
        return html
    soup.head.append(soup.new_tag("link", rel="stylesheet", href="/assets/client-feedback.css"))
    if route == "/":
        for image, src in zip(soup.select(".home-price-card img"), ZONES):
            image.attrs.update(src=src, width="200", height="249", alt="")
        if note := soup.select_one(".home-price-photo-note"):
            note.decompose()
    elif route == "/prijzen/":
        update_pricing(soup)
    elif route in VIDEOS:
        update_audience(soup, route)
    elif route == "/reviews/":
        update_reviews(soup)
    elif route == GUIDE:
        update_aftercare(soup)
    elif team := soup.select_one("main .article-shell"):
        team["class"].append("client-full-team")
    return str(soup)
