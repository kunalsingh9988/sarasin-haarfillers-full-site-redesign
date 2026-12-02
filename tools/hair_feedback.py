"""Patient journey, hair-loss education and product navigation."""
from html import escape
import json

from bs4 import BeautifulSoup

TREATMENT_PATH = "/haarfiller-behandeling/"
TREATMENT_TITLE = "Hoe werkt Hairfiller? Van haarconsult tot behandeling"
TREATMENT_DESCRIPTION = (
    "Volg het Hairfiller-traject, van dunner wordend haar en het eerste haarconsult tot behandeling en nazorg. "
    "Lees over haaruitval, haarzakjes, minoxidil, finasteride en dutasteride."
)
SHOP = "https://www.sarasin.shop/"
COLLAGEN = SHOP + "products/collageen"
CLINIC = "https://sarasinclinic.com/behandelingen/"
TRANSPLANT = CLINIC + "haartransplantatie/"
MEDICINE_GUIDELINE = "https://onlinelibrary.wiley.com/doi/10.1111/jdv.14624"
EMA = "https://www.ema.europa.eu/en/medicines/dhpc/finasteride-dutasteride"
FAGG = "https://www.fagg.be/sites/default/files/2025-2%20VIG-news%20NL_DEF%20new%20.pdf#page=7"
HAIR_LOSS = "https://www.thuisarts.nl/haaruitval/ik-heb-haaruitval-wat-kan-zijn"
MEDIA = "/assets/hair-education/"
PRODUCTS_IN_DEVELOPMENT = (
    ("Hoofdhuidserum met koperpeptiden", "Het serum met microneedlingsysteem wordt voorbereid."),
    ("Sarasin-shampoo", "Deze shampoo is in ontwikkeling."),
)
STEPS = (
    ("wat-je-merkt", "Wat je merkt", "Mijn haar wordt dunner, ik verlies meer haar en ik zie mijn hoofdhuid beter door mijn haar heen."),
    ("het-haarconsult", "Het haarconsult", "We bespreken wanneer je de verandering voor het eerst merkte. Je behandelaar bekijkt je hoofdhuid en haar, bespreekt mogelijke oorzaken en legt uit welke vervolgstap bij je past."),
    ("eerste-behandeling", "Eerste behandeling", "Is Hairfiller passend en geef je toestemming? Als er aansluitend tijd beschikbaar is, kan de eerste behandeling tijdens hetzelfde bezoek plaatsvinden. Volgens de clinic duurt het injecteren zelf ongeveer twee minuten. De totale afspraak kan langer duren door het gesprek, het onderzoek en de voorbereiding."),
    ("opvolging", "Nazorg en opvolging", "De prikjes zijn meestal goed te verdragen en kunnen kort gevoelig zijn. Vaak zijn er weinig zichtbare sporen, al kunnen roodheid, kleine prikpuntjes of zwelling tijdelijk voorkomen. Je krijgt nazorgadvies en bespreekt of opvolging nodig is."),
)


def animation(name, label, summary, *, autoplay=False):
    description_id = f"{name}-beschrijving"
    playback = 'loop muted' if autoplay else 'controls'
    video = f'''<video {playback} playsinline preload="none" width="768" height="480" poster="{MEDIA}{name}.webp" aria-label="{escape(label)}" aria-describedby="{description_id}">
          <source src="{MEDIA}{name}.mp4" type="video/mp4">
          <a href="{MEDIA}{name}.mp4">Bekijk de 3D-animatie</a>
        </video>'''
    if autoplay:
        video = f'''<div class="follicle-video-player">
          {video}
          <button type="button" hidden data-video-label="{escape(label)}" aria-describedby="{description_id}"></button>
        </div>'''
    return f'''<figure class="follicle-video">
        {video}
        <figcaption><strong>{escape(label)}</strong><span id="{description_id}">{escape(summary)}</span></figcaption>
    </figure>'''


def collagen_panel(*, upcoming=False):
    panel = f'''<section class="hair-shop" id="sarasin-webshop" aria-labelledby="hair-shop-title">
      <div class="hair-feedback-wrap">
        <div class="hair-shop-split">
          <div class="hair-feedback-copy">
            <h2 id="hair-shop-title">Ontdek Sarasin Collageen Tripeptide Complex 360™</h2>
            <p>Het door Sarasin aanbevolen collageenpoeder vind je in de webshop. Bekijk daar de ingrediënten, gebruiksinformatie en actuele beschikbaarheid.</p>
            <div class="hair-feedback-actions">
              <a class="button-primary" href="{COLLAGEN}">Shop collageen</a>
              <a class="inline-link" href="{SHOP}">Bekijk de hele webshop</a>
            </div>
          </div>
          <img src="{MEDIA}collageen.webp" alt="Sarasin Collageen Tripeptide Complex 360™ in de originele verpakking" width="850" height="850" loading="lazy" decoding="async">
        </div>'''
    if upcoming:
        panel += '<div class="hair-upcoming"><h3>In ontwikkeling</h3><div>'
        panel += "".join(f"<article><h4>{escape(name)}</h4><p>{escape(copy)}</p></article>"
                         for name, copy in PRODUCTS_IN_DEVELOPMENT)
        panel += "</div></div>"
    return panel + "</div></section>"


def treatment_journey(book_href):
    wheel = "".join(f'<li><a href="#{ident}"><span aria-hidden="true">{i:02d}</span>{escape(title)}</a></li>'
                    for i, (ident, title, _) in enumerate(STEPS, 1))
    steps = "".join(f'<li id="{ident}"><h3>{escape(title)}</h3><p>{escape(text)}</p></li>'
                    for ident, title, text in STEPS)
    return f'''<nav class="scope-jumps hair-guide-jumps" aria-label="Direct naar">
      <div><a href="#haarfiller-traject">Het traject</a><a href="#voor-wie">Voor wie?</a>
      <a href="#haaruitval-uitgelegd">Haaruitval uitgelegd</a><a href="#medicatie-bij-haaruitval">Medicatie</a>
      <a href="#sarasin-webshop">Webshop</a></div></nav>
    <section class="hair-guide-section hair-journey" id="haarfiller-traject">
      <div class="hair-feedback-wrap">
        <div class="hair-feedback-copy"><h2>Van wat je merkt tot je eerste behandeling</h2>
          <p>In vier stappen weet je wat je van een haarconsult bij Sarasin Clinic kunt verwachten.</p></div>
        <div class="hair-journey-layout">
          <ol class="hair-journey-wheel" role="list">{wheel}</ol>
          <ol class="hair-journey-steps" role="list">{steps}</ol>
        </div>
        <div class="hair-feedback-actions"><a class="button-primary" href="{escape(book_href)}">Plan een haarconsult</a>
        <a class="inline-link" href="#nazorg-hairfiller">Bekijk de nazorg</a></div>
      </div>
    </section>
    <section class="hair-guide-section hair-suitability" id="voor-wie">
      <div class="hair-feedback-wrap hair-guide-split">
        <div class="hair-feedback-copy"><h2>Voor welke zones is Hairfiller bedoeld?</h2>
          <p>Hairfiller is bedoeld voor zones waar je haar dunner wordt en nog haar aanwezig is. In volledig kale zones laat het geen nieuw haar groeien.</p>
          <p>Als het omliggende haar dikker wordt, kan het meer van de hoofdhuid bedekken. Daardoor kan een kale zone minder opvallen. Hoeveel verschil je ziet, verschilt per persoon.</p>
          <p>Wil je weer haarbedekking in een kale zone? Tijdens een consult kan een arts nagaan of een haartransplantatie een optie is.</p>
          <a class="inline-link" href="{TRANSPLANT}">Lees over haartransplantatie bij Sarasin Clinic</a>
        </div>
        <figure><img src="/assets/price-treatment-crown.webp" alt="Behandelaar bekijkt en reinigt de kruin" loading="lazy" decoding="async"><figcaption>Beeld uit een behandelvideo van Sarasin Clinic</figcaption></figure>
      </div>
    </section>
    <section class="hair-guide-section hair-education" id="haaruitval-uitgelegd">
      <div class="hair-feedback-wrap">
        <div class="hair-feedback-copy"><h2>Wat gebeurt er bij het haarzakje?</h2>
        <p>Een haarzakje doorloopt een groeifase, een overgangsfase en een rustfase. Bij erfelijke haaruitval worden de haren die uit sommige haarzakjes groeien geleidelijk fijner.</p></div>
        <div class="hair-animation-grid">
          {animation("haargroeicyclus", "De haargroeicyclus", "Een haar groeit, stopt met groeien en valt uiteindelijk uit. Daarna kan een nieuwe haar uit hetzelfde haarzakje groeien.", autoplay=True)}
          {animation("folliculaire-miniaturisatie", "Hoe haar geleidelijk fijner wordt", "Bij erfelijke haaruitval kunnen opeenvolgende haren steeds korter en dunner worden.", autoplay=True)}
        </div>
        <div class="hair-causes">
          <h3>Welke oorzaken van haaruitval zijn er?</h3>
          <dl>
            <div><dt>Erfelijke haaruitval</dt><dd>Geleidelijke verdunning in een herkenbaar patroon, bijvoorbeeld bij de kruin of langs de scheiding.</dd></div>
            <div><dt>Tijdelijk meer haarverlies</dt><dd>Haarverlies verspreid over het hoofd kan volgen op onder meer ziekte, een bevalling, een operatie of langdurige stress.</dd></div>
            <div><dt>Plekken zonder haar of klachten aan de hoofdhuid</dt><dd>Plaatselijke kale plekken, schilfering, pijn of roodheid kunnen een andere oorzaak hebben. Bespreek dit met een huisarts of dermatoloog.</dd></div>
          </dl>
          <a class="inline-link" href="/blog/waarom-valt-mijn-haar-uit/">Lees meer over oorzaken van haaruitval</a>
          <a class="inline-link hair-secondary-source" href="{HAIR_LOSS}">Bron: Thuisarts</a>
        </div>
      </div>
    </section>
    <section class="hair-guide-section hair-medication" id="medicatie-bij-haaruitval">
      <div class="hair-feedback-wrap">
        <div class="hair-feedback-copy"><h2>Wanneer bespreekt een arts medicatie bij haaruitval?</h2>
          <p>Dat hangt af van de oorzaak, je medische voorgeschiedenis en het verwachte voordeel en risico. Deze opties komen vooral aan bod bij erfelijke haaruitval.</p></div>
        <div class="hair-medicine-list">
          <details><summary>Minoxidil</summary><p>Bij erfelijke haaruitval kan een arts minoxidil voor op de hoofdhuid bespreken. De geschikte vorm hangt onder meer af van je gezondheid en hoe je hoofdhuid erop reageert.</p></details>
          <details><summary>Finasteride</summary><p>Een arts kan bij sommige mannen met beginnende erfelijke haaruitval finasteride bespreken. In België hebben de tabletten voor deze indicatie een ongunstige risico-batenbeoordeling van het FAGG. Bespreek de beschikbare vormen, bijwerkingen en waarschuwingen over stemming met je arts.</p></details>
          <details><summary>Dutasteride</summary><p>In geselecteerde gevallen kan een specialist dutasteride voor erfelijke haaruitval overwegen. Dat gebruik valt in België buiten de goedgekeurde indicatie. Een specialist beoordeelt of het verwachte voordeel opweegt tegen de risico’s en bespreekt de waarschuwingen over stemming.</p></details>
        </div>
        <p class="hair-guide-sources"><a href="{MEDICINE_GUIDELINE}">Europese behandelrichtlijn</a><a href="{FAGG}">FAGG</a><a href="{EMA}">EMA</a></p>
      </div>
    </section>
    {collagen_panel()}'''


def _install_links(soup):
    destinations = (
        (TREATMENT_PATH, "Hoe werkt het?"),
        (SHOP, "Webshop"),
    )
    desktop = soup.select_one(".desktop-nav")
    mobile = soup.select_one(".mobile-nav-grid")
    if toggle := soup.select_one(".site-header .menu-toggle"):
        shortcut = soup.new_tag("a", href=SHOP, attrs={"class": "hair-shop-mobile"})
        shortcut.string = "Webshop"
        toggle.insert_before(shortcut)
    for href, text in destinations:
        if desktop and not desktop.find("a", href=href):
            link = soup.new_tag("a", href=href)
            link.string = text
            if href == SHOP:
                link["class"] = "hair-shop-nav"
                desktop.append(link)
            else:
                desktop.insert(2, link)
        if mobile and not mobile.find("a", href=href):
            item = soup.new_tag("li")
            link = soup.new_tag("a", href=href, attrs={"class": "mobile-nav-link"})
            label = soup.new_tag("span")
            label.string = text
            icon = "arrow-up-right" if href == SHOP else "circle-help"
            link.append(BeautifulSoup(f'<svg class="ui-icon" aria-hidden="true" focusable="false"><use href="/assets/lucide.svg#{icon}"></use></svg>', "html.parser").svg)
            link.append(label)
            item.append(link)
            mobile.append(item)


def _replace_anatomy(soup):
    placeholder = soup.select_one(".wf-photo--anatomy")
    if placeholder:
        new = BeautifulSoup(animation("haargroeicyclus", "De haargroeicyclus",
            "Een haar groeit, gaat in rust en valt uit. Daarna kan uit hetzelfde haarzakje een nieuwe haar groeien."), "html.parser")
        placeholder.replace_with(new.figure)
        detail = soup.new_tag("a", href=TREATMENT_PATH + "#haaruitval-uitgelegd", attrs={"class": "wf-link"})
        detail.string = "Bekijk de 3D-animaties over haaruitval"
        soup.select_one(".wf-science .wf-copy").append(detail)
    if longevity := soup.select_one(".wf-longevity .wf-actions"):
        link = soup.new_tag("a", href=COLLAGEN, attrs={"class": "wf-link"})
        link.string = "Shop Sarasin-collageen"
        longevity.append(link)


def _update_treatment_reference(soup):
    if suitability := soup.select_one("#wie + ul"):
        suitability.li.string = "Hairfiller kan een optie zijn bij dunner wordend haar op zones waar nog haar aanwezig is. De arts beoordeelt tijdens het consult of de behandeling past."
    if mechanism := soup.select_one("#overbehandeling + h3"):
        mechanism.string = "Wat is het doel van Hairfiller?"
        mechanism.find_next_sibling("p").string = (
            "Hairfiller wordt in de hoofdhuid geïnjecteerd op plekken waar het haar dunner is geworden. "
            "Het doel is om het bestaande haar te ondersteunen. Als het omliggende haar dikker wordt, kan het meer van de hoofdhuid bedekken. "
            "In volledig kale zones groeit door Hairfiller geen nieuw haar."
        )
    if diagram := soup.select_one('figure a[href$="/Dr_Cyj_hairfiller-haargroei.png"]'):
        link = soup.new_tag("a", href="#haaruitval-uitgelegd", attrs={"class": "inline-link"})
        link.string = "Bekijk de 3D-animaties over het haarzakje"
        diagram.find_parent("figure").replace_with(link)


def collapse_treatment_reference(soup):
    if reference := soup.select_one("main > .article-shell"):
        details = soup.new_tag("details", attrs={"class": "hair-reference"})
        summary = soup.new_tag("summary")
        summary.string = "Lees de uitgebreide behandelinformatie"
        reference.wrap(details)
        details.insert(0, summary)


def apply_hair_feedback(html, route):
    """Apply this revision to freshly built and checked-in pages."""
    soup = BeautifulSoup(html, "html.parser")
    if not soup.select_one(".site-footer") or soup.select_one('link[href="/assets/hair-feedback.css"]'):
        return html
    soup.head.append(soup.new_tag("link", rel="stylesheet", href="/assets/hair-feedback.css"))
    _install_links(soup)
    footer_guide = soup.select_one(f'.footer-top a[href="{TREATMENT_PATH}"]')
    if footer_guide:
        footer_guide.string = "Hoe werkt het?"
    if route == "/":
        section = soup.select_one(".home-clinic")
        section.insert_after(BeautifulSoup(collagen_panel(upcoming=True), "html.parser"))
        process = soup.select_one(".process-feature a[href='/videos/']")
        if process:
            process["href"] = TREATMENT_PATH
            process.string = "Bekijk hoe het werkt"
    elif route in {"/mannen/", "/vrouwen/"}:
        _replace_anatomy(soup)
        if journey := soup.select_one(".wf-journey .wf-section-head"):
            link = soup.new_tag("a", href=TREATMENT_PATH + "#haarfiller-traject", attrs={"class": "wf-link"})
            link.string = "Bekijk het volledige behandeltraject"
            journey.append(link)
    elif route == TREATMENT_PATH:
        hero = soup.select_one(".editorial-hero")
        hero.h1.string = "Hoe werkt Hairfiller?"
        hero.select_one(".hero-intro").string = "Mijn haar wordt dunner, ik verlies meer haar en ik zie mijn hoofdhuid beter door mijn haar heen. Wat kan ik doen?"
        hero.select_one(".button-text")["href"] = "#haarfiller-traject"
        hero.select_one(".button-text").string = "Bekijk het traject"
        soup.title.string = TREATMENT_TITLE + " | Sarasin Clinic"
        soup.select_one('meta[name="description"]')["content"] = TREATMENT_DESCRIPTION
        soup.body["class"] = [*soup.body.get("class", []), "hair-guide-page"]
        book = hero.select_one(".button-primary")["href"]
        hero.insert_after(BeautifulSoup(treatment_journey(book), "html.parser"))
        _update_treatment_reference(soup)
        collapse_treatment_reference(soup)
        if not soup.select_one('script[type="application/ld+json"]'):
            schema = soup.new_tag("script", type="application/ld+json")
            schema.string = json.dumps({
                "@context": "https://schema.org", "@type": "WebPage",
                "name": TREATMENT_TITLE, "description": TREATMENT_DESCRIPTION,
                "inLanguage": "nl-BE", "url": soup.select_one('link[rel="canonical"]')["href"],
            }, ensure_ascii=False)
            soup.head.append(schema)
    return str(soup)
