"""Final client copy, review presentation, and media metadata."""

import re
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString

ROOT = Path(__file__).resolve().parents[1]
NURSE = re.compile(r"\b(?:esthetisch(?:e)?\s+(verpleegkundigen?)|aesthetic\s+(nurses?))\b", re.I)
REWORDS = (
    ("verpleegster & esthetisch specialist", "verpleegkundige"),
    ("esthetische wensen en doelen", "vragen en behandeldoelen"),
    ("esthetische doelen", "behandeldoelen"),
    ("esthetische wensen", "vragen over de behandeling"),
    ("esthetische zorg", "patiëntenzorg"),
    ("medisch-esthetisch geschoolde", "medisch geschoolde"),
    ("esthetisch arts", "arts"),
    ("esthetisch inzicht", "klinisch inzicht"),
    ("esthetisch-medisch centrum", "medisch centrum"),
    ("esthetisch medisch centrum", "medisch centrum"),
    ("medisch-esthetische instituten", "klinieken"),
    ("esthetisch instituut", "kliniek"),
    ("een esthetisch probleem", "een lichamelijke verandering"),
    ("een intensieve cosmetische ingreep", "een ingrijpende behandeling"),
    ("cosmetische boost + ondersteuning van de follikelomgeving", "ondersteuning van de hoofdhuid en de omgeving van de haarzakjes"),
    ("snel een zichtbaar cosmetisch effect wil", "met de behandelaar een herstelgericht behandelplan wil bespreken"),
    ("een snelle cosmetische boost via injecties", "een herstelgerichte behandeling van de hoofdhuid via injecties"),
    ("medisch-cosmetische behandeling die haarzakjes activeert en de groeicyclus ondersteunt", "herstelgerichte behandeling van de hoofdhuid die de omgeving van de haarzakjes ondersteunt"),
    ("een behandeling die niet enkel cosmetisch werkt, maar ook op biologisch niveau ondersteuning biedt", "een herstelgerichte behandeling die de hoofdhuid en de omgeving van de haarzakjes ondersteunt"),
    ("werkt dus niet alleen cosmetisch, maar ondersteunt ook op biologisch niveau", "is gericht op ondersteuning van de hoofdhuid en haarzakjes"),
    ("duidelijke cosmetische verbetering en ondersteuning van de hoofdhuid", "ondersteuning van de hoofdhuid met herstel van haardichtheid als behandeldoel"),
    ("hair fillers zijn zowat het nieuwste van het nieuwste in de wereld van esthetische ingrepen.",
     "Hairfiller is een herstelgerichte behandeling van de hoofdhuid bij haarverlies."),
    ("het belangrijkste aan een plastische of esthetische ingreep is steeds dat het resultaat er zo natuurlijk mogelijk uitziet.",
     "Bij een herstelgerichte aanpak bespreek je vooraf met de behandelaar welke verandering je realistisch kunt verwachten."),
    ("een esthetisch of plastisch arts", "een arts met ervaring in haarverlies"),
    ("ons team heeft uitgebreide ervaring in esthetische behandelingen.", "Ons team heeft ervaring met het beoordelen en behandelen van haarverlies."),
    ("onze verschillende esthetische behandelingen", "onze verschillende behandelingen"),
    ("meer dan 10 jaar ervaring in diverse esthetische ingrepen", "meer dan 10 jaar ervaring met verschillende behandelingen"),
    ("net zoals bij elke cosmetische procedure", "zoals bij andere injectiebehandelingen"),
)
TITLES = {
    "index.html": "Haarverlies en Hairfiller in Gent en Beveren",
    "haarfiller-behandeling/index.html": "Hairfiller bij haarverlies: behandeling, opvolging en nazorg",
    "mannen/index.html": "Hairfiller bij mannen: behandeling, prijzen en resultaten",
    "vrouwen/index.html": "Hairfiller bij vrouwen: behandeling, prijzen en resultaten",
    "voor-en-na/index.html": "Hairfiller voor en na: foto’s en resultaten vergelijken",
    "prijzen/index.html": "Hairfiller prijzen per behandelzone en sessie",
    "sarasin-clinic/ons-team/index.html": "Het Hairfiller-team: artsen, verpleegkundigen en ervaringen",
    "videos/index.html": "Hairfillervideo’s: behandeling, haaruitval en resultaten",
    "reviews/index.html": "Google-reviews en ervaringen bij Sarasin Clinic",
}
PURPOSE = ("Hairfiller wordt ingezet als therapeutische, herstelgerichte behandeling bij haarverlies. "
           "De behandeling is gericht op ondersteuning van de hoofdhuid en het behoud of herstel van haardichtheid. "
           "Tijdens het consult bespreken we of dit past bij jouw situatie.")
IMAGE_LABELS = {
    "/assets/source/b2e3c7927e.png": "Voor-en-nafoto van de kruin met lang bruin haar",
    "/assets/source/da7bea1536.png": "Hoofdillustratie met één gemarkeerde behandelzone",
    "/assets/source/849b45965c.png": "Hoofdillustratie met twee gemarkeerde behandelzones",
    "/assets/source/5b34bb13a8.png": "Hoofdillustratie met drie gemarkeerde behandelzones",
}


def rewrite_copy(value):
    value = NURSE.sub(lambda match: (match[1] or match[2]).capitalize() if match[0][0].isupper()
                     else (match[1] or match[2]), value)
    for original, revised in REWORDS:
        value = re.sub(re.escape(original), lambda m: revised.capitalize() if m[0][0].isupper() else revised,
                       value, flags=re.I)
    return value


def team_reviews(soup):
    heading = soup.main.select_one("h2#section-4")
    if not heading or heading.get_text(" ", strip=True) != "positieve reviews":
        return
    panel = heading.find_parent(class_="support-panel")
    if not panel:
        return
    records = []
    for divider in panel.select(".support-panel-copy > hr"):
        name = divider.find_previous_sibling("p")
        quote = divider.find_next_sibling("p")
        if name and quote:
            records.append((name.get_text(" ", strip=True), quote.get_text(" ", strip=True)))
    if not records:
        return
    section = soup.new_tag("section", id="section-2", attrs={"class": "staff-reviews", "aria-labelledby": "section-4"})
    section.append(BeautifulSoup('''
      <div class="staff-reviews-head"><div><h2 id="section-4">Ervaringen van patiënten</h2>
      <p>Lees hoe patiënten het onthaal, de uitleg en hun afspraak hebben ervaren.</p></div>
      <div class="staff-review-controls" hidden>
      <button type="button" data-review-step="-1" aria-controls="section-3" aria-label="Vorige reviews">←</button>
      <button type="button" data-review-step="1" aria-controls="section-3" aria-label="Volgende reviews">→</button>
      </div></div>
      <ul id="section-3" class="staff-review-rail" role="list" tabindex="0" aria-label="Patiëntervaringen"></ul>
      <a class="inline-link" href="/reviews/">Bekijk meer reviews</a>
    ''', "html.parser"))
    rail = section.ul
    for name, quote in records:
        card = soup.new_tag("li", attrs={"class": "staff-review-card"})
        blockquote = soup.new_tag("blockquote")
        blockquote.string = quote
        author = soup.new_tag("p", attrs={"class": "staff-review-author"})
        author.string = name
        card.extend([blockquote, author])
        rail.append(card)
    for anchor in ("section-2", "section-3"):
        old = soup.main.find(id=anchor)
        if old:
            old.decompose()
    panel.replace_with(section)
    for a in soup.main.select('.reading-contents a[href="#section-2"], .reading-contents a[href="#section-3"]'):
        a.decompose()
    if link := soup.main.select_one('.reading-contents a[href="#section-4"]'):
        link.string = "Ervaringen van patiënten"


def label_video_cards(soup):
    for card in soup.main.select(".clinic-clip"):
        link = card.select_one(".clinic-clip-play")
        caption = card.select_one("figcaption p[id]")
        if link and caption:
            link["aria-describedby"] = caption["id"]
    for index, card in enumerate(soup.main.select(".home-videos .video-preview"), 1):
        if description := card.select_one(".video-preview-description"):
            description["id"] = f"video-overzicht-{index}-beschrijving"
            card["aria-describedby"] = description["id"]


def apply_client_release(target):
    source = target.read_text(encoding="utf-8")
    soup = BeautifulSoup(source, "html.parser")
    if not soup.main or soup.main.has_attr("data-client-release"):
        return
    route = target.relative_to(ROOT).as_posix()
    if route in TITLES:
        soup.title.string = TITLES[route] + " | Sarasin Clinic"
    if route == "haarfiller-behandeling/index.html":
        if intro := soup.main.select_one(".editorial-hero .hero-intro"):
            intro.string = PURPOSE
        if description := soup.head.select_one('meta[name="description"]'):
            description["content"] = ("Lees over Hairfiller als herstelgerichte behandeling bij haarverlies, "
                                      "van het eerste consult tot opvolging en nazorg.")
    if route in {"mannen/index.html", "vrouwen/index.html"}:
        if intro := soup.main.select_one(".wf-hero .wf-lead"):
            intro.append(" Bespreek tijdens je consult of een herstelgerichte behandeling met Hairfiller bij jouw haarverlies past.")
    if route == "sarasin-clinic/ons-team/index.html":
        team_reviews(soup)

    for node in soup.main.find_all(string=True):
        if type(node) is NavigableString and node.parent.name not in {"script", "style", "blockquote"} and not node.find_parent("blockquote"):
            amended = rewrite_copy(str(node))
            if amended != node:
                node.replace_with(amended)
    for img in soup.main.select("img"):
        if img["src"] in IMAGE_LABELS:
            img["alt"] = IMAGE_LABELS[img["src"]]
        elif img.has_attr("alt"):
            img["alt"] = rewrite_copy(img["alt"])
    for description in soup.head.select('meta[name="description"][content]'):
        description["content"] = rewrite_copy(description["content"])

    label_video_cards(soup)
    rendered = str(soup)
    if rendered != source:
        soup.main["data-client-release"] = ""
        target.write_text(str(soup), encoding="utf-8")


if __name__ == "__main__":
    for page in sorted(ROOT.glob("**/index.html")):
        apply_client_release(page)
