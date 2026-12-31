"""Apply the approved Hairfiller roster to the clinic page and portrait strips."""
from copy import deepcopy

from bs4 import BeautifulSoup

TEAM_URL = "https://sarasinclinic.com/over-ons/team/"
PORTRAITS = "/assets/clinic-media/"
DEPARTED = ("dr-hauspy.png", "lisse.png")


def fragment(html):
    return BeautifulSoup(html, "html.parser").find()


def profile(name, role, photo, url=TEAM_URL, number=None):
    registration = f"<p>RIZIV-nummer <span>{number}</span></p>" if number else ""
    return fragment(
        f'<article class="doctor-profile"><img src="{PORTRAITS}{photo}" alt="" '
        f'loading="lazy" decoding="async" width="400" height="400">'
        f'<div><h3>{name}</h3><p>{role}</p>{registration}'
        f'<a class="inline-link" href="{url}">Profiel bij Sarasin Clinic</a></div></article>'
    )


def apply_team_roster(root):
    routes = ("sarasin-clinic", "sarasin-clinic/ons-team", "mannen", "vrouwen")
    paths = {route: root / route / "index.html" for route in routes}
    sources = {route: path.read_text() for route, path in paths.items()}
    pages = {route: BeautifulSoup(html, "html.parser") for route, html in sources.items()}
    clinic = pages["sarasin-clinic"]
    section = clinic.select_one(".team-doctor-panel")
    doctors = section.select_one(":scope > .doctor-profiles")
    if not doctors.select_one('img[src$="dr-kenis.jpg"]'):
        magnus = section.select_one('.doctor-profile:has(img[src$="dr-magnus.png"])')
        magnus.select_one("h3 + p").string = "Arts · Hairfiller · Esthetische behandelingen"
        doctors.append(magnus.extract())
        doctors.append(profile("Dr. Kenis", "Arts · Sarasin Clinic", "dr-kenis.jpg"))
        doctors.append(profile("Dr. Toma", "Arts · Hairfiller · Beveren", "dr-toma.webp",
                               TEAM_URL + "dr-toma/", "1-39806-68-000"))
    nurses = section.select_one('.clinic-specialists:has(img[src$="nurse-hayat.png"])')
    nurses.h3.string = "Hairfiller-verpleegkundigen en therapeuten"
    if not nurses.select_one('img[src$="karen.webp"]'):
        nurses.select_one(".doctor-profiles").insert(0, fragment(
            '<article class="doctor-profile"><img src="/assets/women/karen.webp" alt="" '
            'loading="lazy" decoding="async" width="400" height="400"><div><h3>Karen Sarasin</h3>'
            '<p>Esthetisch verpleegkundige · Hairfiller</p>'
            '<a class="inline-link" href="/auteurs/karen-sarasin/">Meer over Karen Sarasin</a></div></article>'
        ))
    for file in DEPARTED:
        for card in section.select(f'.doctor-profile:has(img[src$="{file}"])'):
            card.decompose()
    doctors_only = section.select_one('.clinic-specialists:has(img[src$="dr-doornaert.jpeg"])')
    nurses.insert_after(doctors_only.extract())

    team = pages["sarasin-clinic/ons-team"]
    team.select_one(".team-doctor-panel").replace_with(deepcopy(section))
    roster_cards = doctors.select(".doctor-profile") + nurses.select(".doctor-profile")
    for page in pages.values():
        for strip in page.select(".current-team-portraits"):
            strip.clear()
            strip["aria-label"] = "Het Hairfiller-team van Sarasin Clinic"
            for card in roster_cards:
                photo = deepcopy(card.img)
                photo["alt"] = card.h3.get_text(" ", strip=True)
                strip.append(photo)
    for route, page in pages.items():
        updated = str(page)
        if updated != sources[route]:
            paths[route].write_text(updated)
