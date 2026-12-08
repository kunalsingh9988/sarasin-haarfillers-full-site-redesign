"""Hair Filler revisions from the December client review."""
from html import escape
from urllib.parse import urlencode

from bs4 import BeautifulSoup

MEDIA = "/assets/hairfiller-dec4/"
GUIDE = "/haarfiller-behandeling/"
AFTERCARE_BLOG = ("Was je haar niet op de dag van je Hairfillerbehandeling. Vraag je behandelaar wanneer "
                  "je je haar weer mag wassen, wanneer je mag sporten en hoe je je hoofdhuid verzorgt.")
CARE = (
    ("Op de behandeldag", "Was je haar niet en sport niet op de dag van je behandeling. Volg de instructies van je behandelaar over wanneer je weer mag wassen of sporten en of je je hoofdhuid mag masseren."),
    ("Hoe kan je hoofdhuid aanvoelen?", "Lichte warmte of jeuk kan voorkomen. Neem bij vragen of aanhoudende klachten contact op met de clinic."),
    ("Vervolgsessies", "De tweede sessie wordt doorgaans twee weken na de eerste gepland. Meestal start je met drie tot vier sessies. Meer dan zes sessies worden alleen overwogen als dat nodig is."),
    ("Onderhoud", "Onderhoud wordt vaak om de vier maanden besproken. Afhankelijk van de situatie kan het interval voor vrouwen vijf tot zes maanden zijn en voor mannen drieënhalf tot vier maanden. Je behandelaar stemt het schema op jou af."),
)
ZONES = ("/assets/source/da7bea1536.png", "/assets/source/849b45965c.png", "/assets/source/5b34bb13a8.png")
AFTERCARE_VIDEO = (
    ("16.24.35", "Voorbereiding en nazorg in beeld", "Sarasin Clinic bespreekt voorbereiding, haar wassen en het hervatten van activiteiten. Volg het nazorgadvies dat je behandelaar persoonlijk meegeeft."),
)
VIDEOS = {
    "/mannen/": (
        ("16.27.01", "Hoe de kruin verandert", "Vergelijkingsbeelden van de kruin van een man op verschillende momenten in zijn behandeltraject."),
        ("16.27.59", "Dunner haar bij de inhammen", "De behandelaar laat de haarlijn en inhammen van dichtbij zien en vergelijkt die met een eerdere opname."),
        ("16.36.20", "Hoe herken je verschillende types haaruitval?", "Aan de hand van beelden van de kruin legt Sarasin Clinic uit dat haaruitval er bij mannen verschillend kan uitzien."),
        ("16.36.52", "Een eerdere foto van de kruin vergelijken", "De behandelaar toont een eerdere foto van de kruin op een telefoon en vergelijkt die met de huidige opname."),
    ),
    "/vrouwen/": (
        ("16.16.14", "Haarscheiding in beeld", "Een korte vergelijking van een haarscheiding met een eerdere opname uit oktober 2023."),
        *AFTERCARE_VIDEO,
        ("16.38.05", "De haarscheiding vergelijken met een voorfoto", "De behandelaar toont een voorfoto op een telefoon en bekijkt de haarscheiding van dezelfde patiënt."),
        ("16.39.16", "Hoe het haar bovenop eruitziet", "De behandelaar houdt het haar opzij om de hoofdhuid te bekijken en toont een eerdere opname ter vergelijking."),
        ("16.40.09", "Voor-en-nabeelden bij een patiënte", "Sarasin Clinic bespreekt beelden van de haarscheiding en hoofdhuid op verschillende momenten."),
    ),
}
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
    videos.h2.string = ("Haaruitval, resultaten en nazorg in beeld" if route == "/vrouwen/"
                        else "Haaruitval en behandelresultaten in beeld")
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


def compact_price_page(soup):
    archive = soup.select_one("main > .client-archive")
    if not archive:
        return
    # Preserve the main price jump and the existing treatment-count fragment.
    archive.replace_with(fragment(f'''<section class="client-price-followup" id="pagina-informatie">
      <div>
        <h2 id="section-6">Hoeveel behandelingen heb ik nodig?</h2>
        <p>De prijs hierboven geldt per sessie. Tijdens je gratis consultatie bespreken we welke zone en hoeveel sessies bij jouw situatie passen.</p>
      </div>
      <nav aria-label="Meer over prijzen en behandeling">
        <a class="inline-link" href="{GUIDE}#nazorg-hairfiller">Bekijk opvolging en onderhoud</a>
        <a class="inline-link" href="/voor-en-na/">Bekijk voor-en-nafoto’s</a>
      </nav>
    </section>''').section)
    for section in soup.select("main > .next-steps, main > .closing"):
        section.decompose()


def compact_team_profiles(soup):
    heading = soup.select_one(".client-full-team #section-1")
    if not heading:
        return
    portraits = heading.parent.select(":scope > img")
    if not portraits:
        return
    heading.string = "Maak kennis met het volledige team"
    grid = soup.new_tag("div", attrs={"class": "client-team-grid"})
    heading.insert_after(grid)
    for portrait in portraits:
        siblings = []
        for sibling in portrait.next_siblings:
            if sibling.name in {"img", "h2", "h3"}:
                break
            siblings.append(sibling)
        card = soup.new_tag("div", attrs={"class": "client-team-profile"})
        copy = soup.new_tag("div")
        card.append(portrait.extract())
        for sibling in siblings:
            copy.append(sibling.extract())
        if booking := copy.select_one(':scope > a[href*="booking.sarasinclinic.com"]'):
            copy.append(booking.extract())
        card.append(copy)
        grid.append(card)


def upgrade_clip_playback(soup, grid):
    """Use a swipeable poster rail and create the player only after a tap."""
    section = grid.parent
    grid.wrap(soup.new_tag("div", attrs={"class": "clinic-video-gallery"}))
    grid.attrs.update(role="group", tabindex="0", **{"aria-label": "Haarfillervideo’s"})
    for clip in grid.select(".clinic-clip"):
        video = clip.video
        title = clip.figcaption.strong.get_text(strip=True)
        card = fragment(f'''<a class="video-preview clinic-clip-play" href="{escape(video.source['src'])}"
              aria-label="{escape('Speel af: ' + title)}">
              <img src="{escape(video['poster'])}" alt="" width="480" height="854" loading="lazy" decoding="async">
              <span aria-hidden="true" class="clinic-play-icon">▶</span>
              </a>''').a
        video.replace_with(card)
        for item, cls in [(clip.figcaption.strong, "clinic-clip-title"), (clip.figcaption.p, "video-preview-description")]:
            item["class"] = [cls]
    title_id = section.get("id", "clinic-video") + "-player-title"
    description_id = title_id + "-description"
    grid.insert_after(fragment(f'''<dialog class="video-dialog" aria-labelledby="{title_id}" aria-describedby="{description_id}">
      <div class="video-dialog-header"><h3 id="{title_id}"></h3>
      <button type="button" class="video-dialog-close" aria-label="Sluit video" autofocus>×</button></div>
      <div class="video-dialog-player"></div>
      <p class="video-dialog-description" id="{description_id}"></p>
      <a class="inline-link video-dialog-source" target="_blank" rel="noopener">Open originele video</a>
    </dialog>''').dialog)


def finish_client_feedback(target, root):
    path = target.parent.relative_to(root)
    route = f"/{path.as_posix()}/" if path.parts else "/"
    soup = fragment(target.read_text(encoding="utf-8"))
    if not soup.main or soup.main.has_attr("data-client-refinements"):
        return
    changed = route in {"/prijzen/", "/sarasin-clinic/ons-team/", GUIDE, *VIDEOS}
    if route == "/prijzen/":
        compact_price_page(soup)
    if route == "/sarasin-clinic/ons-team/":
        compact_team_profiles(soup)
    if route == GUIDE:
        rows = soup.select("#nazorg-hairfiller dl > div")
        for row, (title, text) in zip(rows, CARE):
            row.dt.string = title
            row.dd.string = text
        if clip := soup.select_one(".client-care-grid > .clinic-clip"):
            clip.wrap(soup.new_tag("div", attrs={"class": "clinic-clip-single"}))
    for grid in soup.select(".clinic-clip-grid:has(video), .clinic-clip-single:has(video)"):
        upgrade_clip_playback(soup, grid)
    if route == "/blog/haarfiller-nazorg/":
        intro = soup.select_one(".blog-entry-intro p")
        intro.string = AFTERCARE_BLOG
        changed = True
    # Retire specific incompatible legacy advice while keeping the rest of each article.
    for item in soup.select(".source-content :is(p, li)"):
        plain = item.get_text(" ", strip=True)
        if (
            plain.startswith(("Was je haar de eerste 48 uur na je behandeling niet",
                              "Zodra de injecties zijn geplaatst, neemt de arts de nazorginstructies met je door."))
            or (route == "/faq/kennisbank/vrouw/" and plain in {
                "Was je haar de eerste 24 uur niet", "Vermijd hitte (sauna, zonnebank, hete douche) de eerste 2 dagen",
                "Geen intensieve sportlessen de eerste 48 uur", "Bescherm je hoofdhuid tegen direct zonlicht",
            })
        ):
            item.clear()
            item.append(fragment(f'<a href="{GUIDE}#nazorg-hairfiller">Bekijk het actuele nazorgadvies van Sarasin Clinic</a>').a)
            changed = True
    if changed:
        for duplicate in soup.select(".source-content ul:has(li > a[href='/haarfiller-behandeling/#nazorg-hairfiller'])"):
            items = duplicate.find_all("li", recursive=False)
            if len(items) > 1 and len({item.get_text(strip=True) for item in items}) == 1:
                for item in items[1:]:
                    item.decompose()
        soup.main["data-client-refinements"] = ""
        target.write_text(str(soup), encoding="utf-8")
