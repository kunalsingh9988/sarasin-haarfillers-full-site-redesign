"""Compose the dedicated results page and put article navigation above the text."""

from html import escape
from pathlib import Path

from bs4 import BeautifulSoup

from women_page import render_comparison_gallery

ROOT = Path(__file__).resolve().parents[1]
FEATURED = (
    ("59c9b97482.jpg", 800, 693, "Middenscheiding bij lang bruin haar voor en na Hairfiller"),
    ("8905a3cd60.jpg", 800, 653, "Kruin met kort bruin haar voor en na Hairfiller"),
    ("fe5b164a47.jpg", 800, 800, "Bovenkant van het hoofd bij lichtblond haar voor en na Hairfiller"),
)


def icon(name, classes=""):
    return (f'<svg class="ui-icon {classes}" aria-hidden="true" focusable="false">'
            f'<use href="/assets/lucide.svg#{name}"></use></svg>')


def fragment(markup):
    return BeautifulSoup(markup, "html.parser")


def results_page(soup):
    main = soup.main
    book = main.select_one(".hero-actions .button-primary")["href"]
    photos = {}
    featured_paths = {f"/assets/source/{file}" for file, *_ in FEATURED}
    for img in main.select(".results-module img, .source-results-gallery img"):
        src = img["src"]
        if src not in featured_paths:
            photos.setdefault(src, img)

    featured = [
        fragment(f'<img src="/assets/source/{file}" width="{width}" height="{height}" alt="{escape(alt)}">').img
        for file, width, height, alt in FEATURED
    ]
    compare = render_comparison_gallery(
        featured, "Vergelijk voor en na.", icon, section_id="nieuwe-resultaten",
        action=f'<a class="wf-link" href="#pagina-informatie">Bekijk de volledige galerij {icon("arrow-right")}</a>',
    )

    tiles = "".join(
        f'<a href="{escape(src)}"><img src="{escape(src)}" alt="{escape(img.get("alt", "Voor en na Hairfiller"))}"'
        f' loading="lazy" decoding="async"></a>'
        for src, img in photos.items()
    )
    media_links = []
    media_heading = main.find(id="section-2")
    if media_heading:
        for link, label in zip(media_heading.parent.select("a[href]"), ("Lees het artikel in Blik", "Lees het artikel in Nina")):
            media_links.append(f'<a class="wf-link" href="{escape(link["href"])}">{label} {icon("arrow-up-right")}</a>')
    video_heading = main.find(id="section-3")
    if video_heading and (video := video_heading.parent.select_one('a[href*="youtube.com/"]')):
        media_links.append(f'<a class="wf-link" href="{escape(video["href"])}">Bekijk het fragment met Peter Vanlaet {icon("arrow-up-right")}</a>')
    press = "".join(media_links)

    main.clear()
    main["class"] = ["women-feature", "results-feature"]
    main.append(fragment(f'''
      <section class="wf-hero wf-wrap" aria-labelledby="wf-title">
        <div class="wf-hero-copy">
          <nav class="wf-breadcrumb" aria-label="Broodkruimelpad"><a href="/">Home</a><span aria-hidden="true">/</span><span aria-current="page">Resultaten</span></nav>
          <h1 id="wf-title">Hairfiller voor en na.</h1>
          <p class="wf-lead">Bekijk foto’s van Sarasin Clinic en vergelijk dezelfde haarlijn, kruin of haarscheiding vóór en na een behandeling.</p>
          <div class="wf-actions"><a class="button-primary wf-book" href="#nieuwe-resultaten">Vergelijk resultaten {icon("arrow-right")}</a>
          <a class="wf-link" href="{escape(book)}">Plan een haarconsult {icon("arrow-up-right")}</a></div>
        </div>
        <figure class="wf-photo wf-photo--hero result-hero-photo">
          <img src="/assets/source/b98700dcc8.jpg" alt="Voor en na Hairfiller bij Sarasin Clinic" fetchpriority="high" decoding="async">
          <figcaption>Voor en na bij Sarasin Clinic. Resultaten verschillen per persoon.</figcaption>
        </figure>
      </section>
      <nav class="wf-sticky result-jumps" aria-label="Direct naar"><div class="wf-wrap">
        <a href="#nieuwe-resultaten">Vergelijken</a><a href="#pagina-informatie">Galerij</a>
        <a href="#section-3">Video’s</a><a href="#section-4">Consult</a>
      </div></nav>
      {compare}
      <section class="wf-section wf-wrap result-library" id="pagina-informatie">
        <h2 id="section-1">Meer voor-en-nafoto’s</h2>
        <p>Open een foto om die op groot formaat te bekijken.</p>
        <details class="wf-disclosure">
          <summary><span>Bekijk alle {len(photos)} foto’s</span>{icon("plus", "wf-expand")}{icon("minus", "wf-collapse")}</summary>
          <div class="result-photo-grid">{tiles}</div>
        </details>
      </section>
      <section class="wf-section wf-science" id="section-3">
        <div class="wf-wrap wf-split result-video-section">
          <figure class="wf-photo"><img src="/assets/clinic-media/haarfiller-haarlijn-en-kruin-poster.webp" alt="Haarlijn en kruin tijdens een Hairfillerbehandeling" loading="lazy" decoding="async"></figure>
          <div><h2>Bekijk de behandeling in beeld</h2><p class="wf-lead">In de videobibliotheek vind je korte uitleg over de behandeling en voorbeelden van resultaten.</p>
            <a class="wf-link" href="/videos/">Bekijk de video’s {icon("arrow-right")}</a>
            <details class="wf-disclosure" id="section-2"><summary><span>Sarasin Clinic in de media</span>{icon("plus", "wf-expand")}{icon("minus", "wf-collapse")}</summary>
              <div class="wf-disclosure-body result-press">{press}</div></details>
          </div>
        </div>
      </section>
      <section class="wf-section wf-wrap" id="section-7">
        <h2>Verder kijken</h2>
        <ul class="wf-benefit-list results-related" role="list">
          <li><a href="/mannen/">Resultaten bij mannen {icon("arrow-right")}</a></li>
          <li><a href="/vrouwen/">Resultaten bij vrouwen {icon("arrow-right")}</a></li>
          <li><a href="/prijzen/">Prijzen per zone {icon("arrow-right")}</a></li>
          <li id="section-5"><a id="section-6" href="/reviews/">Ervaringen en reviews {icon("arrow-right")}</a></li>
        </ul>
      </section>
      <section class="wf-closing" id="section-4">
        <div class="wf-closing-copy"><h2>Wat past bij jouw situatie?</h2>
          <p>Tijdens een gratis consult bekijken we je hoofdhuid en bespreken we wat je van een behandeling kunt verwachten.</p>
          <a class="button-primary wf-book" href="{escape(book)}">Plan een haarconsult {icon("arrow-up-right")}</a>
        </div>
        <figure class="wf-photo wf-photo--closing"><img src="/assets/beveren-waiting.webp" alt="Wachtruimte van Sarasin Clinic Beveren" loading="lazy" decoding="async"></figure>
      </section>
    '''))
    soup.head.append(soup.new_tag("link", rel="stylesheet", href="/assets/women.css"))
    soup.head.append(soup.new_tag("script", src="/assets/women.js", defer=True))


def migrate_article(soup, flow):
    flow["class"] = ["reading-flow" if cls == "article-grid" else cls for cls in flow["class"]]
    aside = flow.select_one(":scope > .article-aside")
    if not aside:
        return
    navigation = aside.nav.extract()
    contents = fragment('<details class="reading-contents"><summary>Op deze pagina</summary></details>').details
    contents.append(navigation)
    aside.decompose()
    flow.insert_before(contents)


def apply_editorial_pages(target):
    source = target.read_text(encoding="utf-8")
    is_results = target == ROOT / "voor-en-na/index.html"
    if not is_results and "article-grid" not in source:
        return
    soup = fragment(source)
    if is_results:
        if soup.select_one(".results-feature"):
            return
        results_page(soup)
    else:
        flows = soup.select("main .article-shell .article-grid")
        if not flows:
            return
        for flow in flows:
            migrate_article(soup, flow)
    target.write_text(str(soup), encoding="utf-8")


if __name__ == "__main__":
    for page in sorted(ROOT.glob("**/index.html")):
        apply_editorial_pages(page)
