"""Page directory and shared presentation for the quotation scope."""
from functools import lru_cache
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
PRIORITY_GROUPS = (
    ("Ontdek", (
        ("/", "Home"), ("/mannen/", "Voor mannen"), ("/vrouwen/", "Voor vrouwen"),
        ("/voor-en-na/", "Voor en na"), ("/prijzen/", "Prijzen"),
        ("/faq/", "Veelgestelde vragen"), ("/reviews/", "Reviews"), ("/videos/", "Video’s"),
    )),
    ("Bezoek", (
        ("/sarasin-clinic/", "Over Sarasin Clinic"), ("/sarasin-clinic/gent/", "Sint-Martens-Latem (Gent)"),
        ("/sarasin-clinic/beveren/", "Beveren"), ("/sarasin-clinic/ons-team/", "Ons team"),
    )),
)
PRIORITY_PATHS = frozenset(route for _, links in PRIORITY_GROUPS for route, _ in links)
POLICIES = {
    "/privacy-policy/": ("Privacybeleid en algemene voorwaarden", "Lees de algemene voorwaarden, de privacyverklaring en welke rechten je hebt over je gegevens bij Sarasin Clinic."),
    "/cookie-policy-eu/": ("Cookiebeleid", "Lees welke cookies de website van Sarasin Clinic gebruikt en hoe je je cookievoorkeuren beheert."),
}
UTILITY = {"/afspraak-boeken/", "/bedankt-afspraak-ingepland/"}
JUMPS = {
    "/voor-en-na/": (("Voor-en-nafoto’s", "#nieuwe-resultaten"), ("Volledige galerij", "#pagina-informatie"), ("Prijzen", "/prijzen/")),
    "/prijzen/": (("Prijzen per zone", "#prijzen-per-zone"), ("Aantal behandelingen", "#section-6"), ("Voor en na", "/voor-en-na/")),
    "/faq/": (("Vragen over haarverlies", "#vragen-haarverlies"), ("Kennisbank", "#kennisbank"), ("Alle vragen", "#pagina-informatie")),
    "/sarasin-clinic/": (("Onze locaties", "#onze-locaties"), ("Ons team", "/sarasin-clinic/ons-team/"), ("Ervaringen", "/reviews/")),
    "/sarasin-clinic/gent/": (("Bekijk de praktijk", "#section-1"), ("Contact", "#section-2"), ("Openingsuren", "#section-3")),
    "/sarasin-clinic/beveren/": (("Bekijk de praktijk", "#beveren-in-beeld"), ("Contact", "#section-2"), ("Openingsuren", "#section-3")),
    "/sarasin-clinic/ons-team/": (("Hairfiller-artsen", "#haarfiller-artsen"), ("Volledig team", "#section-1"), ("Locaties", "/sarasin-clinic/")),
    "/reviews/": (("Ervaringen in beeld", "#ervaringen-in-beeld"), ("Alle ervaringen", "#pagina-informatie"), ("Voor en na", "/voor-en-na/")),
    "/videos/": (("Video’s bekijken", "#haarfiller-videos"), ("Videoarchief", "#pagina-informatie"), ("Voor en na", "/voor-en-na/")),
}
MODULE_IDS = {
    "/prijzen/": (".price-module", "prijzen-per-zone"),
    "/sarasin-clinic/": (".places-module", "onze-locaties"),
    "/reviews/": (".review-feature", "ervaringen-in-beeld"),
}
SHOP = "https://www.sarasin.shop/"
INFO_NAV = (
    ("/haarfiller-behandeling/", "Hoe werkt het?"),
    ("/afspraak-boeken/", "Afspraak boeken"),
    ("/blog/", "Blog"),
    (SHOP, "Webshop"),
    ("mailto:welcome@sarasinclinic.com", "E-mail"),
)


@lru_cache(maxsize=1)
def supporting_pages():
    records = json.loads((ROOT / "content-inventory.json").read_text())
    categories = {"mannen": "Haarverlies bij mannen", "vrouwen": "Haarverlies bij vrouwen",
                  "haartransplantatie": "Haartransplantatie", "faq": "Vragen over haarverlies"}
    groups = {title: [] for title in (*categories.values(), "Over haarfillers")}
    for item in sorted(records, key=lambda item: item["path"]):
        path = item["path"]
        if urlsplit(item["source_url"]).hostname != "www.haarfillers.com" or path in PRIORITY_PATHS | POLICIES.keys() | UTILITY:
            continue
        group = categories.get(path.strip("/").split("/")[0], "Over haarfillers")
        groups[group].append((path, item["title"].removesuffix(" | Sarasin Clinic")))
    return groups


def _links(links):
    return "".join(f'<li><a href="{escape(href)}">{escape(label)}</a></li>' for href, label in links)


def footer_navigation(records):
    featured = PRIORITY_PATHS | POLICIES.keys() | {path for path, _ in INFO_NAV}
    categories = {
        "mannen": "Haarverlies bij mannen",
        "vrouwen": "Haarverlies bij vrouwen",
        "haartransplantatie": "Haartransplantatie",
        "faq": "Vragen over haarverlies",
        "blog": "Blogartikels",
        "sarasin-clinic": "Sarasin Clinic",
        "haarfillers": "Over haarfillers",
    }
    groups = {title: [] for title in (*categories.values(), "Kennisbank", "Meer pagina’s")}
    for item in sorted(records, key=lambda item: item["path"]):
        path = item["path"]
        if path in featured:
            continue
        if path.startswith("/faq/kennisbank/"):
            group = "Kennisbank"
        else:
            group = categories.get(path.strip("/").split("/")[0], "Meer pagina’s")
        groups[group].append((path, item["title"].removesuffix(" | Sarasin Clinic")))

    primary = "".join(
        f'<nav aria-label="{label}"><h2>{label}</h2><ul role="list">{_links(links)}</ul></nav>'
        for label, links in (*PRIORITY_GROUPS, ("Meer informatie", INFO_NAV))
    )
    directory = "".join(
        f'<div><h3>{label}</h3><ul role="list">{_links(links)}</ul></div>'
        for label, links in groups.items() if links
    )
    columns = f'''<details class="footer-directory" id="alle-paginas">
        <summary>Alle pagina’s <span aria-hidden="true"></span></summary>
        <div class="footer-directory-grid">{directory}</div>
    </details>'''
    return primary, columns


@lru_cache(maxsize=1)
def _default_footer_navigation():
    return footer_navigation(json.loads((ROOT / "content-inventory.json").read_text()))


def refresh_footer(soup, navigation):
    top = soup.select_one(".site-footer .footer-top")
    if not top:
        return False
    if directory := soup.select_one(".site-footer .footer-directory"):
        directory.decompose()
    for old in top.find_all(recursive=False)[1:]:
        old.decompose()
    primary, directory = navigation
    top.append(BeautifulSoup(primary, "html.parser"))
    top.insert_after(BeautifulSoup(directory, "html.parser"))
    return True


def _prepare_questions(soup):
    for question in soup.select(".source-content h3"):
        answer = []
        for item in question.next_siblings:
            if getattr(item, "name", None) in {"h2", "h3", "hr"}:
                break
            answer.append(item)
        if not any(getattr(item, "name", None) in {"p", "ul", "ol"} for item in answer):
            continue
        details = soup.new_tag("details", attrs={"class": "reading-question"})
        summary = soup.new_tag("summary")
        body = soup.new_tag("div", attrs={"class": "reading-answer"})
        question.insert_before(details)
        summary.append(question.extract())
        for item in answer:
            body.append(item.extract())
        details.extend((summary, body))


def _policy_heading(soup, route):
    title, description = POLICIES[route]
    soup.h1.string = title
    soup.title.string = f"{title} | Sarasin Clinic"
    soup.select_one('meta[name="description"]')["content"] = description
    introduction = soup.select_one(".hero-intro")
    if introduction:
        introduction.string = description
    breadcrumb = soup.select_one(".article-shell .breadcrumb > span:last-child")
    if breadcrumb:
        breadcrumb.string = title
    for link in soup.select(".hero-actions .button-primary"):
        link.decompose()
    for panel in soup.select("main > .closing, main > .next-steps"):
        panel.decompose()


def _structured_page(soup, route, priority):
    canonical = soup.select_one('link[rel="canonical"]')
    if not canonical or soup.select_one('script[type="application/ld+json"]'):
        return
    url = canonical["href"]
    base = urlsplit(url)
    origin = f"{base.scheme}://{base.netloc}"
    heading = soup.h1.get_text(" ", strip=True)
    data = {"@context": "https://schema.org",
            "@type": "CollectionPage" if route in {"/faq/", "/voor-en-na/", "/videos/"} else "WebPage",
            "name": heading, "url": url, "inLanguage": "nl-BE"}
    if route != "/":
        data["breadcrumb"] = {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": origin + "/"},
            {"@type": "ListItem", "position": 2, "name": dict(
                link for _, links in PRIORITY_GROUPS for link in links
            ).get(route, heading) if priority else heading, "item": url},
        ]}
    script = soup.new_tag("script", type="application/ld+json")
    script.string = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    soup.head.append(script)


def apply_site_design(html, route):
    """Apply the shared presentation without refetching or rewriting existing content."""
    soup = BeautifulSoup(html, "html.parser")
    if not soup.select_one(".site-footer") or soup.select_one('link[href="/assets/scope-design.css"]'):
        return html
    soup.head.append(soup.new_tag("link", rel="stylesheet", href="/assets/scope-design.css"))
    refresh_footer(soup, _default_footer_navigation())

    priority = route in PRIORITY_PATHS
    supporting = any(route == path for links in supporting_pages().values() for path, _ in links)
    if not (priority or supporting or route in POLICIES):
        return str(soup)
    if route in POLICIES:
        _policy_heading(soup, route)
        soup.body["class"] = [*soup.body.get("class", []), "scope-policy"]
    elif supporting:
        soup.body["class"] = [*soup.body.get("class", []), "scope-reading"]
    elif route in JUMPS:
        soup.body["class"] = [*soup.body.get("class", []), "scope-priority"]
        if route in MODULE_IDS:
            selector, identifier = MODULE_IDS[route]
            soup.select_one(selector)["id"] = identifier
        label, href = JUMPS[route][0]
        secondary = soup.select_one(".editorial-hero .button-text")
        if secondary and soup.find(id=href[1:]):
            icon = secondary.find("svg")
            secondary.clear()
            secondary["href"] = href
            secondary.append(label + " ")
            if icon:
                secondary.append(icon)
        jumps = "".join(f'<a href="{href}">{escape(label)}</a>' for label, href in JUMPS[route]
                        if not href.startswith("#") or soup.find(id=href[1:]))
        soup.select_one(".editorial-hero").insert_after(BeautifulSoup(
            f'<nav class="scope-jumps" aria-label="Direct naar"><div>{jumps}</div></nav>', "html.parser"))
        if route == "/faq/":
            _prepare_questions(soup)
    _structured_page(soup, route, priority)
    return str(soup)
