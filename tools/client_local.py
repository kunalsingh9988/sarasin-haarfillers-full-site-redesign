"""Apply the December 17 editorial, local and design review changes."""

import json
import xml.etree.ElementTree as ET
from html import escape
from urllib.parse import urlencode

from client_review_round import ROOT, parse
from editorial_pages import icon

PUBLIC = "https://haarfillers-complete-redesign.vercel.app"
AUTHOR = "/auteurs/karen-sarasin/"
AUTHOR_NAME = "Karen Sarasin, BSc. Nursing"
CONTACT = "https://sarasinclinic.com/contact/"
CLINICS = {
    "gent": ("Gent", "Sint-Martens-Latem", "Kortrijksesteenweg 20, 9830 Sint-Martens-Latem", "gent-exterieur.webp",
             "Je vindt de clinic aan de Kortrijksesteenweg, aan de rand van Gent. Parkeren kan vooraan of in de straat."),
    "beveren": ("Antwerpen", "Beveren", "Gentseweg 436, 9120 Beveren", "beveren-gevel.webp",
                "Je vindt de clinic langs de N70. Er is gratis parking bij de clinic."),
}
LANDINGS = {"gent": "/haarfillers-gent/", "beveren": "/haarfillers-antwerpen/"}
CLINIC_LABELS = {"gent": "Hairfillers in Gent", "beveren": "Hairfillers in Antwerpen"}
AUTHOR_TITLE = "Over Karen Sarasin, BSc. Nursing"


def block(html):
    return parse(html).find()


def map_url(leaf, **params):
    return "https://www.google.com/maps/" + leaf + "?" + urlencode(params)


def clinic_faq(slug=None):
    links = (f'<a href="/sarasin-clinic/{slug}/">Sarasin Clinic {CLINICS[slug][1]}</a>'
             if slug else '<a href="/sarasin-clinic/#onze-locaties">een locatie van Sarasin Clinic</a>')
    return f'<details class="local-faq-item"><summary>Waar kan ik een Hairfillerbehandeling krijgen?</summary><p>Je kunt terecht bij {links}. Tijdens het consult bespreek je of Hairfiller bij jouw situatie past.</p></details>'


def add_faq(soup, slug=None):
    if target := soup.select_one(".wf-faq .wf-faq-list, .wf-faq .wf-disclosure-list"):
        target.append(block(clinic_faq(slug)))
    elif target := soup.select_one(".wf-faq .wf-disclosure"):
        target.insert_after(block(clinic_faq(slug)))
    else:
        section = block(f'<section class="local-faq" aria-label="Veelgestelde vragen">{clinic_faq(slug)}</section>')
        if article := soup.select_one(".blog-entry-body"):
            article.append(section)
        elif closing := soup.select_one("main > .closing, main > .wf-closing"):
            closing.insert_before(section)
        else:
            soup.main.append(section)


def hair_topics_comparison(route):
    if route == "mannen":
        source, height = "8905a3cd60", 653
        alt = "De kruin van een man voor en na een haarfillerbehandeling"
    else:
        source, height = "fe5b164a47", 800
        alt = "De kruin van een vrouw met blond haar voor en na een haarfillerbehandeling"
    return block(f'''<figure class="hair-topic-comparison transformation-photo">
      <div class="transformation-labels" aria-hidden="true"><span>Voor</span><span>Na</span></div>
      <img src="/assets/hero-result-{source}.webp" alt="{alt}" width="800" height="{height}" loading="lazy" decoding="async">
      </figure>''')


def hair_topics(soup, route):
    links = soup.select("main > .audience-link")
    signs = soup.select_one("main > .client-archive:has(.wf-concerns)")
    if not links or not signs:
        return
    labels = (
        ("Herken de eerste signalen", "sprout", "Verandert je scheiding, haarlijn of kruin? Lees welke veranderingen je kunt opmerken."),
        ("Hoe werken haarzakjes?", "chart-no-axes-combined", "Lees hoe de haargroeicyclus werkt en waarom haar geleidelijk dunner kan worden."),
        ("Hoe verloopt de behandeling?", "clock-3", "Lees wat je behandelaar met je bespreekt vóór de behandeling."),
        ("Wat zijn de voordelen?", "list-checks", "Lees voor wie de clinic Hairfiller overweegt en waar het advies van afhangt."),
        ("Jouw behandeltraject", "clipboard-list", "Bekijk het traject van een eerste consult tot opvolging en nazorg."),
    )
    panel = block('''<section class="wf-wrap hair-topic-panel" aria-labelledby="hair-topic-title">
      <div class="hair-topic-copy"><h2 id="hair-topic-title">Alles wat je moet weten over haaruitval</h2>
      <p>Van de eerste signalen tot jouw behandeltraject. Open een onderwerp om verder te lezen.</p>
      <div class="hair-topic-list"></div></div></section>''')
    panel.append(hair_topics_comparison(route))
    topic_list = panel.select_one(".hair-topic-list")
    links[0].insert_before(panel)
    source_order = [links[0], links[2], links[1], links[3], links[4]]
    for (label, symbol, detail), source in zip(labels, source_order):
        anchor = source.a
        row = block(f'<details class="hair-topic-row"><summary>{icon(symbol)}<span>{escape(label)}</span>{icon("plus")}</summary><div><p>{escape(detail)}</p></div></details>')
        row["id"] = source["id"]
        for marker in list(source.select("span[id]")):
            row.div.append(marker.extract())
        anchor.clear()
        anchor.append("Lees verder ")
        anchor.append(parse(icon("arrow-right")))
        row.div.append(anchor.extract())
        if source is links[0]:
            row.div.append(signs.extract())
        topic_list.append(row)
        source.decompose()


def team_layout(soup):
    hero = soup.select_one(".editorial-hero .hero-intro")
    hero.string = "Bij Sarasin Clinic voeren ervaren artsen de Hairfillerbehandelingen uit. Maak kennis met het team dat je begeleidt tijdens je traject."
    bio = soup.select_one(".client-full-team .source-content")
    soup.title.string = "Het Hairfiller-team: ervaren artsen | Sarasin Clinic"
    for meta in soup.head.select('meta[name="description"], meta[property="og:description"]'):
        meta["content"] = "Maak kennis met de ervaren artsen die Hairfillerbehandelingen uitvoeren bij Sarasin Clinic."
    for meta in soup.head.select('meta[property="og:title"]'):
        meta["content"] = soup.title.string
    for p in bio.find_all("p"):
        if "uitgevoerd door ervaren artsen" in p.get_text(" ", strip=True):
            p.string = "Tijdens het consult bespreken we je haarverlies, je verwachtingen en welke aanpak bij jou past."
    for node in soup.main.find_all(["p", "li"]):
        if node.find() is None and node.string and "Onze verpleegkundigen en patiëntcoördinatoren" in node.string:
            node.string = node.string.replace("Onze verpleegkundigen en patiëntcoördinatoren", "Onze patiëntcoördinatoren")
    roster = soup.select_one(".doctor-profiles")
    if "team-doctor-panel" not in roster.parent["class"]:
        roster.parent["class"].append("team-doctor-panel")
    # Keep the existing quotes and controls while giving them a clearer layout.
    for section in soup.select(".inline-experiences"):
        if "team-experiences" not in section["class"]:
            section["class"].append("team-experiences")


def article_layout(soup):
    article = soup.select_one(".blog-entry")
    note = article.select_one(".blog-article-summary").extract()
    toc = article.select_one(".blog-article-contents").extract()
    body = article.select_one(".blog-entry-body")
    layout = block('<div class="editorial-article-layout"><aside class="editorial-article-sidebar" aria-label="Leeswijzer"></aside></div>')
    body.insert_before(layout)
    layout.aside.append(note)
    layout.aside.append(toc)
    layout.append(body.extract())
    banner = block('''<aside class="editorial-consult-banner"><div><h2>Vragen over je haarverlies?</h2>
      <p>Bespreek wat je merkt en welke volgende stap bij je past.</p></div>
      <a class="button-primary" href="/haarfiller-behandeling/">Bekijk hoe Hairfiller werkt</a></aside>''')
    article.append(banner)


def hair_question_article(soup):
    hero = soup.select_one("main > .editorial-hero")
    shell = soup.select_one("main > .article-shell")
    if not hero or not shell or not shell.select_one(".reading-flow .source-content"):
        return False

    entry = block('<article class="blog-section blog-entry shop-editorial hair-question-entry">'
                  '<div class="support-blog-hero"><header class="blog-entry-intro"></header></div></article>')
    entry["id"] = shell["id"]
    if not soup.head.select_one('link[href="/assets/blog.css"]'):
        soup.head.select_one('link[href="/assets/supporting.css"]').insert_before(
            block('<link rel="stylesheet" href="/assets/blog.css">'))
    if breadcrumb := shell.select_one(".breadcrumb"):
        breadcrumb.name = "nav"
        breadcrumb["class"] = ["blog-breadcrumb"]
        entry.insert(0, breadcrumb.extract())
    intro = entry.select_one(".blog-entry-intro")
    for heading in hero.select(".hero-inner > h1, .hero-inner > .medical-byline"):
        intro.append(heading.extract())
    if cover := hero.select_one(".editorial-hero-media"):
        cover["class"] = ["blog-cover"]
        entry.select_one(".support-blog-hero").append(cover.extract())
    contents = shell.select_one(".reading-contents").extract()
    contents["class"].append("blog-article-contents")
    note = block('<div class="blog-article-summary"><strong>In het kort</strong></div>')
    note.append(hero.select_one(".hero-intro").extract())
    body = shell.select_one(".reading-flow").extract()
    body["class"].append("blog-entry-body")
    entry.extend([note, contents, body])
    hero.replace_with(entry)
    shell.decompose()
    article_layout(soup)
    return True


def location_details(soup, slug):
    _, city, address, _, travel = CLINICS[slug]
    query = f"Sarasin Clinic {city}, {address}"
    directions = map_url("dir/", api=1, destination=query)
    place = map_url("search/", api=1, query=query)
    embed = map_url("", q=query, output="embed")
    section = block(f'''<section class="local-map-panel" id="route-en-reviews" aria-labelledby="local-map-title">
      <div><h2 id="local-map-title">Zo bereik je Sarasin Clinic {city}</h2><address>{address}</address>
      <p>{travel}</p><div class="local-actions"><a class="button-primary" href="{escape(directions)}">Plan je route</a>
      <a class="inline-link" href="{escape(place)}">Bekijk Google-reviews voor {city}</a></div>
      <p><a class="inline-link" href="{CONTACT}">Meer over parkeren en bereikbaarheid</a></p></div>
      <iframe title="Google Maps · Sarasin Clinic {city}" src="{escape(embed)}" loading="lazy" referrerpolicy="no-referrer"></iframe></section>''')
    soup.select_one(".location-module").insert_after(section)
    existing = soup.select_one(".inline-experiences")
    if existing:
        # Existing archive reviews are clinic-wide. Preserve incoming anchors.
        anchors = "".join(f'<span id="{escape(n["id"])}"></span>' for n in [existing, *existing.select("[id]")] if n.get("id"))
        section.insert_before(parse(anchors))
        existing.decompose()
    if nav := soup.select_one("main .scope-jumps > div"):
        nav.append(block('<a href="#route-en-reviews">Route en Google-reviews</a>'))
    details = {"@context": "https://schema.org", "@type": "MedicalClinic", "name": f"Sarasin Clinic {city}",
               "url": PUBLIC + f"/sarasin-clinic/{slug}/", "hasMap": place, "telephone": "+3292783630",
               "address": {"@type": "PostalAddress", "streetAddress": address.split(",")[0],
                           "postalCode": address.split(", ")[1].split()[0], "addressLocality": city, "addressCountry": "BE"}}
    data = soup.new_tag("script", type="application/ld+json")
    data.string = json.dumps(details, ensure_ascii=False)
    soup.head.append(data)


def footer_links(soup):
    for region in soup.select(".footer-top, .mobile-footer-links, .footer-directory-grid"):
        # The mobile directory already contains a copy of the main links.
        if region.find_parent(class_="mobile-footer-links"):
            continue
        for ul in region.select("ul"):
            if not ul.find("a", href="/sarasin-clinic/gent/") or ul.find("a", href=LANDINGS["gent"]):
                continue
            for key, url in LANDINGS.items():
                ul.append(block(f'<li><a href="{url}">{CLINIC_LABELS[key]}</a></li>'))
            break


def add_editorial_location(soup, route):
    if route == "blog/wanneer-haaruitval-laten-onderzoeken":
        target = soup.select_one(".editorial-consult-banner p")
        target.append(parse(' Meer over consultaties bij de clinic in de regio <a href="/haarfillers-gent/">Gent</a>.'))
    elif route == "haarfillers/haarkliniek-antwerpen":
        intro = soup.select_one(".hero-inner")
        intro.append(block('<p><a class="inline-link" href="/haarfillers-antwerpen/">Hairfillers in de regio Antwerpen</a></p>'))


def eligible(route, soup):
    if route in {".", "mannen", "vrouwen", "haarfiller-behandeling", "faq", "prijzen", "voor-en-na", "videos"}:
        return True
    return route.startswith(("faq/", "mannen/", "vrouwen/", "haarfillers/")) or bool(soup.select_one(".blog-entry"))


def add_byline(soup):
    heading = soup.main.h1
    if heading:
        heading.insert_after(block(f'<p class="medical-byline">Auteur: <a rel="author" href="{AUTHOR}">{AUTHOR_NAME}</a></p>'))


def apply_client_local(target):
    soup = parse(target.read_text(encoding="utf-8"))
    if not soup.main or soup.main.has_attr("data-client-local"):
        return
    route = target.parent.relative_to(ROOT).as_posix()
    if route in {"mannen", "vrouwen"}:
        hair_topics(soup, route)
        if route == "vrouwen":
            for index, image in enumerate(soup.select(".audience-zones img"), 1):
                image["src"] = f"/assets/women/pricing-zone-{index}.png"
    if route == "sarasin-clinic/ons-team":
        team_layout(soup)
    if route.startswith("sarasin-clinic/") and route.split("/")[-1] in CLINICS:
        slug = route.split("/")[-1]
        location_details(soup, slug)
        add_faq(soup, slug)
    if soup.select_one(".blog-entry"):
        article_layout(soup)
    add_editorial_location(soup, route)
    if eligible(route, soup):
        add_faq(soup, "beveren" if route == "haarfillers/haarkliniek-antwerpen" else None)
        if route not in {".", "videos", "prijzen", "voor-en-na", "haarfillers/ervaringen", "haarfillers/haarkliniek-antwerpen"}:
            add_byline(soup)
    if route.startswith("faq/"):
        hair_question_article(soup)
    footer_links(soup)
    soup.main["data-client-local"] = ""
    soup.head.append(block('<link rel="stylesheet" href="/assets/client-local.css">'))
    target.write_text(str(soup), encoding="utf-8")


def local_page(path, title, description, body, source):
    soup = parse((ROOT / source / "index.html").read_text(encoding="utf-8"))
    soup.title.string = title + " | Sarasin Clinic"
    canonical = PUBLIC + path
    for meta in soup.head.select('meta[name="description"], meta[property^="og:"], meta[name^="twitter:"]'):
        key = (meta.get("property") or meta.get("name")).split(":")[-1]
        if key in {"title", "description", "url"}:
            meta["content"] = {"title": title, "description": description, "url": canonical}[key]
        elif key in {"image", "alt"}:
            meta.decompose()
    soup.select_one('link[rel="canonical"]')["href"] = canonical
    for data in soup.head.select('script[type="application/ld+json"]'):
        data.decompose()
    for tag in soup.head.select('link[as="image"]'):
        tag.decompose()
    soup.main.clear()
    soup.main.append(parse(body))
    soup.body["class"] = [c for c in soup.body.get("class", []) if not c.startswith("route-")] + ["local-editorial-page"]
    target = ROOT / path.lstrip("/") / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(str(soup), encoding="utf-8")


def build_local_pages():
    for slug, (region, city, address, photo, _) in CLINICS.items():
        path = LANDINGS[slug]
        title = CLINIC_LABELS[slug]
        clinic = f"/sarasin-clinic/{slug}/"
        relation = "aan de rand van Gent" if slug == "gent" else "voor wie uit de regio Antwerpen komt"
        local_page(path, title, f"Informatie over haarverlies en Hairfiller bij Sarasin Clinic {city}. Ontdek wat je kunt bespreken tijdens een haarconsult.",
                   f'''<section class="local-opening"><div><h1>{title}</h1>
                     <p>Merk je een bredere scheiding, een dunnere kruin of meer haarverlies? Bij Sarasin Clinic {city} bekijkt een arts je situatie en bespreekt welke volgende stap passend kan zijn.</p>
                     <a class="button-primary" href="{clinic}">Naar de clinic in {city}</a></div>
                     <img src="/assets/clinic-media/{photo}" alt="Buitengevel van Sarasin Clinic {city}"></section>
                   <section class="local-text"><h2>Welke veranderingen merk je aan je haar?</h2><p>Noteer wanneer je haarverlies begon en waar je het ziet. Foto’s van verschillende momenten kunnen helpen om te beschrijven wat er veranderd is. Bij plotselinge kale plekken, pijn of roodheid kan je huisarts helpen uitzoeken wat er speelt.</p>
                   <a class="inline-link" href="/blog/waarom-valt-mijn-haar-uit/">Lees over oorzaken van haarverlies</a>
                   <h2>Wat bespreek je tijdens het consult?</h2><p>De arts bespreekt de voorgeschiedenis, bekijkt je hoofdhuid en licht de mogelijkheden toe. Of Hairfiller passend is, hangt onder meer af van de oorzaak en het patroon van je haarverlies.</p>
                   <a class="inline-link" href="/haarfiller-behandeling/">Bekijk het behandeltraject</a>
                   <h2>Prijs, opvolging en resultaten</h2><p>De prijs hangt af van de te behandelen zone. Tijdens het consult kun je ook vragen hoe de arts je vooruitgang volgt en wat je in jouw situatie kunt verwachten.</p>
                   <div class="local-actions"><a href="/prijzen/">Bekijk de prijzen per zone</a><a href="/voor-en-na/">Bekijk voor-en-nafoto’s</a></div>
                   <h2>Je bezoek aan Sarasin Clinic {city}</h2><p>De clinic ligt {relation}. Je vindt ons op {address}.</p>
                   <a class="button-primary" href="{clinic}#route-en-reviews">Contact en route naar {city}</a></section>
                   <section class="local-faq" aria-label="Veelgestelde vragen">{clinic_faq(slug)}</section>''',
                   f"sarasin-clinic/{slug}")
        # Keep prominent booking shortcuts on the same clinic journey.
        target = ROOT / path.lstrip("/") / "index.html"
        page = parse(target.read_text(encoding="utf-8"))
        for link in page.select(".site-header .header-cta, .mobile-nav-book, .site-mobile-book a"):
            link["href"] = clinic
        add_byline(page)
        target.write_text(str(page), encoding="utf-8")
    local_page(AUTHOR, AUTHOR_TITLE, "Bekijk de achtergrond en expertise van Karen Sarasin, BSc. Nursing.",
               f'''<section class="local-opening"><div><h1>{AUTHOR_NAME}</h1><p>Zaakvoerder van Sarasin Clinic en oprichter van de Sarasin-productlijn.</p>
               <a class="button-primary" href="https://sarasinclinic.com/the-team/karen-sarasin/">Bekijk het officiële profiel en de diploma’s</a></div>
               <img src="/assets/women/karen.webp" alt="Portret van Karen Sarasin"></section>
               <section class="local-text"><h2>Opleiding en beroepsachtergrond</h2><p>Karen is geregistreerd verpleegkundige met een bachelor in de verpleegkunde en een medische achtergrond in huidzorg.</p>
               <h2>Professionele expertise</h2><p>Haar werk omvat huidgezondheid, hoofdhuidzorg en de ontwikkeling van behandelprotocollen en verzorgingsproducten bij Sarasin.</p>
               <p><a class="inline-link" href="https://sarasinclinic.com/rcblocks/over-de-auteur-hair/">Lees de officiële auteursbiografie</a></p></section>''',
               "sarasin-clinic/ons-team")
    path = ROOT / "sitemap.xml"
    tree = ET.parse(path)
    ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("", ns)
    urls = {node.text for node in tree.findall(f".//{{{ns}}}loc")}
    for address in [*LANDINGS.values(), AUTHOR]:
        url = PUBLIC + address
        if url not in urls:
            ET.SubElement(ET.SubElement(tree.getroot(), f"{{{ns}}}url"), f"{{{ns}}}loc").text = url
    ET.indent(tree)
    tree.write(path, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    for target in sorted(ROOT.glob("**/index.html")):
        apply_client_local(target)
    build_local_pages()
