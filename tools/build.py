#!/usr/bin/env python3
"""Build a static, content-preserving redesign from the public Haarfillers pages."""
from __future__ import annotations

import concurrent.futures
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse, unquote
from xml.etree import ElementTree as ET

import requests
from bs4 import BeautifulSoup, Comment

from minisite import build_minisite
from blog_content import POSTS, TREATMENT
from women_page import render_treatment
from editorial_pages import apply_editorial_pages
from client_release import apply_client_release
from desktop_revision import apply_desktop_revision
from client_review_round import apply_client_review_round
from client_compact import apply_client_compact
from client_dec26 import apply_dec26
from team_roster import apply_team_roster
from client_local import apply_client_local, build_local_pages
from client_final import apply_client_final
from scope_design import PRIORITY_PATHS, apply_site_design, footer_navigation, refresh_footer
from hair_feedback import apply_hair_feedback
from client_feedback import apply_client_feedback, finish_client_feedback
from supporting_design import apply_supporting_design
from media_content import (ARCHIVE_RESULT_PHOTOS, BEVEREN_PHOTOS, BEVEREN_RECEPTION, BEVEREN_TOUR, BEVEREN_WAITING,
                           CLIENT_CLIPS, CLIENT_MEDIA, CLIPS, IMAGE_ALT, RESULT_PHOTOS,
                           VIDEO_DESCRIPTIONS)

from clinic_content import (ANSWERS, BEVEREN, BOOK_LABEL, CLINIC, CONCERNS, DOCTORS,
                            SOURCE_GROUPS, answer_card, clinic_route)

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "source"
ASSETS.mkdir(parents=True, exist_ok=True)
BASE = "https://www.haarfillers.com"
PUBLIC_SITE = "https://haarfillers-complete-redesign.vercel.app"
BOOK = "https://booking.sarasinclinic.com/appointment/locations?strict_subcategory_id=58"
PRIORITY = PRIORITY_PATHS
TREATMENT_ZONES = (
    ("Kleine zone", "1 handpalm · 1 ml", "€210", "https://www.haarfillers.com/wp-content/uploads/2022/06/SarasinClinic_hairfiller_tekening-zone1-200x249-1.png"),
    ("Middelgrote zone", "2 handpalmen · 2 ml", "€310", "https://www.haarfillers.com/wp-content/uploads/2022/06/SarasinClinic_hairfiller_tekening-zone2-200x249-1.png"),
    ("Grote zone", "3 handpalmen · 3 ml", "€415", "https://www.haarfillers.com/wp-content/uploads/2022/06/SarasinClinic_hairfiller_tekening-zone3-200x249-1.png"),
)

SHORT_TITLES = {
    "/": "Mijn haar wordt dunner. Wat nu?",
    "/mannen/": "Haarfillers voor mannen.",
    "/vrouwen/": "Haarfillers voor vrouwen.",
    "/voor-en-na/": "Resultaten die je zelf kunt bekijken.",
    "/prijzen/": "Duidelijkheid over de prijs.",
    "/faq/": "Antwoorden over haarverlies.",
    "/sarasin-clinic/": "Persoonlijke zorg, dichtbij.",
    "/sarasin-clinic/gent/": "Welkom in Gent.",
    "/sarasin-clinic/beveren/": "Welkom in Beveren.",
    "/sarasin-clinic/ons-team/": "De mensen achter Sarasin.",
    "/reviews/": "Ervaringen van onze bezoekers.",
    "/videos/": "Zie hoe de behandeling verloopt.",
}
HERO_DECKS = {
    "/": "Je merkt dat je scheiding breder wordt, je paardenstaart dunner aanvoelt of er meer haar in je borstel achterblijft. Tijdens een consult bekijken we samen wat er aan de hand kan zijn en of Hairfiller bij jouw situatie past.",
    "/mannen/": "Van een terugtrekkende haarlijn tot een dunnere kruin: ontdek hoe een persoonlijk behandelplan begint.",
    "/vrouwen/": "Haarverlies kan verschillende oorzaken hebben. We bekijken jouw situatie zorgvuldig, stap voor stap.",
    "/voor-en-na/": "Bekijk foto's uit de bestaande Sarasin Clinic galerij en lees wat realistische verwachtingen zijn.",
    "/prijzen/": "Bekijk de prijs per behandelzone en bespreek het aantal sessies tijdens een gratis consultatie.",
    "/haarfiller-behandeling/": "Lees hoe het consult, de behandeling en de nazorg worden besproken, welke alternatieven er zijn en waar je vooraf naar kunt vragen.",
    "/faq/": "Heldere informatie over haaruitval, haarfillers, behandelingen en verwachtingen.",
    "/sarasin-clinic/": "Maak kennis met de mensen en plekken achter je behandeling in Gent en Beveren.",
    "/sarasin-clinic/gent/": "Ontdek de privépraktijk in Sint-Martens-Latem, vlak bij Gent.",
    "/sarasin-clinic/beveren/": "Ontdek onze praktijk in Beveren, vlak bij Antwerpen.",
    "/sarasin-clinic/ons-team/": "Bekijk wie je begeleidt tijdens je consultatie en behandeling.",
    "/reviews/": "Lees bestaande ervaringen van bezoekers en ontdek hoe zij Sarasin Clinic beleven.",
    "/videos/": "Echte behandelbeelden maken de stappen, de omgeving en de ervaring concreter.",
}
session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0 (compatible; SarasinRedesign/1.0)"})


def get_pages():
    response = session.get(f"{BASE}/wp-json/wp/v2/pages?per_page=100&_fields=id,link,slug,title", timeout=30)
    response.raise_for_status()
    return [p for p in response.json() if p["link"].startswith(BASE)]


def path_for(url):
    path = urlparse(url).path
    return path if path.endswith("/") else path + "/"


def source_asset(url):
    if not url:
        return None
    if url.startswith("//"):
        url = "https:" + url
    parsed = urlparse(url)
    if parsed.netloc not in {"www.haarfillers.com", "haarfillers.com", "sarasinclinic.com"}:
        return url
    if "/wp-content/uploads/" not in parsed.path:
        return url
    key = hashlib.sha1(url.encode()).hexdigest()[:10]
    suffix = Path(unquote(parsed.path)).suffix.lower() or ".jpg"
    if suffix not in {".jpg", ".jpeg", ".png", ".webp", ".svg", ".gif"}:
        suffix = ".jpg"
    filename = f"{key}{suffix}"
    dest = ASSETS / filename
    if not dest.exists():
        try:
            r = session.get(url, timeout=25)
            if r.ok and len(r.content) < 10_000_000 and r.headers.get("content-type", "").startswith("image/"):
                dest.write_bytes(r.content)
        except requests.RequestException:
            pass
    return "/assets/source/" + filename if dest.exists() else url


def clean_fragment(node):
    frag = BeautifulSoup(str(node), "html.parser")
    for el in frag.find_all(["script", "style", "noscript", "input", "svg"]):
        el.decompose()
    for comment in frag.find_all(string=lambda x: isinstance(x, Comment)):
        comment.extract()
    for el in frag.find_all(True):
        if el.parent is None:
            continue
        if el.name in {"iframe", "video", "audio"}:
            # Preserve the original video link as a readable link where available.
            src = el.get("src") or el.get("data-src")
            if src:
                a = frag.new_tag("a", href=src, target="_blank", rel="noopener")
                a.string = "Bekijk de video"
                el.replace_with(a)
            else:
                el.decompose()
            continue
        if el.name == "img":
            src = el.get("src") or el.get("data-src")
            if src:
                el["src"] = source_asset(src)
            el.attrs = {k: v for k, v in el.attrs.items() if k in {"src", "alt", "width", "height"}}
            el["loading"] = "lazy"
            continue
        if el.name == "a":
            href = el.get("href", "#")
            if href.startswith(BASE) and "/wp-content/" not in urlparse(href).path:
                href = path_for(href)
            if "clone-of-haarfillers-mannen" in href:
                href = "/vrouwen/"
            el.attrs = {"href": href}
            if href.startswith("http"):
                el["rel"] = "noopener"
            continue
        if el.name in {"div", "section", "span", "figure", "figcaption", "button", "form"}:
            identifier = el.get("id")
            if el.name == "figure":
                el.attrs = {"id": identifier} if identifier else {}
            elif identifier:
                el.name = "span"
                el.attrs = {"id": identifier}
            else:
                el.unwrap()
            continue
        if el.name not in {"h1", "h2", "h3", "h4", "h5", "h6", "p", "ul", "ol", "li", "table", "thead", "tbody", "tr", "th", "td", "blockquote", "strong", "em", "br", "hr", "small", "sup", "sub"}:
            el.unwrap()
        else:
            identifier = el.get("id")
            el.attrs = {"id": identifier} if identifier else {}
    return frag


def extract(page):
    url = page["link"]
    r = session.get(url, timeout=30)
    r.raise_for_status()
    if urlparse(r.url).netloc not in {"www.haarfillers.com", "haarfillers.com", "sarasinclinic.com"}:
        title_text = BeautifulSoup(page["title"]["rendered"], "html.parser").get_text(" ", strip=True)
        return {"path": path_for(url), "title": title_text, "description": "", "intro": "", "body": "",
                "images": [], "headings": [], "source_url": url, "source_text": "", "redirect": r.url}
    soup = BeautifulSoup(r.text, "html.parser")
    editor = soup.select_one("#tve_editor") or soup.select_one("#content") or soup.body
    title = soup.find("h1") or soup.find("h2")
    title_text = title.get_text(" ", strip=True) if title else BeautifulSoup(page["title"]["rendered"], "html.parser").get_text(" ", strip=True)
    description = soup.find("meta", attrs={"name": "description"})
    description = description.get("content", "") if description else ""
    frag = clean_fragment(editor)
    # An editorial hero carries the original heading; leave the complete source body below it.
    original = frag.find("h1")
    if original:
        original.decompose()
    # Fix an old footer-like link in the source body if it appears there.
    images = [img.get("src") for img in frag.find_all("img") if img.get("src")]
    headings = [h.get_text(" ", strip=True) for h in frag.find_all(["h2", "h3"])]
    paragraphs = [p.get_text(" ", strip=True) for p in frag.find_all("p")]
    intro = next((p for p in paragraphs if len(p) > 75), description)
    return {"path": path_for(url), "title": title_text, "description": description,
            "intro": intro, "body": str(frag), "images": images, "headings": headings,
            "source_url": url, "source_text": editor.get_text(" ", strip=True)}


def category(path):
    if path == "/": return "home"
    if path.startswith("/mannen/"): return "men"
    if path.startswith("/vrouwen/"): return "women"
    if path.startswith("/haartransplantatie/") or path == "/haartransplantatie/": return "transplant"
    if path.startswith("/sarasin-clinic/") or path == "/sarasin-clinic/": return "clinic"
    if path in {"/voor-en-na/", "/reviews/", "/videos/", "/prijzen/"}: return "feature"
    return "guide"


def hero_image(page):
    path = page["path"]
    curated = {
        "/mannen/": "https://www.haarfillers.com/wp-content/uploads/2022/12/2022-12-23_SarasinClinic_Haarfiller-man_06.jpg",
        "/vrouwen/": "https://www.haarfillers.com/wp-content/uploads/2022/12/2022-12-23_SarasinClinic_Haarfiller-vrouw_03.jpg",
        "/voor-en-na/": "https://www.haarfillers.com/wp-content/uploads/2023/09/2023-09_haarfiller-man_04.jpg",
        "/sarasin-clinic/gent/": "https://www.haarfillers.com/wp-content/uploads/2022/11/SarasinClinic_interieur_Gent_01.jpg",
        "/sarasin-clinic/beveren/": BEVEREN_WAITING,
        "/sarasin-clinic/": BEVEREN_RECEPTION,
        "/sarasin-clinic/ons-team/": "https://www.haarfillers.com/wp-content/uploads/2026/09/karen-sarasin.png",
        "/prijzen/": "https://www.haarfillers.com/wp-content/uploads/2022/11/SarasinClinic_interieur_Gent_02.jpg",
        "/reviews/": BEVEREN,
        "/videos/": "/assets/hairfiller-treatment-poster.jpg",
        "/faq/": "/assets/source/aec4456964.jpg",
    }
    if path in curated: return source_asset(curated[path])
    if page.get("clinic_original"): return "/assets/beveren-treatment.webp"
    for image in page["images"]:
        low = image.lower()
        if not any(x in low for x in ["review", "zone", "logo", ".svg"]): return image
    return BEVEREN_RECEPTION


def escape(s): return html.escape(s or "", quote=True)


def ui_icon(name, extra_class=""):
    classes = f"ui-icon {extra_class}".strip()
    return f'<svg class="{classes}" aria-hidden="true" focusable="false"><use href="/assets/lucide.svg#{name}"></use></svg>'


def next_steps(path):
    portraits = [
        ("cf5f1d632b", "Karen Sarasin"),
        ("ff33a39ffc", "Dr. Van Gasse"),
        ("d8fd035c5a", "Dr. Zin Mar Aung"),
        ("b4bacde2c8", "Nurse Hayat"),
        ("a794178995", "Dr. Debeuf"),
        ("e8913570f3", "Dr. Monné"),
    ]
    team_images = "".join(
        f'<img src="/assets/next-team-{asset}.webp" alt="{name}" width="256" height="256" loading="lazy" decoding="async">'
        for asset, name in portraits
    )
    results = ("/assets/source/8905a3cd60.jpg", "De kruin van een man voor en na Hairfiller", 653) if path == "/mannen/" else ("/assets/next-steps-result.webp", IMAGE_ALT["next-steps-result"], 607)
    price_photo, price_width, price_height = ("/assets/hairfiller-women-poster.jpg", 480, 848) if path == "/vrouwen/" else ("/assets/price-treatment-crown.webp", 608, 406)
    price_alt = IMAGE_ALT[Path(price_photo).stem]
    cards = [
        ("results", "/voor-en-na/", f'<img src="{results[0]}" alt="{results[1]}" width="800" height="{results[2]}" loading="lazy" decoding="async">', "Bekijk echte resultaten"),
        ("price", "/prijzen/", f'<img src="{price_photo}" alt="{price_alt}" width="{price_width}" height="{price_height}" loading="lazy" decoding="async">', "Ontdek de prijzen"),
        ("team", "/sarasin-clinic/ons-team/", team_images, "Maak kennis met het team"),
    ]
    links = "".join(
        f'''<a class="next-card next-card-{kind}" href="{url}">
            <div class="next-card-media" aria-hidden="true">{media}</div>
            <span class="next-card-label"><strong>{title}</strong>{ui_icon("arrow-right")}</span>
        </a>'''
        for kind, url, media, title in cards
    )
    return f'''<section class="next-steps"><p class="section-kicker">VERDER LEZEN</p><h2>Een volgende stap, op jouw tempo.</h2><div>{links}</div></section>'''


def mobile_nav():
    destinations = [
        ("/mannen/", "Voor mannen", "mars"),
        ("/vrouwen/", "Voor vrouwen", "venus"),
        ("/voor-en-na/", "Resultaten", "images"),
        ("/prijzen/", "Prijzen", "euro"),
        ("/sarasin-clinic/", "De clinic", "map-pin"),
        ("/faq/", "Veelgestelde vragen", "circle-help"),
        ("/blog/", "Blog", "clipboard-list"),
    ]
    links = "".join(
        f'<li><a class="mobile-nav-link" href="{url}">{ui_icon(icon)}<span>{label}</span></a></li>'
        for url, label, icon in destinations
    )
    return f'''<nav class="mobile-nav" id="mobile-menu" aria-label="Mobiele navigatie" hidden>
        <ul class="mobile-nav-grid" role="list">{links}</ul>
        <a class="button-primary mobile-nav-book" href="{BOOK}">{BOOK_LABEL} {ui_icon("arrow-up-right")}</a>
    </nav>'''


def nav():
    return f'''<header class="site-header"><a class="brand" href="/" aria-label="Sarasin Clinic – startpagina">{brand_markup()}</a>
    <nav class="desktop-nav" aria-label="Hoofdnavigatie"><a href="/mannen/">Voor mannen</a><a href="/vrouwen/">Voor vrouwen</a><a href="/voor-en-na/">Resultaten</a><a href="/prijzen/">Prijzen</a><a href="/sarasin-clinic/">De clinic</a><a href="/faq/">Haarvragen</a><a href="/blog/">Blog</a></nav>
    <a class="header-cta" href="{BOOK}">{BOOK_LABEL} {ui_icon("arrow-up-right")}</a><button type="button" class="menu-toggle" aria-label="Open menu" aria-expanded="false" aria-controls="mobile-menu">{ui_icon("menu", "menu-open")}{ui_icon("x", "menu-close")}</button></header>
    {mobile_nav()}'''


def footer():
    return f'''<footer class="site-footer"><div class="footer-top"><div>{brand_markup()}<p>Haarfillers met persoonlijk advies in Gent en Beveren.</p></div><div><h2>Ontdek</h2><a href="/mannen/">Voor mannen</a><a href="/vrouwen/">Voor vrouwen</a><a href="/voor-en-na/">Resultaten</a><a href="/prijzen/">Prijzen</a><a href="/faq/">FAQ</a><a href="/blog/">Blog</a></div><div><h2>Bezoek</h2><a href="/sarasin-clinic/gent/">Sint-Martens-Latem (Gent)</a><a href="/sarasin-clinic/beveren/">Beveren</a><a href="/sarasin-clinic/ons-team/">Ons team</a><a href="mailto:welcome@sarasinclinic.com">welcome@sarasinclinic.com</a></div></div><div class="footer-bottom"><span>© 2026 Sarasin Clinic · BE 0681.553.375</span><a href="/privacy-policy/">Privacy Policy</a><a href="/cookie-policy-eu/">Cookiebeleid</a><span>Voor-en-nafoto’s tonen individuele resultaten.</span></div></footer>'''


def brand_markup():
    return '<img class="clinic-wordmark" src="/assets/sarasin-clinic-logo.svg" alt="Sarasin Clinic" width="1024" height="410">'


def patient_concerns():
    photos = {
        "dunner-haar": ("/assets/source/393161444f.png", "Vrouw houdt bruin haar opzij", 750, 300),
        "plots-haarverlies": ("/assets/source/3f7fd8c9b4.jpg", "Losse haren op een lichte ondergrond", 1200, 1200),
        "bredere-scheiding": ("/assets/source/421b3e41ed.png", "Behandelaar houdt het haar opzij om de hoofdhuid te bekijken", 750, 300),
    }
    cards = []
    for anchor, concern, question, text, url, label in CONCERNS:
        photo, alt, width, height = photos[anchor]
        cards.append(f'''<article class="concern-card">
            <a class="concern-trigger" href="#{anchor}">
                <img src="{photo}" alt="{escape(alt)}" width="{width}" height="{height}" loading="lazy" decoding="async">
                <span>{escape(concern)} {ui_icon("arrow-right")}</span>
            </a>
            <div class="patient-answer concern-answer" id="{anchor}" tabindex="-1">
                <h3>{escape(question)}</h3>
                <p>{escape(text)}</p>
                <a class="inline-link" href="{escape(url)}">{escape(label)} {ui_icon("arrow-right")}</a>
            </div>
        </article>''')
    return f'''<section class="patient-section home-concerns" aria-labelledby="patient-concerns">
        <h2 id="patient-concerns">Wat merk jij aan je haar?</h2>
        <div class="concern-grid">{"".join(cards)}</div>
        <p class="concern-disclosure">Foto’s van Sarasin Clinic.</p>
    </section>'''


def question_hub():
    concerns = [(anchor, question, text, url, label) for anchor, _, question, text, url, label in CONCERNS]
    cards = "".join(answer_card(*answer, ui_icon) for answer in (*concerns, *ANSWERS))
    return f'''<section class="patient-section" aria-labelledby="vragen-haarverlies">
        <h2 id="vragen-haarverlies">Vragen over haaruitval en Hairfiller</h2>
        <div class="patient-answers">{cards}</div>
    </section>'''


def clinic_library(groups):
    blocks = []
    for title, pages in groups.items():
        links = "".join(f'<li><a href="{escape(page["path"])}">{escape(page["title"])}</a></li>' for page in pages)
        blocks.append(f'<div><h3>{escape(title)}</h3><ul>{links}</ul></div>')
    return ('<section class="patient-section clinic-library" aria-labelledby="kennisbank">'
            '<h2 id="kennisbank">Kennisbank over haarverlies</h2><div class="library-groups">'
            + "".join(blocks) + '</div></section>')


def doctor_cards():
    cards = []
    for name, riziv, photo, locations, qualifications, link in DOCTORS:
        image = source_asset(BASE + "/wp-content/uploads/2026/09/" + photo)
        qualification_paragraphs = "".join(f"<p>{escape(line)}</p>" for line in qualifications)
        cards.append(f'''<article class="doctor-profile">
            <img src="{escape(image)}" alt="Portret van {escape(name)}" loading="lazy" decoding="async">
            <div><h3>{escape(name)}</h3><p>Arts · Hairfiller · {escape(locations)}</p>
            <p><strong>RIZIV-nummer</strong> {riziv}</p>{qualification_paragraphs}
            <a class="inline-link" href="{link}">Profiel bij Sarasin Clinic {ui_icon("arrow-up-right")}</a></div>
        </article>''')
    return ('<section class="patient-section" id="haarfiller-artsen"><h2>Artsen die Hairfiller uitvoeren</h2>'
            '<div class="doctor-profiles">' + "".join(cards) + '</div></section>')


# Use clinic photography and existing media where it helps explain the section.
ARTICLE_PHOTOS = (
    (("over karen", "zaakvoerster"), "/assets/source/cf5f1d632b.png", "Karen Sarasin"),
    (("consultatie", "afspraak maken"), "/assets/source/fda5d240c0.jpg", "Consultatieruimte van Sarasin Clinic in Gent"),
    (("resultaat", "verwacht"), "/assets/next-steps-result.webp", "Voor en na een haarfillerbehandeling bij Sarasin Clinic"),
    (("hoe verloopt", "behandeling precies", "hoe wordt", "behandelmethode"), "/assets/price-treatment-crown.webp", "Voorbereiding van de hoofdhuid tijdens een Sarasin Clinic behandeling"),
    (("onderhoud", "opvolging", "hoeveel sessies", "aantal benodigde"), "/assets/source/aec4456964.jpg", "Behandelruimte bij Sarasin Clinic Gent"),
)

TEXT_ONLY_ROUTES = {"/privacy-policy/", "/cookie-policy-eu/", "/bedankt-afspraak-ingepland/"}


def add_article_photos(body, page, hero):
    path = page["path"]
    if path in TEXT_ONLY_ROUTES:
        return
    used = {hero, *(img.get("src") for img in body.find_all("img"))}
    added = 0
    for heading in body.find_all("h2", recursive=False):
        nodes = []
        for sibling in heading.next_siblings:
            if getattr(sibling, "name", None) == "h2":
                break
            nodes.append(sibling)
        if any(getattr(node, "name", None) and (node.name == "img" or node.find("img")) for node in nodes):
            continue
        topic = heading.get_text(" ", strip=True).casefold()
        for terms, photo, caption in ARTICLE_PHOTOS:
            # Treatment results must never represent a different procedure.
            if photo == "/assets/next-steps-result.webp":
                if "haarfiller" not in topic:
                    continue
                if path == "/mannen/":
                    photo = "/assets/source/b98700dcc8.jpg"
                    caption = "Voor en na een haarfillerbehandeling bij een man"
            if path == "/vrouwen/" and photo == "/assets/price-treatment-crown.webp":
                photo = "/assets/hairfiller-women-poster.jpg"
                caption = "Voorbereiding van de haarlijn tijdens een behandeling bij een vrouw"
            if photo in used or not any(term in topic for term in terms):
                continue
            if "/haartransplantatie/" in path and "haarfiller" not in topic and photo.startswith("/assets/price-treatment-"):
                continue
            markup = f'''<figure class="editorial-photo">
                <img src="{photo}" alt="{escape(caption)}" loading="lazy" decoding="async">
                <figcaption>{escape(caption)}</figcaption>
            </figure>'''
            # Place the image after the opening paragraph so its context is clear.
            anchor = next((node for node in nodes if getattr(node, "name", None) == "p" and node.get_text(strip=True)), heading)
            anchor.insert_after(BeautifulSoup(markup, "html.parser"))
            used.add(photo)
            added += 1
            break
        if added == 3:
            break


def group_gent_clinic_photos(body):
    heading = next(
        (item for item in body.find_all("h2")
         if item.get_text(" ", strip=True).startswith("Kijk binnen in onze privépraktijk")),
        None,
    )
    if heading is None:
        return
    photos = []
    for sibling in heading.find_next_siblings():
        if sibling.name != "img":
            break
        photos.append(sibling)
    if not photos:
        return

    clinic_article = heading.parent
    if clinic_article.name == "span":
        clinic_article.name = "div"
    clinic_article["class"] = [*clinic_article.get("class", []), "gent-clinic-article"]
    gallery = body.new_tag("div", attrs={"class": "gent-clinic-gallery"})
    heading.insert_after(gallery)
    for photo in photos:
        gallery.append(photo.extract())


def editorial_hero(page, title, desc, photo):
    path = page["path"]
    if path in TEXT_ONLY_ROUTES:
        return f'''<section class="hero editorial-hero editorial-hero-text">
            <div class="hero-inner"><h1>{title}</h1><p class="hero-intro">{desc}</p></div>
        </section>'''
    captions = {
        "/mannen/": "Voor en na een haarfillerbehandeling bij een man",
        "/vrouwen/": "Voor en na een haarfillerbehandeling bij een vrouw",
        "/voor-en-na/": "Voor en na bij Sarasin Clinic. Resultaten verschillen per persoon.",
        "/prijzen/": "Interieur van Sarasin Clinic Gent",
        "/faq/": "Behandelruimte van Sarasin Clinic Gent",
        "/sarasin-clinic/": "Ontvangstbalie van Sarasin Clinic Beveren",
        "/sarasin-clinic/gent/": "Sarasin Clinic Gent",
        "/sarasin-clinic/beveren/": "Wachtruimte van Sarasin Clinic Beveren",
        "/sarasin-clinic/ons-team/": "Karen Sarasin, verpleegkundige",
        "/reviews/": "Wachtruimte van Sarasin Clinic Beveren",
        "/videos/": "Beeld uit een behandelvideo van Sarasin Clinic",
    }
    caption = captions.get(path, "")
    if page.get("clinic_original"):
        caption = "Behandelruimte van Sarasin Clinic Beveren"
    if photo == BEVEREN_RECEPTION:
        caption = "Onthaal van Sarasin Clinic Beveren"
    alt = caption or next((img.get("alt") for img in BeautifulSoup(page["body"], "html.parser").find_all("img") if img.get("src") == photo and img.get("alt")), "")
    primary = f'<a class="button-primary" href="{BOOK}">{BOOK_LABEL} {ui_icon("arrow-up-right")}</a>'
    return f'''<section class="hero editorial-hero">
        <div class="hero-inner">
            <h1>{title}</h1><p class="hero-intro">{desc}</p>
            <div class="hero-actions">{primary}<a class="button-text" href="#pagina-informatie">Meer informatie {ui_icon("arrow-right")}</a></div>
        </div>
        <figure class="editorial-hero-media">
            <img src="{escape(photo)}" alt="{escape(alt)}" fetchpriority="high" decoding="async">
            {f'<figcaption>{escape(caption)}</figcaption>' if caption else ''}
        </figure>
    </section>'''


def feature_module(page):
    path = page["path"]
    if path == "/":
        man = source_asset("https://www.haarfillers.com/wp-content/uploads/2022/12/2022-12-23_SarasinClinic_Haarfiller-man_06.jpg")
        woman = source_asset("https://www.haarfillers.com/wp-content/uploads/2022/12/2022-12-23_SarasinClinic_Haarfiller-vrouw_03.jpg")
        return f'''<section class="feature-module pathway-module"><div class="module-heading"><p class="section-kicker">KIES JOUW ROUTE</p><h2>Begin bij jouw verhaal.</h2><p>Haarverlies ziet er bij iedereen anders uit. Lees verder over de behandeling, of start met een persoonlijke consultatie.</p></div><div class="pathway-grid"><a href="/mannen/"><img src="{escape(man)}" alt="Kruin van een man met bruin haar voor en na Hairfiller"><span>Voor mannen</span><strong>Behoud en versterk het haar dat er is.</strong><em>Ontdek de behandeling {ui_icon("arrow-up-right")}</em></a><a href="/vrouwen/"><img src="{escape(woman)}" alt="Haarscheiding van een vrouw met bruin haar voor en na Hairfiller"><span>Voor vrouwen</span><strong>Een plan dat rekening houdt met jouw haarverlies.</strong><em>Ontdek de behandeling {ui_icon("arrow-up-right")}</em></a></div></section>'''
    if path == "/prijzen/":
        cards = ''.join(f'<div class="price-card"><img src="{escape(source_asset(im))}" alt="Illustratie {escape(name.lower())}"><div><h3>{name}</h3><p>{size}</p><strong>{price}</strong><span>per sessie</span></div></div>' for name,size,price,im in TREATMENT_ZONES)
        return '<section class="feature-module price-module"><div class="module-heading"><p class="section-kicker">TRANSPARANTE PRIJZEN</p><h2>Een helder overzicht per zone.</h2><p>Het aantal behandelingen en de geschikte zone worden tijdens een consultatie besproken.</p></div><div class="price-grid">'+cards+'</div></section>'
    if path in {"/mannen/", "/vrouwen/"}:
        video = CLIPS[1] if path == "/vrouwen/" else CLIPS[0]
        return f'''<section class="feature-module journey-module"><div class="module-heading"><p class="section-kicker">ZO VERLOOPT HET</p><h2>Vier momenten in je behandeltraject.</h2><p>Bekijk echte Sarasin Clinic beelden van de hoofdhuid en de behandeling.</p></div><div class="journey-layout"><div class="journey-steps"><p><strong>01 · Consultatie</strong><span>We bekijken je hoofdhuid, haarverlies en verwachtingen.</span></p><p><strong>02 · Persoonlijk plan</strong><span>De behandelaar bespreekt of haarfillers passend zijn.</span></p><p><strong>03 · Behandeling</strong><span>De injecties worden in de gekozen zones toegediend.</span></p><p><strong>04 · Opvolging</strong><span>We evalueren het verloop en bespreken eventuele onderhoudssessies.</span></p></div><figure><video controls preload="none" poster="/assets/{video[1]}" aria-label="{escape(video[0])}" aria-describedby="journey-video-description"><source src="{video[2]}" type="video/mp4">Je browser ondersteunt deze video niet.</video><figcaption id="journey-video-description">{escape(video[4])}</figcaption></figure></div></section>'''
    if path == "/voor-en-na/":
        urls = [
            "https://www.haarfillers.com/wp-content/uploads/2022/12/2022-12-23_SarasinClinic_Haarfiller-vrouw_03.jpg",
            "https://www.haarfillers.com/wp-content/uploads/2022/12/2022-12-23_SarasinClinic_Haarfiller-man_06.jpg",
            "https://www.haarfillers.com/wp-content/uploads/2023/09/2023-09_haarfiller-man_04.jpg",
            "https://www.haarfillers.com/wp-content/uploads/2023/09/2023-09_haarfiller-vrouw_01.jpg",
        ]
        tiles = ''.join(f'<figure><div class="comparison-labels" aria-hidden="true"><span>Voor</span><span>Na</span></div><img src="{escape(source_asset(u))}" alt="Voor en na een haarfillerbehandeling bij Sarasin Clinic" loading="lazy" decoding="async"></figure>' for u in urls)
        return f'''<section class="feature-module results-module" id="nieuwe-resultaten">
            <div class="module-heading"><h2>Bekijk de verandering van dichtbij.</h2>
                <p>Voor-en-nafoto’s van Sarasin Clinic. Resultaten verschillen per persoon. Selecteer een foto om die op groot formaat te bekijken.</p>
            </div>
            {client_results_grid(RESULT_PHOTOS[:6])}
            <details class="result-disclosure">
                <summary>Bekijk meer voor-en-nafoto’s</summary>
                {client_results_grid(RESULT_PHOTOS[6:])}
            </details>
            <div class="results-grid">{tiles}</div>
        </section>'''
    if path == "/sarasin-clinic/":
        places = [
            ("Sint-Martens-Latem", "Kortrijksesteenweg 20, 9830 Sint-Martens-Latem", "/sarasin-clinic/gent/", "https://www.haarfillers.com/wp-content/uploads/2022/11/SarasinClinic_interieur_Gent_01.jpg"),
            ("Beveren", "Gentseweg 436, 9120 Beveren", "/sarasin-clinic/beveren/", BEVEREN_WAITING),
        ]
        return '<section class="feature-module places-module"><div class="module-heading"><p class="section-kicker">TWEE LOCATIES</p><h2>Een plek waar je je op je gemak voelt.</h2></div><div class="places-grid">'+''.join(f'<a href="{link}"><img src="{escape(source_asset(im))}" alt="Sarasin Clinic {name}"><h3>{name} {ui_icon("arrow-up-right")}</h3><p>{address}</p></a>' for name,address,link,im in places)+'</div></section>'
    if path == "/sarasin-clinic/ons-team/":
        return doctor_cards()
    if path == "/faq/":
        topics = [
            ("Wat zijn haarfillers?", "Zo werkt de behandeling en voor wie ze bedoeld is.", "/faq/wat-zijn-haarfillers/", "/assets/price-treatment-crown.webp"),
            ("Waarom verlies ik haar?", "Lees over oorzaken van zichtbaar haarverlies.", "/faq/veel-haarverlies/", "/assets/source/446e35acd5.png"),
            ("Welke behandeling past?", "Vergelijk mogelijke routes en verwachtingen.", "/faq/haaruitval-behandeling/", "/assets/source/aec4456964.jpg"),
            ("Hoe groeit haar?", "Begrijp de haarcyclus en wat normaal is.", "/faq/hoe-snel-groeien-haren/", "/assets/source/a417d863ea.png"),
        ]
        cards = "".join(
            f'<a href="{link}"><img src="{photo}" alt="" loading="lazy" decoding="async"><div><h3>{name} {ui_icon("arrow-right")}</h3><p>{desc}</p></div></a>'
            for name, desc, link, photo in topics
        )
        return '<section class="feature-module topics-module"><div class="module-heading"><p class="section-kicker">INFORMATIEHUB</p><h2>Begin met de vraag die jij hebt.</h2><p>De volledige vragen en antwoorden staan verderop op deze pagina.</p></div><div class="topic-grid">'+cards+'</div></section>'
    if path in {"/sarasin-clinic/gent/", "/sarasin-clinic/beveren/"}:
        gent = path.endswith("gent/")
        name = "Sint-Martens-Latem (Gent)" if gent else "Beveren"
        address = "Kortrijksesteenweg 20, 9830 Sint-Martens-Latem" if gent else "Gentseweg 436, 9120 Beveren"
        first = "https://www.haarfillers.com/wp-content/uploads/2022/11/SarasinClinic_interieur_Gent_03.jpg" if gent else BEVEREN_RECEPTION
        second = "https://www.haarfillers.com/wp-content/uploads/2022/11/SarasinClinic_interieur_Gent_05.jpg" if gent else CLIENT_MEDIA + "beveren-behandelruimte-donkere-stoel.webp"
        map_url = "https://www.google.com/maps/search/?api=1&query=" + ("Kortrijksesteenweg+20+9830+Sint-Martens-Latem" if gent else "Gentseweg+436+9120+Beveren")
        first_alt = "Interieur Sarasin Clinic " + name if gent else "Ontvangstbalie van Sarasin Clinic Beveren"
        extra = "" if gent else beveren_gallery()
        return f'''<section class="feature-module location-module"><div class="module-heading"><p class="section-kicker">BEZOEK ONS</p><h2>Voel je welkom in {name}.</h2></div><div class="location-layout"><div class="location-photos"><img src="{escape(source_asset(first))}" alt="{first_alt}"><img src="{escape(source_asset(second))}" alt="Behandelruimte Sarasin Clinic {name}"></div><div class="location-details"><p class="section-kicker">CONTACTGEGEVENS</p><h3>{name}</h3><p>{address}</p><p><a href="tel:+32476689799">+32 476 68 97 99</a><br><a href="mailto:welcome@sarasinclinic.com">welcome@sarasinclinic.com</a></p><a class="button-primary" href="{BOOK}">{BOOK_LABEL} {ui_icon("arrow-up-right")}</a><a class="inline-link" href="{map_url}" target="_blank" rel="noopener">Plan je route {ui_icon("arrow-up-right")}</a></div></div>{extra}</section>'''
    if path == "/reviews/":
        shots = [f"https://www.haarfillers.com/wp-content/uploads/2026/01/haarfiller_review_{i}.png" for i in (1,2,3,4)]
        gallery = ''.join(f'<figure><img src="{escape(source_asset(u))}" alt="Bestaande Sarasin Clinic reviewafbeelding" loading="lazy"></figure>' for u in shots)
        return '<section class="feature-module review-feature"><div class="module-heading"><p class="section-kicker">ERVARINGEN</p><h2>Lees hoe bezoekers hun bezoek beleefden.</h2><p>De beoordelingen komen uit de bestaande Sarasin Clinic reviewcollectie. Sommige gaan over de clinic in het algemeen; ervaringen met haarfillers vind je in de volledige inhoud hieronder.</p></div><div class="review-mosaic">'+gallery+'</div></section>'
    if path == "/videos/":
        return home_video_gallery(archive=True)
    return ""


def home_treatment():
    steps = [
        ("clipboard-list", "Consultatie", "We luisteren naar wat je merkt, bekijken je hoofdhuid en bespreken mogelijke oorzaken en verwachtingen."),
        ("syringe", "Mogelijk behandelplan", "Als Hairfiller bij je past, bespreek je welke zones, hoeveel sessies, mogelijke risico’s en de kosten."),
        ("list-checks", "Opvolging", "We bespreken hoe het gaat en of een vervolgsessie zinvol is."),
    ]
    rows = "".join(
        f'''<li>
            <span class="process-step-icon">{ui_icon(icon)}</span>
            <div><h3>{title}</h3><p>{description}</p></div>
        </li>'''
        for icon, title, description in steps
    )
    return f'''<section class="process-feature" aria-labelledby="home-treatment-title">
        <div class="process-image">
            <video controls playsinline preload="none" poster="/assets/hairfiller-treatment-poster.jpg" aria-label="{escape(CLIPS[0][0])}" aria-describedby="home-process-video-description">
                <source src="/assets/hairfiller-treatment.mp4" type="video/mp4">
                Je browser ondersteunt deze video niet.
            </video>
        </div>
        <div class="process-copy">
            <h2 id="home-treatment-title">Jouw haartraject</h2>
            <ol class="process-steps" role="list">{rows}</ol>
            <p class="image-disclosure" id="home-process-video-description">{escape(CLIPS[0][4])}</p>
            <a class="inline-link" href="/videos/">Bekijk alle video’s {ui_icon("arrow-up-right")}</a>
        </div>
    </section>'''


def client_result_image(case):
    number, height, alt = case
    path = f"{CLIENT_MEDIA}haarfiller-resultaat-{number}.webp"
    return path, f'<img src="{path}" alt="{escape(alt)}" width="1080" height="{height}" loading="lazy" decoding="async">'


def result_photo_grid(photos, class_name="client-results-grid"):
    rows = []
    for start in range(0, len(photos), 3):
        links = [
            f'<a href="{escape(path)}" style="--photo-ratio: {ratio:.6f}">{image}</a>'
            for path, image, ratio in photos[start:start + 3]
        ]
        rows.append('<div class="client-results-row">' + "".join(links) + '</div>')
    return f'<div class="{class_name}">' + "".join(rows) + '</div>'


def client_results_grid(cases):
    return result_photo_grid([(*client_result_image(case), 1080 / case[1]) for case in cases])


def group_archived_result_photos(body):
    first = next((image for image in body.select("img[src]")
                  if Path(image["src"]).stem in ARCHIVE_RESULT_PHOTOS), None)
    if first is None:
        return
    originals = [first]
    for sibling in first.find_next_siblings():
        if sibling.name != "img":
            break
        originals.append(sibling)

    container = first.parent
    if container.name == "span":
        container.name = "div"
    container["class"] = [*container.get("class", []), "source-results-article"]
    photos = []
    for image in originals:
        thumb = image["src"]
        details = ARCHIVE_RESULT_PHOTOS.get(Path(thumb).stem)
        if details:
            filename, width, height, thumb_width, alt = details
            full = source_asset(f"{BASE}/wp-content/uploads/{filename}")
            image.attrs.update(
                src=full, alt=alt, width=str(width), height=str(height), decoding="async",
                srcset=f"{thumb} {thumb_width}w, {full} {width}w",
                sizes="(max-width: 640px) calc(100vw - 32px), (max-width: 1050px) 47vw, 34vw",
            )
        width, height = (image.get(key, "") for key in ("width", "height"))
        ratio = int(width) / int(height) if width.isdecimal() and height.isdecimal() and int(height) else 1
        photos.append((image["src"], str(image), ratio))

    gallery = result_photo_grid(photos, "client-results-grid source-results-gallery")
    first.insert_before(BeautifulSoup(gallery, "html.parser").div)
    for image in originals:
        image.extract()


def beveren_gallery():
    photos = "".join(
        f'<img src="{CLIENT_MEDIA}{filename}" alt="{escape(alt)}" width="768" height="1024" loading="lazy" decoding="async">'
        for filename, alt in BEVEREN_PHOTOS
    )
    return f'''<section class="beveren-gallery" id="beveren-in-beeld" aria-labelledby="beveren-gallery-title">
        <div class="home-videos-heading">
            <h2 id="beveren-gallery-title">Beveren in beeld</h2>
            <a class="inline-link" href="{BEVEREN_TOUR}">Bekijk de video van Beveren {ui_icon("arrow-up-right")}</a>
        </div>
        <div class="client-media-grid">{photos}</div>
    </section>'''


def home_results():
    photos = "".join(
        f'''<figure class="home-result-card">
            <div class="home-result-labels" aria-hidden="true"><span>Voor</span><span>Na</span></div>
            {image}
        </figure>'''
        for _, image in map(client_result_image, RESULT_PHOTOS[:2])
    )
    return f'''<section class="home-results" id="haarfiller-resultaten" aria-labelledby="home-results-title">
        <div class="home-preview-heading">
            <h2 id="home-results-title">Voor en na haarfillers</h2>
            <p>Foto’s uit de Sarasin Clinic resultatengalerij. Resultaten verschillen per persoon.</p>
            <a class="inline-link" href="/voor-en-na/">Bekijk alle resultaten {ui_icon("arrow-right")}</a>
        </div>
        <div class="home-results-grid">{photos}</div>
    </section>'''


def home_prices():
    photos = [
        ("hairline", 480, 320),
        ("crown", 608, 406),
        ("scalp", 540, 360),
    ]
    cards = "".join(
        f'''<li class="home-price-card">
            <img src="/assets/price-treatment-{photo}.webp" alt="" width="{width}" height="{height}" loading="lazy" decoding="async">
            <div class="home-price-details">
                <h3>{name}</h3>
                <p>{size}</p>
                <p class="home-price-amount"><strong>{price}</strong> <span>per sessie</span></p>
            </div>
        </li>'''
        for (name, size, price, _), (photo, width, height) in zip(TREATMENT_ZONES, photos, strict=True)
    )
    return f'''<section class="home-prices" id="haarfiller-prijzen" aria-labelledby="home-prices-title">
        <div class="home-preview-heading">
            <h2 id="home-prices-title">Prijzen per zone</h2>
            <p>Tijdens je consultatie bespreken we de behandelzone en hoeveel sessies bij jouw situatie passen.</p>
            <p class="home-price-photo-note">Foto’s uit Sarasin Clinic behandelvideo’s.</p>
            <a class="inline-link" href="/prijzen/">Bekijk alle prijsinformatie {ui_icon("arrow-right")}</a>
        </div>
        <ul class="home-price-grid">{cards}</ul>
    </section>'''


def home_essentials():
    topics = [
        ("Wat zijn haarfillers?", "Hair Fillers bevatten onder andere hyaluronzuur en een complex van biomimetische peptiden. De behandeling wordt met kleine injecties in de hoofdhuid toegepast."),
        ("Voor wie is de behandeling bedoeld?", "Haarfillers kunnen worden besproken bij beginnend of matig haarverlies, zowel bij mannen als vrouwen. Tijdens een consultatie bekijken we de conditie van je hoofdhuid en haarzakjes."),
        ("Hoe ziet een behandeltraject eruit?", "Na de analyse bespreekt de behandelaar de geschikte zones en het aantal sessies. Een behandeling duurt gemiddeld 30 minuten; opvolging en eventuele onderhoudssessies zijn persoonlijk."),
    ]
    items = ''.join(f'<details class="essential-item"><summary><span>{escape(question)}</span>{ui_icon("plus", "disclosure-plus")}{ui_icon("minus", "disclosure-minus")}</summary><p>{escape(answer)}</p></details>' for question,answer in topics)
    return f'''<section class="home-essentials" aria-labelledby="essentials-title"><div class="essentials-intro"><h2 id="essentials-title">Haarfillers, helder uitgelegd.</h2><p>De belangrijkste informatie op één plek. Verdiep je daarna in de behandeling die bij jouw situatie past.</p><a href="/faq/">Bekijk alle vragen {ui_icon("arrow-up-right")}</a></div><div class="essentials-list">{items}</div></section>'''


def home_clinic():
    locations = [
        ("Gent", "Sint-Martens-Latem", "/sarasin-clinic/gent/", "/assets/hairfiller-dec4/behandelstoel.webp",
         "Donkere behandelstoel in een behandelruimte van Sarasin Clinic"),
        ("Beveren", "Regio Antwerpen", "/sarasin-clinic/beveren/", CLIENT_MEDIA + "beveren-wachtruimte-overzicht.webp",
         "Wachtruimte van Sarasin Clinic Beveren met een bank, lage tafel en verlicht Sarasin-monogram"),
    ]
    cards = "".join(
        f'''<a href="{url}" class="clinic-preview">
            <img src="{photo}" alt="{alt}" loading="lazy" decoding="async">
            <span class="clinic-preview-label">
                <span><strong>{name}</strong><small>{region}</small></span>
                {ui_icon("arrow-right")}
            </span>
        </a>'''
        for name, region, url, photo, alt in locations
    )
    return f'''<section class="home-clinic" id="sarasin-locaties" aria-labelledby="home-clinic-title">
        <div class="home-clinic-copy">
            <h2 id="home-clinic-title">Haarfillers in Gent en Beveren.</h2>
            <p>Bij Sarasin Clinic helpen we vrouwen en mannen met haarverlies. Tijdens een gratis consultatie bespreken we je hoofdhuid, je verwachtingen en de voorbereiding en nazorg.</p>
            <ul class="home-clinic-points">
                <li>{ui_icon("list-checks")}<span>Meer dan 10 jaar ervaring in patiëntenzorg</span></li>
                <li>{ui_icon("clipboard-list")}<span>Persoonlijk advies in alle privacy</span></li>
            </ul>
            <div class="home-clinic-actions">
                <a class="button-primary" href="{BOOK}">{BOOK_LABEL} {ui_icon("arrow-up-right")}</a>
                <a class="inline-link" href="/sarasin-clinic/">Over Sarasin Clinic {ui_icon("arrow-right")}</a>
            </div>
        </div>
        <div class="home-clinic-photos">{cards}</div>
    </section>'''


def home_reviews():
    quotes = [
        ("Heel vriendelijke ontvangst, en duidelijke uitleg. Ik kwam voor de hairfiller behandeling, en ben nu heel benieuwd naar het resultaat", "Anja", "Ervaring met een haarfillerbehandeling"),
        ("Heel vriendelijke ontvangst en je wordt heel goed begeleid en geïnformeerd over wat er precies gaat gebeuren tijdens de behandeling. Zeer aan te raden !", "Wendy N.", "Ervaring met Sarasin Clinic"),
        ("Een zeer vriendelijke ontvangst gevolgd door een professionele analyse. Ik voelde ook het enthousiasme voor het vak wat altijd veel vertrouwen geeft. Ik boek snel mijn volgende sessie in.", "Edward R.", "Ervaring met Sarasin Clinic"),
    ]
    cards = ''.join(f'<figure class="home-review"><blockquote>“{escape(quote)}”</blockquote><figcaption><strong>{escape(name)}</strong><span>{escape(context)}</span></figcaption></figure>' for quote,name,context in quotes)
    return f'''<section class="home-reviews" id="haarfiller-reviews" aria-labelledby="home-reviews-title"><div class="home-reviews-head"><div><h2 id="home-reviews-title">Ervaringen, in eigen woorden.</h2><p>Reacties uit de bestaande Sarasin Clinic reviewcollectie. Sommige ervaringen gaan over de clinic in het algemeen.</p></div><a href="/reviews/">Bekijk alle reviews {ui_icon("arrow-up-right")}</a></div><div class="home-review-grid">{cards}</div></section>'''


def home_video_gallery(archive=False):
    clinic_clips = tuple(
        (title, f"clinic-media/haarfiller-{slug}-poster.webp",
         f"{CLIENT_MEDIA}haarfiller-{slug}.mp4", "", description)
        for title, slug, description in CLIENT_CLIPS
    )
    clips = clinic_clips + CLIPS if archive else (CLIPS[0], *clinic_clips[:2], CLIPS[1], clinic_clips[3])
    cards = []
    for title, poster, url, youtube_id, description in clips:
        embed = f' data-youtube="{youtube_id}"' if youtube_id else ""
        cards.append(f'''<a class="video-preview" href="{url}"{embed}>
            <span class="video-preview-media">
                <img src="/assets/{poster}" alt="{escape(IMAGE_ALT[Path(poster).stem])}" loading="lazy" decoding="async">
                <span class="video-preview-play">{ui_icon("play")}</span>
            </span>
            <strong>{escape(title)}</strong>
            <span class="video-preview-description">{escape(description)}</span>
        </a>''')
    more_url = "#pagina-informatie" if archive else "/videos/"
    more_label = "Bekijk het videoarchief" if archive else "Bekijk alle video’s"
    return f'''<section class="home-videos" aria-labelledby="home-videos-title" id="haarfiller-videos">
    <div class="home-videos-heading">
        <h2 id="home-videos-title">Video’s over haarfillers</h2>
        <a class="inline-link" href="{more_url}">{more_label} {ui_icon("arrow-up-right")}</a>
    </div>
    <div class="video-preview-grid" role="group" aria-label="Haarfillervideo’s" tabindex="0">{"".join(cards)}</div>
    <dialog class="video-dialog" aria-labelledby="video-dialog-title" aria-describedby="video-dialog-description">
        <div class="video-dialog-header">
            <h3 id="video-dialog-title"></h3>
            <button type="button" class="video-dialog-close" aria-label="Sluit video" autofocus>{ui_icon("x")}</button>
        </div>
        <div class="video-dialog-player"></div>
        <p class="video-dialog-description" id="video-dialog-description"></p>
        <a class="inline-link video-dialog-source" target="_blank" rel="noopener">Open originele video {ui_icon("arrow-up-right")}</a>
    </dialog>
</section>'''


def home_hero_results():
    cases = [
        ("59c9b97482", "Haarscheiding met donker haar voor en na een haarfillerbehandeling"),
        ("8905a3cd60", "De kruin van een man voor en na een haarfillerbehandeling"),
        ("fe5b164a47", "Haarscheiding met blond haar voor en na een haarfillerbehandeling"),
    ]
    photos = []
    for index, (asset, alt) in enumerate(cases):
        attrs = 'fetchpriority="high"' if index == 0 else 'fetchpriority="low" decoding="async" hidden'
        photos.append(f'<img src="/assets/hero-result-{asset}.webp" alt="{alt}" {attrs}>')
    dots = '<span class="transformation-dot is-current"></span>' + '<span class="transformation-dot"></span>' * (len(cases) - 1)
    return f'''<figure class="home-transformation">
        <div class="transformation-photo">
            <div class="transformation-labels" aria-hidden="true"><span>Voor</span><span>Na</span></div>
            <div class="transformation-images">{"".join(photos)}</div>
        </div>
        <div class="transformation-controls" hidden>
            <button type="button" class="transformation-prev" aria-label="Vorig resultaat">{ui_icon("arrow-right")}</button>
            <span class="transformation-dots" aria-hidden="true">{dots}</span>
            <div class="transformation-actions">
                <button type="button" class="transformation-pause" aria-label="Stop automatisch wisselen">{ui_icon("pause")}</button>
                <button type="button" class="transformation-next" aria-label="Volgend resultaat">{ui_icon("arrow-right")}</button>
            </div>
        </div>
        <figcaption>Resultaten verschillen per persoon.</figcaption>
    </figure>'''


BLOG_DESCRIPTION = "Lees heldere antwoorden over haaruitval, een bredere haarscheiding, Hairfiller, PRP, prijzen en nazorg bij Sarasin Clinic."


def blog_card(post, heading="h3"):
    return f'''<a class="blog-card" href="{post.path}">
        <img src="{escape(post.image)}" alt="{escape(post.alt)}" loading="lazy" decoding="async">
        <div class="blog-card-copy"><small>{escape(post.category)}</small>
        <{heading}>{escape(post.title)}</{heading}><p>{escape(post.description)}</p>
        <span class="blog-card-action">Lees het artikel {ui_icon("arrow-right")}</span></div>
    </a>'''


def blog_preview():
    selected = (POSTS[0], POSTS[3], POSTS[6])
    cards = "".join(blog_card(post) for post in selected)
    return f'''<section class="blog-section blog-preview" aria-labelledby="blog-preview-title">
        <div class="blog-section-head"><h2 id="blog-preview-title">Verder lezen over haaruitval en Hairfiller</h2>
        <a class="inline-link" href="/blog/">Bekijk alle artikels {ui_icon("arrow-right")}</a></div>
        <div class="blog-grid">{cards}</div>
    </section>'''


def blog_page(page):
    post = page.get("post")
    if post is None:
        featured = POSTS[0]
        groups = (
            ("Haaruitval", "haaruitval"),
            ("Behandeling", "behandeling"),
            ("Nazorg", "nazorg"),
        )
        group_links = "".join(f'<a href="#{id}">{label}</a>' for label, id in groups)
        group_sections = "".join(
            f'<section class="blog-topic" id="{id}"><h2>{label}</h2><div class="blog-grid">'
            + "".join(blog_card(item) for item in POSTS[1:] if item.category == label)
            + '</div></section>'
            for label, id in groups
        )
        return f'''<div class="blog-section blog-index">
            <div class="blog-index-intro"><h1>Blog over haaruitval en Hairfiller</h1>
            <p>Van de eerste haren in je borstel tot vragen over een consult of nazorg. Kies het onderwerp dat jou bezighoudt.</p>
            <nav class="blog-topics" aria-label="Blogonderwerpen">{group_links}</nav></div>
            <div class="blog-feature">{blog_card(featured, "h2")}</div>
            {group_sections}
            <p class="blog-note">De beelden van haar en haarborstels zijn illustratief.</p>
            <p><a class="inline-link" href="/faq/#kennisbank">Bekijk ook de kennisbank {ui_icon("arrow-right")}</a></p>
        </div>'''

    sections = "".join(f'<h2>{escape(title)}</h2><p>{escape(text)}</p>' for title, text in post.sections)
    links = "".join(f'<li><a href="{escape(url)}">{escape(label)}</a></li>' for label, url in post.links)
    sources = "".join(f'<li><a class="clinic-source" href="{escape(url)}">{escape(label)}</a></li>' for label, url in post.sources)
    consultation = (f'<a class="button-primary" href="{BOOK}">{BOOK_LABEL} {ui_icon("arrow-up-right")}</a>'
                    if post.category != "Haaruitval" else "")
    return f'''<article class="blog-section blog-entry">
        <nav class="blog-breadcrumb" aria-label="Broodkruimelpad"><a href="/">Home</a>
        <a href="/blog/">Blog</a><span aria-current="page">{escape(post.category)}</span></nav>
        <header class="blog-entry-intro"><h1>{escape(post.title)}</h1>
        <p>{escape(post.answer)}</p></header>
        <figure class="blog-cover"><img src="{escape(post.image)}" alt="{escape(post.alt)}" fetchpriority="high" decoding="async">
        <figcaption>{escape(post.credit)}</figcaption></figure>
        <div class="blog-entry-body">{sections}
        <h2>Verder lezen</h2><ul>{links}</ul>{consultation}
        <h2>Bronnen</h2><ul class="blog-sources">{sources}</ul></div>
    </article>'''


def blog_pages():
    return [
        {"path": "/blog/", "title": "Blog over haaruitval en Hairfiller", "description": BLOG_DESCRIPTION,
         "source_url": TREATMENT, "source_text": BLOG_DESCRIPTION, "blog": True},
        *({"path": post.path, "title": post.title, "description": post.description, "post": post,
           "source_url": TREATMENT,
           "source_text": " ".join((post.answer, *(text for _, text in post.sections))),
           "blog": True} for post in POSTS),
    ]


def page_html(page, library):
    route = page["path"]
    html = apply_hair_feedback(apply_site_design(_page_html(page, library), route), route)
    return apply_client_feedback(html, route)


def _page_html(page, library):
    if page.get("redirect"):
        dest = escape(page["redirect"])
        return f'<!doctype html><html lang="nl-BE"><head><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={dest}"><meta name="robots" content="noindex"><title>Afspraak boeken | Sarasin Clinic</title></head><body><p>Je wordt doorgestuurd naar de boekingspagina. <a href="{dest}">Open de boekingspagina</a>.</p></body></html>'
    path = page["path"]
    is_home = path == "/"
    title = escape(page["title"])
    display_title = escape(SHORT_TITLES.get(path, page["title"]))
    desc = escape(HERO_DECKS.get(path, page["description"] or page.get("intro", "")))
    route_class = "route-" + (path.strip("/").replace("/", "-") or "home")
    priority_css = '<link rel="stylesheet" href="/assets/priority.css">' if path in PRIORITY else ''
    interior_css = '<link rel="stylesheet" href="/assets/interior.css">' if not is_home else ''
    canonical = escape(PUBLIC_SITE + path)
    seo_title = escape("Dunner wordend haar? Haarconsult en Hairfiller" if is_home else page.get("seo_title") or page["title"])
    seo_description = escape("Merk je dat je haar dunner wordt of dat je meer haar verliest? Lees over mogelijke oorzaken en plan een haarconsult bij Sarasin Clinic in Gent of Beveren." if is_home else page.get("seo_description") or page["description"] or page.get("intro", "")[:155] or page["title"])
    robots = "noindex,follow" if path in TEXT_ONLY_ROUTES else "index,follow,max-image-preview:large"
    blog_css = '<link rel="stylesheet" href="/assets/blog.css">' if page.get("blog") or is_home else ''
    treatment_assets = (
        '<link rel="stylesheet" href="/assets/women.css"><script defer src="/assets/women.js"></script>'
        if path in {"/vrouwen/", "/mannen/"} else ""
    )
    head = f'''<!doctype html><html lang="nl-BE"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#18352d"><meta name="robots" content="{robots}"><title>{seo_title} | Sarasin Clinic</title><meta name="description" content="{seo_description}"><link rel="canonical" href="{canonical}"><link rel="icon" href="/assets/sarasin-clinic-logo.svg" type="image/svg+xml"><link rel="stylesheet" href="/assets/site.css">{priority_css}{interior_css}<link rel="stylesheet" href="/assets/patient.css">{blog_css}<script defer src="/assets/site.js"></script>{treatment_assets}</head><body class="page-{category(path)} {route_class}">'''
    if page.get("blog"):
        return head + nav() + '<main id="hoofdinhoud">' + blog_page(page) + '</main>' + footer() + '</body></html>'
    if treatment_assets:
        treatment = render_treatment(page["body"], display_title, desc, BOOK, BOOK_LABEL, ui_icon, men=path == "/mannen/")
        return head + nav() + '<main id="hoofdinhoud" class="women-feature">' + treatment + '</main>' + footer() + '</body></html>'
    photo = hero_image(page) if not is_home else None
    hero_copy = f'''<div class="hero-inner"><h1>{display_title}</h1><p class="hero-intro">{desc}</p><div class="hero-actions"><a class="button-primary" href="{BOOK}">{BOOK_LABEL} {ui_icon("arrow-up-right")}</a><a class="button-text" href="/voor-en-na/">Bekijk resultaten {ui_icon("arrow-up-right")}</a></div></div>'''
    if is_home:
        quick_links = (
            ("#haarfiller-resultaten", "Voor en na", "images"),
            ("#haarfiller-videos", "Video’s", "play"),
            ("#haarfiller-prijzen", "Prijzen", "euro"),
            ("#haarfiller-reviews", "Reviews", "clipboard-list"),
        )
        jumps = "".join(f'<a href="{href}">{ui_icon(icon)} {label}</a>' for href, label, icon in quick_links)
        hero_copy = hero_copy.removesuffix("</div>") + f'<nav class="home-priority-links" aria-label="Direct naar">{jumps}</nav></div>'
        hero = f'<section class="hero home-hero">{hero_copy}{home_hero_results()}</section>'
    else:
        hero = editorial_hero(page, display_title, desc, photo)
    if is_home:
        quick = f'''<section class="quick-facts"><div>{ui_icon("clipboard-list", "fact-icon")}<strong>Persoonlijk behandelplan</strong><p>Start met een gratis consultatie.</p></div><div>{ui_icon("clock-3", "fact-icon")}<strong>30 minuten</strong><p>Gemiddelde behandeltijd.</p></div><div>{ui_icon("euro", "fact-icon")}<strong>Vanaf €210</strong><p>Per sessie, afhankelijk van de zone.</p></div></section>'''
        process = home_treatment()
    else:
        quick = ""
        process = ""
    breadcrumb = f'<div class="breadcrumb"><a href="/">Home</a><span aria-hidden="true">/</span><span>{title}</span></div>'
    body = BeautifulSoup(page["body"], "html.parser")
    for p in body.find_all("p"):
        plain = p.get_text(" ", strip=True)
        if len(plain) > 1200 and plain.count("★") >= 10:
            details = body.new_tag("details", attrs={"class": "review-archive"})
            summary = body.new_tag("summary")
            summary.append("Lees alle ervaringen en reviews")
            for svg in BeautifulSoup(ui_icon("plus", "disclosure-plus") + ui_icon("minus", "disclosure-minus"), "html.parser").find_all("svg"):
                summary.append(svg)
            details.append(summary)
            p.wrap(details)
    # Imported headings can skip levels after the source layout is flattened.
    prior_level = 2 if path in SHORT_TITLES and not is_home else 1
    for heading in body.find_all(re.compile(r"^h[1-6]$")):
        level = min(max(2, int(heading.name[1])), prior_level + 1)
        heading.name = f"h{level}"
        prior_level = level
    identifiers = set()
    for element in body.select("[id]"):
        if element["id"] in identifiers:
            del element["id"]
        else:
            identifiers.add(element["id"])
    headings = (body.find_all(["h2", "h3"]) if page.get("clinic_original") else body.find_all("h2")) or body.find_all("h3")
    contents = []
    for index, heading in enumerate(headings, 1):
        heading["id"] = heading.get("id") or f"section-{index}"
        name = heading.get_text(" ", strip=True)
        if name:
            contents.append(f'<a href="#{escape(heading["id"])}">{escape(name)}</a>')
    if path == "/haarimplantatie/":
        missing_faq = body.find("a", href="#t-1771599784007")
        if missing_faq:
            missing_faq["href"] = "/faq/#vragen-haarverlies"
    if not is_home:
        add_article_photos(body, page, photo)
    if path == "/sarasin-clinic/gent/":
        group_gent_clinic_photos(body)
    if path == "/voor-en-na/":
        group_archived_result_photos(body)
    article_heading = f'<div class="article-lead"><h2>{title}</h2></div>' if path in SHORT_TITLES and not is_home else ''
    sidebar = f'''<aside class="article-aside"><p>Op deze pagina</p><nav aria-label="Op deze pagina">{"".join(contents)}</nav></aside>''' if contents else ""
    article = home_essentials() + home_clinic() if is_home else f'''<section class="article-shell" id="pagina-informatie">
        {breadcrumb}{article_heading}
        <div class="article-grid">{sidebar}<article class="source-content">{body}</article></div>
    </section>'''
    if page.get("clinic_original"):
        article = article.replace(
            '<article class="source-content">',
            f'<article class="source-content"><p><a class="clinic-source" href="{escape(page["source_url"])}">Origineel artikel bij Sarasin Clinic</a></p>',
            1,
        )
        article += '<section class="patient-section"><h2>Verder lezen over je haar</h2><p><a href="/faq/#kennisbank">Alle artikels over haarverlies</a> · <a href="/faq/#vragen-haarverlies">Veelgestelde vragen</a></p></section>'
    if path == "/faq/":
        article = question_hub() + clinic_library(library) + article
    if is_home:
        article += blog_preview()
    nearby = next_steps(path)
    closing_photo = BEVEREN
    closing_alt = "Wachtruimte van Sarasin Clinic Beveren"
    closing = f'''<section class="closing"><div><p class="section-kicker">SARASIN CLINIC</p><h2>Goed advies begint met goed kijken.</h2><p>Vertel ons wat je merkt aan je haar. Tijdens een gratis consultatie bekijken we samen wat voor jou passend is.</p><a class="button-primary" href="{BOOK}">{BOOK_LABEL} {ui_icon("arrow-up-right")}</a></div><img src="{escape(closing_photo)}" alt="{closing_alt}" loading="lazy"></section>'''
    intro_modules = (home_results() + home_video_gallery() + patient_concerns() + home_prices() + home_reviews()
                     + process + quick) if is_home else ""
    featured = feature_module(page)
    return (head + nav() + '<main id="hoofdinhoud">' + hero + intro_modules + featured
            + article + nearby + closing + '</main>' + footer() + '</body></html>')


def import_clinic_page(source):
    url = CLINIC + source
    response = requests.get(url, timeout=25)
    response.raise_for_status()
    soup = BeautifulSoup(response.content, "html.parser")
    content = soup.select_one(".nv-content-wrap, .entry-content")
    title = soup.select_one("main h1") or soup.select_one("main h2")
    if content is None or title is None:
        raise ValueError(f"Clinic article missing title or content: {url}")
    video_urls = set()
    for element in content.select("[data-full]"):
        href = element["data-full"]
        parsed = urlparse(href)
        if parsed.scheme == "https" and parsed.hostname in {"www.youtube.com", "www.youtube-nocookie.com"} and parsed.path.startswith("/embed/") and href not in video_urls:
            video_urls.add(href)
            link = soup.new_tag("a", href=href.replace("/embed/", "/watch?v=", 1))
            link.string = f"Bekijk video {len(video_urls)} van Sarasin Clinic"
            element.insert_after(link)
    for video in content.select("iframe[data-src]"):
        if not video.get("src"):
            video["src"] = video["data-src"]
    for link in content.select("a[href]"):
        href = link["href"]
        if href.startswith("#") and href != "#":
            link["href"] = url + href
        elif href.startswith("/"):
            link["href"] = urljoin(url, href)
        elif not href or href == "#" or href.lower().startswith("javascript:"):
            link.unwrap()
    for image in content.find_all("img"):
        src = image.get("data-src") or image.get("src")
        if not src or src.startswith("data:"):
            image.decompose()
            continue
        image["src"] = urljoin(url, src)
        if not image.get("alt"):
            readable = re.sub(r"[-_]+", " ", Path(unquote(urlparse(src).path)).stem)
            readable = re.sub(r"^SarasinClinic +", "", readable, flags=re.I).strip()
            if re.search(r"^.{0,3}$|^\s*\d+(?: \d+)*$", readable):
                image["alt"] = ""
            else:
                image["alt"] = readable[:130]
    title_text = title.get_text(" ", strip=True)
    if title in content.descendants:
        title.decompose()
    fragment = clean_fragment(content)
    meta = soup.select_one('meta[name="description"]')
    description = meta.get("content", "") if meta else ""
    if not description:
        description = next((e.get_text(" ", strip=True) for e in fragment.find_all("p")
                            if len(e.get_text(" ", strip=True)) > 65), title_text)
        if len(description) > 160:
            description = description[:157].rsplit(" ", 1)[0] + "…"
    return {
        "path": clinic_route(source), "title": title_text, "description": description,
        "intro": description, "body": str(fragment), "clinic_original": True,
        "images": [img["src"] for img in fragment.select("img[src]")],
        "source_url": url, "source_text": content.get_text(" ", strip=True),
    }


def write_search_files(pages):
    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for page in pages:
        if not page.get("redirect") and page["path"] not in TEXT_ONLY_ROUTES:
            ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = PUBLIC_SITE + page["path"]
    ET.indent(sitemap)
    ET.ElementTree(sitemap).write(ROOT / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    (ROOT / "robots.txt").write_text(
        "User-agent: Googlebot\nAllow: /\n\nUser-agent: OAI-SearchBot\nAllow: /\n\n"
        f"User-agent: *\nAllow: /\n\nSitemap: {PUBLIC_SITE}/sitemap.xml\n", encoding="utf-8")


def write_page(target, html_text):
    target.write_text("\n".join(line.rstrip() for line in html_text.split("\n")), encoding="utf-8")


def enrich_media(soup):
    changed = False
    for image in soup.select("img[src]"):
        src = Path(unquote(urlparse(image["src"]).path)).stem
        alt = IMAGE_ALT.get(src)
        if alt and image.get("alt") != alt:
            image["alt"] = alt
            changed = True
    for link in soup.select('main a[href*="youtube.com/"], main a[href*="youtu.be/"]'):
        if {"video-preview", "wf-video-card"} & set(link.get("class", [])):
            continue
        url = urlparse(link["href"])
        if url.hostname not in {"www.youtube.com", "youtube.com", "youtu.be"}:
            continue
        video_id = url.path.rsplit("/", 1)[-1] if url.path.startswith("/embed/") or url.hostname == "youtu.be" else parse_qs(url.query).get("v", [""])[0]
        description = VIDEO_DESCRIPTIONS.get(video_id)
        if description:
            label = link.get_text(" ", strip=True)
            if not label or re.match(r"Bekijk (?:de video|video \d+ van Sarasin Clinic)$", label):
                link.string = "Video · " + description
            else:
                note = soup.new_tag("span", attrs={"class": "archive-video-description"})
                note.string = description
                link.insert_after(note)
            changed = True
    return changed


def main():
    pages = get_pages()
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(extract, pages))
    sources = [source for paths in SOURCE_GROUPS.values() for source in paths]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        imported = dict(zip(sources, pool.map(import_clinic_page, sources)))
    library = {group: [imported[path] for path in paths] for group, paths in SOURCE_GROUPS.items()}
    results.extend(imported.values())
    results.extend(blog_pages())
    seo_keys = {"title": {}, "description": {}}
    for page in results:
        if page.get("redirect"):
            continue
        for key in seo_keys:
            value = page[key] or page["title"]
            seo_keys[key].setdefault(value, []).append(page)
    for key, values in seo_keys.items():
        for value, matching in values.items():
            if len(matching) > 1:
                for page in matching:
                    context = page["path"].rstrip("/").rsplit("/", 1)[-1].replace("-", " ") or "haarfiller"
                    page["seo_" + key] = f"{value.rstrip('.')} · {context}"
    index = []
    for page in results:
        target = ROOT / page["path"].lstrip("/") / "index.html"
        if page["path"] == "/": target = ROOT / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        write_page(target, page_html(page, library))
        index.append({k: page[k] for k in ["path", "title", "source_url", "source_text"]})
    navigation = footer_navigation(index)
    routes = {p["path"] for p in index}
    clinic_routes = {CLINIC + source: page["path"] for source, page in imported.items()}
    clinic_routes[CLINIC + "/haar-filler-alternatief-haartransplantatie/"] = "/haarfiller-behandeling/"
    aliases = {
        "/haargroei-supplementen/": "/faq/haargroei-supplementen/",
        "/haaruitval-behandeling/": "/faq/haaruitval-behandeling/",
        "/wat-zijn-haarfillers/": "/faq/wat-zijn-haarfillers/",
        "/faq/haaruitval-stress/": "/haarfillers/haaruitval-stress/",
        "/vrouwen/haaruitval-na-zwangerschap/": "/vrouwen/haaruitval-na-bevalling/",
        "/vrouwen/haaruitval-vrouwen-overgang/": "/vrouwen/haaruitval-menopauze/",
        "/haaruitval-stress/": "/haarfillers/haaruitval-stress/",
        "/veel-haarverlies/": "/faq/veel-haarverlies/",
        "/hoe-snel-groeien-haren/": "/faq/hoe-snel-groeien-haren/",
        "/dun-haar-hoofdhuid-te-zien/": "/faq/dun-haar-hoofdhuid-te-zien/",
        "/mannen/oorzaken-haaruitval/": "/mannen/oorzaken-haarverlies/",
        "/mannen/haaruitval-oorzaken-en-oplossingen/": "/mannen/oorzaken-haarverlies/",
        "/vrouwen/haaruitval/kruin/": "/vrouwen/haaruitval/",
        "/vrouwen/haaruitval/schildklier/": "/vrouwen/oorzaken-haaruitval/",
        "/vrouwen/haaruitval/haarkliniek-gent/": "/sarasin-clinic/gent/",
    }
    for page in results:
        target = ROOT / page["path"].lstrip("/") / "index.html" if page["path"] != "/" else ROOT / "index.html"
        soup = BeautifulSoup(target.read_text(encoding="utf-8"), "html.parser")
        changed = refresh_footer(soup, navigation)
        changed = enrich_media(soup) or changed
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href in clinic_routes and "clinic-source" not in a.get("class", []):
                a["href"] = clinic_routes[href]
                changed = True
                continue
            if not href.startswith("/") or href.startswith("//"):
                continue
            parsed = urlparse(href)
            route = parsed.path if parsed.path.endswith("/") else parsed.path + "/"
            if route == "/boek-afspraak/":
                a["href"] = BOOK
            elif route not in routes and not Path(parsed.path).suffix:
                a["href"] = aliases.get(route, BASE + href)
            else:
                continue
            changed = True
        if changed:
            write_page(target, str(soup))
        apply_supporting_design(target)
        finish_client_feedback(target, ROOT)
        apply_editorial_pages(target)
        apply_client_release(target)
        apply_desktop_revision(target)
        apply_client_review_round(target)
        apply_client_compact(target)
        apply_client_local(target)
        apply_client_final(target)
    (ROOT / "content-inventory.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    write_search_files(results)
    build_local_pages()
    build_minisite()
    apply_dec26(ROOT)
    apply_team_roster(ROOT)
    print(f"Built {len(results)} routes; downloaded {len(list(ASSETS.iterdir()))} source images")


if __name__ == "__main__": main()
