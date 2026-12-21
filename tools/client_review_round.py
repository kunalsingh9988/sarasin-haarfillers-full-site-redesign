"""Apply the consolidated client design review to the static output."""

from html import escape
from pathlib import Path

from bs4 import BeautifulSoup

from editorial_pages import FEATURED, icon
from women_page import MEN_RESULTS

ROOT = Path(__file__).resolve().parents[1]
MEDIA = "/assets/clinic-media/"
CHAIR = "/assets/hairfiller-dec4/behandelstoel.webp"
GENT = MEDIA + "gent-exterieur.webp"
BEVEREN = MEDIA + "beveren-gevel.webp"
TEAM = MEDIA + "sarasin-team.webp"
PRODUCT = "/assets/hair-education/collageen.webp"
GUIDE = "/haarfiller-behandeling/"
BOOK = "https://booking.sarasinclinic.com/appointment/locations?strict_subcategory_id=58"
TEAM_SOURCE = "https://sarasinclinic.com/over-ons/team/"


def parse(html):
    return BeautifulSoup(html, "html.parser")


def swap_image(img, url, alt):
    img.attrs.update(src=url, alt=alt)
    for attr in ("srcset", "sizes", "width", "height"):
        img.attrs.pop(attr, None)
    parent = img.find_parent("figure")
    caption = parent and parent.find("figcaption", recursive=False)
    if caption:
        caption.string = alt


def cards_from_archive(panel):
    items = []
    for divider in panel.select("hr"):
        label = divider.find_previous_sibling("p")
        quote = divider.find_next_sibling("p")
        stamp = label and label.find_previous_sibling("p")
        if not (label and quote and stamp and "geleden" in stamp.get_text(strip=True)):
            continue
        items.append((label.get_text(" ", strip=True), quote.get_text(" ", strip=True), None))
    return items


def reviews_rail(items, key):
    cards = []
    for name, quote, locale in items:
        lang = f' lang="{escape(locale)}"' if locale else ""
        cards.append(f'<li class="staff-review-card"><blockquote{lang}>{escape(quote)}</blockquote>'
                     f'<p class="staff-review-author">{escape(name)}</p></li>')
    return f'''<div class="staff-reviews review-cards">
      <div class="staff-review-controls" hidden>
        <button type="button" data-review-step="-1" aria-controls="{key}" aria-label="Vorige reviews">←</button>
        <button type="button" data-review-step="1" aria-controls="{key}" aria-label="Volgende reviews">→</button>
      </div>
      <ul id="{key}" class="staff-review-rail" role="list" tabindex="0" aria-label="Patiëntervaringen">{''.join(cards)}</ul>
    </div>'''


def compact_reviews(soup):
    for index, heading in enumerate(soup.select(".source-content h2"), 1):
        panel = heading.find_parent(class_="support-panel")
        if not panel:
            continue
        items = cards_from_archive(panel)
        if not items:
            continue
        label = "Ervaringen van patiënten"
        anchor = heading.get("id", f"ervaringen-{index}")
        retired = []
        if heading.get_text(" ", strip=True).casefold() == "positieve reviews":
            for sibling in list(panel.previous_siblings):
                if not sibling.name:
                    continue
                words = sibling.get_text(" ", strip=True)
                if len(words) >= 120 or ("reviews" not in words.casefold() and words != "100+" and "4,8 op 5" not in words):
                    break
                if sibling.name in ("h2", "h3", "p"):
                    if sibling.get("id"):
                        retired.append(sibling["id"])
                    sibling.decompose()
        aliases = "".join(f'<span id="{escape(ident)}"></span>' for ident in retired)
        panel.replace_with(parse(f'<section class="inline-experiences" id="{escape(anchor)}">{aliases}<h2>{label}</h2>'
                                  + reviews_rail(items, f"patient-reviews-{index}")
                                  + '<a class="inline-link" href="/reviews/">Bekijk meer reviews</a></section>').section)
        for link in soup.select('.reading-contents a'):
            if link.get("href") == "#" + anchor:
                link.string = label
            elif link.get("href", "")[1:] in retired:
                link.decompose()


def home(soup):
    box = soup.select_one(".home-reviews")
    grid = box.select_one(".home-review-grid")
    items = [(card.figcaption.strong.get_text(strip=True), card.blockquote.get_text(" ", strip=True), None)
             for card in grid.select("figure")]
    grid.replace_with(parse(reviews_rail(items, "home-patient-reviews")).div)
    essentials = soup.select_one(".quick-facts")
    if essentials:
        facts = essentials.find_all("div", recursive=False)
        facts[0]["class"] = ["hair-quick-fact"]
        facts[2]["class"] = ["hair-quick-fact"]
        facts[0].insert_after(facts[2].extract())


def slide_hero(soup, images, label, hero=None):
    if hero is None:
        hero = soup.select_one(".wf-hero .wf-photo")
    if not hero:
        return
    slides = "".join(f'<img src="{escape(url)}" alt="{escape(alt)}" width="{width}" height="{height}" '
                     f'{"hidden" if index else "fetchpriority=high"} decoding="async">'
                     for index, (url, width, height, alt) in enumerate(images))
    dots = '<span class="transformation-dot is-current"></span>' + '<span class="transformation-dot"></span>' * (len(images)-1)
    hero.replace_with(parse(f'''<figure class="home-transformation review-round-transformation" aria-label="{escape(label)}">
      <div class="transformation-photo"><div class="transformation-labels" aria-hidden="true"><span>Voor</span><span>Na</span></div>
      <div class="transformation-images">{slides}</div></div>
      <div class="transformation-controls" hidden>
        <button class="transformation-prev" type="button" aria-label="Vorig resultaat">{icon("arrow-right")}</button>
        <span class="transformation-dots" aria-hidden="true">{dots}</span>
        <div class="transformation-actions"><button class="transformation-pause" type="button" aria-label="Pauzeer automatische wisseling">{icon("pause")}</button>
        <button class="transformation-next" type="button" aria-label="Volgend resultaat">{icon("arrow-right")}</button></div>
      </div><figcaption>Resultaten verschillen per persoon.</figcaption></figure>''').figure)


def audience(soup, slug):
    actions = soup.select_one(".wf-hero .wf-actions")
    price = soup.select_one(".wf-facts dl > div")
    price.decompose()
    actions.insert_after(parse('''<div class="audience-fact-pair">
      <a href="/haarfiller-behandeling/#voor-wie"><strong>Gerichte behandeling</strong><span>Afgestemd op je hoofdhuid</span></a>
      <a href="/prijzen/"><strong>Prijs per sessie</strong><span>Vanaf €210</span></a>
    </div>''').div)
    if slug == "vrouwen":
        photos = [(img["src"], img["width"], img["height"], img["alt"]) for img in soup.select(".wf-case img")[:3]]
        slide_hero(soup, photos, "Voor en na Hairfiller bij vrouwen")
    longevity = soup.select_one(".wf-longevity")
    gallery = longevity.select_one(".wf-longevity-media")
    gallery.clear()
    gallery.append(parse(f'<figure class="wf-photo wf-photo--product"><img src="{PRODUCT}" alt="Sarasin Collageen Tripeptide Complex 360™" width="850" height="850" loading="lazy" decoding="async"></figure>'))
    for link in longevity.select('a[href*="/products/hydrating-milk-cleanser"]'):
        link["href"] = "https://www.sarasin.shop/"
    if expert := soup.select_one(".wf-expert"):
        heading = expert.h2
        heading.string = "Het Hairfiller-team"
        swap_image(expert.img, TEAM, "Team van Sarasin Clinic in Beveren")
        lead = expert.select_one(".wf-lead")
        lead.string = "Artsen en verpleegkundigen begeleiden je van consult tot opvolging."
        for paragraph in expert.find_all("p"):
            if paragraph is not lead:
                paragraph.decompose()
        for link in expert.select(f'a:not([href="{BOOK}"])'):
            link["href"] = "/sarasin-clinic/ons-team/"
            link.string = "Maak kennis met het team"
    if slug == "vrouwen":
        audience_intro = '''<section class="wf-wrap audience-reading" aria-labelledby="women-reading-title">
          <h2 id="women-reading-title">Haarverlies bij vrouwen begrijpen</h2>
          <p>Een bredere scheiding, minder volume of meer haar in je borstel kan verschillende oorzaken hebben. Tijdens het consult bespreek je wanneer de verandering begon en laat je je hoofdhuid bekijken.</p>
          <p>Lees <a href="/blog/waarom-valt-mijn-haar-uit/">meer over mogelijke oorzaken</a> of bekijk <a href="/haarfiller-behandeling/#voor-wie">wanneer Hairfiller kan worden besproken</a>.</p>
        </section>'''
        soup.select_one(".wf-facts").insert_after(parse(audience_intro).section)


def before_after(soup):
    # Use distinct cases in the opening carousel so it does not repeat the interactive comparison.
    files = [
        ("/assets/source/" + MEN_RESULTS[1][0], *MEN_RESULTS[1][1:3], "Haarlijn bij een man voor en na Hairfiller"),
        ("/assets/source/23b6205d2a.jpg", 800, 607, "Kruin bij donker haar voor en na Hairfiller"),
        ("/assets/source/" + MEN_RESULTS[2][0], *MEN_RESULTS[2][1:3], "Voorhoofd en haarlijn voor en na Hairfiller"),
    ]
    slide_hero(soup, files, "Voor-en-naresultaten bij Sarasin Clinic")
    soup.select_one(".result-library h2").string = "Onze haarresultaten en nazorg in beeld"
    soup.select_one(".result-library > p").string = "Open een resultaat op groot formaat of bekijk hoe Sarasin Clinic de nazorg toelicht."
    soup.select_one(".result-library details").insert_after(parse(f'''
      <div class="result-aftercare-note">
        <img src="/assets/hairfiller-dec4/16.24.35.webp" alt="Stilstaand beeld uit de video over voorbereiding en nazorg" loading="lazy" decoding="async">
        <div><h3>Voorbereiding en nazorg in beeld</h3><p>Sarasin Clinic bespreekt de voorbereiding en de adviezen voor thuis.</p>
        <a class="wf-link" href="{GUIDE}#nazorg-hairfiller">Bekijk de nazorgvideo {icon("arrow-right")}</a></div>
      </div>''').div)


def compact_video():
    return '''<figure class="rounded-video review-round-video"><video controls playsinline preload="none"
      poster="/assets/hairfiller-treatment-poster.jpg" aria-label="Hoe verloopt een Hairfillerbehandeling?"
      aria-describedby="pricing-video-description"><source src="/assets/hairfiller-treatment.mp4" type="video/mp4"></video>
      <figcaption id="pricing-video-description">Beelden uit de clinic laten zien hoe de behandelaar de hoofdhuid voorbereidt en Hairfiller toedient.</figcaption></figure>'''


def pricing(soup):
    soup.select_one(".price-page-heading").append(parse('<p class="pricing-kicker">Transparante prijzen</p>'))
    soup.select_one(".client-price-followup").insert_after(parse(f'''
      <section class="shared-compact pricing-media" aria-labelledby="pricing-video-title">
        <div><h2 id="pricing-video-title">Zo voeren we de behandeling uit</h2>
        <p>De behandelaar bekijkt eerst je hoofdhuid. Als Hairfiller bij je past, bespreek je samen welke zones behandeld worden en hoe je het verloop opvolgt.</p>
        <a class="inline-link" href="{GUIDE}">Bekijk het behandeltraject</a></div>{compact_video()}
      </section>
      <section class="shared-compact pricing-results" aria-labelledby="pricing-results-title">
       <img src="/assets/hero-result-8905a3cd60.webp" alt="Kruin voor en na Hairfiller bij een man" loading="lazy" decoding="async">
       <div><h2 id="pricing-results-title">Behandelresultaten en voor-en-nafoto’s</h2>
       <p>Elk behandeltraject is anders. Bekijk voorbeelden van Sarasin Clinic en bespreek tijdens je consult wat je kunt verwachten.</p>
       <a class="inline-link" href="/voor-en-na/">Bekijk de resultaten {icon("arrow-right")}</a></div>
      </section>'''))


def faq(soup):
    swap_image(soup.select_one(".editorial-hero img"), "/assets/next-steps-result.webp", "Voor-en-nafoto van donker haar bij de kruin")
    pictures = (
        ("/assets/source/8a74d66b83.png", "DR. CYJ Hair Filler verpakking met spuit"),
        ("/assets/source/393161444f.png", "Vrouw houdt haar opzij om een plek met haarverlies te tonen"),
        ("/assets/price-treatment-crown.webp", "Behandelaar bereidt de kruin voor tijdens een Hairfillerbehandeling"),
        ("/assets/women/anatomy.webp", "Medische illustratie van de anatomie van een haarzakje"),
    )
    for image, (url, alt) in zip(soup.select(".topic-grid img"), pictures):
        swap_image(image, url, alt)
    if photo := soup.select_one('[aria-labelledby="vragen-haarverlies"] .support-photo img'):
        swap_image(photo, "/assets/source/3f7fd8c9b4.jpg", "Losse haren op een lichte ondergrond")
    if heading := soup.select_one(".topics-module .module-heading"):
        heading.append(parse('<p>In de kennisbank vind je uitleg over haarverlies en Hairfiller uit de oorspronkelijke Hairfiller-site en informatie van Sarasin Clinic. Nieuws en nieuwe artikels staan in <a href="/blog/">de blog</a>.</p>'))
    if photo := soup.select_one(".topics-module .support-photo"):
        photo.decompose()


def about(soup):
    hero = soup.select_one(".editorial-hero")
    hero.replace_with(parse(f'''
      <section class="shared-compact about-opening">
       <div><h1>Over Sarasin Clinic</h1><p>We nemen de tijd om te luisteren, je hoofdhuid te beoordelen en samen te bespreken welke behandeling bij je past.</p>
       <p>Onze artsen, verpleegkundigen en patiëntcoördinatoren begeleiden je in Sint-Martens-Latem en Beveren.</p>
       <a class="button-primary" href="/sarasin-clinic/ons-team/">Maak kennis met het team {icon("arrow-right")}</a></div>
       <img src="{TEAM}" alt="Het team van Sarasin Clinic Beveren" decoding="async">
      </section>''').section)
    places = soup.select_one(".places-module")
    places.select_one(".module-heading h2").string = "Onze twee locaties"
    for index, image in enumerate(places.select("img")):
        swap_image(image, (GENT, BEVEREN)[index], ("Buitengevel van Sarasin Clinic Sint-Martens-Latem", "Buitengevel van Sarasin Clinic Beveren")[index])
    if quote := soup.select_one(".inline-experiences"):
        places.insert_after(quote.extract())


def location(soup, slug):
    beveren = slug == "beveren"
    swap_image(soup.select_one(".editorial-hero img"), BEVEREN if beveren else GENT,
               "Buitengevel van Sarasin Clinic " + ("Beveren" if beveren else "Sint-Martens-Latem"))
    if beveren:
        gallery = soup.select_one(".beveren-gallery")
        keep = {BEVEREN, MEDIA + "beveren-onthaal.webp", MEDIA + "beveren-wachtruimte-overzicht.webp", CHAIR}
        for image in list(gallery.select("img")):
            if image["src"] == MEDIA + "beveren-behandelruimte-donkere-stoel.webp":
                swap_image(image, CHAIR, "Donkere behandelstoel in een behandelruimte van Sarasin Clinic")
                if link := image.find_parent("a"):
                    link["href"] = CHAIR
            elif image["src"] not in keep:
                (image.find_parent("figure") or image.find_parent("a") or image).decompose()
        old_gallery = soup.select_one(".source-content #section-1")
        if old_gallery:
            panel = old_gallery.find_parent(class_="support-panel")
            if panel:
                panel.replace_with(parse('<p id="section-1"><a href="#beveren-in-beeld">Bekijk Beveren in beeld</a></p>').p)
        photos = soup.select_one(".location-photos")
        if photos:
            photos.decompose()
            soup.select_one(".location-layout")["class"].append("single-location-layout")


def team(soup):
    section = soup.select_one("#haarfiller-artsen")
    section.h2.string = "Ontmoet ons team"
    section.h2.insert_after(parse('''<p id="section-1">Alle artsen hieronder voeren Hairfiller uit, behalve Dr. Toma. Onze verpleegkundigen en patiëntcoördinatoren begeleiden je tijdens jouw traject.</p>'''))
    swap_image(soup.select_one(".editorial-hero img"), TEAM, "Het team van Sarasin Clinic Beveren")
    grid = section.select_one(".doctor-profiles")
    doctors = {doctor.img["src"]: doctor for doctor in grid.select(".doctor-profile")}
    full = soup.select_one(".client-team-grid")
    for profile in full.select(".client-team-profile"):
        photo = profile.img
        content = profile.find("div", recursive=False)
        if photo["src"] in doctors:
            details = soup.new_tag("details", attrs={"class": "team-practice-details"})
            details.append(parse("<summary>Beschikbaarheid en specialisaties</summary>"))
            for block in list(content.find_all(["ul", "a", "p"], recursive=False))[1:]:
                block_text = block.get_text(" ", strip=True)
                if block.name != "ul" or "Ervaring:" not in block_text:
                    details.append(block.extract())
                else:
                    for item in block.select("li"):
                        if item.get_text(" ", strip=True).startswith("Ervaring:"):
                            item.decompose()
                    details.append(block.extract())
            doctors[photo["src"]].div.append(details)
        else:
            label = "Karen Sarasin" if "cf5f1d632b" in photo["src"] else "Nurse Hayat"
            first = content.find("p", recursive=False)
            if first and first.br:
                first.contents[0].extract()
                first.br.decompose()
            card = soup.new_tag("article", attrs={"class": "doctor-profile"})
            card.append(photo.extract())
            content.insert(0, parse(f'<h3>{label}</h3>'))
            card.append(content.extract())
            grid.append(card)
    grid.append(parse(f'''<article class="doctor-profile"><img src="{MEDIA}dr-toma.webp" alt="Portret van Dr. Toma" loading="lazy" decoding="async">
      <div><h3>Dr. Toma</h3><p>Arts · Beveren</p><p>Voert geen Hairfillerbehandelingen uit.</p>
      <p><strong>RIZIV-nummer</strong> 1-39806-68-000</p><a class="inline-link" href="{TEAM_SOURCE}dr-toma/">Profiel bij Sarasin Clinic</a></div></article>''').article)
    grid.append(parse(f'''<article class="doctor-profile coordinator-profile"><div><h3>Patiëntcoördinatie</h3>
      <p>Laurence en Sarah helpen je met praktische vragen en afspraken.</p>
      <a class="inline-link" href="mailto:welcome@sarasinclinic.com">Mail het team</a></div></article>''').article)
    review_section = soup.select_one(".staff-reviews:has(.staff-review-rail)")
    if review_section:
        review_section["class"] = ["inline-experiences"]
        review_cards = soup.new_tag("div", attrs={"class": "staff-reviews review-cards"})
        for item in review_section.select(".staff-review-controls, .staff-review-rail"):
            review_cards.append(item.extract())
        review_section.append(review_cards)
    duplicate = full.find_parent(class_="support-panel")
    duplicate.decompose()
    if lead := soup.select_one(".client-full-team .article-lead"):
        lead.decompose()
    if link := soup.select_one('.client-full-team .reading-contents a[href="#section-1"]'):
        link.decompose()


def remove_team_repetition(soup):
    if next_steps := soup.select_one("main > .next-steps"):
        next_steps.decompose()


def patient_experiences(soup):
    main = soup.main
    archive = main.select_one(".article-shell")
    cards = archive.select_one(".inline-experiences").extract()
    cards.h2.string = "Wat patiënten over Hairfiller vertellen"
    links = (
        ("section-2", GUIDE, "Hoe Hairfiller werkt"),
        ("section-4", GUIDE + "#nazorg-hairfiller", "Voorbereiding en nazorg"),
        ("section-5", "/voor-en-na/", "Voor-en-nafoto’s"),
        ("section-7", "/faq/", "Veelgestelde vragen"),
    )
    navigation = "".join(
        f'<li id="{anchor}"><a class="inline-link" href="{url}">{label} {icon("arrow-right")}</a></li>'
        for anchor, url, label in links
    )
    reserved = {anchor for anchor, _, _ in links}
    aliases = "".join(f'<span id="{escape(node["id"])}"></span>'
                      for node in archive.select("[id]") if node["id"] not in reserved)
    main.select_one(".editorial-hero").replace_with(parse(f"""
      <section class="shared-compact patient-voices-intro">
        <div><h1>Ervaringen met Hairfiller</h1>
          <p>Lees wat patiënten vertellen over hun bezoek, hun behandeling en hun ervaring bij Sarasin Clinic.</p>
          <a class="button-primary" href="#section-9">Lees de ervaringen {icon("arrow-right")}</a>
        </div>
        <figure><img src="/assets/next-steps-result.webp" alt="Voor- en nafoto van donker haar bij de kruin" decoding="async">
          <figcaption>Resultaten verschillen per persoon.</figcaption></figure>
      </section>""").section)
    archive.replace_with(parse(aliases + str(cards) + f"""
      <section class="shared-compact patient-voices-links">
        <div><h2>Meer over Hairfiller</h2><p>Bekijk de behandeling, nazorg en resultaten.</p></div>
        <ul>{navigation}</ul>
      </section>"""))
    if next_steps := main.select_one(".next-steps"):
        next_steps.decompose()


def reviews(soup):
    original = soup.select_one(".review-feature")
    items = [(item.figcaption.get_text(strip=True), item.blockquote.get_text(" ", strip=True), item.blockquote.get("lang"))
             for item in original.select(".client-review-quotes figure")]
    maps = str(original.select_one(".client-google-links"))
    hero = soup.select_one(".editorial-hero")
    hero.replace_with(parse(f'''
      <section class="review-hero" id="ervaringen-in-beeld" aria-labelledby="review-hero-title">
        <div><h1 id="review-hero-title">Ervaringen bij Sarasin Clinic</h1>
          <p class="review-score"><strong>4,8 / 5</strong> <span aria-hidden="true">★★★★★</span></p>
          <p>Op basis van meer dan 100 beoordelingen, zoals gepubliceerd op de <a href="https://www.haarfillers.com/sarasin-clinic/">Hairfiller-site van Sarasin Clinic</a>.</p>
          {maps}<a class="button-primary" href="{BOOK}">Plan een haarconsult {icon("arrow-up-right")}</a>
        </div><div><h2>Wat patiënten vertellen</h2>{reviews_rail(items,"review-page-rail")}</div>
      </section>''').section)
    original.decompose()
    if menu := soup.select_one("main > .scope-jumps"):
        menu.decompose()
    gallery = soup.select_one("#pagina-informatie")
    gallery.insert_before(parse('''
      <section class="shared-compact review-results">
        <div><h2>Bekijk Hairfillerresultaten</h2><p>Vergelijk foto’s uit de clinic. Resultaten verschillen per persoon.</p>
        <a class="inline-link" href="/voor-en-na/">Bekijk alle voor-en-nafoto’s</a></div>
        <div><a href="/voor-en-na/"><img src="/assets/hero-result-59c9b97482.webp" alt="Haarscheiding voor en na Hairfiller" loading="lazy"></a>
        <a href="/voor-en-na/"><img src="/assets/hero-result-8905a3cd60.webp" alt="Kruin voor en na Hairfiller" loading="lazy"></a></div>
      </section>''').section)


def apply_client_review_round(target):
    soup = parse(target.read_text(encoding="utf-8"))
    if not soup.main or soup.main.has_attr("data-client-review-round"):
        return
    path = target.relative_to(ROOT).as_posix()
    compact_reviews(soup)
    if path == "index.html":
        home(soup)
    elif path in ("mannen/index.html", "vrouwen/index.html"):
        audience(soup, path.split("/")[0])
    elif path == "voor-en-na/index.html":
        before_after(soup)
    elif path == "prijzen/index.html":
        pricing(soup)
    elif path == "faq/index.html":
        faq(soup)
    elif path == "sarasin-clinic/index.html":
        about(soup)
    elif path in ("sarasin-clinic/beveren/index.html", "sarasin-clinic/gent/index.html"):
        location(soup, target.parent.name)
    elif path == "sarasin-clinic/ons-team/index.html":
        team(soup)
        remove_team_repetition(soup)
    elif path == "reviews/index.html":
        reviews(soup)
    elif path == "haarfillers/ervaringen/index.html":
        patient_experiences(soup)

    for img in soup.select("main .closing > img, main .wf-closing img"):
        swap_image(img, CHAIR, "Behandelstoel in een behandelruimte van Sarasin Clinic")
    if old := soup.select_one(".wf-mobile-book"):
        old.decompose()
    soup.main.insert_after(parse(f'<div class="site-mobile-book"><a class="button-primary" href="{BOOK}">Plan een haarconsult {icon("arrow-up-right")}</a></div>'))
    if not soup.head.select_one('link[href="/assets/priority.css"]') and soup.select_one(".review-round-transformation"):
        soup.head.append(soup.new_tag("link", rel="stylesheet", href="/assets/priority.css"))
    soup.head.append(soup.new_tag("link", rel="stylesheet", href="/assets/client-review-round.css"))
    soup.main["data-client-review-round"] = ""
    target.write_text(str(soup), encoding="utf-8")


if __name__ == "__main__":
    for page in sorted(ROOT.glob("**/index.html")):
        apply_client_review_round(page)
