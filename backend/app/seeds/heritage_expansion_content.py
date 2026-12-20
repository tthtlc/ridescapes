"""Heritage route expansion: twenty sourced, slow-riding routes across Singapore.

This module is hand-authored content. Route geometry and sections are generated
separately by ``scripts/build_heritage_expansion.py`` and stored in
``heritage_expansion_routes.py`` so the seed path never needs network access.

Each stop follows the existing heritage contract: factual content is separated
from editorial interpretation and every historical statement has a source.
The routes are demo fixtures, not official trails, and their lines have not been
field verified.
"""

from __future__ import annotations

from typing import Any

ACCESSED = "2026-11-23"
ACCESSED_CITATION = "Accessed 23 Nov 2026."


def _wiki(title: str, url: str, supports: str, *, primary: bool = True) -> dict[str, Any]:
    return {
        "title": title,
        "publisher": "Wikipedia",
        "url": url,
        "citation": f"Wikipedia, '{title}'. {ACCESSED_CITATION}",
        "supports_claim": supports,
        "is_primary": primary,
    }


def _nparks(title: str, slug: str, supports: str) -> dict[str, Any]:
    return {
        "title": title,
        "publisher": "National Parks Board (NParks)",
        "url": f"https://www.nparks.gov.sg/visit/parks/park-detail/{slug}",
        "citation": f"National Parks Board, '{title}'. {ACCESSED_CITATION}",
        "supports_claim": supports,
        "is_primary": True,
    }


def _stop(
    slug: str,
    title: str,
    location: list[float],
    themes: list[str],
    summary: str,
    short: str,
    long: str,
    facts: str,
    editorial: str,
    hours: str,
    admission: str,
    access: str,
    bike: str,
    sources: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "slug": slug,
        "title": title,
        "location": location,
        "themes": themes,
        "summary": summary,
        "short_text": short,
        "long_text": long,
        "factual_content": facts,
        "editorial_interpretation": editorial,
        "languages": ["en"],
        "opening_hours": {"note": hours},
        "admission_notes": admission,
        "accessibility_notes": access,
        "bicycle_parking_notes": bike,
        "sources": sources,
    }


def _route(
    slug: str,
    title: str,
    area_label: str,
    themes: list[str],
    summary: str,
    description: str,
    stops: list[dict[str, Any]],
    *,
    is_loop: bool = True,
) -> dict[str, Any]:
    return {
        "slug": slug,
        "title": title,
        "area_label": area_label,
        "themes": themes,
        "summary": summary,
        "description": description,
        "is_loop": is_loop,
        "stops": stops,
    }


HERITAGE_EXPANSION_ROUTES = [
    _route(
        "kampong-glam-palaces-mosques-arab-street",
        "Kampong Glam: Palaces, Mosques and Arab Street",
        "Kampong Glam",
        ["architecture", "cultural-landmarks", "neighbourhood-history"],
        "A compact loop through the old Malay palace quarter, its congregational mosque and the shophouse streets around Arab Street.",
        (
            "Start at Sultan Mosque, continue to the former Istana Kampong Glam and finish at Hajjah Fatimah Mosque. "
            "The loop uses busy shared streets: ride at walking pace, dismount in Bussorah Street and Arab Street when "
            "the crowds are thick, and park only in marked racks. The line is a demo fixture and has not been field verified."
        ),
        [
            _stop(
                "sultan-mosque-kampong-glam",
                "Sultan Mosque",
                [103.8590, 1.3022],
                ["architecture", "cultural-landmarks"],
                "Singapore's best-known mosque, rebuilt in its present form in 1932 at the heart of Kampong Glam.",
                "First built in 1826, Sultan Mosque was rebuilt in 1932 with its distinctive onion domes. It remains an active place of worship and the landmark of Kampong Glam.",
                (
                    "Sultan Mosque traces its origins to 1826, when a mosque was built beside the palace of Sultan Hussein Shah. "
                    "The present building was completed in 1932 to a design by Denis Santry of Swan & Maclaren, with large "
                    "onion domes and a prayer hall that can hold thousands of worshippers.\n"
                    "The mosque is a national monument and remains an active congregational mosque. Visitors should dress "
                    "respectfully, avoid prayer times and check the mosque's own visitor guidance before entering."
                ),
                "First mosque on the site built in 1826; current building completed in 1932, designed by Denis Santry of Swan & Maclaren; gazetted a national monument in 1975; remains an active congregational mosque.",
                "The mosque anchors Kampong Glam's identity as a historic Malay-Muslim quarter. Read it together with the Malay Heritage Centre a short ride away.",
                "Visitors are welcome outside prayer times; check the notices at the entrance.",
                "Free entry; donations welcome.",
                "Main entrances have steps; ask staff about step-free access.",
                "Use public racks along Bussorah Street; do not block shophouse walkways.",
                [
                    _wiki(
                        "Sultan Mosque",
                        "https://en.wikipedia.org/wiki/Sultan_Mosque,_Singapore",
                        "Foundation date, 1932 rebuilding, architect, national-monument status and active use.",
                    )
                ],
            ),
            _stop(
                "malay-heritage-centre-kampong-glam",
                "Malay Heritage Centre (Istana Kampong Glam)",
                [103.8603, 1.3022],
                ["architecture", "cultural-landmarks", "local-communities"],
                "The former Istana Kampong Glam tells the story of Malay Singapore through a palace turned museum.",
                "Istana Kampong Glam, once the residence of Sultan Hussein Shah's family, now houses the Malay Heritage Centre. Its galleries cover Malay migration, trade and cultural life.",
                (
                    "Istana Kampong Glam was built in the early nineteenth century for the family of Sultan Hussein Shah, "
                    "who ceded Singapore to the British in 1819. The present palace was reconstructed in stages and later "
                    "served as a residential compound before being restored.\n"
                    "Since 2005 it has housed the Malay Heritage Centre, with exhibitions on Malay communities, maritime "
                    "trade and cultural traditions. The compound and the lanes around it form part of the Kampong Glam "
                    "conservation area."
                ),
                "Palace associated with Sultan Hussein Shah's family; restored and opened as the Malay Heritage Centre in 2005; national monument; located within the Kampong Glam conservation area.",
                "The centre supplies the political and cultural context that the mosque alone cannot. Give it more time than a photo stop.",
                "Galleries usually open Tuesday to Sunday; check the museum's current hours before visiting.",
                "Check current ticketing and free-entry periods.",
                "Lifts and level access are available in the main building; check gallery closures.",
                "Use public racks near Sultan Gate; dismount in the pedestrian lanes.",
                [
                    _wiki(
                        "Malay Heritage Centre",
                        "https://en.wikipedia.org/wiki/Malay_Heritage_Centre",
                        "Palace history, restoration, museum opening and conservation-area context.",
                    )
                ],
            ),
            _stop(
                "hajjah-fatimah-mosque",
                "Hajjah Fatimah Mosque",
                [103.8629, 1.3028],
                ["architecture", "cultural-landmarks"],
                "A mid-nineteenth-century mosque with a famously leaning minaret, built at the initiative of a Malay businesswoman.",
                "Hajjah Fatimah Mosque was built in the 1840s on land associated with a Malaccan-born businesswoman. Its leaning minaret and mixed design make it one of Beach Road's most distinctive landmarks.",
                (
                    "Hajjah Fatimah, a widow and trader, commissioned the mosque on Beach Road in the 1840s. The building "
                    "combines Malay, Islamic and European elements, including a minaret that leans slightly from the vertical.\n"
                    "It was gazetted a national monument in 1973 and remains an active mosque. The surrounding kampong has "
                    "largely given way to later development, but the mosque still marks the old shoreline route of Beach Road."
                ),
                "Built in the 1840s at the initiative of Hajjah Fatimah, a Malaccan-born businesswoman; gazetted a national monument in 1973; active mosque; noted for its leaning minaret and mixed architectural influences.",
                "The mosque shows how trade and migration shaped the religious landscape beyond the immediate palace quarter.",
                "Open to worshippers; visitors should check with staff and avoid prayer times.",
                "Free entry; donations welcome.",
                "Street-level entrance; ask staff about step-free access.",
                "Park at public racks along Beach Road or Jalan Sultan; do not block the entrance.",
                [
                    _wiki(
                        "Hajjah Fatimah Mosque",
                        "https://en.wikipedia.org/wiki/Hajjah_Fatimah_Mosque",
                        "Founding story, architectural influences, leaning minaret and national-monument status.",
                    )
                ],
            ),
        ],
    ),
    _route(
        "little-india-temples-shophouse-streets",
        "Little India: Temples and Shophouse Streets",
        "Little India",
        ["architecture", "cultural-landmarks", "local-communities"],
        "A short loop through Little India's temple, market and painted shophouse lanes.",
        (
            "This route links Sri Veeramakaliamman Temple, Tekka Centre and the House of Tan Teng Niah. "
            "Serangoon Road is busy with buses, deliveries and pedestrians: walk the bicycle through the market "
            "frontages and use the marked crossings. The line is a demo fixture and has not been field verified."
        ),
        [
            _stop(
                "sri-veeramakaliamman-temple",
                "Sri Veeramakaliamman Temple",
                [103.85249, 1.30787],
                ["architecture", "cultural-landmarks"],
                "One of Singapore's oldest Hindu temples, with a shrine dating from 1855 and a temple built in 1881.",
                "Sri Veeramakaliamman Temple began as a shrine in 1855 and was built as a temple by Bengali labourers in 1881. It is dedicated to the goddess Kali and remains a landmark of Little India.",
                (
                    "Sri Veeramakaliamman Temple began as a shrine dedicated to the goddesses Kali and Parvati in 1855. "
                    "A temple was built on the site by Bengali labourers in 1881, and the building has been enlarged and "
                    "rebuilt over time.\n"
                    "It is one of Singapore's oldest Hindu temples and remains active. Visitors may enter outside worship "
                    "hours if dressed respectfully; shoes are removed before entering."
                ),
                "Shrine founded in 1855; temple built by Bengali labourers in 1881; dedicated to Kali and Parvati; one of Singapore's oldest Hindu temples; enlarged and rebuilt over time.",
                "The temple is a living community institution, not only a monument. Keep voices low and follow the temple's own visitor rules.",
                "Open to visitors outside worship hours; check notices at the entrance.",
                "Free entry.",
                "Street-level entrance with steps; remove shoes before entering.",
                "Park at public racks along Serangoon Road; do not block the temple entrance.",
                [
                    _wiki(
                        "Sri Veeramakaliamman Temple",
                        "https://en.wikipedia.org/wiki/Sri_Veeramakaliamman_Temple",
                        "Foundation, dedication, reconstruction and role in Little India.",
                    )
                ],
            ),
            _stop(
                "tekka-centre-little-india",
                "Tekka Centre",
                [103.8508, 1.3062],
                ["local-communities", "neighbourhood-history"],
                "A wet market, food centre and shop complex that has served Little India since the colonial era.",
                "Tekka Centre combines a wet market, hawker food and small shops. Its name comes from the Hokkien pronunciation of the area, and the market has been a daily meeting point for generations.",
                (
                    "Tekka Centre occupies the site of the old Kandang Kerbau market, which was built in the early "
                    "twentieth century to serve the growing Indian and Chinese communities around Serangoon Road. The "
                    "present complex opened in the 1980s and combines a wet market, food centre and shops.\n"
                    "The market is a working place: keep the walkways clear, park bicycles away from stall frontages and "
                    "avoid photographing vendors or customers without consent."
                ),
                "Site of the early twentieth-century Kandang Kerbau market; current market, food centre and shop complex opened in the 1980s; continues as a daily market and hawker centre.",
                "The market is the best place on this route to see Little India as a working neighbourhood rather than a visitor backdrop.",
                "Market and food centre hours vary by stall; mornings are busiest.",
                "Free entry; pay individual vendors.",
                "Level access from the surrounding streets; lifts serve the upper levels.",
                "Use the public racks behind the market; do not park along the loading bays.",
                [
                    _wiki(
                        "Tekka Centre",
                        "https://en.wikipedia.org/wiki/Tekka_Centre",
                        "Market origins, current complex and uses.",
                    )
                ],
            ),
            _stop(
                "house-of-tan-teng-niah",
                "House of Tan Teng Niah",
                [103.85095, 1.30707],
                ["architecture", "neighbourhood-history"],
                "The last surviving Chinese villa in Little India, now known for its brightly painted facade.",
                "Built around 1900, the House of Tan Teng Niah is the last surviving Chinese villa in Little India. Its restored colours make it one of the district's most photographed buildings.",
                (
                    "The House of Tan Teng Niah was built around 1900 for Tan Teng Niah, a Chinese businessman with "
                    "interests in the area. It is the last surviving Chinese villa in Little India, a district more often "
                    "associated with Indian and Malay communities.\n"
                    "The building was restored and painted in vivid colours in the 1990s. It is a private commercial "
                    "building, so view it from the street and do not enter without permission."
                ),
                "Built around 1900 for Chinese businessman Tan Teng Niah; last surviving Chinese villa in Little India; restored and repainted in the 1990s; now a private commercial building.",
                "The villa is a reminder that Little India was always mixed. Its survival is as much about changing land use as about architectural merit.",
                "Exterior view only; respect the building's current occupants.",
                "No entry; free to view from the street.",
                "View from the level street; the lane has a narrow footway.",
                "Dismount and walk through the lane; do not block the shophouse frontage.",
                [
                    _wiki(
                        "House of Tan Teng Niah",
                        "https://en.wikipedia.org/wiki/House_of_Tan_Teng_Niah",
                        "Construction date, owner, survival as the last Chinese villa in Little India and restoration.",
                    )
                ],
            ),
        ],
    ),
    _route(
        "chinatown-temples-shophouses-ann-siang",
        "Chinatown: Temples, Shophouses and Ann Siang Hill",
        "Chinatown",
        ["architecture", "cultural-landmarks", "neighbourhood-history"],
        "A dense loop through Chinatown's oldest temples, the Buddha Tooth Relic Temple and the Ann Siang Hill shophouses.",
        (
            "This loop starts at Thian Hock Keng, passes Sri Mariamman Temple and the Buddha Tooth Relic Temple, then "
            "climbs to Ann Siang Hill. South Bridge Road and the market lanes are crowded: ride at walking pace, dismount "
            "on the five-foot ways and use marked crossings. The line is a demo fixture and has not been field verified."
        ),
        [
            _stop(
                "thian-hock-keng",
                "Thian Hock Keng",
                [103.84753, 1.28106],
                ["architecture", "cultural-landmarks"],
                "Singapore's oldest Hokkien temple, built in the 1840s for the worship of the sea goddess Mazu.",
                "Thian Hock Keng was built in the 1840s by Hokkien immigrants who depended on the sea. Its granite pillars, terracotta roof and carved beams make it one of Chinatown's finest surviving temples.",
                (
                    "Thian Hock Keng was built between 1839 and 1842 by Hokkien immigrants, many of whom worked in trade "
                    "and depended on safe passage across the sea. It is dedicated to Mazu, the goddess of the sea.\n"
                    "The temple was gazetted a national monument in 1973 and restored in the late twentieth century. It "
                    "remains an active place of worship; visitors should avoid prayer times and follow the temple's notices."
                ),
                "Built between 1839 and 1842 by Hokkien immigrants; dedicated to Mazu; gazetted a national monument in 1973; restored and still active.",
                "The temple's orientation and ornaments record a maritime community's gratitude and anxiety. Look for the sea imagery before entering.",
                "Open to visitors outside worship hours; check the temple's notices.",
                "Free entry; donations welcome.",
                "Street-level entrance; steps at the main doorway.",
                "Dismount at the Telok Ayer Street frontage; use public racks nearby.",
                [
                    _wiki(
                        "Thian Hock Keng",
                        "https://en.wikipedia.org/wiki/Thian_Hock_Keng",
                        "Construction dates, Hokkien community, Mazu dedication and national-monument status.",
                    )
                ],
            ),
            _stop(
                "sri-mariamman-temple-chinatown",
                "Sri Mariamman Temple",
                [103.84528, 1.28261],
                ["architecture", "cultural-landmarks"],
                "Singapore's oldest Hindu temple, founded in 1827 and famous for its gopuram on South Bridge Road.",
                "Sri Mariamman Temple is the oldest Hindu temple in Singapore. Its tall gopuram and annual firewalking ceremony make it a landmark of Chinatown's religious landscape.",
                (
                    "Sri Mariamman Temple was founded in 1827 by Indian immigrants and is the oldest Hindu temple in "
                    "Singapore. It is dedicated to Mariamman, a goddess associated with rain and healing, and was built "
                    "in the Dravidian style.\n"
                    "The temple was gazetted a national monument in 1973 and remains active. Its annual Theemithi "
                    "firewalking ceremony draws devotees from across the island. Visitors should remove shoes and respect "
                    "worship in progress."
                ),
                "Founded in 1827; oldest Hindu temple in Singapore; dedicated to Mariamman; Dravidian-style architecture; gazetted a national monument in 1973; hosts the annual Theemithi firewalking ceremony.",
                "The temple sits a short ride from Thian Hock Keng, a reminder that colonial Chinatown was religiously plural long before it became a heritage district.",
                "Open to visitors outside worship hours; check notices at the entrance.",
                "Free entry.",
                "Street-level entrance with steps; remove shoes before entering.",
                "Park at public racks along South Bridge Road; do not block the temple gate.",
                [
                    _wiki(
                        "Sri Mariamman Temple, Singapore",
                        "https://en.wikipedia.org/wiki/Sri_Mariamman_Temple,_Singapore",
                        "Foundation date, dedication, architecture, national-monument status and Theemithi.",
                    )
                ],
            ),
            _stop(
                "buddha-tooth-relic-temple",
                "Buddha Tooth Relic Temple and Museum",
                [103.84419, 1.28151],
                ["architecture", "cultural-landmarks"],
                "A twenty-first-century Tang-style temple and museum built around a claimed Buddha tooth relic.",
                "The Buddha Tooth Relic Temple opened in 2007. Its five-storey Tang-style complex combines worship spaces, a museum and a relic chamber in the middle of Chinatown.",
                (
                    "The Buddha Tooth Relic Temple and Museum opened in 2007. It was built in a Tang-dynasty architectural "
                    "style and houses a relic that the temple describes as a tooth of the Buddha, along with museum "
                    "galleries and worship halls.\n"
                    "The building is modern, but it continues the long tradition of temple-building in Chinatown. Visitors "
                    "should dress modestly, avoid prayer times and check which galleries are open before entering."
                ),
                "Opened in 2007; built in Tang-dynasty style; houses a relic described by the temple as a Buddha tooth; includes museum galleries and worship halls.",
                "It is a useful contrast to the older temples: heritage here is being made now, not only conserved.",
                "Temple and museum hours vary; check before visiting.",
                "Free entry to the temple; museum donations welcome.",
                "Lifts and step-free access are available; some galleries may be closed.",
                "Dismount on South Bridge Road; use public racks nearby.",
                [
                    _wiki(
                        "Buddha Tooth Relic Temple and Museum",
                        "https://en.wikipedia.org/wiki/Buddha_Tooth_Relic_Temple_and_Museum",
                        "Opening date, architectural style, relic claim and museum use.",
                    )
                ],
            ),
            _stop(
                "ann-siang-hill",
                "Ann Siang Hill",
                [103.8464, 1.2814],
                ["architecture", "neighbourhood-history"],
                "A small hill of restored shophouses named after a nineteenth-century Chinese merchant and plantation owner.",
                "Ann Siang Hill rises above Chinatown's market streets. Its restored shophouses, narrow lanes and former plantation history make it a quiet counterpoint to South Bridge Road.",
                (
                    "Ann Siang Hill is named after Chia Ann Siang, a Chinese merchant who owned a nutmeg plantation in the "
                    "area in the nineteenth century. The hill later became a commercial and residential enclave.\n"
                    "Its shophouses were restored from the late twentieth century and now hold bars, offices and shops. "
                    "The lanes are narrow and pedestrian-heavy at night; ride slowly or walk the bicycle to the top."
                ),
                "Named after nineteenth-century merchant and plantation owner Chia Ann Siang; former nutmeg plantation and shophouse enclave; shophouses restored from the late twentieth century.",
                "The hill shows the layering of Chinatown: plantation, shophouse commerce, conservation and nightlife in a few blocks.",
                "Public lanes are open at all hours; individual businesses keep their own hours.",
                "Free to walk; individual venues charge their own prices.",
                "Steep lanes and steps in places; not fully step-free.",
                "Dismount and push up the hill; parking is limited on the narrow lanes.",
                [
                    _wiki(
                        "Ann Siang Hill",
                        "https://en.wikipedia.org/wiki/Ann_Siang_Hill",
                        "Name, plantation history and shophouse conservation.",
                    )
                ],
            ),
        ],
    ),
    _route(
        "civic-district-singapore-river-frontage",
        "Civic District: The Singapore River's Colonial Frontage",
        "Civic District",
        ["architecture", "neighbourhood-history", "cultural-landmarks"],
        "A short riverfront loop past the Raffles landing site, the former General Post Office and a historic steel bridge.",
        (
            "This loop follows the Singapore River from Raffles' Landing Site to the Fullerton Hotel, Anderson Bridge and "
            "Victoria Theatre. The river promenade is shared with pedestrians: walk the bicycle through crowded sections, "
            "use the underpasses and do not ride on the Esplanade bridge steps. The line is a demo fixture and has not "
            "been field verified."
        ),
        [
            _stop(
                "raffles-landing-site",
                "Raffles' Landing Site",
                [103.85056, 1.28778],
                ["neighbourhood-history", "cultural-landmarks"],
                "The riverbank spot where tradition says Stamford Raffles landed in January 1819.",
                "Raffles' Landing Site marks the spot where, by tradition, Stamford Raffles landed in 1819. The white statue nearby is a later commemoration, not a contemporary monument.",
                (
                    "Raffles' Landing Site is the point on the Singapore River where tradition holds that Stamford Raffles "
                    "landed on 28 January 1819. The landing led to the establishment of a British trading post and changed "
                    "the island's history.\n"
                    "The statue on the riverbank is a later commemoration and has been moved more than once. The site is "
                    "best read as a piece of public memory: what Singapore chooses to mark, and where."
                ),
                "Traditionally identified as the spot where Stamford Raffles landed on 28 January 1819; marked by a later statue; a commemorative site rather than an archaeological landing point.",
                "The site is more useful as a prompt about public memory than as a precise historical coordinate. Look across the river to the old warehouses that made the port work.",
                "Open public promenade at all hours.",
                "Free.",
                "Level promenade; some sections are crowded and have steps to the water edge.",
                "Dismount and walk along the crowded promenade; use public racks near the Asian Civilisations Museum.",
                [
                    _wiki(
                        "Raffles' Landing Site",
                        "https://en.wikipedia.org/wiki/Raffles%27_Landing_Site",
                        "Landing tradition, date and commemorative statue.",
                    )
                ],
            ),
            _stop(
                "fullerton-hotel-former-gpo",
                "The Fullerton Hotel (former General Post Office)",
                [103.85306, 1.28611],
                ["architecture", "neighbourhood-history"],
                "A 1928 neoclassical landmark built as Singapore's General Post Office and now a hotel.",
                "The Fullerton Hotel occupies the former General Post Office, completed in 1928. Its colonnaded facade and riverfront position made it one of colonial Singapore's most visible public buildings.",
                (
                    "The Fullerton Building was completed in 1928 as Singapore's General Post Office and also housed "
                    "government offices. Its neoclassical design, giant columns and riverfront setting made it a civic "
                    "landmark.\n"
                    "The building became a hotel in 2001 and was gazetted a national monument in 2015. The public areas "
                    "and river promenade are open to visitors; check the hotel's current access rules before entering."
                ),
                "Completed in 1928 as the General Post Office; also housed government offices; became a hotel in 2001; gazetted a national monument in 2015.",
                "The building's reuse is typical of the civic district: monumental public architecture converted to hospitality while keeping the public river edge.",
                "Lobby and public areas are generally open; check the hotel's current access rules.",
                "Free to view public areas; hotel services are chargeable.",
                "Step-free access to the lobby and promenade; some heritage rooms have steps.",
                "Dismount on the promenade; use public racks near the hotel entrance.",
                [
                    _wiki(
                        "The Fullerton Hotel Singapore",
                        "https://en.wikipedia.org/wiki/The_Fullerton_Hotel_Singapore",
                        "1928 construction, post-office use, hotel conversion and national-monument status.",
                    )
                ],
            ),
            _stop(
                "anderson-bridge",
                "Anderson Bridge",
                [103.85299, 1.28729],
                ["architecture", "neighbourhood-history"],
                "A 1910 steel arch bridge named after a colonial governor, now part of the riverfront walk.",
                "Anderson Bridge was completed in 1910 to carry traffic across the Singapore River. Its steel arches and hanging walkways make it one of the river's most elegant crossings.",
                (
                    "Anderson Bridge was completed in 1910 and named after Sir John Anderson, a colonial governor. It "
                    "carried road traffic across the Singapore River and was designed to relieve pressure on the older "
                    "Cavenagh Bridge.\n"
                    "The bridge was gazetted a national monument in 2019. It now carries pedestrians and cyclists between "
                    "the civic district and the Fullerton waterfront; dismount where signs require it."
                ),
                "Completed in 1910; named after Governor Sir John Anderson; built to relieve Cavenagh Bridge; gazetted a national monument in 2019; now used by pedestrians and cyclists.",
                "The bridge is a good place to read the river's layers: colonial engineering, port trade and the modern promenade all meet here.",
                "Open public bridge at all hours.",
                "Free.",
                "Level deck; steps connect to some river walks.",
                "Dismount and push across when crowded; follow signs.",
                [
                    _wiki(
                        "Anderson Bridge (Singapore)",
                        "https://en.wikipedia.org/wiki/Anderson_Bridge_(Singapore)",
                        "Completion date, naming, purpose, national-monument status and current use.",
                    )
                ],
            ),
            _stop(
                "victoria-theatre-concert-hall",
                "Victoria Theatre and Concert Hall",
                [103.8514, 1.2886],
                ["architecture", "cultural-landmarks"],
                "A 1905 civic building and memorial hall that remains a centre for performing arts.",
                "Victoria Theatre and Concert Hall began as the Town Hall in 1905, with the Victoria Memorial Hall added alongside. The clock tower and colonnades make it a civic-district landmark.",
                (
                    "Victoria Theatre opened in 1905 as the Town Hall, and the Victoria Memorial Hall was built beside it "
                    "as a memorial to Queen Victoria. The complex served civic ceremonies, concerts and theatre.\n"
                    "It was restored and reopened in 2014, and remains a venue for performing arts. The public forecourt "
                    "and Empress Place frontage are open; check the venue's programme and access rules before entering."
                ),
                "Town Hall opened in 1905; Victoria Memorial Hall added alongside; restored and reopened in 2014; continues as a performing-arts venue.",
                "The complex shows how civic buildings accumulate uses. Its clock tower is a useful orientation point for the whole district.",
                "Forecourt open; performance times vary.",
                "Free to view the forecourt; performances are ticketed.",
                "Step-free access to the main foyer; some historic rooms have steps.",
                "Dismount on Empress Place; use public racks near the venue.",
                [
                    _wiki(
                        "Victoria Theatre and Concert Hall",
                        "https://en.wikipedia.org/wiki/Victoria_Theatre_and_Concert_Hall",
                        "1905 opening, memorial hall, restoration and current use.",
                    )
                ],
            ),
        ],
    ),
    _route(
        "fort-canning-hill-above-the-city",
        "Fort Canning: The Hill Above the City",
        "Fort Canning",
        ["architecture", "neighbourhood-history", "cultural-landmarks"],
        "A loop over Fort Canning Hill, past the National Museum, the old police station and the Armenian Church.",
        (
            "This loop climbs Fort Canning Hill, then drops to the National Museum, Old Hill Street Police Station and "
            "Armenian Church. The park paths are steep in places and shared with pedestrians: use low gears, walk the "
            "bicycle on stairs and avoid the service roads. The line is a demo fixture and has not been field verified."
        ),
        [
            _stop(
                "fort-canning-hill",
                "Fort Canning Hill",
                [103.84601, 1.29402],
                ["neighbourhood-history", "cultural-landmarks"],
                "A hill with fourteenth-century remains, a colonial residence and a nineteenth-century fort.",
                "Fort Canning Hill holds layers of Singapore's history: fourteenth-century Temasek remains, Raffles' residence and a Victorian fort. It is now a public park.",
                (
                    "Fort Canning Hill has been occupied for centuries. Archaeological finds point to a fourteenth-century "
                    "settlement, and the hill was later the site of a Malay royal residence. Stamford Raffles built his "
                    "residence here in 1822.\n"
                    "The British built a fort in the 1850s and named it after Viscount Canning. The hill is now a public "
                    "park with spice gardens, heritage markers and the Battlebox. Paths are steep; ride slowly and give "
                    "way to pedestrians."
                ),
                "Archaeological evidence of a fourteenth-century settlement; site of a Malay royal residence; Raffles built a residence here in 1822; British fort built in the 1850s and named after Viscount Canning; now a public park.",
                "The hill is a vertical timeline. The best way to read it is to walk the heritage markers rather than rush the climb.",
                "Park paths open daily; the Battlebox and some museums keep separate hours.",
                "Free to enter the park; some attractions charge admission.",
                "Steep paths and stairs; not fully step-free.",
                "Use the park entrances on River Valley Road or Stamford Road; dismount on stairs.",
                [
                    _wiki(
                        "Fort Canning Hill",
                        "https://en.wikipedia.org/wiki/Fort_Canning_Hill",
                        "Fourteenth-century settlement, Raffles' residence, fort and park history.",
                    ),
                    _nparks(
                        "Fort Canning Park",
                        "fort-canning-park",
                        "Current park access, trails and heritage features.",
                    ),
                ],
            ),
            _stop(
                "national-museum-of-singapore",
                "National Museum of Singapore",
                [103.84832, 1.29655],
                ["architecture", "cultural-landmarks"],
                "Singapore's oldest museum, with origins in 1849 and a Stamford Road building opened in 1887.",
                "The National Museum of Singapore began as part of the Raffles Library and Museum in 1849. Its Stamford Road building opened in 1887 and now houses the Singapore History Gallery.",
                (
                    "The National Museum of Singapore traces its origins to 1849, when a museum section was established "
                    "within the Raffles Library and Museum. The present Stamford Road building opened in 1887 and has "
                    "been expanded several times.\n"
                    "It is the country's oldest museum and now holds the Singapore History Gallery. The building is a "
                    "national monument; check current exhibition hours and ticketing before visiting."
                ),
                "Museum origins in 1849 within the Raffles Library and Museum; Stamford Road building opened in 1887; oldest museum in Singapore; expanded over time; national monument; houses the Singapore History Gallery.",
                "The museum is the best place to fill in the gaps between the stops on this route. Allow at least an hour.",
                "Daily, usually 10am to 7pm; check current hours.",
                "Ticketed exhibitions; some public areas are free.",
                "Step-free access and lifts throughout; wheelchairs available.",
                "Use public racks near the museum entrance; dismount on the forecourt.",
                [
                    _wiki(
                        "National Museum of Singapore",
                        "https://en.wikipedia.org/wiki/National_Museum_of_Singapore",
                        "1887 origins, building history, museum role and national-monument status.",
                    )
                ],
            ),
            _stop(
                "old-hill-street-police-station",
                "Old Hill Street Police Station",
                [103.84828, 1.29075],
                ["architecture", "neighbourhood-history"],
                "A 1934 police station with hundreds of colourful windows, now a government office.",
                "Old Hill Street Police Station was completed in 1934 and is known for its long facade of colourful louvred windows. It now houses government ministries.",
                (
                    "The Old Hill Street Police Station was completed in 1934 and served as a police headquarters and "
                    "barracks. Its most recognisable feature is the long facade of colourful louvred windows, more than "
                    "900 of them.\n"
                    "The building was gazetted a national monument in 1998 and now houses government ministries. It is "
                    "not generally open for public tours; view the facade from Hill Street and the river walk."
                ),
                "Completed in 1934; former police headquarters and barracks; more than 900 colourful louvred windows; gazetted a national monument in 1998; now government offices.",
                "The facade is a piece of civic showmanship: a police barracks designed to look like a modern office block.",
                "Exterior view only; not generally open for tours.",
                "Free to view from the street.",
                "Street-level pavement; the building itself is not a public attraction.",
                "Dismount on Hill Street; use public racks along the river.",
                [
                    _wiki(
                        "Old Hill Street Police Station",
                        "https://en.wikipedia.org/wiki/Old_Hill_Street_Police_Station",
                        "Completion date, police use, window facade, national-monument status and current use.",
                    )
                ],
            ),
            _stop(
                "armenian-church-singapore",
                "Armenian Church",
                [103.8493, 1.2932],
                ["architecture", "cultural-landmarks"],
                "The oldest Christian church in Singapore, designed by George Coleman and completed in 1835.",
                "Armenian Church was completed in 1835 and is the oldest Christian church in Singapore. Its white portico and quiet garden sit just off Hill Street.",
                (
                    "Armenian Church was completed in 1835 to a design by George Coleman, the colonial architect responsible "
                    "for many early Singapore buildings. It served the small but influential Armenian community.\n"
                    "The church was gazetted a national monument in 1973 and remains active. Its garden and columbarium "
                    "are quiet spaces; visitors should respect services and keep the grounds tidy."
                ),
                "Completed in 1835; designed by George Coleman; oldest Christian church in Singapore; gazetted a national monument in 1973; still active.",
                "The church is easy to miss beside the museum, but it is one of the district's most peaceful stops.",
                "Grounds usually open daily; services may restrict access.",
                "Free entry.",
                "Level garden path; steps at the main portico.",
                "Dismount at the Hill Street gate; use public racks nearby.",
                [
                    _wiki(
                        "Armenian Church, Singapore",
                        "https://en.wikipedia.org/wiki/Armenian_Church,_Singapore",
                        "1835 construction, George Coleman, community and national-monument status.",
                    )
                ],
            ),
        ],
    ),
    _route(
        "emerald-hill-orchard-shophouse-detour",
        "Emerald Hill and Orchard: A Shophouse Detour",
        "Emerald Hill",
        ["architecture", "neighbourhood-history"],
        "A short detour from Orchard Road into the Peranakan shophouses of Emerald Hill and the Istana's public park.",
        (
            "This route leaves the Orchard Road shopping belt for Emerald Hill's conserved shophouses, then returns via "
            "Istana Park. Orchard Road is busy with buses and pedestrians: use the crossings, walk the bicycle on the "
            "five-foot ways and avoid the private lanes on Emerald Hill. The line is a demo fixture and has not been "
            "field verified."
        ),
        [
            _stop(
                "emerald-hill-shophouses",
                "Emerald Hill",
                [103.83906, 1.30181],
                ["architecture", "neighbourhood-history"],
                "A conserved enclave of Peranakan shophouses on the site of a former nutmeg plantation.",
                "Emerald Hill is a short street of ornate Peranakan shophouses just off Orchard Road. The area was once a nutmeg plantation and is now a conservation area.",
                (
                    "Emerald Hill was laid out in the early twentieth century as a residential street of shophouses and "
                    "terrace houses. Many were built by Peranakan families and feature carved timber, tiles and pastel "
                    "facades.\n"
                    "The area was once part of a nutmeg plantation and is now a conservation area. The lane is residential: "
                    "keep noise down, do not enter private forecourts and park only in public racks."
                ),
                "Early twentieth-century shophouse street; associated with Peranakan families; former nutmeg plantation area; conservation area.",
                "Emerald Hill is the best short lesson in how Orchard Road's retail landscape replaced a plantation suburb.",
                "Public street at all hours; respect residents.",
                "Free.",
                "Level street with narrow footways; some steps to shophouse entrances.",
                "Dismount and walk the lane; parking is very limited.",
                [
                    _wiki(
                        "Emerald Hill, Singapore",
                        "https://en.wikipedia.org/wiki/Emerald_Hill,_Singapore",
                        "Plantation history, shophouse architecture and conservation status.",
                    )
                ],
            ),
            _stop(
                "orchard-road",
                "Orchard Road",
                [103.84245, 1.30019],
                ["neighbourhood-history", "local-communities"],
                "Singapore's main shopping street, developed from orchards and nutmeg plantations.",
                "Orchard Road began as a country road through orchards and plantations. It became Singapore's main shopping belt in the second half of the twentieth century.",
                (
                    "Orchard Road takes its name from the orchards and nutmeg plantations that once lined the road. In the "
                    "nineteenth century it was a suburban route rather than a shopping street.\n"
                    "Retail development accelerated from the 1950s, and the street is now one of Asia's best-known shopping "
                    "belts. The heritage here is mostly in street names, surviving buildings and the layers beneath the "
                    "malls; look up as well as into the shop windows."
                ),
                "Named after orchards and nutmeg plantations; nineteenth-century suburban road; retail development from the 1950s; now Singapore's main shopping street.",
                "The route is a reminder that Orchard Road's identity has been remade repeatedly. The conserved side streets are where the older layers survive.",
                "Public street at all hours; malls keep their own hours.",
                "Free to walk; shopping and attractions charge their own prices.",
                "Level pavements and pedestrian crossings; very crowded on weekends.",
                "Dismount and walk on crowded stretches; use public racks at malls.",
                [
                    _wiki(
                        "Orchard Road",
                        "https://en.wikipedia.org/wiki/Orchard_Road",
                        "Name, plantation origins and retail development.",
                    )
                ],
            ),
            _stop(
                "istana-park",
                "Istana Park",
                [103.84361, 1.29944],
                ["architecture", "neighbourhood-history"],
                "A public garden opposite the Istana, marking the ceremonial entrance to the President's official residence.",
                "Istana Park sits opposite the Istana, the President's official residence. Its lawns, pond and Festival Arch form a green threshold between Orchard Road and the civic district.",
                (
                    "Istana Park was opened in the 1990s as a public garden opposite the Istana, the official residence of "
                    "the President of Singapore. The park provides a green edge to the Orchard Road shopping belt.\n"
                    "The Istana itself is a national monument and is open to the public on selected holidays. The park is "
                    "a good place to pause before crossing into the civic district; check the Istana's own open-house "
                    "dates if you want to visit the house."
                ),
                "Opened in the 1990s as a public garden; located opposite the Istana, the President's official residence; the Istana is a national monument and opens on selected public holidays.",
                "The park is a useful reminder that Orchard Road's consumer landscape sits beside the ceremonial core of the state.",
                "Park open daily; Istana open-house dates are announced separately.",
                "Free.",
                "Level paths and lawns; some steps near the Festival Arch.",
                "Dismount and walk in the park; use public racks nearby.",
                [
                    _wiki(
                        "Istana Park",
                        "https://en.wikipedia.org/wiki/Istana_Park",
                        "Park origins, location opposite the Istana and public-garden use.",
                    )
                ],
            ),
        ],
    ),
    _route(
        "balestier-villa-market-temple",
        "Balestier: Villa, Market and Temple",
        "Balestier",
        ["architecture", "cultural-landmarks", "neighbourhood-history"],
        "A short ride through Balestier's revolutionary villa, old market and roadside temple.",
        (
            "This route follows Balestier Road between the Sun Yat Sen Nanyang Memorial Hall, Balestier Market and Goh "
            "Chor Tua Pek Kong Temple. Balestier Road carries fast traffic: use the service roads and crossings, and do "
            "not stop in the bus lanes. The line is a demo fixture and has not been field verified."
        ),
        [
            _stop(
                "sun-yat-sen-nanyang-memorial-hall",
                "Sun Yat Sen Nanyang Memorial Hall",
                [103.84694, 1.32806],
                ["architecture", "cultural-landmarks", "neighbourhood-history"],
                "A colonial villa that served as a base for Chinese revolutionary activity in Southeast Asia.",
                "Wan Qing Yuan, now the Sun Yat Sen Nanyang Memorial Hall, is a colonial villa linked to Sun Yat Sen's revolutionary movement. Its galleries cover the Chinese diaspora in Southeast Asia.",
                (
                    "The villa known as Wan Qing Yuan was built in 1901 for businessman Boey Chuan Poh. It became "
                    "associated with Sun Yat Sen and the Tongmenghui, the revolutionary organisation that sought to "
                    "overthrow the Qing dynasty.\n"
                    "Sun Yat Sen visited Singapore several times, and the villa served as a base for revolutionary "
                    "activity in the region. It opened as a memorial hall in 2001 and is a national monument. Check "
                    "current exhibition hours before visiting."
                ),
                "Villa built in 1901 for Boey Chuan Poh; associated with Sun Yat Sen and the Tongmenghui; used as a base for revolutionary activity; opened as a memorial hall in 2001; national monument.",
                "The villa connects Balestier to a regional political history that is easy to miss from the road.",
                "Usually Tuesday to Sunday; check current hours.",
                "Ticketed exhibitions; check free-entry periods.",
                "Step-free access to the main galleries; some historic rooms have steps.",
                "Use public racks along Tai Gin Road; do not block the entrance.",
                [
                    _wiki(
                        "Sun Yat Sen Nanyang Memorial Hall",
                        "https://en.wikipedia.org/wiki/Sun_Yat_Sen_Nanyang_Memorial_Hall",
                        "Villa construction, Sun Yat Sen and Tongmenghui links, museum opening and monument status.",
                    )
                ],
            ),
            _stop(
                "balestier-market",
                "Balestier Market",
                [103.84904, 1.32560],
                ["local-communities", "neighbourhood-history"],
                "A 1920s market building that survives as a food court in a fast-changing corridor.",
                "Balestier Market was built in the 1920s and is one of the few surviving market buildings from Singapore's rural fringe. It now operates as a food court.",
                (
                    "Balestier Market was built in the 1920s to serve the households and shops along Balestier Road. It "
                    "is one of the few surviving market buildings from Singapore's rural fringe.\n"
                    "The market has been adapted into a food court while keeping its pitched-roof form. It is a working "
                    "place: keep walkways clear, park away from the loading area and check stall hours before a late ride."
                ),
                "Built in the 1920s; one of the few surviving rural-fringe market buildings; adapted into a food court.",
                "The market is a small-scale survivor in a corridor of shophouses, showrooms and condominiums.",
                "Food-court hours vary by stall; lunch is busiest.",
                "Free entry; pay individual stalls.",
                "Level access from Balestier Road; some steps at side entrances.",
                "Use public racks nearby; do not park in the loading bay.",
                [
                    _wiki(
                        "Balestier",
                        "https://en.wikipedia.org/wiki/Balestier",
                        "Balestier Road history, market building and neighbourhood context.",
                    )
                ],
            ),
            _stop(
                "goh-chor-tua-pek-kong-temple",
                "Goh Chor Tua Pek Kong Temple",
                [103.8496, 1.3266],
                ["architecture", "cultural-landmarks"],
                "A mid-nineteenth-century roadside temple built by Hokkien immigrants.",
                "Goh Chor Tua Pek Kong Temple was founded in the 1840s by Hokkien immigrants. Its compact shrine and opera stage are a reminder of Balestier's immigrant roots.",
                (
                    "Goh Chor Tua Pek Kong Temple was founded in the 1840s by Hokkien immigrants who settled along "
                    "Balestier Road. It is dedicated to Tua Pek Kong, a deity associated with prosperity and protection.\n"
                    "The temple has been rebuilt and repaired over the years and remains active. Visitors should avoid "
                    "prayer times, dress respectfully and follow the temple's notices."
                ),
                "Founded in the 1840s by Hokkien immigrants; dedicated to Tua Pek Kong; rebuilt and repaired over time; still active.",
                "The temple's roadside setting shows how religious life adapted to a fast road and a changing suburb.",
                "Open to worshippers; visitors should check with staff and avoid prayer times.",
                "Free entry; donations welcome.",
                "Street-level entrance; some steps.",
                "Dismount and park nearby; do not block the temple frontage.",
                [
                    _wiki(
                        "Balestier",
                        "https://en.wikipedia.org/wiki/Balestier",
                        "Balestier's Hokkien community and temple heritage context.",
                    )
                ],
            ),
        ],
    ),
    _route(
        "geylang-serai-joo-chiat-markets-peranakan",
        "Geylang Serai and Joo Chiat: Markets and Peranakan Facades",
        "Geylang Serai and Joo Chiat",
        ["architecture", "cultural-landmarks", "local-communities"],
        "A ride from the Malay market quarter of Geylang Serai to the Peranakan shophouses of Joo Chiat.",
        (
            "This route runs from Geylang Serai Market to Sri Senpaga Vinayagar Temple and the Koon Seng Road "
            "shophouses. Geylang Road and Joo Chiat Road are busy with traffic and pedestrians: use the service roads, "
            "walk the bicycle past market frontages and park only in marked racks. The line is a demo fixture and has "
            "not been field verified."
        ),
        [
            _stop(
                "geylang-serai-market",
                "Geylang Serai Market",
                [103.89822, 1.31670],
                ["local-communities", "neighbourhood-history"],
                "The centre of Singapore's Malay market and food culture in the east.",
                "Geylang Serai Market combines a wet market and food centre serving the Malay community. The present building opened in 2009, continuing a market tradition that goes back generations.",
                (
                    "Geylang Serai has been a Malay residential and market quarter since the early twentieth century. The "
                    "area's market moved several times before the present market and food centre opened in 2009.\n"
                    "The market is a working place with wet-market stalls, cooked food and festive trade. Keep walkways "
                    "clear, ask before photographing vendors and be especially careful during Ramadan and Hari Raya."
                ),
                "Malay market quarter with origins in the early twentieth century; present market and food centre opened in 2009; continues as a wet market and hawker centre.",
                "The market is the anchor of Malay Singapore's eastern heartland. Arrive hungry and leave time for the surrounding shops.",
                "Market hours vary by stall; mornings and Ramadan evenings are busiest.",
                "Free entry; pay individual vendors.",
                "Level access from Geylang Serai; lifts serve upper levels.",
                "Use public racks at the market edge; do not block loading bays.",
                [
                    _wiki(
                        "Geylang Serai Market",
                        "https://en.wikipedia.org/wiki/Geylang_Serai_Market",
                        "Market history, 2009 building and current uses.",
                    )
                ],
            ),
            _stop(
                "sri-senpaga-vinayagar-temple",
                "Sri Senpaga Vinayagar Temple",
                [103.90251, 1.30552],
                ["architecture", "cultural-landmarks"],
                "A Ceylonese Tamil temple on Ceylon Road with a richly carved rajagopuram.",
                "Sri Senpaga Vinayagar Temple was founded by Ceylonese Tamil residents in the nineteenth century. Its carved gopuram and courtyard make it a focus of the Katong Hindu community.",
                (
                    "Sri Senpaga Vinayagar Temple traces its origins to the nineteenth century, when Ceylonese Tamil "
                    "residents settled around Ceylon Road. It is dedicated to Vinayagar, the elephant-headed deity.\n"
                    "The temple was rebuilt in the early twenty-first century with a carved rajagopuram and a courtyard "
                    "designed for festivals. Visitors should remove shoes, dress respectfully and avoid worship hours."
                ),
                "Founded in the nineteenth century by Ceylonese Tamil residents; dedicated to Vinayagar; rebuilt in the early twenty-first century with a carved rajagopuram; active temple.",
                "The temple records a community that is often overlooked in Katong's Peranakan narrative.",
                "Open to visitors outside worship hours; check notices.",
                "Free entry.",
                "Street-level entrance; remove shoes before entering.",
                "Park at public racks along Ceylon Road; do not block the temple gate.",
                [
                    _wiki(
                        "Sri Senpaga Vinayagar Temple",
                        "https://en.wikipedia.org/wiki/Sri_Senpaga_Vinayagar_Temple",
                        "Ceylonese Tamil origins, dedication and rebuilding.",
                    )
                ],
            ),
            _stop(
                "koon-seng-road-shophouses",
                "Koon Seng Road Shophouses",
                [103.90256, 1.31030],
                ["architecture", "neighbourhood-history"],
                "A street of pastel Peranakan shophouses, among the most photographed in Singapore.",
                "Koon Seng Road is lined with ornate Peranakan shophouses in pastel colours. The street is a conservation area and one of the best places to see Katong's architectural heritage.",
                (
                    "Koon Seng Road's shophouses were built in the early twentieth century for Peranakan families in "
                    "Katong. Their carved timber, tiles and pastel facades combine Chinese, Malay and European elements.\n"
                    "The street is a conservation area and remains residential. Visitors should keep noise down, avoid "
                    "blocking doorways and never enter private forecourts for photographs."
                ),
                "Early twentieth-century Peranakan shophouses; conservation area; residential street; known for pastel facades and carved details.",
                "The street is beautiful but still lived-in. Treat it as a neighbourhood, not an open-air museum.",
                "Public street at all hours; respect residents.",
                "Free.",
                "Level street with narrow footways; some steps to entrances.",
                "Dismount and walk; parking is very limited.",
                [
                    _wiki(
                        "Joo Chiat",
                        "https://en.wikipedia.org/wiki/Joo_Chiat",
                        "Katong/Joo Chiat Peranakan shophouse heritage and conservation context.",
                    )
                ],
            ),
        ],
    ),
    _route(
        "changi-village-beach-wartime-memory",
        "Changi: Village, Beach and Wartime Memory",
        "Changi",
        ["architecture", "local-communities", "neighbourhood-history"],
        "A ride from Changi Village and its beach park to the Changi Chapel and Museum.",
        (
            "This route starts at Changi Village, follows the coast to Changi Beach Park and continues inland to the "
            "Changi Chapel and Museum. The coastal path is shared with pedestrians and runners: keep left, use lights "
            "at dawn and dusk, and do not ride onto the beach. The line is a demo fixture and has not been field verified."
        ),
        [
            _stop(
                "changi-village",
                "Changi Village",
                [103.98808, 1.38966],
                ["local-communities", "neighbourhood-history"],
                "A former kampong and military village that remains a relaxed eating and ferry hub in the east.",
                "Changi Village grew around a kampong and a British military presence. Today it is known for its hawker centre, ferry point and access to Changi Beach.",
                (
                    "Changi Village began as a kampong at the eastern tip of Singapore. Its fortunes changed with the "
                    "British military presence at Changi, which brought servicemen, families and businesses.\n"
                    "After the British withdrawal, the village adapted to civilian life and remains a popular eating and "
                    "ferry hub. The area is a useful starting point for the beach and the wartime sites inland."
                ),
                "Former kampong; grew with the British military presence at Changi; remains a hawker, ferry and recreation hub.",
                "The village shows how military expenditure shaped everyday life far from the city centre.",
                "Village businesses and hawker centre keep their own hours; the ferry point operates services to Pulau Ubin.",
                "Free to explore; food and ferry tickets are chargeable.",
                "Level village streets; some kerbs and crowded hawker centre aisles.",
                "Use public racks near the hawker centre; do not block the ferry queue.",
                [
                    _wiki(
                        "Changi Village",
                        "https://en.wikipedia.org/wiki/Changi_Village",
                        "Kampong origins, military influence and current role.",
                    )
                ],
            ),
            _stop(
                "changi-beach-park",
                "Changi Beach Park",
                [104.00167, 1.38333],
                ["neighbourhood-history", "local-communities"],
                "A long beach park with a dark wartime history and a popular coastal path.",
                "Changi Beach Park stretches along the northern coast. Its calm shoreline is popular with families, but it was also the site of mass executions during the Japanese Occupation.",
                (
                    "Changi Beach Park runs along the northern coast of Changi and is popular for walks, cycling and "
                    "picnics. The beach has a darker history: in 1942, after the fall of Singapore, Japanese forces "
                    "carried out mass executions of Chinese civilians at several coastal points, including Changi Beach.\n"
                    "A memorial marker commemorates the victims. Visitors should treat the site with respect and keep to "
                    "the paths and park furniture."
                ),
                "Coastal park along Changi's northern shore; site of mass executions of Chinese civilians in 1942 during the Japanese Occupation; memorial marker present.",
                "The park is both a leisure space and a memorial landscape. Riding through it should be quiet and unhurried.",
                "Park open daily; swimming and water activities depend on conditions.",
                "Free.",
                "Level park paths; some sandy sections are not suitable for narrow tyres.",
                "Use public racks at the park entrances; do not ride on the sand.",
                [
                    _wiki(
                        "Changi Beach Park",
                        "https://en.wikipedia.org/wiki/Changi_Beach_Park",
                        "Park geography, recreational use and 1942 history.",
                    ),
                    _nparks(
                        "Changi Beach Park",
                        "changi-beach-park",
                        "Current park access and facilities.",
                    ),
                ],
            ),
            _stop(
                "changi-chapel-museum",
                "Changi Chapel and Museum",
                [103.97327, 1.36228],
                ["architecture", "neighbourhood-history"],
                "A museum and replica chapel commemorating the prisoners of war held at Changi.",
                "Changi Chapel and Museum tells the story of the prisoners of war held at Changi during the Japanese Occupation. A replica chapel and displays of personal objects make it a sombre stop.",
                (
                    "Changi Chapel and Museum commemorates the prisoners of war held at Changi during the Japanese "
                    "Occupation of Singapore. The original chapel was built by internees; the museum displays a replica "
                    "and a collection of personal objects, letters and artworks.\n"
                    "The museum moved to its present site on Upper Changi Road North in 2021. It is a place for quiet "
                    "reflection; check current opening hours and ticketing before riding out."
                ),
                "Commemorates prisoners of war held at Changi during the Japanese Occupation; displays a replica chapel and personal objects; moved to its present site in 2021.",
                "The museum is the emotional centre of this route. Do not treat it as a quick photo stop.",
                "Usually Tuesday to Sunday; check current hours.",
                "Ticketed; check free-entry periods.",
                "Step-free access and lifts; some galleries are dimly lit.",
                "Use public racks at the museum entrance.",
                [
                    _wiki(
                        "Changi Chapel and Museum",
                        "https://en.wikipedia.org/wiki/Changi_Chapel_and_Museum",
                        "POW history, chapel replica, collection and 2021 move.",
                    )
                ],
            ),
        ],
        is_loop=False,
    ),
    _route(
        "punggol-waterway-kampong-house-point",
        "Punggol: Waterway, Kampong House and Point",
        "Punggol",
        ["architecture", "neighbourhood-history", "local-communities"],
        "A waterside ride linking Punggol's new waterway, a conserved colonial house and the old coastal point.",
        (
            "This route follows Punggol Waterway Park to Matilda House and Punggol Point. The waterway paths are shared "
            "with pedestrians and skaters: keep left, slow down at blind corners and use the crossings at the town "
            "centre. The line is a demo fixture and has not been field verified."
        ),
        [
            _stop(
                "punggol-waterway-park",
                "Punggol Waterway Park",
                [103.90746, 1.40941],
                ["neighbourhood-history", "local-communities"],
                "A linear park along Punggol's man-made waterway, opened in 2011.",
                "Punggol Waterway Park follows a 4.2-kilometre waterway through Punggol. Its paths, bridges and waterfront lawns have become a model for new-town green space.",
                (
                    "Punggol Waterway Park opened in 2011 as part of the Punggol 21 plan. The waterway links the "
                    "Serangoon and Punggol reservoirs and is lined with paths, bridges and planting.\n"
                    "The park is heavily used by residents, runners and cyclists. Keep left, slow down at blind corners "
                    "and do not ride across the soft landscaped edges. Lighting is available along the main paths."
                ),
                "Opened in 2011; follows a 4.2-kilometre waterway; connects the Serangoon and Punggol reservoirs; part of the Punggol 21 plan.",
                "The park is a good example of new-town heritage in the making: the waterway is engineered, but it is already part of local identity.",
                "Open daily; some facilities close at night.",
                "Free.",
                "Level paths; several bridges with ramps.",
                "Use the park's racks and do not ride on lawns or soft edges.",
                [
                    _wiki(
                        "Punggol Waterway Park",
                        "https://en.wikipedia.org/wiki/Punggol_Waterway_Park",
                        "Opening date, waterway length and park role.",
                    ),
                    _nparks(
                        "Punggol Waterway Park",
                        "punggol-waterway-park",
                        "Current park access and facilities.",
                    ),
                ],
            ),
            _stop(
                "matilda-house",
                "Matilda House",
                [103.89907, 1.40511],
                ["architecture", "neighbourhood-history"],
                "A conserved colonial bungalow from Punggol's rural past, now surrounded by new housing.",
                "Matilda House is one of the oldest surviving buildings in Punggol. The colonial bungalow was conserved and incorporated into the new waterway neighbourhood.",
                (
                    "Matilda House was built in 1902 and is one of the oldest surviving houses in Punggol. It was a "
                    "country bungalow in an area that was then largely rural.\n"
                    "The house was conserved and incorporated into the Punggol Waterway development, a rare survival "
                    "amid new high-rise housing. It is not normally open to the public; view it from the waterway paths "
                    "and respect the surrounding residents."
                ),
                "Built in 1902; one of the oldest surviving buildings in Punggol; rural bungalow; conserved and incorporated into the waterway development.",
                "The house is a single fragment of old Punggol held inside a completely new town. Its setting is as revealing as its architecture.",
                "Exterior view only; not normally open to the public.",
                "Free to view from the public paths.",
                "Level waterway paths nearby; the house itself is not a public facility.",
                "Dismount and walk on the paths around the house; do not enter private grounds.",
                [
                    _wiki(
                        "Matilda House",
                        "https://en.wikipedia.org/wiki/Matilda_House",
                        "1902 construction, rural Punggol context and conservation.",
                    )
                ],
            ),
            _stop(
                "punggol-point",
                "Punggol Point",
                [103.91116, 1.42099],
                ["local-communities", "neighbourhood-history"],
                "The old coastal point of Punggol, once a fishing village and seafood destination.",
                "Punggol Point marks the old coastal edge of Punggol. It was once known for fishing villages and seafood restaurants, and is now a waterfront park.",
                (
                    "Punggol Point was historically the coastal end of Punggol, with fishing villages and later seafood "
                    "restaurants facing the Johor Strait. The area was redeveloped as Punggol New Town took shape.\n"
                    "The point is now a waterfront park with views across the strait. It is a good place to end a ride, "
                    "but the water edge and rocks are hazardous; keep away from the breakwater and do not ride onto "
                    "the jetty."
                ),
                "Historic coastal point of Punggol; former fishing villages and seafood restaurants; now a waterfront park facing the Johor Strait.",
                "The view is a reminder that Punggol's identity was maritime before it was a new town.",
                "Open daily; check park notices for closures.",
                "Free.",
                "Level paths; some uneven waterfront edges.",
                "Use public racks; do not ride onto the jetty or breakwater.",
                [
                    _wiki(
                        "Punggol Point",
                        "https://en.wikipedia.org/wiki/Punggol_Point",
                        "Coastal history, fishing villages and current park use.",
                    )
                ],
            ),
        ],
        is_loop=False,
    ),
    _route(
        "hougang-serangoon-old-kampongs-new-gardens",
        "Hougang and Serangoon: Old Kampongs, New Gardens",
        "Hougang and Serangoon",
        ["local-communities", "neighbourhood-history"],
        "A ride through Hougang's old heartland, Punggol Park and the garden suburb of Serangoon Gardens.",
        (
            "This route runs from Hougang town centre to Punggol Park and Serangoon Gardens. The roads are busy with "
            "buses and delivery traffic: use the service roads, cross at signalised junctions and slow down in the "
            "market areas. The line is a demo fixture and has not been field verified."
        ),
        [
            _stop(
                "hougang-town-centre",
                "Hougang",
                [103.88980, 1.36364],
                ["local-communities", "neighbourhood-history"],
                "A mature HDB town, also known as Aukang, with Teochew kampong roots.",
                "Hougang, also known as Aukang, grew from Teochew farming and fishing kampongs into a mature HDB town. Its markets, temples and neighbourhood centres still carry that history.",
                (
                    "Hougang's name is usually explained as the Teochew phrase for the back of the river, a reference to "
                    "its position relative to the Serangoon River. The area was settled by Teochew farming and fishing "
                    "communities before public housing transformed it.\n"
                    "Hougang is also known as Aukang and is today a mature HDB town with markets, temples and "
                    "neighbourhood centres. The town centre is busy; park away from bus stops and keep the walkways clear."
                ),
                "Name usually explained as a Teochew phrase meaning the back of the river; also known as Aukang; historically a Teochew farming and fishing area; now a mature HDB town.",
                "Hougang's heritage is mostly social rather than monumental: markets, temples and everyday routines.",
                "Town centre businesses keep their own hours; markets are busiest in the morning.",
                "Free.",
                "Level town-centre streets; some crowded market aisles.",
                "Use public racks at the town centre; do not block bus stops.",
                [
                    _wiki(
                        "Hougang",
                        "https://en.wikipedia.org/wiki/Hougang",
                        "Place-name origin, kampong history and HDB development.",
                    )
                ],
            ),
            _stop(
                "punggol-park-hougang",
                "Punggol Park",
                [103.89848, 1.37707],
                ["local-communities", "neighbourhood-history"],
                "A lakeside neighbourhood park in Hougang, popular with walkers and anglers.",
                "Punggol Park is a lakeside park in Hougang. Its paths, pavilions and water edge make it a local gathering place away from the town-centre traffic.",
                (
                    "Punggol Park is a neighbourhood park in Hougang built around a lake. It provides walking paths, "
                    "pavilions and fishing spots for nearby residents.\n"
                    "The park is shared by families, runners and people fishing. Keep to the paths, give anglers space "
                    "and do not ride on the grass edges or into the water."
                ),
                "Neighbourhood park in Hougang built around a lake; used for walking, fishing and community gatherings.",
                "Parks like this are part of the social infrastructure of an old HDB town, not just decoration.",
                "Open daily.",
                "Free.",
                "Level paths; some steps to pavilions.",
                "Use the park racks; dismount on crowded paths.",
                [
                    _nparks(
                        "Punggol Park",
                        "punggol-park",
                        "Park location and amenities.",
                    )
                ],
            ),
            _stop(
                "serangoon-gardens",
                "Serangoon Gardens",
                [103.86666, 1.36274],
                ["local-communities", "neighbourhood-history"],
                "A 1950s garden suburb with a village feel and a famous circular market.",
                "Serangoon Gardens was developed in the 1950s as a garden estate. Its low-rise houses, circular market and leafy streets retain a village atmosphere.",
                (
                    "Serangoon Gardens was laid out in the 1950s as a garden suburb, with low-rise houses and tree-lined "
                    "streets. The estate grew around a circular market and a small shopping centre.\n"
                    "It remains a popular eating and residential area. The streets are narrow and parked cars are common; "
                    "ride slowly, give way to pedestrians and use the market's public racks."
                ),
                "Developed in the 1950s as a garden suburb; low-rise houses, circular market and neighbourhood shops; retains a village atmosphere.",
                "Serangoon Gardens is a reminder that Singapore's housing story includes private garden suburbs as well as HDB towns.",
                "Shops and market stalls keep their own hours; evenings are busy.",
                "Free.",
                "Level streets; narrow footways in the market area.",
                "Use the market racks; park considerately on residential streets.",
                [
                    _wiki(
                        "Serangoon Gardens",
                        "https://en.wikipedia.org/wiki/Serangoon_Gardens",
                        "1950s garden-suburb development and market history.",
                    )
                ],
            ),
        ],
        is_loop=False,
    ),
    _route(
        "seletar-yishun-airfield-dam-pond",
        "Seletar and Yishun: Airfield, Dam and Pond",
        "Seletar and Yishun",
        ["architecture", "neighbourhood-history", "local-communities"],
        "A northern ride from Seletar's historic airfield to Yishun Dam and Yishun Pond.",
        (
            "This route starts at Seletar Airport, heads east to Yishun Dam and finishes at Yishun Pond. The roads "
            "around the aerospace park carry heavy vehicles: use the marked cycle paths and crossings, and avoid the "
            "airport perimeter roads where signs prohibit cycling. The line is a demo fixture and has not been field "
            "verified."
        ),
        [
            _stop(
                "seletar-airport",
                "Seletar Airport",
                [103.86833, 1.41752],
                ["architecture", "neighbourhood-history"],
                "Singapore's first airport, opened as a Royal Air Force station in 1928.",
                "Seletar Airport opened in 1928 as RAF Seletar. It was Singapore's first airport and is now a centre for aerospace and general aviation.",
                (
                    "Seletar Airport opened in 1928 as a Royal Air Force station, making it Singapore's first airport. "
                    "It served military aviation and later civilian functions.\n"
                    "The airfield is now a centre for aerospace industries and general aviation. Its colonial-era "
                    "buildings and the surrounding black-and-white houses recall the RAF period. The airport is a "
                    "working security area; view it from public roads and do not enter restricted zones."
                ),
                "Opened in 1928 as RAF Seletar; Singapore's first airport; later civilian and aerospace use; colonial-era buildings survive in the surrounding area.",
                "Seletar is the northern counterpart to Changi: both are aviation landscapes, but Seletar's scale and history are much older.",
                "Airport operations are not open to casual visitors; surrounding public roads are accessible.",
                "Free to view from public roads.",
                "Public roads and paths; airport buildings are restricted.",
                "Use public roads and marked paths; do not enter the airport perimeter.",
                [
                    _wiki(
                        "Seletar Airport",
                        "https://en.wikipedia.org/wiki/Seletar_Airport",
                        "1928 RAF origins, first-airport status and later use.",
                    )
                ],
            ),
            _stop(
                "yishun-dam",
                "Yishun Dam",
                [103.86022, 1.42387],
                ["neighbourhood-history", "local-communities"],
                "A 1980s dam and scenic road that forms Lower Seletar Reservoir and faces the Johor Strait.",
                "Yishun Dam was built in 1984 as part of a water scheme and forms Lower Seletar Reservoir. Its road is a popular sunset spot with an open view across the Johor Strait.",
                (
                    "Yishun Dam was built in 1984 as part of the Sungei Seletar and Bedok water scheme. It forms Lower "
                    "Seletar Reservoir and separates the reservoir from the Johor Strait.\n"
                    "The dam road is popular with walkers, cyclists and photographers at sunset. The area is exposed, "
                    "with little shade and fast-moving traffic on the approach roads. Use lights after dark, keep to "
                    "the designated path and do not stop in the carriageway for photographs."
                ),
                "Built in 1984 as part of the Sungei Seletar and Bedok water scheme; forms Lower Seletar Reservoir; separates the reservoir from the Johor Strait; popular for sunset views.",
                "The dam is a piece of infrastructure that became a social space. Its popularity is a lesson in how people claim public works.",
                "Open public road and path; best at sunrise and sunset.",
                "Free.",
                "Level path along the dam; fast traffic on approach roads.",
                "Use the designated path; do not stop in the carriageway.",
                [
                    _wiki(
                        "Yishun Dam",
                        "https://en.wikipedia.org/wiki/Yishun_Dam",
                        "Dam location, function and recreational use.",
                    )
                ],
            ),
            _stop(
                "yishun-pond",
                "Yishun Pond",
                [103.83952, 1.42643],
                ["local-communities", "neighbourhood-history"],
                "A former tidal inlet turned neighbourhood park beside Yishun town centre.",
                "Yishun Pond is a landscaped waterbody beside Yishun town centre. Its paths and boardwalks make it a quiet stop after the exposed dam road.",
                (
                    "Yishun Pond began as a tidal inlet and was transformed into a landscaped pond as Yishun New Town "
                    "developed. It now forms a neighbourhood park beside the town centre.\n"
                    "The pond is used by residents for walks and exercise. Keep to the paths, give way to pedestrians "
                    "and do not feed the wildlife."
                ),
                "Former tidal inlet; landscaped as Yishun New Town developed; now a neighbourhood park beside the town centre.",
                "The pond is a small example of the new-town approach: water, planting and paths designed as public amenity.",
                "Open daily.",
                "Free.",
                "Level paths and boardwalks; some steps.",
                "Use public racks; dismount on boardwalks.",
                [
                    _nparks(
                        "Yishun Pond Park",
                        "yishun-pond-park",
                        "Park location, waterbody and amenities.",
                    )
                ],
            ),
        ],
        is_loop=False,
    ),
    _route(
        "sembawang-hot-spring-park-naval-past",
        "Sembawang: Hot Spring, Park and Naval Past",
        "Sembawang",
        ["architecture", "neighbourhood-history", "local-communities"],
        "A northern ride from Singapore's only mainland hot spring to Sembawang Park and its colonial seafront.",
        (
            "This route starts at Sembawang Hot Spring Park, continues to Sembawang Park and finishes at Beaulieu House. "
            "Sembawang Road carries fast traffic: use the service roads, cross at signals and slow down in the park "
            "entrances. The line is a demo fixture and has not been field verified."
        ),
        [
            _stop(
                "sembawang-hot-spring-park",
                "Sembawang Hot Spring Park",
                [103.82280, 1.43437],
                ["local-communities", "neighbourhood-history"],
                "Singapore's only mainland hot spring, now a landscaped public park.",
                "Sembawang Hot Spring Park is the only hot spring on mainland Singapore. Its water is channelled into a public footbath and the surrounding park is landscaped for visitors.",
                (
                    "Sembawang Hot Spring was discovered in 1909 and became a popular local spot. For decades visitors "
                    "collected the warm water in containers; the site was later landscaped as a public park.\n"
                    "The park opened in 2020 with a cascading footbath and education displays. Water temperatures are hot: "
                    "follow the safety notices, supervise children and do not use the water for drinking."
                ),
                "Hot spring discovered in 1909; only mainland hot spring in Singapore; traditionally used by local visitors; landscaped park opened in 2020.",
                "The spring is a rare natural feature in a highly engineered island. Its public footbath is a small piece of social infrastructure.",
                "Park open daily; footbath hours may differ.",
                "Free.",
                "Level park paths; footbath has steps and handrails.",
                "Use public racks at the park entrance; do not ride on the footbath deck.",
                [
                    _wiki(
                        "Sembawang Hot Spring Park",
                        "https://en.wikipedia.org/wiki/Sembawang_Hot_Spring_Park",
                        "1909 discovery, traditional use and 2020 park opening.",
                    )
                ],
            ),
            _stop(
                "sembawang-park",
                "Sembawang Park",
                [103.83615, 1.46136],
                ["architecture", "neighbourhood-history"],
                "A seafront park on the former British naval base, with a beach and colonial-era buildings nearby.",
                "Sembawang Park faces the Johor Strait on the edge of the former British naval base. Its beach, lawns and nearby black-and-white houses recall the area's naval history.",
                (
                    "Sembawang Park occupies part of the former British naval base at Sembawang. The base was developed "
                    "in the 1930s and was a major Royal Navy facility before and during the Second World War.\n"
                    "The park now provides beach access, lawns and paths. The surrounding area retains colonial-era "
                    "buildings and black-and-white houses. Keep off the breakwater and follow park notices."
                ),
                "Located on the former British naval base; base developed in the 1930s; park provides beach access and lawns; colonial-era buildings survive nearby.",
                "The park is a leisure space layered over a strategic military landscape. The black-and-white houses are the clearest surviving clue.",
                "Open daily; beach conditions vary.",
                "Free.",
                "Level park paths; some sandy beach access.",
                "Use public racks; do not ride onto the beach or breakwater.",
                [
                    _wiki(
                        "Sembawang Park",
                        "https://en.wikipedia.org/wiki/Sembawang_Park",
                        "Naval-base context, park location and facilities.",
                    ),
                    _nparks(
                        "Sembawang Park",
                        "sembawang-park",
                        "Current park access and facilities.",
                    ),
                ],
            ),
            _stop(
                "beaulieu-house",
                "Beaulieu House",
                [103.83689, 1.46337],
                ["architecture", "neighbourhood-history"],
                "A colonial seafront house built for the naval base, now a restaurant.",
                "Beaulieu House is a colonial bungalow on the Sembawang seafront. Built in the early twentieth century, it later served the British naval base and is now a restaurant.",
                (
                    "Beaulieu House was built in the early twentieth century as a seafront residence and later became "
                    "associated with the British naval base at Sembawang. Its wide verandahs and waterfront setting are "
                    "typical of colonial-era bungalows.\n"
                    "The house is now used as a restaurant. Visitors may view the exterior from the park; check the "
                    "restaurant's own hours before planning a meal."
                ),
                "Early twentieth-century colonial bungalow; associated with the Sembawang naval base; now a restaurant.",
                "The house is the most legible surviving piece of the naval base's domestic architecture.",
                "Exterior view from the park; restaurant hours vary.",
                "Free to view from the park; restaurant charges apply.",
                "Level park paths; the house itself has steps.",
                "Use public racks in Sembawang Park; do not block the restaurant driveway.",
                [
                    _wiki(
                        "Sembawang",
                        "https://en.wikipedia.org/wiki/Sembawang",
                        "Naval-base history and colonial-era built heritage.",
                    )
                ],
            ),
        ],
        is_loop=False,
    ),
    _route(
        "kranji-woodlands-memorial-reservoir-waterfront",
        "Kranji and Woodlands: Memorial, Reservoir and Waterfront",
        "Kranji and Woodlands",
        ["architecture", "neighbourhood-history", "local-communities"],
        "A long northern ride linking the Kranji War Memorial, Kranji Reservoir Park and Woodlands Waterfront.",
        (
            "This is the longest route in the set. It starts at Kranji War Memorial, continues to Kranji Reservoir Park "
            "and finishes at Woodlands Waterfront Park. Kranji Way and Woodlands Road carry fast traffic: use the "
            "service roads and crossings, and carry lights for the return. The line is a demo fixture and has not been "
            "field verified."
        ),
        [
            _stop(
                "kranji-war-memorial",
                "Kranji War Memorial",
                [103.75730, 1.41900],
                ["architecture", "neighbourhood-history"],
                "A Commonwealth war cemetery and memorial on a quiet hillside in northern Singapore.",
                "Kranji War Memorial commemorates men and women who died in the Second World War. Its lawns, headstones and memorial walls sit on a low hill above Woodlands Road.",
                (
                    "Kranji War Memorial is a Commonwealth war cemetery and memorial dedicated to those who died in the "
                    "Second World War, including civilians and service personnel from many countries.\n"
                    "The cemetery is laid out on a hillside and includes the Singapore State Cemetery. It is a place for "
                    "quiet remembrance: keep voices low, do not climb on the memorials and follow the site's notices."
                ),
                "Commonwealth war cemetery and memorial for Second World War dead; includes the Singapore State Cemetery; located on a hillside off Woodlands Road.",
                "The memorial is the most solemn stop on the northern route. Give it time and silence.",
                "Open daily; check current hours.",
                "Free.",
                "Paved paths and lawns; some slopes.",
                "Park at the entrance racks; do not ride between the headstones.",
                [
                    _wiki(
                        "Kranji War Memorial",
                        "https://en.wikipedia.org/wiki/Kranji_War_Memorial",
                        "Memorial purpose, location and cemetery layout.",
                    )
                ],
            ),
            _stop(
                "kranji-reservoir-park",
                "Kranji Reservoir Park",
                [103.73781, 1.43969],
                ["neighbourhood-history", "local-communities"],
                "A waterside park beside Kranji Reservoir, popular with anglers and birdwatchers.",
                "Kranji Reservoir Park overlooks the reservoir and the Straits of Johor. Its quiet banks are popular with anglers and birdwatchers.",
                (
                    "Kranji Reservoir was formed by damming the Kranji River, and the surrounding park provides access to "
                    "the water's edge. The reservoir is part of Singapore's water system.\n"
                    "The park is quiet and exposed, with limited shade. Keep to the paths, give anglers space, carry water "
                    "and do not enter the water or fish outside permitted areas."
                ),
                "Reservoir formed by damming the Kranji River; park provides waterside access; part of Singapore's water system.",
                "The reservoir is a reminder that Singapore's northern landscape is both rural and engineered.",
                "Open daily; fishing areas have their own rules.",
                "Free.",
                "Level park paths; some uneven banks.",
                "Use public racks; do not ride onto the reservoir edge.",
                [
                    _wiki(
                        "Kranji Reservoir Park",
                        "https://en.wikipedia.org/wiki/Kranji_Reservoir_Park",
                        "Reservoir formation, park location and recreation.",
                    ),
                    _nparks(
                        "Kranji Reservoir Park",
                        "kranji-reservoir-park",
                        "Current park access and facilities.",
                    ),
                ],
            ),
            _stop(
                "woodlands-waterfront-park",
                "Woodlands Waterfront Park",
                [103.78054, 1.45315],
                ["local-communities", "neighbourhood-history"],
                "A waterfront promenade facing the Johor Strait, with a view of the Causeway.",
                "Woodlands Waterfront Park runs along the northern coast with views across the Johor Strait. Its promenade and jetty are popular at sunset.",
                (
                    "Woodlands Waterfront Park opened in 2011 along the northern coast of Singapore. Its promenade "
                    "faces the Johor Strait and the Malaysian coast, and the Causeway is visible to the east.\n"
                    "The park is exposed and busy at weekends. Keep to the paths, do not ride onto the jetty and use "
                    "lights after dark."
                ),
                "Opened in 2011; waterfront promenade facing the Johor Strait; views of the Malaysian coast and the Causeway.",
                "The park makes Singapore's northern edge visible: the strait, the Causeway and the daily cross-border traffic.",
                "Open daily; jetty hours may differ.",
                "Free.",
                "Level promenade; some steps to the jetty.",
                "Use public racks; do not ride onto the jetty.",
                [
                    _wiki(
                        "Woodlands, Singapore",
                        "https://en.wikipedia.org/wiki/Woodlands,_Singapore",
                        "Woodlands waterfront location and northern-coast context.",
                    ),
                    _nparks(
                        "Woodlands Waterfront Park",
                        "woodlands-waterfront-park",
                        "Current park access and facilities.",
                    ),
                ],
            ),
        ],
        is_loop=False,
    ),
    _route(
        "bukit-timah-railway-surrender-rainforest",
        "Bukit Timah: Railway, Surrender and Rainforest",
        "Bukit Timah",
        ["architecture", "neighbourhood-history", "local-communities"],
        "A western ride from the old Bukit Timah railway station to the Ford Factory and the rainforest reserve.",
        (
            "This route starts at Bukit Timah Railway Station, continues to the Former Ford Factory and finishes at "
            "Bukit Timah Nature Reserve. Upper Bukit Timah Road is busy: use the service roads and crossings, and do "
            "not ride the mountain-bike trails in the reserve. The line is a demo fixture and has not been field verified."
        ),
        [
            _stop(
                "bukit-timah-railway-station",
                "Bukit Timah Railway Station",
                [103.78111, 1.33417],
                ["architecture", "neighbourhood-history"],
                "A conserved 1932 railway station on the former Malayan railway line.",
                "Bukit Timah Railway Station opened in 1932 on the Malayan railway. It closed in 2011 and has been conserved as part of the Green Corridor.",
                (
                    "Bukit Timah Railway Station opened in 1932 on the railway line between Singapore and Malaysia. It "
                    "was a small but important stop on the route that carried passengers and goods through the island.\n"
                    "The station closed in 2011 when the railway moved to Woodlands. The building and tracks have been "
                    "conserved as part of the Rail Corridor, a green route for walkers and cyclists."
                ),
                "Opened in 1932 on the Malayan railway; closed in 2011 when the line moved to Woodlands; conserved as part of the Rail Corridor.",
                "The station is a rare surviving piece of railway architecture and a gateway to the Rail Corridor.",
                "The station building has limited opening hours; the Rail Corridor is open daily.",
                "Free.",
                "Level platform and corridor paths; some uneven surfaces.",
                "Use the Rail Corridor racks; dismount at the station platform.",
                [
                    _wiki(
                        "Bukit Timah Railway Station",
                        "https://en.wikipedia.org/wiki/Bukit_Timah_railway_station",
                        "1932 opening, railway use and 2011 closure.",
                    )
                ],
            ),
            _stop(
                "former-ford-factory",
                "Former Ford Factory",
                [103.76890, 1.35280],
                ["architecture", "neighbourhood-history"],
                "The 1941 factory where British forces surrendered Singapore to Japan in 1942.",
                "The Former Ford Factory was built in 1941 as a car plant. In February 1942 it was the site of the British surrender, and it now houses a museum on the occupation.",
                (
                    "The Former Ford Factory opened in 1941 as an assembly plant for Ford vehicles. After the Japanese "
                    "invasion, it became the site of the British surrender on 15 February 1942.\n"
                    "The building now houses a museum about the fall of Singapore and the Japanese Occupation. It was "
                    "gazetted a national monument in 2006. Check current museum hours and ticketing before visiting."
                ),
                "Built in 1941 as a Ford assembly plant; site of the British surrender on 15 February 1942; now a museum; gazetted a national monument in 2006.",
                "The building is a stark example of how ordinary industrial architecture can become a national memory site.",
                "Usually Tuesday to Sunday; check current hours.",
                "Ticketed; check free-entry periods.",
                "Step-free access and lifts; some galleries are dimly lit.",
                "Use public racks at the entrance; do not block the driveway.",
                [
                    _wiki(
                        "Former Ford Factory",
                        "https://en.wikipedia.org/wiki/Former_Ford_Factory",
                        "1941 construction, 1942 surrender, museum use and national-monument status.",
                    )
                ],
            ),
            _stop(
                "bukit-timah-nature-reserve",
                "Bukit Timah Nature Reserve",
                [103.77663, 1.34831],
                ["neighbourhood-history", "local-communities"],
                "A primary rainforest reserve around Singapore's highest natural hill.",
                "Bukit Timah Nature Reserve protects one of the last patches of primary rainforest in Singapore. Its trails climb Bukit Timah Hill, the island's highest natural point.",
                (
                    "Bukit Timah Nature Reserve covers about 160 hectares around Bukit Timah Hill, Singapore's highest "
                    "natural point at about 165 metres. It protects one of the country's last patches of primary "
                    "rainforest.\n"
                    "The reserve is not a cycling venue: bicycles are not allowed on the nature trails. Park at the "
                    "visitor centre, lock the bicycle and walk. Carry water, stay on marked trails and do not feed wildlife."
                ),
                "About 160 hectares; protects primary rainforest; Bukit Timah Hill is Singapore's highest natural point at about 165 metres; bicycles are not allowed on the nature trails.",
                "The reserve is the green counterweight to the industrial and military history on this route.",
                "Visitor centre and trails usually open daily; check current notices.",
                "Free.",
                "Steep trails and steps; not suitable for bicycles.",
                "Park at the visitor centre racks; do not ride the nature trails.",
                [
                    _wiki(
                        "Bukit Timah Nature Reserve",
                        "https://en.wikipedia.org/wiki/Bukit_Timah_Nature_Reserve",
                        "Reserve size, primary rainforest and hill height.",
                    ),
                    _nparks(
                        "Bukit Timah Nature Reserve",
                        "bukit-timah-nature-reserve",
                        "Current reserve access and trail rules.",
                    ),
                ],
            ),
        ],
        is_loop=False,
    ),
    _route(
        "queenstown-first-satellite-town",
        "Queenstown: Singapore's First Satellite Town",
        "Queenstown",
        ["architecture", "neighbourhood-history", "local-communities"],
        "A short western loop through Queenstown's early public housing, library and hospital.",
        (
            "This loop starts at Queenstown Public Library, continues through the Dawson estate and finishes at "
            "Alexandra Hospital. Commonwealth Avenue and Alexandra Road are busy: use the service roads and crossings, "
            "and slow down in the market areas. The line is a demo fixture and has not been field verified."
        ),
        [
            _stop(
                "queenstown-public-library",
                "Queenstown Public Library",
                [103.80536, 1.29864],
                ["architecture", "neighbourhood-history", "local-communities"],
                "The first full-time branch library built by the National Library, opened in 1970.",
                "Queenstown Public Library opened in 1970 as the first full-time branch library built by the National Library. Its building has served generations of Queenstown residents.",
                (
                    "Queenstown Public Library opened in 1970 as the first full-time branch library built by the "
                    "National Library in its plan to decentralise reading services. It was built to serve the new "
                    "Queenstown estate and has been refurbished while keeping its original character.\n"
                    "The library remains a public reading and study space. Keep noise down, use the racks outside and do "
                    "not block the entrance."
                ),
                "Opened in 1970; first full-time branch library built by the National Library; serves the Queenstown estate; still a public library.",
                "The library shows that public housing was planned with social infrastructure, not only flats.",
                "Library hours vary; check the National Library Board's current hours.",
                "Free.",
                "Step-free access and lifts.",
                "Use the library racks; do not block the entrance.",
                [
                    _wiki(
                        "Queenstown Public Library",
                        "https://en.wikipedia.org/wiki/Queenstown_Public_Library",
                        "1970 opening and library role.",
                    )
                ],
            ),
            _stop(
                "dawson-estate",
                "Dawson Estate",
                [103.81037, 1.29331],
                ["architecture", "neighbourhood-history", "local-communities"],
                "An early public-housing estate with some of Queenstown's oldest high-rise blocks.",
                "Dawson Estate was developed in the 1950s and 1960s as part of Queenstown. Its early high-rise blocks and later redevelopment show the changing shape of public housing.",
                (
                    "Dawson Estate is part of Queenstown, Singapore's first satellite town. It was developed from the "
                    "1950s by the Singapore Improvement Trust and later by the HDB.\n"
                    "The estate has been redeveloped several times, with older blocks replaced by denser housing. Its "
                    "streets and surviving blocks record the transition from low-rise colonial housing to high-rise "
                    "public housing."
                ),
                "Part of Queenstown, Singapore's first satellite town; developed from the 1950s by the Singapore Improvement Trust and later the HDB; redeveloped over time.",
                "Dawson is less a single monument than a record of constant renewal. Look for the older blocks among the new towers.",
                "Public streets and common areas.",
                "Free.",
                "Level streets and covered walkways; some slopes.",
                "Use public racks; do not block residents' access.",
                [
                    _wiki(
                        "Queenstown, Singapore",
                        "https://en.wikipedia.org/wiki/Queenstown,_Singapore",
                        "First satellite town, SIT/HDB development and estate history.",
                    )
                ],
            ),
            _stop(
                "alexandra-hospital",
                "Alexandra Hospital",
                [103.80111, 1.28679],
                ["architecture", "neighbourhood-history"],
                "A hospital with Second World War history and a long role in western Singapore.",
                "Alexandra Hospital began as a British military hospital. Its grounds and surviving buildings recall both its medical role and the violence of the Japanese Occupation.",
                (
                    "Alexandra Hospital was built as a British military hospital and served colonial and military "
                    "communities. During the Second World War it was the site of a massacre of hospital staff and "
                    "patients by Japanese forces in 1942.\n"
                    "The hospital is now a public general hospital. The site includes memorial markers; visitors should "
                    "respect patients and staff and keep to public areas."
                ),
                "Former British military hospital; site of a 1942 massacre during the Japanese Occupation; now a public general hospital.",
                "The hospital is a difficult but necessary stop: medical care and wartime violence occupy the same grounds.",
                "Hospital grounds open to visitors; clinical areas are restricted.",
                "Free to enter public areas.",
                "Step-free access and lifts; follow hospital signage.",
                "Use public racks at the entrance; do not block ambulance access.",
                [
                    _wiki(
                        "Alexandra Hospital",
                        "https://en.wikipedia.org/wiki/Alexandra_Hospital",
                        "Military-hospital origins, 1942 history and current role.",
                    )
                ],
            ),
        ],
    ),
    _route(
        "toa-payoh-model-town-playgrounds",
        "Toa Payoh: A Model Town and Its Playgrounds",
        "Toa Payoh",
        ["architecture", "neighbourhood-history", "local-communities"],
        "A compact loop through Toa Payoh's neighbourhood market, HDB Hub and the famous dragon playground.",
        (
            "This loop starts at Toa Payoh West Market & Food Centre, continues to HDB Hub and finishes at the Dragon "
            "Playground. The town centre is busy with buses and pedestrians: use the covered walkways and crossings, "
            "and dismount in the market and playground areas. The line is a demo fixture and has not been field verified."
        ),
        [
            _stop(
                "toa-payoh-west-market",
                "Toa Payoh West Market & Food Centre",
                [103.84473, 1.33817],
                ["architecture", "neighbourhood-history", "local-communities"],
                "A neighbourhood market and hawker centre serving the western edge of Toa Payoh New Town.",
                "Toa Payoh West Market & Food Centre combines a wet market and hawker stalls in Lorong 1 Toa Payoh. It is one of the everyday institutions that made the new town work.",
                (
                    "Toa Payoh West Market & Food Centre serves the western neighbourhood of Toa Payoh New Town, which "
                    "was developed by the HDB from the 1960s as one of Singapore's first planned new towns.\n"
                    "The market and food centre are working spaces: keep walkways clear, park bicycles away from stall "
                    "frontages and ask before photographing vendors or customers."
                ),
                "Neighbourhood market and food centre in Lorong 1 Toa Payoh; serves the western part of Toa Payoh New Town, developed by the HDB from the 1960s.",
                "The market shows the everyday side of the model town: housing was planned together with markets, schools and transport.",
                "Market hours vary by stall; mornings are busiest.",
                "Free entry; pay individual vendors.",
                "Level access from the surrounding streets; crowded aisles.",
                "Use public racks at the market edge; do not block loading bays.",
                [
                    _wiki(
                        "Toa Payoh",
                        "https://en.wikipedia.org/wiki/Toa_Payoh",
                        "Toa Payoh New Town development and neighbourhood context.",
                    )
                ],
            ),
            _stop(
                "hdb-hub-toa-payoh",
                "HDB Hub",
                [103.84852, 1.33198],
                ["architecture", "neighbourhood-history", "local-communities"],
                "The headquarters of Singapore's public-housing authority, with show flats and a public gallery.",
                "HDB Hub is the headquarters of the Housing and Development Board. Its show flats and public areas explain how Singapore's public-housing system works.",
                (
                    "HDB Hub houses the Housing and Development Board, the agency responsible for most of Singapore's "
                    "public housing. The complex includes offices, a mall and show flats used by prospective buyers.\n"
                    "Public areas and show flats are generally open during business hours. The building is a working "
                    "office, so keep noise down and follow visitor signage."
                ),
                "Headquarters of the Housing and Development Board; includes offices, retail and show flats; public areas generally open during business hours.",
                "HDB Hub is where the abstract housing system becomes visible: show flats, queues and the business of home ownership.",
                "Public areas usually open during business hours; check show-flat hours.",
                "Free to enter public areas.",
                "Step-free access and lifts.",
                "Use public racks at the mall; do not block the bus interchange.",
                [
                    _wiki(
                        "Housing and Development Board",
                        "https://en.wikipedia.org/wiki/Housing_and_Development_Board",
                        "HDB role and public-housing system.",
                    )
                ],
            ),
            _stop(
                "dragon-playground-toa-payoh",
                "Dragon Playground",
                [103.85433, 1.33199],
                ["architecture", "neighbourhood-history", "local-communities"],
                "A 1979 playground in the shape of a dragon, one of Singapore's best-loved old playgrounds.",
                "The Dragon Playground in Lorong 6 Toa Payoh was built in 1979. Its tiled dragon body and slide make it one of the few surviving playgrounds from Singapore's early HDB era.",
                (
                    "The Dragon Playground in Lorong 6 Toa Payoh was built in 1979, when many HDB estates had "
                    "distinctive locally designed playgrounds. Its dragon shape, tiled body and slide made it a "
                    "neighbourhood landmark.\n"
                    "The playground has been preserved and remains a public play area. Children have priority; park "
                    "bicycles away from the play equipment and do not climb on the dragon's back."
                ),
                "Built in 1979 in Lorong 6 Toa Payoh; one of the surviving locally designed playgrounds from Singapore's early HDB era; still a public play area.",
                "The dragon is a piece of everyday heritage that residents fought to keep. Its survival says as much about attachment as about design.",
                "Open daily; children have priority.",
                "Free.",
                "Playground surfaces are soft; surrounding paths are level.",
                "Park bicycles away from the play equipment; dismount in the playground.",
                [
                    _wiki(
                        "Toa Payoh",
                        "https://en.wikipedia.org/wiki/Toa_Payoh",
                        "Toa Payoh estate history and community landmarks.",
                    )
                ],
            ),
        ],
    ),
    _route(
        "jurong-town-hall-lake-gardens",
        "Jurong: Town Hall, Lake and Gardens",
        "Jurong",
        ["architecture", "neighbourhood-history", "local-communities"],
        "A western loop linking Jurong Town Hall, the Chinese Garden and Jurong Lake Gardens.",
        (
            "This loop starts at Jurong Town Hall, continues to the Chinese Garden and finishes at Jurong Lake Gardens. "
            "Boon Lay Way and the garden approaches are busy: use the crossings and shared paths, and do not ride on "
            "the garden's soft landscaping. The line is a demo fixture and has not been field verified."
        ),
        [
            _stop(
                "jurong-town-hall",
                "Jurong Town Hall",
                [103.74287, 1.32843],
                ["architecture", "neighbourhood-history"],
                "The 1974 headquarters of the Jurong Town Corporation, now a national monument.",
                "Jurong Town Hall was built in 1974 as the headquarters of the Jurong Town Corporation. Its brutalist form and symbolic position record Singapore's industrialisation drive.",
                (
                    "Jurong Town Hall was completed in 1974 as the headquarters of the Jurong Town Corporation, the "
                    "agency that developed Jurong Industrial Estate. Its design combines offices, a council chamber and "
                    "a public presence.\n"
                    "The building was gazetted a national monument in 2015 and has been adapted for new uses. View it "
                    "from the public forecourt and check current access before entering."
                ),
                "Completed in 1974 as the Jurong Town Corporation headquarters; associated with the development of Jurong Industrial Estate; gazetted a national monument in 2015.",
                "The building is a monument to the administrative side of industrialisation: planning, land and authority.",
                "Public forecourt open; interior access varies.",
                "Free to view the exterior.",
                "Level forecourt; interior access varies.",
                "Use public racks nearby; do not block the entrance.",
                [
                    _wiki(
                        "Jurong Town Hall",
                        "https://en.wikipedia.org/wiki/Jurong_Town_Hall",
                        "1974 construction, JTC role and national-monument status.",
                    )
                ],
            ),
            _stop(
                "chinese-garden-singapore",
                "Chinese Garden",
                [103.72902, 1.33859],
                ["architecture", "cultural-landmarks"],
                "A Suzhou-style garden on an island in Jurong Lake, opened in 1975.",
                "The Chinese Garden is a Suzhou-style landscape on an island in Jurong Lake. Its pagodas, bridges and rockeries were designed as a cultural counterpart to the industrial estate.",
                (
                    "The Chinese Garden opened in 1975 on an island in Jurong Lake. It was designed in the Suzhou style, "
                    "with pavilions, bridges, rockeries and a seven-storey pagoda.\n"
                    "The garden was conceived as a cultural and recreational counterweight to the surrounding industrial "
                    "estate. It is part of Jurong Lake Gardens; check current opening hours and access points."
                ),
                "Opened in 1975; Suzhou-style garden on an island in Jurong Lake; includes pavilions, bridges and a seven-storey pagoda; part of Jurong Lake Gardens.",
                "The garden is a deliberate piece of place-making: industry on one shore, classical landscape on the other.",
                "Usually open daily; check current hours.",
                "Free entry to the gardens; some attractions charge.",
                "Level paths and bridges; some steps to pavilions.",
                "Use public racks at the garden entrances; do not ride on soft paths.",
                [
                    _wiki(
                        "Chinese Garden, Singapore",
                        "https://en.wikipedia.org/wiki/Chinese_Garden,_Singapore",
                        "1975 opening, Suzhou style and Jurong Lake location.",
                    )
                ],
            ),
            _stop(
                "jurong-lake-gardens",
                "Jurong Lake Gardens",
                [103.72833, 1.33806],
                ["architecture", "neighbourhood-history", "local-communities"],
                "Singapore's national garden in the west, combining lakeside trails and community spaces.",
                "Jurong Lake Gardens brings together the Chinese Garden, Japanese Garden and Lakeside Garden. Its trails and lawns have become a major western recreation destination.",
                (
                    "Jurong Lake Gardens is Singapore's national garden in the west. It combines the Chinese Garden, "
                    "Japanese Garden and Lakeside Garden around Jurong Lake.\n"
                    "The gardens opened in stages, with Lakeside Garden opening in 2019. They are popular with families "
                    "and cyclists; keep to the shared paths, slow down at blind corners and do not ride on lawns or "
                    "planting beds."
                ),
                "National garden in western Singapore; combines the Chinese Garden, Japanese Garden and Lakeside Garden; Lakeside Garden opened in 2019.",
                "The gardens show how Jurong's industrial identity is being balanced with large-scale public landscape.",
                "Open daily; some attractions have separate hours.",
                "Free entry to the gardens; some attractions charge.",
                "Level shared paths; some steps and boardwalks.",
                "Use the garden racks; dismount on crowded boardwalks.",
                [
                    _wiki(
                        "Jurong Lake Gardens",
                        "https://en.wikipedia.org/wiki/Jurong_Lake_Gardens",
                        "Garden composition, Lakeside Garden opening and location.",
                    )
                ],
            ),
        ],
    ),
    _route(
        "clementi-west-coast-town-to-sea",
        "Clementi and the West Coast: Town Centre to Sea",
        "Clementi and West Coast",
        ["architecture", "neighbourhood-history", "local-communities"],
        "A western ride from Clementi town centre through West Coast Park to Pasir Panjang.",
        (
            "This route starts at Clementi Town Centre, continues to West Coast Park and finishes at Pasir Panjang. "
            "West Coast Road and Pasir Panjang Road carry fast traffic: use the service roads and crossings, and keep "
            "left on the park connector. The line is a demo fixture and has not been field verified."
        ),
        [
            _stop(
                "clementi-town-centre",
                "Clementi Town Centre",
                [103.76508, 1.31326],
                ["architecture", "neighbourhood-history", "local-communities"],
                "A 1970s HDB town centre with an integrated bus interchange and market.",
                "Clementi Town Centre was developed in the 1970s as the heart of Clementi New Town. Its bus interchange, market and shops remain a busy local hub.",
                (
                    "Clementi New Town was developed in the 1970s to house a growing population in western Singapore. "
                    "The town centre was planned around a bus interchange, market and shops.\n"
                    "The centre has been upgraded over the years but remains a working neighbourhood hub. It is busy "
                    "at peak hours; park away from the interchange and keep the covered walkways clear."
                ),
                "Clementi New Town developed in the 1970s; town centre planned around a bus interchange, market and shops; remains a busy local hub.",
                "The town centre is a good example of the HDB model: housing, transport and daily shopping in one planned cluster.",
                "Businesses and the market keep their own hours; peak hours are busy.",
                "Free.",
                "Level covered walkways; crowded at peak hours.",
                "Use public racks; do not block the bus interchange.",
                [
                    _wiki(
                        "Clementi, Singapore",
                        "https://en.wikipedia.org/wiki/Clementi,_Singapore",
                        "New-town development and town-centre context.",
                    )
                ],
            ),
            _stop(
                "west-coast-park",
                "West Coast Park",
                [103.77328, 1.28835],
                ["local-communities", "neighbourhood-history"],
                "A large coastal park with lawns, playgrounds and a promenade facing Jurong Island.",
                "West Coast Park is a large coastal park in western Singapore. Its lawns, playgrounds and promenade make it a popular family destination.",
                (
                    "West Coast Park covers about 50 hectares along the western coast. It was developed on reclaimed land "
                    "and provides lawns, playgrounds, barbecue areas and a promenade.\n"
                    "The park faces the industrial skyline of Jurong Island and the southern waterfront. Keep to the "
                    "shared paths, slow down near playgrounds and do not ride on the lawns."
                ),
                "About 50 hectares; developed on reclaimed land; includes lawns, playgrounds, barbecue areas and a promenade; faces Jurong Island.",
                "The park's view is a working seascape of ships and industry, not a tropical beach postcard.",
                "Open daily; some facilities close at night.",
                "Free.",
                "Level paths and lawns; some sandy edges.",
                "Use park racks; dismount near playgrounds.",
                [
                    _wiki(
                        "West Coast Park",
                        "https://en.wikipedia.org/wiki/West_Coast_Park",
                        "Park size, reclaimed-land setting and facilities.",
                    ),
                    _nparks(
                        "West Coast Park",
                        "west-coast-park",
                        "Current park access and facilities.",
                    ),
                ],
            ),
            _stop(
                "pasir-panjang",
                "Pasir Panjang",
                [103.79148, 1.27620],
                ["neighbourhood-history", "local-communities"],
                "A coastal road and former military area with a significant Second World War history.",
                "Pasir Panjang is a coastal stretch of western Singapore. Its name means long sand, and its wartime history includes the 1942 battle for Pasir Panjang.",
                (
                    "Pasir Panjang means long sand in Malay, a reference to the old coastal edge. The area was largely "
                    "rural and military land before port and industrial development.\n"
                    "In February 1942, the battle for Pasir Panjang was fought nearby as British and Commonwealth forces "
                    "tried to hold the western approach to Singapore. Today the area is dominated by port and logistics "
                    "infrastructure; ride defensively on the busy roads."
                ),
                "Name meaning long sand; formerly rural and military land; site of the 1942 battle for Pasir Panjang; now dominated by port and logistics infrastructure.",
                "The contrast between the wartime battlefield and today's container port is one of the starkest on the island.",
                "Public roads and park connectors; port areas are restricted.",
                "Free.",
                "Level roads and shared paths; heavy traffic.",
                "Use the park connector and service roads; do not enter port areas.",
                [
                    _wiki(
                        "Pasir Panjang",
                        "https://en.wikipedia.org/wiki/Pasir_Panjang",
                        "Place-name meaning, military history and modern development.",
                    )
                ],
            ),
        ],
        is_loop=False,
    ),
    _route(
        "mount-faber-telok-blangah-ridge-bridge-battery",
        "Mount Faber and Telok Blangah: Ridge, Bridge and Battery",
        "Mount Faber and Telok Blangah",
        ["architecture", "neighbourhood-history", "local-communities"],
        "A southern ride over Mount Faber, across Henderson Waves and down to Labrador Nature Reserve.",
        (
            "This route starts at Mount Faber, crosses Henderson Waves and finishes at Labrador Nature Reserve. The "
            "Southern Ridges paths are steep and shared with pedestrians: walk the bicycle on stairs, use lights under "
            "the canopy and do not ride the narrow boardwalks. The line is a demo fixture and has not been field verified."
        ),
        [
            _stop(
                "mount-faber",
                "Mount Faber",
                [103.81765, 1.27357],
                ["architecture", "neighbourhood-history"],
                "A 94-metre hill with cable-car views over the harbour and the Southern Ridges.",
                "Mount Faber is a 94-metre hill above Telok Blangah. Its cable car, viewing points and ridge paths make it a gateway to the Southern Ridges.",
                (
                    "Mount Faber is a hill about 94 metres high overlooking the harbour and the southern coast. It was "
                    "named after Charles Edward Faber, a colonial engineer, and became a popular lookout and recreation "
                    "spot.\n"
                    "The Singapore Cable Car connects the hill to Sentosa, and the Southern Ridges trails begin nearby. "
                    "The roads are steep; use low gears and give way to pedestrians on the shared paths."
                ),
                "About 94 metres high; named after colonial engineer Charles Edward Faber; cable-car connection to Sentosa; access point for the Southern Ridges.",
                "The hill is a rare place to read Singapore's southern geography: harbour, ridges, port and Sentosa in one view.",
                "Open daily; cable-car and attraction hours vary.",
                "Free to walk or ride the public roads; cable car is ticketed.",
                "Steep roads and paths; some steps.",
                "Use low gears; dismount on stairs and crowded viewpoints.",
                [
                    _wiki(
                        "Mount Faber",
                        "https://en.wikipedia.org/wiki/Mount_Faber",
                        "Hill height, naming and cable-car/ridge context.",
                    )
                ],
            ),
            _stop(
                "henderson-waves",
                "Henderson Waves",
                [103.81541, 1.27605],
                ["architecture", "local-communities"],
                "A wave-shaped pedestrian bridge linking Mount Faber and Telok Blangah Hill.",
                "Henderson Waves is a 274-metre pedestrian bridge with a wave-like timber deck. It is the highest pedestrian bridge in Singapore.",
                (
                    "Henderson Waves opened in 2008 and links Mount Faber Park to Telok Blangah Hill Park. Its "
                    "wave-shaped ribs and timber deck make it one of the Southern Ridges' signature structures.\n"
                    "At about 36 metres above Henderson Road, it is the highest pedestrian bridge in Singapore. The "
                    "bridge is for pedestrians; cyclists should dismount and push across, especially at busy times."
                ),
                "Opened in 2008; 274 metres long; about 36 metres above Henderson Road; highest pedestrian bridge in Singapore; links Mount Faber and Telok Blangah Hill.",
                "The bridge is engineering as landscape: a piece of infrastructure designed to be walked slowly.",
                "Open daily; best at sunrise and after rain.",
                "Free.",
                "Timber deck with gentle slopes; stairs at some approaches.",
                "Dismount and push across; do not ride on the timber deck when crowded.",
                [
                    _wiki(
                        "Henderson Waves",
                        "https://en.wikipedia.org/wiki/Henderson_Waves",
                        "Opening date, length, height and pedestrian-bridge status.",
                    )
                ],
            ),
            _stop(
                "labrador-nature-reserve",
                "Labrador Nature Reserve",
                [103.80167, 1.26722],
                ["architecture", "neighbourhood-history", "local-communities"],
                "A coastal nature reserve with a British fort, sea cliffs and wartime history.",
                "Labrador Nature Reserve combines coastal forest, sea cliffs and the remains of a British fort. Its paths and gun emplacements record Singapore's southern defences.",
                (
                    "Labrador Nature Reserve protects a stretch of coastal cliff and forest in southern Singapore. It "
                    "includes the remains of Fort Pasir Panjang, a British coastal fort built in the nineteenth century.\n"
                    "The area was also part of the southern defences during the Second World War. The reserve is now a "
                    "quiet place for walks; bicycles are not allowed on the nature trails, so park at the entrance and "
                    "walk."
                ),
                "Coastal nature reserve; includes the remains of Fort Pasir Panjang, a nineteenth-century British coastal fort; part of Singapore's southern defences in the Second World War; bicycles not allowed on nature trails.",
                "The reserve is where military heritage and coastal ecology overlap. The gun emplacements are best read on foot.",
                "Open daily; check current notices.",
                "Free.",
                "Some steep paths and steps; not fully step-free.",
                "Park at the entrance racks; do not ride the nature trails.",
                [
                    _wiki(
                        "Labrador Nature Reserve",
                        "https://en.wikipedia.org/wiki/Labrador_Nature_Reserve",
                        "Coastal reserve, Fort Pasir Panjang and wartime context.",
                    ),
                    _nparks(
                        "Labrador Nature Reserve",
                        "labrador-nature-reserve",
                        "Current reserve access and trail rules.",
                    ),
                ],
            ),
        ],
        is_loop=False,
    ),
]
