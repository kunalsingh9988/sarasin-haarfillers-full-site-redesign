"""Apply the compact layouts requested in the December 15 design review."""

from html import escape

from client_review_round import ROOT, TEAM, parse, slide_hero
from editorial_pages import icon

ZONES = (
    ("da7bea1536", "1 zone", "€210"),
    ("849b45965c", "2 zones", "€310"),
    ("5b34bb13a8", "3 zones", "€415"),
)

ARTICLES = (
    ("Erfelijke haaruitval", "/blog/waarom-valt-mijn-haar-uit/", "/assets/hair-education/folliculaire-miniaturisatie.webp",
     "Illustratie van een haarzakje", "Hoe erfelijke aanleg het haar geleidelijk dunner kan maken."),
    ("Tijdelijk meer haarverlies", "/haarfillers/haaruitval-stress/", "/assets/source/3f7fd8c9b4.jpg",
     "Losse haren op een lichte ondergrond", "Lees over tijdelijk haarverlies en de rol van stress."),
    ("Kale plekken of hoofdhuidklachten", "/blog/wanneer-haaruitval-laten-onderzoeken/", "/assets/source/393161444f.png",
     "Een vrouw houdt haar haar opzij bij een kale plek", "Wanneer kun je plotseling of plaatselijk haarverlies laten bekijken?"),
)

PORTRAITS = (
    ("/assets/source/ff33a39ffc.png", "Dr. Van Gasse"),
    ("/assets/source/a794178995.png", "Dr. Valérie Debeuf"),
    ("/assets/source/d8fd035c5a.png", "Dr. Zin Mar Aung"),
    ("/assets/source/e8913570f3.png", "Dr. Monné"),
)


def compact_treatment(soup):
    hero = soup.select_one(".journey-hero")
    hero.select_one(".hero-inner").append(parse('<figure class="wf-photo"></figure>'))
    slide_hero(soup, (
        ("/assets/hero-result-8905a3cd60.webp", 800, 653, "Kruin van een man voor en na Hairfiller"),
        ("/assets/next-steps-result.webp", 800, 607, "Kruin met donker haar voor en na Hairfiller"),
        ("/assets/source/3f907cd871.jpg", 1024, 1024, "Haarlijn van een man voor en na Hairfiller"),
    ), "Hairfillerresultaten voor en na", hero.select_one(".wf-photo"))
    soup.head.append(parse('<link rel="stylesheet" href="/assets/priority.css">').link)
    cards = "".join(
        f'<a class="cause-card" href="{url}"><img src="{image}" alt="{escape(alt)}" loading="lazy" decoding="async">'
        f'<div><h4>{escape(title)}</h4><p>{escape(copy)}</p></div>{icon("arrow-right")}</a>'
        for title, url, image, alt, copy in ARTICLES
    )
    causes = soup.select_one(".hair-causes")
    source = causes.select_one(".hair-secondary-source").extract()
    causes.dl.replace_with(parse(f'<div class="cause-card-grid">{cards}</div>'))
    causes.select_one(':scope > a[href="/blog/waarom-valt-mijn-haar-uit/"]').replace_with(
        parse('<a class="inline-link" href="/faq/#kennisbank">Alle artikels over haarverlies</a>').a)
    causes.append(source)
    if reading := soup.select_one('main > .patient-section'):
        if reading.h2 and reading.h2.get_text(strip=True) == "Verder lezen over je haar":
            reading.decompose()


def compact_audience(soup, men):
    prices = soup.select_one(".wf-pricing .audience-price")
    prices.select_one("p").decompose()
    items = "".join(
        f'<li><img src="/assets/source/{asset}.png" alt="" loading="lazy" decoding="async">'
        f'<span>{label}</span><strong>{price}</strong></li>'
        for asset, label, price in ZONES
    )
    prices.h2.insert_after(parse(f'<ul class="audience-zones" role="list">{items}</ul><p>Prijzen per sessie.</p>'))
    if men:
        results = soup.select_one("main > #resultaten")
        video = soup.select_one("main > #behandelvideos")
        results.h2.string = "Voor en na"
        results["class"].append("audience-result-preview")
        results.append(parse('<img src="/assets/source/3f907cd871.jpg" alt="Haarlijn van een man voor en na Hairfiller" width="1024" height="1024" loading="lazy" decoding="async">'))
        results.a.clear()
        results.a.append("Bekijk alle resultaten ")
        results.a.append(parse(icon("arrow-right")))
        if head := video.h2:
            head.string = "Behandelvideo’s"


def compact_pricing(soup):
    followup = soup.select_one(".client-price-followup")
    followup.select_one("p").string = ("Bij Sarasin Clinic stemmen we het aantal sessies af op jouw reactie. "
                                       "We streven naar zo weinig behandelingen als nodig.")
    followup.select_one("p").insert_after(parse('''
      <ol class="pricing-protocol" aria-label="Behandeltraject bij Sarasin Clinic" role="list">
        <li><span>Start</span><strong>3 behandelingen</strong><p>Met telkens twee weken ertussen.</p></li>
        <li><span>Evaluatie</span><strong>Tot 6 behandelingen</strong><p>Dat volstaat meestal, afhankelijk van je reactie.</p></li>
        <li><span>Vervolg</span><strong>Maximale respons bereikt</strong><p>Extra Hairfillersessies zijn dan meestal overbodig.</p></li>
      </ol>'''))
    soup.select_one(".price-module > .button-primary").insert_before(followup.extract())


def current_team(soup):
    for photo in list(soup.select(f'img[src="{TEAM}"]')):
        people = "".join(f'<img src="{src}" alt="{name}" loading="lazy" decoding="async">' for src, name in PORTRAITS)
        figure = photo.find_parent("figure")
        photo.replace_with(parse(f'<div class="current-team-portraits" aria-label="Artsen van Sarasin Clinic">{people}</div>'))
        if figure and figure.figcaption:
            figure.figcaption.decompose()
    for photo in soup.select('.next-card-media img[alt="Karen Sarasin"], .next-card-media img[alt="Nurse Hayat"]'):
        photo.decompose()
    for card in soup.select(".doctor-profile"):
        name = card.h3.get_text(" ", strip=True)
        if name in {"Karen Sarasin", "Nurse Hayat"}:
            card.decompose()


def compact_footer(soup):
    top = soup.select_one(".site-footer .footer-top")
    if not top:
        return
    # Keep all original links available in the existing directory or this disclosure on phones.
    lists = top.find_all("nav", recursive=False)
    if not lists:
        lists = top.find_all("div", recursive=False)[1:]
    if not lists:
        return
    extra = parse('<details class="mobile-footer-links"><summary>Ontdek de website</summary><div></div></details>').details
    for menu in lists:
        extra.div.append(parse(str(menu)))
    if directory := soup.select_one(".site-footer .footer-directory"):
        mobile_directory = parse(str(directory)).details
        if mobile_directory.has_attr("id"):
            mobile_directory["id"] += "-mobiel"
        extra.append(mobile_directory)
    top.insert_after(extra)


def apply_client_compact(target):
    soup = parse(target.read_text(encoding="utf-8"))
    if not soup.main or soup.main.has_attr("data-client-compact"):
        return
    route = target.relative_to(ROOT).as_posix()
    if route == "haarfiller-behandeling/index.html":
        compact_treatment(soup)
        for answer in soup.select(".client-aftercare dd"):
            if "Meestal start je met drie tot vier sessies" in answer.get_text():
                answer.clear()
                answer.append(parse('<a href="/prijzen/#section-6">Bekijk het aantal sessies en het behandeltraject.</a>'))
    elif route in {"mannen/index.html", "vrouwen/index.html"}:
        compact_audience(soup, route.startswith("mannen/"))
        for answer in soup.select(".wf-faq .wf-disclosure-body p"):
            if "Meestal start je met een kuur van 3 tot 4 sessies" in answer.get_text():
                answer.clear()
                answer.append(parse('<a href="/prijzen/#section-6">Bekijk het aantal sessies en het behandeltraject.</a>'))
    elif route == "prijzen/index.html":
        compact_pricing(soup)
    elif route.startswith("blog/") and (article := soup.select_one(".blog-entry")):
        article["class"].append("shop-editorial")
    current_team(soup)
    compact_footer(soup)
    soup.main["data-client-compact"] = ""
    soup.head.append(parse('<link rel="stylesheet" href="/assets/client-compact.css">').link)
    target.write_text(str(soup), encoding="utf-8")


if __name__ == "__main__":
    for page in sorted(ROOT.glob("**/index.html")):
        apply_client_compact(page)
