"""Apply the supporting-page layouts to the generated static site."""

import re
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {"index.html", "mannen/index.html", "vrouwen/index.html"}
UTILITY = {"privacy-policy", "cookie-policy-eu", "bedankt-afspraak-ingepland"}

CONSULT = ("source/fda5d240c0.jpg", "Consultatieruimte van Sarasin Clinic in Gent")
ROOM = ("clinic-media/beveren-behandelruimte-witte-stoel.webp", "Behandelruimte bij Sarasin Clinic Beveren")
RECEPTION = ("clinic-media/beveren-onthaal.webp", "Onthaal bij Sarasin Clinic Beveren")
WAITING = ("clinic-media/beveren-wachtruimte-overzicht.webp", "Wachtruimte bij Sarasin Clinic Beveren")
TREATMENT = ("price-treatment-crown.webp", "Voorbereiding van de hoofdhuid tijdens een Hairfillerbehandeling")
CYCLE = ("hair-education/haargroeicyclus.webp", "Illustratie van de haargroeicyclus")
THINNING = ("hair-education/folliculaire-miniaturisatie.webp", "Illustratie van het dunner worden van haar bij folliculaire miniaturisatie")
SHEDDING = ("source/3f7fd8c9b4.jpg", "Losse haren op een lichte ondergrond")

BLOG_PHOTOS = {
    "haarfiller-nazorg": (ROOM, None, CONSULT),
    "haarfiller-of-prp": (None, ROOM, CONSULT),
    "haarfiller-sessies-en-resultaat": (CONSULT, CYCLE, ROOM),
    "is-haarfiller-geschikt-voor-mij": (CONSULT, TREATMENT, ROOM),
    "mijn-haarscheiding-wordt-breder": (THINNING, None, CONSULT),
    "waarom-valt-mijn-haar-uit": (THINNING, SHEDDING, CONSULT),
    "wanneer-haaruitval-laten-onderzoeken": (CONSULT, None, ROOM),
    "wat-kost-haarfiller": (TREATMENT, CONSULT, None),
}
TOPIC_PHOTOS = (
    (r"haargroei|groeicyclus", CYCLE),
    (r"dunner|miniaturisatie|androgenet", THINNING),
    (r"consult|onderzoek|afspraak|diagnose", CONSULT),
    (r"nazorg|opvolging|onderhoud", ROOM),
    (r"haaruitval|haarverlies", SHEDDING),
)
MODULE_PHOTOS = {
    "faq": (
        (".topics-module .module-heading", CONSULT),
        ('[aria-labelledby="vragen-haarverlies"]', SHEDDING),
        ('[aria-labelledby="kennisbank"]', CYCLE),
    ),
    "reviews": ((".review-feature .module-heading", WAITING),),
    "haarfiller-behandeling": ((".hair-medication .hair-feedback-wrap", CONSULT),),
}


def figure(soup, photo):
    path, description = photo
    media = soup.new_tag("figure", attrs={"class": "support-photo"})
    media.append(soup.new_tag("img", src="/assets/" + path, alt=description,
                              loading="lazy", decoding="async"))
    return media


def add_article_sections(soup, article, used, slug, is_blog, utility):
    if not article:
        return
    # Imported pages can wrap the article in one or more legacy containers.
    headings = article.select("h2")
    if not headings:
        headings = article.select("h3")
    for index, heading in enumerate(headings):
        if heading.find_parent(["figure", "table", "li"]):
            continue
        nodes = []
        for node in heading.next_siblings:
            if getattr(node, "name", None) in {"h1", heading.name}:
                break
            nodes.append(node)
        if not any(getattr(node, "name", None) or str(node).strip() for node in nodes):
            continue
        title = heading.get_text(" ", strip=True).casefold()
        photos = BLOG_PHOTOS.get(slug, ())
        candidates = (photos[index],) if is_blog and index < len(photos) else ()
        if not is_blog and not utility:
            candidates = tuple(photo for pattern, photo in TOPIC_PHOTOS if re.search(pattern, title))
        photo = next((item for item in candidates if item and item[0] not in used), None)
        has_media = any(getattr(node, "name", None) and
                        (node.name in {"img", "video", "iframe"} or node.select_one("img,video,iframe"))
                        for node in nodes)
        panel = soup.new_tag("div", attrs={"class": "support-panel"})
        heading.insert_before(panel)
        copy = soup.new_tag("div", attrs={"class": "support-panel-copy"})
        panel.append(copy)
        copy.append(heading.extract())
        for node in nodes:
            copy.append(node.extract())
        if photo and not has_media:
            panel.append(figure(soup, photo))
            used.add(photo[0])


def apply_supporting_design(target):
    relative = target.relative_to(ROOT).as_posix()
    if relative in EXCLUDED:
        return
    soup = BeautifulSoup(target.read_text(encoding="utf-8"), "html.parser")
    if not soup.main or soup.head.select_one('link[href="/assets/supporting.css"]'):
        return
    slug = target.parent.name
    utility = slug in UTILITY
    soup.body["class"] = [*soup.body.get("class", []), "support-page"]
    if utility:
        soup.body["class"].append("support-utility")
    soup.head.append(soup.new_tag("link", rel="stylesheet", href="/assets/supporting.css"))
    used = {img["src"].removeprefix("/assets/") for img in soup.main.select("img[src]")}

    for selector, photo in MODULE_PHOTOS.get(slug, ()):
        section = soup.main.select_one(selector)
        if section and photo[0] not in used:
            section["class"] = [*section.get("class", []), "support-section-intro"]
            section.insert(0, figure(soup, photo))
            used.add(photo[0])

    if slug == "bedankt-afspraak-ingepland":
        hero = soup.select_one(".editorial-hero")
        if hero:
            hero["class"].remove("editorial-hero-text")
            hero.append(figure(soup, RECEPTION))

    blog = soup.select_one(".blog-entry")
    if blog:
        hero = soup.new_tag("div", attrs={"class": "support-blog-hero"})
        intro = blog.select_one(".blog-entry-intro")
        intro.insert_before(hero)
        hero.append(intro.extract())
        hero.append(blog.select_one(".blog-cover").extract())
    add_article_sections(soup, soup.select_one(".blog-entry-body, .article-shell .source-content"),
                         used, slug, bool(blog), utility)
    target.write_text(str(soup), encoding="utf-8")


if __name__ == "__main__":
    for page in sorted(ROOT.glob("**/index.html")):
        apply_supporting_design(page)
