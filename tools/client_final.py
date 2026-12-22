"""Apply the December 21 final client review round.

Covers: Google Maps and opening hours on the local landing pages, the
"Plan een consult en/of behandeling" call to action, Google review
sections with star ratings for men and women, navigation without the
webshop, an inverted footer logo and single-open FAQ accordions.
"""

import json
import re
from html import escape
from urllib.parse import urlencode

from client_review_round import ROOT, parse

PUBLIC = "https://haarfillers-complete-redesign.vercel.app"
BOOK = "https://booking.sarasinclinic.com/appointment/locations?strict_subcategory_id=58"
OLD_CTA = "Plan een haarconsult"
NEW_CTA = "Plan een consult en/of behandeling"

CLINICS = {
    "gent": {
        "label": "Gent",
        "city": "Sint-Martens-Latem",
        "address": "Kortrijksesteenweg 20, 9830 Sint-Martens-Latem",
        "landing": "haarfillers-gent",
        "hours_html": "<li><strong>Maandag – zaterdag</strong><span>op afspraak</span></li>"
                      "<li><strong>Zondag</strong><span>één zondag per maand open</span></li>",
        "hours_text": "De clinic in Sint-Martens-Latem is open van maandag tot zaterdag, en één zondag per maand.",
        "opening_hours": ["Mo-Sa"],
        "schema_days": [["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]],
        "hours_table_rows": [
            "<td><strong>Maandag – zaterdag</strong></td><td>op afspraak</td>",
            "<td><strong>Zondag</strong></td><td>één zondag per maand open</td>",
        ],
    },
    "beveren": {
        "label": "Antwerpen",
        "city": "Beveren",
        "address": "Gentseweg 436, 9120 Beveren",
        "landing": "haarfillers-antwerpen",
        "hours_html": "<li><strong>Maandag, dinsdag, donderdag, vrijdag, zaterdag</strong><span>op afspraak</span></li>"
                      "<li><strong>Woensdag en zondag</strong><span>gesloten</span></li>",
        "hours_text": "De clinic in Beveren is elke dag open, behalve op woensdag en zondag.",
        "opening_hours": ["Mo", "Tu", "Th", "Fr", "Sa"],
        "schema_days": [["Monday", "Tuesday", "Thursday", "Friday", "Saturday"]],
        "hours_table_rows": [
            "<td><strong>Maandag, dinsdag, donderdag, vrijdag, zaterdag</strong></td><td>op afspraak</td>",
            "<td><strong>Woensdag en zondag</strong></td><td>gesloten</td>",
        ],
    },
}

REVIEWS = {
    "mannen": (
        ("Tom", "Kort en krachtig. Karen begint direct zonder twijfelen en voor je het weet is het voorbij. Heel tevreden over de aanpak."),
        ("Edward R.", "Een zeer vriendelijke ontvangst gevolgd door een professionele analyse. Ik voelde ook het enthousiasme voor het vak wat altijd veel vertrouwen geeft. Ik boek snel mijn volgende sessie in."),
        ("Patrick", "De afspraak is perfect verlopen. Vriendelijk onthaal. Duidelijke en voor een leek verstaanbare uitleg."),
    ),
    "vrouwen": (
        ("Anja", "Heel vriendelijke ontvangst, en duidelijke uitleg. Ik kwam voor de hairfiller behandeling, en ben nu heel benieuwd naar het resultaat."),
        ("Wendy N.", "Heel vriendelijke ontvangst en je wordt heel goed begeleid en geïnformeerd over wat er precies gaat gebeuren tijdens de behandeling. Zeer aan te raden!"),
        ("Sandra", "Vriendelijke ontvangst en deskundige uitleg door Karen. Ze deed er alles aan om mij gerust te stellen."),
    ),
}

TREATMENT_NOTE = ("Je kunt zowel een consult als een behandeling boeken. Als het medisch passend is, "
                  "kan een eerste behandeling al tijdens het eerste consult plaatsvinden — de ingreep zelf duurt niet lang.")


def block(html):
    return parse(html).find()


def stars():
    return '<span class="g-review-stars" aria-label="5 van 5 sterren">★★★★★</span>'


# ---------------------------------------------------------------- Task: CTA

def replace_cta(soup):
    count = 0
    for node in soup.find_all(string=re.compile(re.escape(OLD_CTA))):
        node.replace_with(node.replace(OLD_CTA, NEW_CTA))
        count += 1
    return count


def add_treatment_note(soup):
    """Clarify that a first treatment can happen during the first consult."""
    added = 0
    if not soup.select_one(".closing, .wf-closing"):
        if opening := soup.select_one(".local-opening div, .editorial-hero .hero-inner"):
            if not opening.select_one(".consult-treatment-note"):
                opening.append(block(f'<p class="consult-treatment-note">{escape(TREATMENT_NOTE)}</p>'))
                added += 1
        elif soup.main and not soup.select_one(".consult-treatment-note"):
            cta = soup.main.select('a[href*="booking.sarasinclinic.com"]')
            if cta:
                cta[-1].insert_after(block(f'<p class="consult-treatment-note">{escape(TREATMENT_NOTE)}</p>'))
                added += 1
    for closing in soup.select(".closing, .wf-closing"):
        if closing.select_one(".consult-treatment-note"):
            continue
        copy = closing.select_one(".wf-closing-copy") or closing.find("div")
        if copy is None:
            continue
        note = block(f'<p class="consult-treatment-note">{escape(TREATMENT_NOTE)}</p>')
        cta = copy.select_one("a.button-primary, a.wf-book")
        if cta:
            cta.insert_after(note)
        else:
            copy.append(note)
        added += 1
    return added


# ------------------------------------------------- Task: webshop out of nav

def strip_webshop_nav(soup):
    removed = 0
    for link in soup.select("a.hair-shop-nav, a.hair-shop-mobile"):
        link.decompose()
        removed += 1
    for link in soup.select('#mobile-menu a.mobile-nav-link[href*="sarasin.shop"]'):
        if link.parent and link.parent.name == "li":
            link.parent.decompose()
        else:
            link.decompose()
        removed += 1
    return removed


# ------------------------------------------------------------ Task: reviews

def review_section(audience):
    cards = "".join(
        f'<li class="g-review-card">{stars()}<blockquote>{escape(text)}</blockquote>'
        f'<p class="g-review-author">{escape(author)}</p><span class="g-review-source">Google review</span></li>'
        for author, text in REVIEWS[audience]
    )
    label = "mannen" if audience == "mannen" else "vrouwen"
    return (f'<section class="wf-wrap g-reviews" aria-labelledby="g-reviews-title">'
            f'<div class="g-reviews-head"><h2 id="g-reviews-title">Google-reviews van Sarasin Clinic</h2>'
            f'<p>Wat {label} zeggen over hun ontvangst en behandeling.</p></div>'
            f'<ul class="g-review-grid" role="list">{cards}</ul>'
            f'<a class="inline-link" href="/reviews/">Lees alle ervaringen</a></section>')


def add_reviews(soup, audience):
    if soup.select_one(".g-reviews"):
        return False
    target = soup.select_one(".client-review-link")
    section = block(review_section(audience))
    if target:
        target.replace_with(section)
        return True
    faq = soup.select_one(".wf-faq")
    if faq:
        faq.insert_before(section)
        return True
    return False


# ------------------------------------------------------- Task: local clinics

def map_embed(query):
    return "https://www.google.com/maps/?" + urlencode({"q": query, "output": "embed"})


def clinic_visit_panel(slug):
    c = CLINICS[slug]
    query = f"Sarasin Clinic {c['city']}, {c['address']}"
    directions = "https://www.google.com/maps/dir/?" + urlencode({"api": 1, "destination": query})
    return (f'<section class="local-visit" aria-labelledby="local-visit-title">'
            f'<div class="local-visit-info"><h2 id="local-visit-title">Bezoek Sarasin Clinic {c["city"]}</h2>'
            f'<address>{escape(c["address"])}</address>'
            f'<h3>Openingsdagen</h3><ul class="local-hours" role="list">{c["hours_html"]}</ul>'
            f'<p class="local-hours-note">{escape(c["hours_text"])} Bezoek is op afspraak.</p>'
            f'<a class="button-primary" href="{escape(directions)}">Plan je route</a></div>'
            f'<iframe title="Google Maps · Sarasin Clinic {escape(c["city"])}" src="{escape(map_embed(query))}" '
            f'loading="lazy" referrerpolicy="no-referrer"></iframe></section>')


def add_landing_map(soup, slug):
    if soup.select_one(".local-visit"):
        return False
    text = soup.select_one(".local-text")
    panel = block(clinic_visit_panel(slug))
    if text:
        text.insert_after(panel)
    else:
        soup.main.append(panel)
    # schema.org opening hours
    c = CLINICS[slug]
    days = c["schema_days"][0]
    data = {
        "@context": "https://schema.org", "@type": "MedicalClinic",
        "name": f"Sarasin Clinic {c['city']}", "url": f"{PUBLIC}/{c['landing']}/",
        "address": {"@type": "PostalAddress", "streetAddress": c["address"].split(",")[0],
                    "postalCode": c["address"].split(", ")[1].split()[0],
                    "addressLocality": c["city"], "addressCountry": "BE"},
        "openingHoursSpecification": [{
            "@type": "OpeningHoursSpecification", "dayOfWeek": days,
        }],
    }
    tag = soup.new_tag("script", type="application/ld+json")
    tag.string = json.dumps(data, ensure_ascii=False)
    soup.head.append(tag)
    return True


GENERIC_HOURS_ROWS = [
    "<td><strong>Sint-Martens-Latem (Gent)</strong></td><td>maandag – zaterdag, plus één zondag per maand — op afspraak</td>",
    "<td><strong>Beveren (Antwerpen)</strong></td><td>elke dag behalve woensdag en zondag — op afspraak</td>",
]


def fix_legacy_hours_table(soup, rows):
    """The scraped tablepress table listed identical unverified times for both
    clinics and contradicts the client's stated opening days (Beveren closed on
    Wednesday, Gent open one Sunday a month). Replace it with the client days."""
    table = soup.select_one("#tablepress-1")
    if not table or table.has_attr("data-days-fixed"):
        return False
    tbody = table.find("tbody")
    if tbody:
        markup = "".join(f"<tr>{row}</tr>" for row in rows)
        fresh = parse(f"<table><tbody>{markup}</tbody></table>").find("tbody")
        tbody.replace_with(fresh)
    table["data-days-fixed"] = ""
    # heading covers days now, not hours
    panel = table.find_parent(class_="support-panel-copy")
    if panel and (heading := panel.find("h2")) and heading.get_text(strip=True) == "Openingsuren":
        heading.string = "Openingsdagen"
    return True


def add_clinic_hours(soup, slug):
    """Add opening days to the existing clinic location pages."""
    panel = soup.select_one(".local-map-panel")
    if not panel or panel.select_one(".local-hours"):
        return False
    c = CLINICS[slug]
    hours = block(f'<div class="local-hours-block"><h3>Openingsdagen</h3>'
                  f'<ul class="local-hours" role="list">{c["hours_html"]}</ul>'
                  f'<p class="local-hours-note">{escape(c["hours_text"])} Bezoek is op afspraak.</p></div>')
    anchor = panel.select_one(".local-actions")
    if anchor:
        anchor.insert_before(hours)
    else:
        panel.find("div").append(hours)
    return True


# ------------------------------------------------- Task: closing photo cleanup

def clean_closing_photo(soup):
    """The closing photo caption repeats the image alt text verbatim, so it
    only duplicates what screen readers already announce."""
    removed = 0
    for fig in soup.select(".wf-closing .wf-photo--closing"):
        for cap in fig.select("figcaption"):
            cap.decompose()
            removed += 1
    return removed


# ------------------------------------------------------------- Task: FAQ open

def open_first_faq(soup):
    """Exactly one answer expanded per page: the first item of the primary
    group. Everything else is closed, but stays in the HTML for crawlers."""
    groups = []
    reading = [d for d in soup.select("details.reading-question")]
    if reading:
        groups.append(reading)
    for container in soup.select(".wf-faq, .local-faq"):
        items = container.select("details")
        if items:
            groups.append(items)
    count = 0
    opened = False
    for items in groups:
        for index, item in enumerate(items):
            keep_open = not opened and index == 0
            if keep_open:
                if not item.has_attr("open"):
                    item["open"] = ""
                    count += 1
                opened = True
            elif item.has_attr("open"):
                del item["open"]
                count += 1
    return count


# ------------------------------------------------------------------ pipeline

def apply_client_final(target):
    soup = parse(target.read_text(encoding="utf-8"))
    if not soup.main or soup.main.has_attr("data-client-final"):
        return
    route = target.parent.relative_to(ROOT).as_posix()

    replace_cta(soup)
    strip_webshop_nav(soup)
    open_first_faq(soup)
    clean_closing_photo(soup)

    clinic_slugs = {f"sarasin-clinic/{slug}": slug for slug in CLINICS}
    rows = CLINICS[clinic_slugs[route]]["hours_table_rows"] if route in clinic_slugs else GENERIC_HOURS_ROWS
    fix_legacy_hours_table(soup, rows)

    if route in {".", "mannen", "vrouwen", "haarfiller-behandeling", "prijzen",
                 "voor-en-na", "sarasin-clinic", "sarasin-clinic/gent", "sarasin-clinic/beveren",
                 "haarfillers-gent", "haarfillers-antwerpen"}:
        add_treatment_note(soup)

    if route in {"mannen", "vrouwen"}:
        add_reviews(soup, route)

    for slug, c in CLINICS.items():
        if route == c["landing"]:
            add_landing_map(soup, slug)
        if route == f"sarasin-clinic/{slug}":
            add_clinic_hours(soup, slug)

    if not soup.head.select_one('link[href="/assets/client-final.css"]'):
        soup.head.append(block('<link rel="stylesheet" href="/assets/client-final.css">'))
    soup.main["data-client-final"] = ""
    target.write_text(str(soup), encoding="utf-8")


if __name__ == "__main__":
    for target in sorted(ROOT.glob("**/index.html")):
        apply_client_final(target)
    print("client_final applied")
