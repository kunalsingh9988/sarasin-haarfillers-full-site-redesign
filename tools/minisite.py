"""Compose the compact review pages after the editorial build."""
from copy import deepcopy
from html import escape
from pathlib import Path
import json
import re

from bs4 import BeautifulSoup

from client_feedback import CARE
from desktop_revision import JOURNEY

ROOT = Path(__file__).resolve().parents[1]
TEAM = 'sarasin-clinic/ons-team'
STORIES = 'haarfillers/ervaringen'
CLINICS = ('sarasin-clinic/gent', 'sarasin-clinic/beveren')
BOOK = '<a class="button-primary" href="https://booking.sarasinclinic.com/appointment/locations?strict_subcategory_id=58">Plan een consult en/of behandeling</a>'


def fragment(markup):
    return BeautifulSoup(markup, 'html.parser').find()


def remove(root, selector):
    for node in root.select(selector):
        node.decompose()


def video_library(pages):
    gallery = deepcopy(pages['videos'].select_one('.home-videos'))
    gallery['class'].append('mini-library')
    grid = gallery.select_one('.video-preview-grid')
    template = grid.a
    for audience in ('mannen', 'vrouwen'):
        for clip in pages[audience].select('.wf-videos .clinic-clip'):
            link = clip.a
            if grid.find('a', href=link['href']):
                continue
            card = deepcopy(template)
            card['href'] = link['href']
            card.attrs.pop('data-youtube', None)
            card.img.replace_with(deepcopy(link.img))
            card.strong.string = clip.strong.get_text(strip=True)
            description = clip.select_one('.video-preview-description')
            card['aria-describedby'] = description['id']
            card.select_one('.video-preview-description').replace_with(deepcopy(description))
            grid.append(card)
    heading = gallery.select_one('.home-videos-heading')
    if heading.a:
        heading.a.decompose()
    heading.append(fragment('''<div class="rail-controls" hidden>
        <button type="button" aria-label="Vorige video’s"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="m15 18-6-6 6-6"/></svg></button>
        <button type="button" aria-label="Volgende video’s"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="m9 18 6-6-6-6"/></svg></button></div>'''))
    return gallery


def consultation(hero):
    journey = fragment(f'''<section class="consult-split" id="consult">
      <div class="consult-copy"><h2>Van eerste gesprek tot behandeling</h2>
      <p>Je vertelt wat je merkt. De arts onderzoekt je hoofdhuid en bespreekt je opties.
      Als het medisch passend is, kan je eerste behandeling al tijdens het consult plaatsvinden.</p>
      <div class="consult-actions">{BOOK}<a href="/haarfiller-behandeling/">Zo verloopt het traject</a></div></div>
      <figure class="consult-results"></figure></section>''')
    comparison = deepcopy(hero.select_one('.transformation-photo'))
    images = comparison.select_one('.transformation-images')
    images.append(images.img.extract())
    for i, photo in enumerate(images.select('img')):
        photo['fetchpriority'] = 'low'
        if i:
            photo['hidden'] = ''
        else:
            photo.attrs.pop('hidden', None)
    journey.figure.append(comparison)
    return journey


def homepage(main, gallery):
    hero = main.select_one('.home-hero')
    remove(hero, '.home-priority-links')
    hero.h1.string = 'Haarfillers voor mannen en vrouwen'
    hero.select_one('.hero-intro').string = (
        'Een bredere scheiding, diepere inhammen of een dunnere kruin? '
        'Onze artsen bekijken samen met jou wat er aan de hand is en of haarfillers bij je passen.')
    prices = main.select_one('.home-prices')
    prices.p.string = 'Dezelfde prijzen voor mannen en vrouwen. Een traject start met minstens drie behandelingen.'
    reading = main.select_one('.blog-preview')
    reading.h2.string = 'Wat merk jij aan je haar?'
    for card in reading.select('.blog-card'):
        remove(card, 'small, p, span')
    journey = consultation(hero)
    blocks = [hero.extract(), prices.extract(), deepcopy(gallery), reading.extract(), journey]
    main.clear()
    main.extend(blocks)


def reviews(main, pages):
    rail = main.select_one('.staff-reviews').extract()
    for quote in pages[STORIES].select('.inline-experiences .staff-review-card'):
        rail.ul.append(deepcopy(quote))
    main.clear()
    main.append(fragment('''<section class="mini-intro"><h1>Ervaringen met haarfillers</h1>
        <p>Lees hoe patiënten hun consult, behandeling en nazorg bij Sarasin Clinic ervaren.</p></section>'''))
    main.select_one('.mini-intro').append(rail)
    locations = fragment('<section class="mini-locations"><h2>Google-reviews per locatie</h2><div></div></section>')
    for route in CLINICS:
        panel = pages[route].select_one('.local-map-panel')
        place = pages[route].select_one('.location-details h3').get_text(strip=True)
        card = fragment(f'<article><h3>{place}</h3></article>')
        card.append(deepcopy(panel.iframe))
        link = deepcopy(panel.select_one('a.inline-link'))
        link.string = 'Lees de reviews op Google'
        card.append(link)
        locations.div.append(card)
    main.append(locations)
    main.append(fragment(f'<section class="mini-band"><h2>Bespreek je haarverlies met een arts</h2>{BOOK}</section>'))


def clinic(main, team):
    places = main.select_one('.places-module').extract()
    doctors = deepcopy(team.select_one('.team-doctor-panel'))
    doctors.h2.string = 'Ons team'
    main.clear()
    main.append(fragment(f'''<section class="mini-band"><div><h1>Over Sarasin Clinic</h1>
      <p>Bij Sarasin Clinic voeren ervaren artsen de haarfillerbehandelingen uit.
      Tijdens een consult onderzoekt ons team je hoofdhuid en bespreken we wat bij je past.</p></div>{BOOK}</section>'''))
    for card in doctors.select('article.doctor-profile'):
        if 'Toma' in card.get_text():
            card.decompose()
    main.extend([places, doctors])


def location(main):
    details = main.select_one('.location-module').extract()
    panel = main.select_one('.local-map-panel').extract()
    details.h2.name = 'h1'
    gallery = details.select_one('.beveren-gallery')
    if gallery:
        photos = fragment('<div class="location-photos"></div>')
        photos.extend([image.extract() for image in gallery.select('img')[:2]])
        layout = details.select_one('.location-layout')
        layout['class'] = ['location-layout']
        layout.insert(0, photos)
        gallery.decompose()
    remove(details, '.section-kicker, .inline-link')
    remove(panel, '.local-hours-note, address')
    panel.h2.string = 'Route en openingsdagen'
    remove(panel, '.local-hours-block h3')
    panel.select_one('.local-actions .inline-link').string = 'Google-reviews'
    details.select_one('.location-details h3').decompose()
    main.clear()
    main.extend([details, panel])


def compose(pages):
    gallery = video_library(pages)
    homepage(pages[''].main, gallery)
    reviews(pages['reviews'].main, pages)
    clinic(pages['sarasin-clinic'].main, pages[TEAM])
    for route in CLINICS:
        location(pages[route].main)
    for route in ('mannen', 'vrouwen'):
        main = pages[route].main
        videos = deepcopy(gallery)
        videos['id'] = 'behandelvideos'
        main.select_one('.wf-videos').replace_with(videos)
        remove(main, '.wf-longevity, .wf-related, .audience-reading, .wf-sticky, .wf-breadcrumb, .audience-fact-pair, .wf-kicker')
    results = pages['voor-en-na'].main
    remove(results, '.wf-sticky, .result-aftercare-note, #section-7, .wf-breadcrumb')
    results.select_one('.result-library > p').string = 'Open een foto om de resultaten van dichtbij te bekijken.'
    results.select_one('#section-3').replace_with(deepcopy(gallery))
    # Alternate women and men in both result banners.
    photos = pages[''].select('.home-transformation .transformation-images img')
    for old, new in zip(results.select('.transformation-images img'), [photos[1], photos[0], photos[2]]):
        replacement = deepcopy(new)
        replacement.attrs.pop('hidden', None)
        if old.has_attr('hidden'):
            replacement['hidden'] = ''
        old.replace_with(replacement)
    guide = pages['haarfiller-behandeling'].main
    remove(guide, '.hair-shop, .hair-guide-jumps, .client-care-grid .clinic-video-gallery')
    guide.select_one('.local-faq').replace_with(fragment('''<section class="mini-band mini-band--locations">
      <div class="mini-band-copy"><h2>Waar kan ik een haarfillerbehandeling krijgen?</h2>
      <p>Je bent welkom bij Sarasin Clinic in Sint-Martens-Latem en in Beveren. Tijdens een gratis consult bekijken we samen wat voor jou passend is.</p>
      <div class="mini-actions"><a class="button-primary" href="/sarasin-clinic/gent/">Sint-Martens-Latem</a>
      <a class="button-primary" href="/sarasin-clinic/beveren/">Beveren</a></div></div>
      <div class="mini-band-media">
      <a class="mini-band-place" href="/sarasin-clinic/gent/"><img alt="Buitengevel van Sarasin Clinic Sint-Martens-Latem" decoding="async" loading="lazy" src="/assets/clinic-media/gent-exterieur.webp"/><span>Sint-Martens-Latem</span></a>
      <a class="mini-band-place" href="/sarasin-clinic/beveren/"><img alt="Buitengevel van Sarasin Clinic Beveren" decoding="async" loading="lazy" src="/assets/clinic-media/beveren-gevel.webp"/><span>Beveren</span></a>
      </div></section>'''))
    remove(guide, '.closing, .guide-topic-section')
    guide.select_one('.client-aftercare').insert_after(deepcopy(gallery))
    prices = pages['prijzen'].main
    prices.select_one('.price-page-heading p').string = (
        'De prijs per sessie is gelijk voor mannen en vrouwen. '
        'Bij de start van een behandeltraject zijn minimaal drie behandelingen nodig.')
    remove(prices, '.pricing-kicker')
    prices.select_one('.pricing-media').replace_with(deepcopy(gallery))
    overview = pages['videos'].main
    remove(overview, '.hero, .scope-jumps, .next-steps')
    remove(gallery, '.home-videos-heading a, .rail-controls')
    gallery.h2.name = 'h1'
    overview.select_one('.home-videos').replace_with(gallery)
    archive = fragment('<details class="mini-archive" id="pagina-informatie"><summary>Meer video’s op YouTube</summary></details>')
    seen = {card['data-youtube'] for card in gallery.select('[data-youtube]')}
    for link in overview.select('.article-shell a[href*="youtube.com/embed/"]'):
        video_id = link['href'].split('/embed/')[1].split('?')[0]
        if video_id not in seen:
            seen.add(video_id)
            link['href'] = 'https://www.youtube.com/watch?v=' + video_id
            archive.append(link.extract())
    overview.select_one('.article-shell').replace_with(archive)
    for route in ('haarfillers-gent', 'haarfillers-antwerpen'):
        remove(pages[route], '.local-hours-note')


GUIDE = "/haarfiller-behandeling/"
PREPARATION = ("Kom met een schone hoofdhuid, zonder gel, haarlak of haarvezels. "
               "Ons team bespreekt vóór de behandeling eventuele allergieën en gezondheidsinformatie met je.")
FOLLICLE_SCOPE = ("Hairfiller is bedoeld voor zones met bestaande, levensvatbare haarzakjes. "
                  "Een haarzakje dat blijvend is vernietigd, kan Hairfiller niet herstellen.")


def latest_client_pass(pages):
    home_dots = pages[''].select_one('.home-hero .transformation-dots')
    if home_dots and not home_dots.button:
        home_dots.attrs.pop('aria-hidden', None)
        home_dots.attrs.update(role='group', **{'aria-label': 'Kies een voor-en-naresultaat'})
        for index, dot in enumerate(home_dots.select('.transformation-dot'), 1):
            dot.name = 'button'
            dot.attrs.update(type='button', **{'aria-label': f'Resultaat {index}',
                                               'aria-pressed': 'true' if index == 1 else 'false'})

    guide = pages['haarfiller-behandeling']
    if scope := guide.select_one('.hair-suitability .hair-feedback-copy > p'):
        scope.string = FOLLICLE_SCOPE
    price_location = pages['prijzen'].main.select_one('.local-faq')
    if price_location:
        price_location.replace_with(fragment('''<section class="pricing-clinic-links" aria-labelledby="pricing-clinic-title">
          <h2 id="pricing-clinic-title">Waar kan ik een Hairfillerbehandeling krijgen?</h2>
          <ul><li><a class="inline-link" href="/sarasin-clinic/gent/">Sint-Martens-Latem (Gent)</a></li>
          <li><a class="inline-link" href="/sarasin-clinic/beveren/">Beveren (Antwerpen)</a></li></ul>
        </section>'''))

    icons = ('droplets', 'zap', 'sun', 'calendar-sync')
    cards = ''.join(
        f'<div class="care-card"><span class="care-icon" aria-hidden="true">'
        f'<svg class="ui-icon" focusable="false"><use href="/assets/lucide.svg#{icon}"></use></svg></span>'
        f'<h3>{escape(title)}</h3><p>{escape(copy)}</p></div>'
        for (title, copy), icon in zip(CARE, icons)
    )
    for route in ('mannen', 'vrouwen'):
        page = pages[route]
        if care := page.select_one('.wf-care-grid'):
            care.replace_with(fragment(f'''<div class="audience-care">
                <div class="audience-care-before"><h3>Voor je behandeling</h3><p>{PREPARATION}</p></div>
                <div class="care-grid">{cards}</div></div>'''))
            if more := page.select_one('.wf-care .wf-small a'):
                more['href'] = GUIDE + '#haarfiller-traject'
                more.find(string=True).replace_with('Bekijk het behandeltraject ')
        panel = page.select_one('.hair-topic-panel')
        if not panel:
            continue
        if topic_intro := panel.select_one('.hair-topic-copy p'):
            topic_intro.string = 'Open een onderwerp voor uitleg over haaruitval en Hairfiller.'
        for detail in panel.select('details'):
            if detail.summary.get_text(strip=True) != 'Jouw behandeltraject':
                continue
            steps = [copy for _, _, copy in JOURNEY]
            steps[-1] = steps[-1].split(' Voor vrouwen')[0] if route == 'mannen' else (
                'Voor vrouwen kunnen één of twee onderhoudssessies per jaar voldoende zijn.'
            )
            items = ''.join(f'<li><strong>{title}</strong> {escape(copy)}</li>'
                            for (_, title, _), copy in zip(JOURNEY, steps))
            detail.replace_with(fragment(f'<section class="hair-topic-journey"><h3>Jouw behandeltraject</h3>'
                                         f'<ol>{items}</ol></section>'))


def build_minisite():
    routes = ['', 'mannen', 'vrouwen', 'voor-en-na', 'prijzen', 'haarfiller-behandeling',
              'reviews', 'sarasin-clinic', TEAM, STORIES, *CLINICS, 'videos',
              'haarfillers-gent', 'haarfillers-antwerpen']
    pages = {r: BeautifulSoup((ROOT / r / 'index.html').read_text(), 'html.parser') for r in routes}
    if pages[''].select_one('.mini-library'):
        # A library-only rebuild propagates new cards from the overview.
        source = pages['videos'].select_one('.video-preview-grid')
        for page in pages.values():
            target = page.select_one('.mini-library .video-preview-grid')
            if target and target is not source:
                target.replace_with(deepcopy(source))
    else:
        compose(pages)
        for route, page in pages.items():
            if route in (TEAM, STORIES):
                continue
            page.head.append(fragment('<link rel="stylesheet" href="/assets/minisite.css">'))
            page.main['class'] = [*page.main.get('class', []), 'mini']
            for data in page.select('script[type="application/ld+json"]'):
                obj = json.loads(data.string)
                if isinstance(obj, dict) and obj.get('@type') == 'WebPage':
                    obj['name'] = page.h1.get_text(' ', strip=True)
                    data.string = json.dumps(obj, ensure_ascii=False)
    latest_client_pass(pages)
    for route, page in pages.items():
        if route not in (TEAM, STORIES):
            (ROOT / route / 'index.html').write_text(str(page))
    for file in ROOT.rglob('index.html'):
        old = file.read_text()
        new = old.replace('/#home-treatment-title', '/#consult')
        new = new.replace('href="/sarasin-clinic/ons-team/"', 'href="/sarasin-clinic/#haarfiller-artsen"')
        new = new.replace('href="/haarfillers/ervaringen/"', 'href="/reviews/"')
        new = re.sub(r'<li><a href="/reviews/">Hair filler ervaringen:[^<]+</a></li>', '', new)
        if new != old:
            file.write_text(new)
    sitemap = ROOT / 'sitemap.xml'
    xml = sitemap.read_text()
    for route in (STORIES, TEAM):
        xml = re.sub(r'\s*<url>\s*<loc>[^<]+/' + route + r'/</loc>.*?</url>', '', xml, flags=re.S)
    sitemap.write_text(xml)


if __name__ == '__main__':
    build_minisite()
