"""Demo content for the four vertical slices.

Every historical claim in heritage content is paired with a dated source URL in
``sources``. Text is deliberately separated into factual and editorial fields.
The demo routes are clearly labelled fixtures, not official trails. Coordinates
are approximate and hand-curated for the demo; they are not a published route
card and have not been field verified.
"""

from __future__ import annotations

ACCESSED = "2026-11-22"

HERITAGE_ROUTE = {
    "slug": "tiong-bahru-neighbourhood-loop",
    "title": "Tiong Bahru: Housing, Market and Community",
    "themes": ["architecture", "local-communities", "neighbourhood-history", "cultural-landmarks"],
    "summary": (
        "A slow neighbourhood loop through Tiong Bahru's public housing, market and community landmarks. "
        "Every historical statement carries a source list; the demo route line is hand-curated and not field verified."
    ),
    "description": (
        "This demo heritage ride links five curated stops in Tiong Bahru. Ride at a walking pace, give way to "
        "pedestrians, and dismount wherever signs or crowded shared streets require it. The route is a demonstration "
        "fixture: section evidence is shown separately from the historical sources, and some links require review. "
        "Audio for each stop unlocks only after you reach that stop and confirm you have stopped."
    ),
    "geometry": [
        [103.83218, 1.28479],
        [103.83360, 1.28415],
        [103.83433, 1.28383],
        [103.83400, 1.28410],
        [103.83414, 1.28441],
        [103.83300, 1.28380],
        [103.83120, 1.28350],
        [103.83101, 1.28333],
        [103.83200, 1.28310],
        [103.83220, 1.28305],
        [103.83220, 1.28390],
        [103.83218, 1.28479],
    ],
    "sections": [
        {
            "name": "Seng Poh Road and Eng Hoon Street",
            "kind": "road_link",
            "coords": [
                [103.83218, 1.28479],
                [103.83360, 1.28415],
                [103.83433, 1.28383],
            ],
            "notes": (
                "Shared street link through the market and temple edge. Dismount and walk where signs or pedestrian "
                "volume require it. Demo line; not field verified."
            ),
        },
        {
            "name": "Tiong Bahru Road crossing approach",
            "kind": "unverified_connector",
            "coords": [
                [103.83433, 1.28383],
                [103.83400, 1.28410],
                [103.83414, 1.28441],
            ],
            "notes": (
                "Approach to the Tiong Bahru Road frontage. Use the marked pedestrian crossing and dismount; "
                "the crossing layout must be checked on site. This connecting section requires review."
            ),
        },
        {
            "name": "Guan Chuan Street lanes",
            "kind": "road_link",
            "coords": [
                [103.83414, 1.28441],
                [103.83300, 1.28380],
                [103.83120, 1.28350],
                [103.83101, 1.28333],
            ],
            "notes": "Residential lanes with pedestrians and parked vehicles. Walking pace; do not block the lane.",
        },
        {
            "name": "Eu Chin Street return",
            "kind": "road_link",
            "coords": [
                [103.83101, 1.28333],
                [103.83200, 1.28310],
                [103.83220, 1.28305],
                [103.83220, 1.28390],
                [103.83218, 1.28479],
            ],
            "notes": "Return through the community centre edge to the market. Dismount where signed.",
        },
    ],
    "evidence": [
        {
            "category": "manual_curation",
            "status": "verified",
            "title": "NHB Roots heritage trail pages for Tiong Bahru",
            "description": "Stop-level source lists use National Heritage Board Roots pages and the URA conservation document.",
            "source_url": "https://www.roots.gov.sg/places/places-landing/Places/landmarks/tiong-bahru-heritage-trail/the-origin-development-of-tiong-bahru",
            "confidence": "high",
            "limitations": "Demo editorial selection. A published trail would require an independent content editor review and field check.",
        },
        {
            "category": "product_estimate",
            "status": "unverified",
            "title": "Hand-curated demo route line",
            "description": "The route line connects the five stops for demonstration purposes.",
            "confidence": "low",
            "limitations": "Not a field-verified route card. Crossings, closures and access must be checked before departure.",
        },
    ],
}

HERITAGE_STOPS = [
    {
        "slug": "tiong-bahru-market",
        "title": "Tiong Bahru Market & Food Centre",
        "location": [103.83218, 1.28479],
        "themes": ["local-communities", "neighbourhood-history"],
        "summary": "A market that has served the estate since the 1950s and remains a daily social anchor.",
        "short_text": (
            "Tiong Bahru Market opened in 1951 as Seng Poh Road Market, built to rehouse street hawkers serving the "
            "growing estate. The market has been rebuilt and now combines a wet market with a food centre. Its "
            "changing stalls and routines remain part of the neighbourhood's daily life."
        ),
        "long_text": (
            "The market was completed in 1950 and opened in March 1951 as Seng Poh Road Market. It gave the fast-growing "
            "Tiong Bahru estate a dedicated hawker and wet-market building. The Roots account records that many early "
            "vendors came from a temporary market of sheds erected in 1940, and that the building hosted community "
            "meetings and served as a polling centre in the early 1950s. It was renamed Tiong Bahru Market after a "
            "revamp in 1993. The market closed for a complete rebuild in the 2000s and reopened as today's two-storey "
            "market and food centre in 2006, incorporating Art Deco references to the surrounding estate. The market "
            "is a workplace as well as a visitor stop: keep walkways clear, park bicycles away from stall frontages, "
            "and treat the hawkers' routines with respect."
        ),
        "factual_content": (
            "NHB Roots records that the market opened in 1951 as Seng Poh Road Market; that early vendors included "
            "hawkers from a temporary 1940 market; that it hosted a 1951 meeting which decided to establish a Tiong "
            "Bahru community centre; that it was renamed Tiong Bahru Market after a 1993 revamp; and that it reopened "
            "in 2006 after a complete rebuild. NHB also notes that the food centre portion was formerly the Lim Liak "
            "Street Hawker Centre."
        ),
        "editorial_interpretation": (
            "The market is presented here as a living civic room rather than a museum exhibit. That is an editorial "
            "framing, separate from the dated facts above."
        ),
        "languages": ["en"],
        "opening_hours": {
            "note": "Market and food centre stall hours vary by stall. Check the market's official listing before visiting.",
        },
        "admission_notes": "No admission ticket is required for the market. Individual businesses set their own hours.",
        "accessibility_notes": (
            "The rebuilt market has lifts and escalators according to NHB's rebuilding account. Access can vary by stall "
            "and crowd level; verify on site."
        ),
        "bicycle_parking_notes": "Park bicycles away from stall frontages and pedestrian routes. Do not wheel bicycles through the market.",
        "sources": [
            {
                "title": "Tiong Bahru Market & Food Centre",
                "publisher": "National Heritage Board, Roots",
                "url": "https://www.roots.gov.sg/stories-landing/stories/hawker-centres/tiong-bahru-market-food-centre",
                "citation": "National Heritage Board, Roots, 'Tiong Bahru Market & Food Centre'. Accessed 22 Nov 2026.",
                "supports_claim": "Opening date, Seng Poh Road Market name, vendor relocation, 1993 renaming and 2006 rebuild.",
                "is_primary": True,
            },
            {
                "title": "A Tiong Bahru Heritage Trail: A Route to Discovery",
                "publisher": "National Heritage Board, Roots",
                "url": "https://www.roots.gov.sg/stories-landing/stories/a-tiong-bahru-heritage-trail-a-route-to-discovery/story",
                "citation": "National Heritage Board, Roots, 'A Tiong Bahru Heritage Trail: A Route to Discovery'. Accessed 22 Nov 2026.",
                "supports_claim": "Trail context and the market's role in the heritage trail.",
                "is_primary": False,
            },
        ],
    },
    {
        "slug": "qi-tian-gong-temple",
        "title": "Tiong Bahru Qi Tian Gong Temple",
        "location": [103.83433, 1.28383],
        "themes": ["cultural-landmarks", "local-communities"],
        "summary": "A Monkey God temple founded in 1920 and at 44 Eng Hoon Street since 1938.",
        "short_text": (
            "Qi Tian Gong is dedicated to the Monkey God, Sun Wukong. NHB Roots and the temple describe it as "
            "Singapore's oldest temple dedicated to the Monkey God. It was founded in 1920 in an attap hut across "
            "Eng Hoon Street and moved to its present shophouse at 44 Eng Hoon Street in 1938."
        ),
        "long_text": (
            "The temple's own history and NHB Roots trace its founding to 1920, when it began in a small attap hut "
            "within a taro garden across Eng Hoon Street. It moved to 44 Eng Hoon Street in 1938. The trustees later "
            "purchased the shophouse in 1985, and the temple was renovated in 1992-93. It holds more than ten Monkey "
            "God statues, some of which are described as nearly a century old. The temple's festival calendar follows "
            "the lunar month, with the Monkey God's birthday observed on the 16th day of the eighth lunar month. "
            "Visitors should check whether the temple is open, dress respectfully, and stay out of areas used for "
            "ritual preparation. This is a place of worship, not a staged attraction."
        ),
        "factual_content": (
            "Founded in 1920 (NHB Roots; temple history), located at 44 Eng Hoon Street since 1938, shophouse "
            "purchased by the trustees in 1985, renovated 1992-93, and described by the temple and NHB as Singapore's "
            "oldest temple dedicated to the Monkey God. The temple's own site lists its collection of Monkey God statues."
        ),
        "editorial_interpretation": (
            "The stop asks riders to treat the temple as an active religious space. This is editorial guidance, not a "
            "historical claim."
        ),
        "languages": ["en"],
        "opening_hours": {
            "note": "Religious use takes priority. Check the temple's official channels for visitor access and festival closures.",
        },
        "admission_notes": "Check current visitor guidance with the temple. Do not enter restricted ritual areas.",
        "accessibility_notes": "The shophouse entrance has steps and a threshold; check access on site. Ask temple staff for guidance.",
        "bicycle_parking_notes": "Dismount at the street edge and park clear of the temple entrance and pedestrian route.",
        "sources": [
            {
                "title": "Monkey God Temple",
                "publisher": "National Heritage Board, Roots",
                "url": "https://www.roots.gov.sg/places/places-landing/places/landmarks/tiong-bahru-heritage-trail/monkey-god-temple",
                "citation": "National Heritage Board, Roots, 'Monkey God Temple'. Accessed 22 Nov 2026.",
                "supports_claim": "Founding in 1920, move to 44 Eng Hoon Street in 1938, 1985 purchase and 1992-93 renovation.",
                "is_primary": True,
            },
            {
                "title": "Tiong Bahru Qi Tian Gong Temple",
                "publisher": "Tiong Bahru Qi Tian Gong Temple",
                "url": "https://www.qitiangong.com.sg/",
                "citation": "Tiong Bahru Qi Tian Gong Temple, official website. Accessed 22 Nov 2026.",
                "supports_claim": "Temple's own account of its history, collection and festival calendar.",
                "is_primary": False,
            },
        ],
    },
    {
        "slug": "tiong-bahru-estate-block-55",
        "title": "Tiong Bahru Estate and Block 55",
        "location": [103.83414, 1.28441],
        "themes": ["architecture", "neighbourhood-history"],
        "summary": "SIT's 1930s public housing estate, conserved for its Art Deco and Streamline Moderne forms.",
        "short_text": (
            "Tiong Bahru's low-rise flats were built by the Singapore Improvement Trust between 1936 and 1941. URA "
            "conservation status covers 20 pre-war blocks and 36 shophouse units. The estate is known for curved "
            "corners, horizontal lines, fair-faced brickwork and rear staircases."
        ),
        "long_text": (
            "The Singapore Improvement Trust, the colonial predecessor of the HDB, developed Tiong Bahru's public "
            "housing estate from 1936. URA's conservation document records 20 pre-war blocks and 36 shophouse units "
            "within the conserved area, and describes the estate as possibly the only intact public housing scheme "
            "of its period in Southeast Asia. The architecture is associated with Art Deco and Streamline Moderne "
            "forms: curved corners, horizontal bands, fair-faced brickwork, rear staircases and internal airwells. "
            "By 1941 the estate contained 784 flats, 54 tenements and 33 shops. The estate is a residential "
            "neighbourhood first: keep noise low, do not enter private common areas, and do not photograph into "
            "homes. Block 55 is commonly identified as the first block completed, in December 1936; confirm this "
            "against the URA conservation document and NHB trail material."
        ),
        "factual_content": (
            "URA's Tiong Bahru conservation document records 20 conserved pre-war blocks and 36 shophouse units, "
            "development by the Singapore Improvement Trust, and completion between 1936 and 1941. NHB Roots gives "
            "784 flats, 54 tenements, 33 shops and over 6,000 residents by 1941. NHB identifies Block 55 as the first "
            "block built, completed in December 1936. The architectural descriptions (curved corners, fair-faced "
            "brickwork, rear staircases, internal airwells) come from the URA conservation document and NHB trail page."
        ),
        "editorial_interpretation": (
            "Calling the curved flats a distinctive neighbourhood signature is interpretation. The conservation "
            "figures and dates are factual and cited."
        ),
        "languages": ["en"],
        "opening_hours": {
            "note": "This is a residential neighbourhood. Public streets are always open, but homes and common areas are private.",
        },
        "admission_notes": "No ticket; public streets only. Do not enter private corridors, staircases or residential common areas.",
        "accessibility_notes": "Five-foot ways and narrow lanes can be uneven or crowded. Expect kerbs and occasional obstructions.",
        "bicycle_parking_notes": "Dismount in residential lanes and park clear of five-foot ways and entrances.",
        "sources": [
            {
                "title": "Tiong Bahru Estate, Singapore (conservation document)",
                "publisher": "Urban Redevelopment Authority",
                "url": "https://www.ura.gov.sg/services/download_file.aspx?f=%7B774DC121-3E1B-49FA-ACDE-DF6B82699971%7D",
                "citation": "Urban Redevelopment Authority, 'Tiong Bahru Estate, Singapore' conservation document. Accessed 22 Nov 2026.",
                "supports_claim": "SIT development, 20 conserved blocks and 36 shophouses, architectural form and conservation status.",
                "is_primary": True,
            },
            {
                "title": "The Origin & Development of Tiong Bahru",
                "publisher": "National Heritage Board, Roots",
                "url": "https://www.roots.gov.sg/places/places-landing/Places/landmarks/tiong-bahru-heritage-trail/the-origin-development-of-tiong-bahru",
                "citation": "National Heritage Board, Roots, 'The Origin & Development of Tiong Bahru'. Accessed 22 Nov 2026.",
                "supports_claim": "Development dates, Block 55 completion, estate population and 1941 flat/shop counts.",
                "is_primary": False,
            },
        ],
    },
    {
        "slug": "tiong-bahru-horse-shoe-block-shelter",
        "title": "The Horse-Shoe Block and its Air Raid Shelter",
        "location": [103.83101, 1.28333],
        "themes": ["architecture", "neighbourhood-history"],
        "summary": "Block 78's curved form contains a pre-war civilian air raid shelter built into its basement.",
        "short_text": (
            "Block 78 is known as the Horse-Shoe Block for its curved plan. Built between 1936 and 1940, it included a "
            "semi-basement air raid shelter announced in 1939, with room for an estimated 1,600 people. NHB describes "
            "it as the only SIT public housing block designed with a shelter, and the last remaining pre-war civilian "
            "air raid shelter in Singapore."
        ),
        "long_text": (
            "The Horse-Shoe Block spans three addresses at Moh Guan Terrace, Guan Chuan Street and Yong Siak Street. "
            "Its curved plan gives the block its name. NHB's account records that the semi-basement was announced in "
            "June 1939 as a covered children's playground that could become an air raid shelter in emergencies, "
            "converted from play pavilions and garages. The shelter had an estimated capacity of 1,600 people and "
            "19-inch walls. It was later used as a community centre, storage, and briefly as a museum. Interior access "
            "is usually only available on guided heritage visits; do not attempt to enter closed shelter areas. The "
            "block remains a residential building. View it from the public street and keep entrances clear."
        ),
        "factual_content": (
            "NHB/Roots dates Block 78 to 1936-1940, describes it as the Horse-Shoe Block spanning three addresses, and "
            "records the June 1939 announcement of a semi-basement shelter with an estimated capacity of 1,600 people. "
            "NHB describes it as the only SIT public housing block built with an air raid shelter and the last "
            "remaining pre-war civilian air raid shelter in Singapore."
        ),
        "editorial_interpretation": (
            "The stop frames the block as a layered piece of neighbourhood memory; that framing is editorial. The "
            "shelter dates and capacity are sourced."
        ),
        "languages": ["en"],
        "opening_hours": {
            "note": "The street and block exterior are public. The shelter interior opens only for guided programmes; check NHB listings.",
        },
        "admission_notes": "No general admission to the shelter. Do not enter restricted or closed areas.",
        "accessibility_notes": "The public street has kerbs and narrow pavements. Shelter access, when programmed, may involve steps.",
        "bicycle_parking_notes": "Dismount and park clear of resident entrances and the curved lane.",
        "sources": [
            {
                "title": "The Horse-Shoe Block",
                "publisher": "National Heritage Board, Roots",
                "url": "https://www.roots.gov.sg/places/places-landing/Places/landmarks/tiong-bahru-heritage-trail/the-horse-shoe-block",
                "citation": "National Heritage Board, Roots, 'The Horse-Shoe Block'. Accessed 22 Nov 2026.",
                "supports_claim": "Block 78 addresses, construction dates, curved plan, shelter announcement and capacity.",
                "is_primary": True,
            },
            {
                "title": "Tiong Bahru Air Raid Shelter",
                "publisher": "National Heritage Board, Roots",
                "url": "https://www.roots.gov.sg/resources-landing/online-exhibitions/tiong-bahru-air-raid-shelter",
                "citation": "National Heritage Board, Roots online exhibition, 'Tiong Bahru Air Raid Shelter'. Accessed 22 Nov 2026.",
                "supports_claim": "Shelter context, post-war uses and significance.",
                "is_primary": False,
            },
        ],
    },
    {
        "slug": "tiong-bahru-community-centre",
        "title": "Tiong Bahru Community Centre",
        "location": [103.83220, 1.28305],
        "themes": ["local-communities", "neighbourhood-history"],
        "summary": "Regarded as Singapore's first community centre, rooted in a 1948 residents' proposal.",
        "short_text": (
            "Residents proposed a community centre in 1948 to promote friendship across races and creeds. It opened "
            "at Eu Chin Street in July 1951, in a converted stand-alone air-raid shelter. NHB and Singapore's "
            "'Singapore First' series describe it as Singapore's first community centre."
        ),
        "long_text": (
            "In 1948 a Tiong Bahru resident proposed a community centre at a public meeting, and a committee drafted "
            "a blueprint for what NHB calls 'local self-government for a mixed community'. The centre opened at Eu "
            "Chin Street in July 1951 in a converted stand-alone air-raid shelter. NHB records that 13,000 members "
            "joined within six weeks and that the centre offered film shows, weekend dances, basketball, and ambulance "
            "and civil defence training. The community centre movement spread across Singapore from this beginning. "
            "The centre has been extended and renovated several times, including a 2023 reopening after a major "
            "upgrade. It remains an active community building; check current programmes and avoid blocking entrances."
        ),
        "factual_content": (
            "NHB Roots records the 1948 proposal, the July 1951 opening at Eu Chin Street in a converted air-raid "
            "shelter, 13,000 members within six weeks, and the activity programme. The Government's 'Singapore First' "
            "series describes it as Singapore's first community centre."
        ),
        "editorial_interpretation": (
            "The stop treats the centre as an example of residents shaping neighbourhood institutions. This framing "
            "is editorial; the dates and membership figures are sourced."
        ),
        "languages": ["en"],
        "opening_hours": {
            "note": "The centre is an active community facility. Check current opening hours and programme listings.",
        },
        "admission_notes": "Public areas may be open during programmes; some rooms are booked or restricted.",
        "accessibility_notes": "The upgraded centre has public facilities; check current lift and entrance access on site.",
        "bicycle_parking_notes": "Park clear of the centre's entrance, vehicle drop-off and pedestrian routes.",
        "sources": [
            {
                "title": "Tiong Bahru Community Centre",
                "publisher": "National Heritage Board, Roots",
                "url": "https://www.roots.gov.sg/places/places-landing/trails/landmarks/tiong-bahru-heritage-trail/tiong-bahru-community-centre",
                "citation": "National Heritage Board, Roots, 'Tiong Bahru Community Centre'. Accessed 22 Nov 2026.",
                "supports_claim": "1948 proposal, 1951 opening, converted shelter, membership and programme details.",
                "is_primary": True,
            },
            {
                "title": "Singapore First: Tiong Bahru Community Centre",
                "publisher": "Government of Singapore, SG101",
                "url": "https://www.sg101.gov.sg/resources/archives/singaporefirst-tiong-bahru-community-centre/",
                "citation": "Government of Singapore, SG101, 'Singapore First: Tiong Bahru Community Centre'. Accessed 22 Nov 2026.",
                "supports_claim": "Status as Singapore's first community centre and historical context.",
                "is_primary": False,
            },
        ],
    },
]

NATURE_ROUTE = {
    "slug": "bishan-ang-mo-kio-stop-and-observe",
    "title": "Bishan-Ang Mo Kio Park: Stop and Observe",
    "themes": ["waterways", "birds", "urban-habitats", "parks", "seasonal-observations"],
    "summary": (
        "A low-pressure park loop with four designated stop-and-observe places along the naturalised Kallang River. "
        "Navigation pauses at each stop; sensitive wildlife locations are never published."
    ),
    "description": (
        "A demo nature-observation ride through Bishan-Ang Mo Kio Park. The loop is designed around stopping, not "
        "collecting sightings. Observe from a distance, never feed wildlife, dismount where signs require, and keep "
        "the riverbank clear after heavy rain. The hand-curated demo line must be checked against current park routes "
        "and NParks notices before departure."
    ),
    "geometry": [
        [103.84770, 1.36110],
        [103.84600, 1.36020],
        [103.84500, 1.35920],
        [103.84580, 1.35870],
        [103.84800, 1.35880],
        [103.85000, 1.35950],
        [103.85150, 1.36080],
        [103.85000, 1.36200],
        [103.84700, 1.36230],
        [103.84550, 1.36180],
        [103.84770, 1.36110],
    ],
    "sections": [
        {
            "name": "River Plains approach",
            "kind": "park_shared_path",
            "coords": [[103.84770, 1.36110], [103.84600, 1.36020], [103.84500, 1.35920]],
            "notes": "Shared park path. Slow down near walkers and families; dismount where signed.",
        },
        {
            "name": "Pond Gardens edge",
            "kind": "park_shared_path",
            "coords": [[103.84500, 1.35920], [103.84580, 1.35870], [103.84800, 1.35880]],
            "notes": "Stop at the designated observation point, not in the path. Keep bicycles off planting beds.",
        },
        {
            "name": "Dragonfly Pond link",
            "kind": "park_shared_path",
            "coords": [[103.84800, 1.35880], [103.85000, 1.35950], [103.85150, 1.36080]],
            "notes": "Slow and quiet around the pond. Do not approach the water edge or leave the path.",
        },
        {
            "name": "Recycle Hill return",
            "kind": "park_shared_path",
            "coords": [[103.85150, 1.36080], [103.85000, 1.36200], [103.84700, 1.36230], [103.84550, 1.36180], [103.84770, 1.36110]],
            "notes": "Return on shared paths. Walk bicycles on bridges if signs or crowding require it.",
        },
    ],
    "evidence": [
        {
            "category": "manual_curation",
            "status": "verified",
            "title": "NParks park and etiquette pages",
            "description": "Route content is reviewed against NParks park features, PCN etiquette and wildlife-viewing guidance.",
            "source_url": "https://www.nparks.gov.sg/visit/parks/bishan-ang-mo-kio-park/special-features",
            "confidence": "medium",
            "limitations": "Demo route line and stop positions are hand-curated; a published route would need a field check and park notice review.",
        },
        {
            "category": "product_estimate",
            "status": "unverified",
            "title": "Hand-curated demo loop",
            "confidence": "low",
            "limitations": "Not a field-verified route card. Check park notices, closures, weather and water-level warnings.",
        },
    ],
}

NATURE_STOPS = [
    {
        "sequence": 1,
        "name": "River Plains",
        "location": [103.84770, 1.36110],
        "habitat": "Naturalised river corridor and open lawns",
        "observation_prompt": (
            "Stop clear of the path. Watch the river for a few quiet minutes without approaching the bank. "
            "What do you notice about water flow, bank vegetation, birds or insects? Record observations, not pursuit."
        ),
        "seasonal_notes": (
            "After heavy rain the river can rise quickly. Heed NParks/PUB warning lights and sirens and move away from "
            "the water edge. Seasonal bird and dragonfly activity varies; do not expect a particular sighting."
        ),
        "conservation_notes": "Observe from a distance with binoculars if available. Do not feed or approach wildlife.",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bishan-ang-mo-kio-park/special-features",
        "sensitivity": "public",
        "public_location": True,
        "public_area_label": "Bishan-Ang Mo Kio Park, River Plains",
    },
    {
        "sequence": 2,
        "name": "Pond Gardens",
        "location": [103.84580, 1.35870],
        "habitat": "Garden planting, pond edges and open water",
        "observation_prompt": (
            "Find a designated stopping place away from the narrow path. Look for birds, insects or flowering plants. "
            "Keep your distance and do not pick, feed or disturb anything."
        ),
        "seasonal_notes": "Flowering and insect activity vary through the year. Heavy rain can change pond levels and visibility.",
        "conservation_notes": "Stay on designated paths and keep bicycles off planted areas and pond edges.",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bishan-ang-mo-kio-park/special-features",
        "sensitivity": "public",
        "public_location": True,
        "public_area_label": "Bishan-Ang Mo Kio Park, Pond Gardens",
    },
    {
        "sequence": 3,
        "name": "Dragonfly Pond",
        "location": [103.85000, 1.35950],
        "habitat": "Freshwater pond and wetland planting",
        "observation_prompt": (
            "Watch dragonflies from the path, not the water edge. Note behaviour and habitat rather than trying to get "
            "close. Do not net, handle or bait insects."
        ),
        "seasonal_notes": "Dragonflies are most noticeable in warm daylight; activity changes with weather and season.",
        "conservation_notes": "Never publish a precise location for a nest, roost or sensitive species. Use the approximate observation workflow.",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bishan-ang-mo-kio-park/special-features",
        "sensitivity": "public",
        "public_location": True,
        "public_area_label": "Bishan-Ang Mo Kio Park, Dragonfly Pond",
    },
    {
        "sequence": 4,
        "name": "Recycle Hill",
        "location": [103.84700, 1.36230],
        "habitat": "Reused canal concrete, open views and urban park edge",
        "observation_prompt": (
            "From a designated stopping place, look across the park and note how the old canal material has been reused. "
            "Observe birds and people moving through the landscape; do not block the slope or path."
        ),
        "seasonal_notes": "Open and exposed in strong sun or rain. Carry water and check the forecast before setting out.",
        "conservation_notes": "Stay on paths; do not climb barriers or disturb vegetation.",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bishan-ang-mo-kio-park/special-features",
        "sensitivity": "public",
        "public_location": True,
        "public_area_label": "Bishan-Ang Mo Kio Park, Recycle Hill",
    },
]

NATURE_GUIDANCE = [
    {
        "slug": "observe-from-a-distance",
        "title": "Observe wildlife from a distance",
        "category": "conservation",
        "body": (
            "Use binoculars or a zoom lens rather than approaching animals. If an animal reacts to you, back away slowly. "
            "Never feed, touch, corner or chase wildlife. Keep noise low and keep dogs away from wildlife."
        ),
        "source_url": "https://www.nparks.gov.sg/visit/when-visiting-parks/etiquette/nature-parks-reserve-dos-donts",
        "publisher": "National Parks Board",
    },
    {
        "slug": "pcn-etiquette",
        "title": "Shared-path and PCN etiquette",
        "category": "park_rules",
        "body": (
            "Keep left, give way to pedestrians, slow down in busy areas and in Attention Zones, and observe all signs. "
            "Dismount and push where required. Do not use a phone while riding; stop first and move off the path."
        ),
        "source_url": "https://www.nparks.gov.sg/-/media/nparks-real-content/gardens-parks-and-nature/park-connector-network/00-pcn-overview-page/faqs-on-pcn-etiquette-and-usage.ashx",
        "publisher": "National Parks Board",
    },
    {
        "slug": "river-safety",
        "title": "Riverbank and flood warning safety",
        "category": "safety",
        "body": (
            "The naturalised Kallang River can rise quickly after heavy rain. Heed warning lights and sirens, stay back "
            "from the water edge, and keep children and bicycles away from the channel."
        ),
        "source_url": "https://www.pub.gov.sg/Public/Places-of-Interest/Our-Reservoirs-and-Waterways/Bishan-Ang-Mo-Kio-Park",
        "publisher": "PUB, Singapore's National Water Agency",
    },
    {
        "slug": "no-sensitive-locations",
        "title": "Protect sensitive wildlife locations",
        "category": "conservation",
        "body": (
            "Never publish exact coordinates for nests, roosts, breeding sites or sensitive species. Public observations "
            "use approximate zones and require moderation. If in doubt, keep the observation private."
        ),
        "source_url": "https://www.nparks.gov.sg/visit/when-visiting-parks/etiquette/nature-parks-reserve-dos-donts",
        "publisher": "National Parks Board",
    },
]

OBSERVATION_CATEGORIES = [
    {"slug": "birds", "name": "Birds", "description": "Bird sightings and behaviour, observed without approach.", "icon": "bird", "sensitivity_default": "approximate", "seasonal_notes": "Activity varies with season, weather and time of day."},
    {"slug": "trees", "name": "Trees and plants", "description": "Tree, shrub and flowering-plant observations.", "icon": "tree", "sensitivity_default": "public", "seasonal_notes": "Flowering and fruiting periods vary."},
    {"slug": "waterways", "name": "Waterways", "description": "River, pond, tide and water-level observations.", "icon": "water", "sensitivity_default": "public", "seasonal_notes": "Water levels change quickly after rain."},
    {"slug": "dragonflies", "name": "Dragonflies and insects", "description": "Dragonflies, damselflies and other insects.", "icon": "dragonfly", "sensitivity_default": "approximate", "seasonal_notes": "Warm, still weather often improves visibility."},
    {"slug": "urban-habitats", "name": "Urban habitats", "description": "Observations about habitat structure, edges and human-wildlife overlap.", "icon": "habitat", "sensitivity_default": "approximate", "seasonal_notes": "Look at changes over time rather than single sightings."},
    {"slug": "seasonal", "name": "Seasonal observation", "description": "Seasonal change, flowering, fruiting, migration or tide notes.", "icon": "calendar", "sensitivity_default": "approximate", "seasonal_notes": "Record the date and conditions with your note."},
    {"slug": "nesting-or-protected-species", "name": "Sensitive / protected species", "description": "Records that must remain private or highly approximate to protect wildlife.", "icon": "shield", "sensitivity_default": "restricted", "seasonal_notes": "Private by default. Do not publish nests, roosts or protected-species coordinates."},
]

PHOTO_ROUTE = {
    "slug": "marina-bay-stop-first-photo-loop",
    "title": "Marina Bay: Stop First, Then Photograph",
    "themes": ["architecture", "waterways", "skyline", "golden-hour"],
    "summary": (
        "A Marina Bay loop built around stop-first photography. The riding line and the photography points are "
        "separate, and every stop reminds you to clear the path, park safely and check permissions."
    ),
    "description": (
        "A demo photo ride around Marina Bay. Arrival times and sun positions are estimates. The route line is a "
        "hand-curated demo and must be checked against current PCN and venue notices. Photography points can require "
        "a short walk from the bicycle stopping point. Do not stop in a cycle lane, on a narrow path or in a traffic "
        "lane. Check drone, tripod, private-property and event restrictions before you travel."
    ),
    "geometry": [
        [103.85450, 1.28680],
        [103.85500, 1.28820],
        [103.85540, 1.28970],
        [103.85700, 1.28900],
        [103.85850, 1.28680],
        [103.86100, 1.28480],
        [103.86470, 1.28460],
        [103.86750, 1.28250],
        [103.87050, 1.27990],
        [103.86700, 1.27850],
        [103.86300, 1.28000],
        [103.85900, 1.28250],
        [103.85600, 1.28500],
        [103.85450, 1.28680],
    ],
    "sections": [
        {
            "name": "Merlion to Esplanade waterfront",
            "kind": "park_shared_path",
            "coords": [[103.85450, 1.28680], [103.85500, 1.28820], [103.85540, 1.28970]],
            "notes": "Busy waterfront. Walk the bicycle through crowds and never stop in the path.",
        },
        {
            "name": "Esplanade to Bayfront",
            "kind": "road_link",
            "coords": [[103.85540, 1.28970], [103.85700, 1.28900], [103.85850, 1.28680], [103.86100, 1.28480]],
            "notes": "Use designated crossings and shared paths. Check current signage; this demo link requires review.",
        },
        {
            "name": "Gardens edge and Marina Barrage",
            "kind": "park_shared_path",
            "coords": [[103.86100, 1.28480], [103.86470, 1.28460], [103.86750, 1.28250], [103.87050, 1.27990]],
            "notes": "Venue and event restrictions can change. Do not trespass into ticketed or private areas.",
        },
        {
            "name": "Marina Bay return",
            "kind": "park_shared_path",
            "coords": [[103.87050, 1.27990], [103.86700, 1.27850], [103.86300, 1.28000], [103.85900, 1.28250], [103.85600, 1.28500], [103.85450, 1.28680]],
            "notes": "Return on shared paths. Lights may be needed after sunset; mapped-lamp proximity is not a lighting guarantee.",
        },
    ],
    "evidence": [
        {
            "category": "manual_curation",
            "status": "verified",
            "title": "Curated photography permissions and access notes",
            "description": "Every viewpoint carries photography permission, drone, tripod and trespass notes for editorial review.",
            "source_url": "https://www.caas.gov.sg/unmanned-aircraft/no-fly-zones-and-ua-flying-areas/",
            "confidence": "medium",
            "limitations": "Venue rules and events change. The demo does not independently verify each permission.",
        },
        {
            "category": "product_estimate",
            "status": "unverified",
            "title": "Arrival and sun estimates",
            "description": "Arrival times combine route distance with a broad planning speed range; sun positions use astral.",
            "confidence": "medium",
            "limitations": "Estimates only; weather, closures and site access can change.",
        },
    ],
}

VIEWPOINTS = [
    {
        "slug": "merlion-park-waterfront",
        "name": "Merlion Park waterfront",
        "description": "A public waterfront promenade with views across Marina Bay. Expect crowds and moving vessels.",
        "themes": ["skyline", "waterways"],
        "subject_tags": ["skyline", "water", "architecture"],
        "location": [103.85450, 1.28680],
        "ride_line_point": [103.85450, 1.28680],
        "access_hours": {"note": "Public outdoor area; lighting and crowds vary. Check One Fullerton venue notices."},
        "entrance_notes": "Approach on foot from the waterfront. Do not wheel a bicycle into crowded viewing areas.",
        "photography_permissions": "Public outdoor space. Check venue/event rules and do not photograph identifiable people for publication without permission.",
        "drone_notes": "Do not fly a drone without checking CAAS no-fly zones and obtaining any required approval.",
        "tripod_notes": "A tripod can obstruct a busy promenade. Keep it close, never block a path, and follow venue staff.",
        "private_property_notes": "Stay in public areas; One Fullerton and nearby venues are private property.",
        "safety_notes": "Stop at a clear edge, park the bicycle fully off the path, and watch for moving crowds.",
        "best_light_notes": "Blue hour and early evening can bring balanced skyline and water reflections; check the forecast.",
        "source_url": "https://www.caas.gov.sg/unmanned-aircraft/no-fly-zones-and-ua-flying-areas/",
        "source_attribution": "Drone guidance: Civil Aviation Authority of Singapore. Access notes: RideScapes editorial review (demo).",
        "evidence_status": "not_reviewed",
    },
    {
        "slug": "esplanade-waterfront",
        "name": "Esplanade waterfront",
        "description": "A public bayfront promenade looking toward the financial district and the Esplanade theatres.",
        "themes": ["architecture", "skyline"],
        "subject_tags": ["architecture", "skyline", "water"],
        "location": [103.85540, 1.28970],
        "ride_line_point": [103.85540, 1.28970],
        "access_hours": {"note": "Outdoor promenade; venue programme and crowd levels vary."},
        "entrance_notes": "Use the waterfront promenade and avoid theatre entrances.",
        "photography_permissions": "Public outdoor space. Check venue rules for professional shoots, tripods and identifiable people.",
        "drone_notes": "Check CAAS no-fly zones and obtain required approval before flying.",
        "tripod_notes": "Tripods can obstruct a busy promenade; keep them off the walking line.",
        "private_property_notes": "The Esplanade buildings are private property; do not enter non-public areas.",
        "safety_notes": "Do not stop on the path or at a pinch point. Move fully aside before setting up.",
        "best_light_notes": "Evening blue hour can suit city lights; watch for backlight and glare.",
        "source_url": "https://www.caas.gov.sg/unmanned-aircraft/no-fly-zones-and-ua-flying-areas/",
        "source_attribution": "Drone guidance: Civil Aviation Authority of Singapore. Access notes: RideScapes editorial review (demo).",
        "evidence_status": "not_reviewed",
    },
    {
        "slug": "helix-bridge-view",
        "name": "Helix Bridge view",
        "description": "A pedestrian bridge with distinctive helicoidal structure. The photographing point is separate from the bicycle stopping point.",
        "themes": ["architecture"],
        "subject_tags": ["architecture", "bridge", "night"],
        "location": [103.86070, 1.28760],
        "ride_line_point": [103.85850, 1.28680],
        "access_hours": {"note": "Pedestrian bridge; check current access and crowd conditions. Walk the bicycle if permitted."},
        "entrance_notes": "Do not cycle across the pedestrian bridge. Stop on the mainland approach, park clear of the path, and walk to the bridge.",
        "photography_permissions": "Public pedestrian bridge in normal conditions. Event restrictions may apply; do not block movement.",
        "drone_notes": "Do not fly from or over the bridge without CAAS approval and landowner permission.",
        "tripod_notes": "A tripod on a busy bridge is a serious obstruction. Avoid it at peak times or use a small support.",
        "private_property_notes": "Stay on public walkways; do not enter construction or venue areas.",
        "safety_notes": "Walk, do not ride, on the pedestrian bridge. Keep the deck clear and do not lean over barriers.",
        "best_light_notes": "Night and blue hour suit the structure; check crowd levels and weather.",
        "source_url": "https://www.caas.gov.sg/unmanned-aircraft/no-fly-zones-and-ua-flying-areas/",
        "source_attribution": "Drone guidance: Civil Aviation Authority of Singapore. Access notes: RideScapes editorial review (demo).",
        "evidence_status": "not_reviewed",
    },
    {
        "slug": "gardens-by-the-bay-outdoor",
        "name": "Gardens by the Bay outdoor gardens",
        "description": "Views of the Supertrees and waterfront from public outdoor areas. Ticketed conservatories and private event spaces need separate permission.",
        "themes": ["architecture", "gardens"],
        "subject_tags": ["supertrees", "architecture", "gardens", "night"],
        "location": [103.86470, 1.28460],
        "ride_line_point": [103.86470, 1.28460],
        "access_hours": {"note": "Outdoor areas have venue hours and event closures. Check the official Gardens listing."},
        "entrance_notes": "Use public entrances and do not enter ticketed or fenced areas without a ticket.",
        "photography_permissions": "Public outdoor areas may have photography restrictions during events. Check venue notices and seek permission for professional or identifiable-person photography.",
        "drone_notes": "No drone flying without CAAS approval and landowner permission; check the venue's rules.",
        "tripod_notes": "Tripods may be restricted in gardens and crowded areas. Ask venue staff before setting up.",
        "private_property_notes": "The conservatories, venues and event spaces are private property. Do not trespass.",
        "safety_notes": "Park bicycles in designated areas and walk to the photography point. Do not block paths or queues.",
        "best_light_notes": "Evening Supertree lighting is a popular subject; arrive early and keep walkways clear.",
        "source_url": "https://www.gardensbythebay.com.sg/",
        "source_attribution": "Venue: Gardens by the Bay. Drone guidance: CAAS. Permissions need venue confirmation.",
        "evidence_status": "not_reviewed",
    },
    {
        "slug": "marina-barrage-rooftop",
        "name": "Marina Barrage rooftop",
        "description": "A public rooftop with wide views over Marina Bay and the strait. Access can be affected by events and weather.",
        "themes": ["waterways", "skyline", "sunset"],
        "subject_tags": ["skyline", "sunset", "water", "kites"],
        "location": [103.87050, 1.27990],
        "ride_line_point": [103.87050, 1.27990],
        "access_hours": {"note": "Check PUB's Marina Barrage opening hours and event notices before travelling."},
        "entrance_notes": "Use public pedestrian access; do not enter restricted plant or operations areas.",
        "photography_permissions": "Public rooftop areas. Do not block ramps, evacuation routes or other visitors; check event restrictions.",
        "drone_notes": "Drone use is restricted around the barrage and bay; check CAAS and PUB rules before any flight.",
        "tripod_notes": "Wind can be strong. Secure equipment and never block access or evacuation routes.",
        "private_property_notes": "Stay in public areas; operational areas are restricted.",
        "safety_notes": "Do not climb barriers. Keep children and bicycles away from edges and water.",
        "best_light_notes": "Sunset and blue hour can give open sky views; check the forecast and wind.",
        "source_url": "https://www.pub.gov.sg/MarinaBarrage",
        "source_attribution": "Venue guidance: PUB, Singapore's National Water Agency. Drone guidance: CAAS.",
        "evidence_status": "not_reviewed",
    },
]

SOCIAL_ROUTE = {
    "slug": "east-coast-park-beginner-no-drop",
    "title": "East Coast Park Beginner No-Drop Loop",
    "themes": ["parks", "waterways", "beginner-friendly"],
    "summary": (
        "A published route card for a beginner-friendly, no-drop East Coast Park loop. The route uses shared paths "
        "and has regroup points; give way to pedestrians and never treat the route card as a speed target."
    ),
    "description": (
        "A demo social ride route card along East Coast Park. It is a shared-use park connector environment: keep left, "
        "give way to pedestrians, slow in crowded areas, and follow all signs. The group regroups rather than leaving "
        "people behind. Distances, durations and evidence labels are shown separately from the ride listing."
    ),
    "geometry": [
        [103.90780, 1.29930],
        [103.91200, 1.30050],
        [103.91600, 1.30100],
        [103.92100, 1.30200],
        [103.92700, 1.30400],
        [103.93300, 1.30600],
        [103.93800, 1.30750],
        [103.94200, 1.30900],
        [103.94600, 1.31000],
        [103.94200, 1.30900],
        [103.93800, 1.30750],
        [103.93300, 1.30600],
        [103.92700, 1.30400],
        [103.92100, 1.30200],
        [103.91600, 1.30100],
        [103.91200, 1.30050],
        [103.90780, 1.29930],
    ],
    "sections": [
        {
            "name": "East Coast Park Area C to midway",
            "kind": "park_shared_path",
            "coords": [
                [103.90780, 1.29930], [103.91200, 1.30050], [103.91600, 1.30100],
                [103.92100, 1.30200], [103.92700, 1.30400],
            ],
            "notes": "Shared PCN. Keep left, give way to pedestrians and slow down around families and park users.",
        },
        {
            "name": "Midway regroup and rest",
            "kind": "park_shared_path",
            "coords": [[103.92700, 1.30400], [103.93300, 1.30600], [103.93800, 1.30750], [103.94200, 1.30900]],
            "notes": "Regroup clear of the path. Do not block the path or facilities while waiting.",
        },
        {
            "name": "Return to Area C",
            "kind": "park_shared_path",
            "coords": [
                [103.94200, 1.30900], [103.93800, 1.30750], [103.93300, 1.30600],
                [103.92700, 1.30400], [103.92100, 1.30200], [103.91600, 1.30100],
                [103.91200, 1.30050], [103.90780, 1.29930],
            ],
            "notes": "Return on the same shared path. Keep the group predictable and call hazards without shouting.",
        },
    ],
    "evidence": [
        {
            "category": "manual_curation",
            "status": "verified",
            "title": "LTA Active Mobility Code of Conduct and NParks PCN etiquette",
            "description": "Route expectations reference the public-path code of conduct and PCN guidance.",
            "source_url": "https://www.lta.gov.sg/content/dam/ltagov/getting_around/active_mobility/rules_public_education/rules_code_of_conduct/pdf/am_coc.pdf",
            "confidence": "high",
            "limitations": "A demo route line; a leader must review current notices, closures and crowd patterns.",
        },
        {
            "category": "product_estimate",
            "status": "unverified",
            "title": "Regroup plan",
            "description": "Three regroup locations are part of the demo route card.",
            "limitations": "Regroup points must be checked on site and kept clear of paths and facilities.",
        },
    ],
}

HERITAGE_THEMES = {
    "architecture": "Architecture and built form",
    "local-communities": "Local communities",
    "neighbourhood-history": "Neighbourhood history",
    "cultural-landmarks": "Cultural landmarks",
}

REPORT_CATEGORIES = [
    {"slug": "obstruction", "name": "Path obstruction", "description": "A fallen branch, parked vehicle, construction barrier or other obstruction on a path.", "applies_to": ["cycling_path_segment", "route_section", "route_stop"], "requires_verification": True, "default_severity": 3},
    {"slug": "surface_damage", "name": "Surface damage", "description": "A pothole, loose gravel, cracked surface or other damage.", "applies_to": ["cycling_path_segment", "route_section"], "requires_verification": True, "default_severity": 2},
    {"slug": "closure", "name": "Closure or diversion", "description": "A path closure, diversion or access restriction.", "applies_to": ["cycling_path_segment", "route_section", "route_stop"], "requires_verification": True, "default_severity": 3},
    {"slug": "signage", "name": "Signage or dismount instruction", "description": "Missing, unclear or conflicting signs, including no-riding and dismount instructions.", "applies_to": ["cycling_path_segment", "route_section", "route_stop"], "requires_verification": True, "default_severity": 2},
    {"slug": "access", "name": "Access issue", "description": "A gate, lift, ramp, connector or entrance is unavailable or not as mapped.", "applies_to": ["route_stop", "point_of_interest"], "requires_verification": True, "default_severity": 2},
    {"slug": "mapped_lamp_outage", "name": "Mapped lamp issue", "description": "A mapped lamp asset is damaged or missing. This is not a lighting-coverage claim.", "applies_to": ["cycling_path_segment", "route_section", "point_of_interest"], "requires_verification": True, "default_severity": 2},
    {"slug": "observation_concern", "name": "Observation concern", "description": "A concern about the accuracy, sensitivity or appropriateness of a nature observation.", "applies_to": ["nature_observation"], "requires_verification": True, "default_severity": 2},
]

SOCIAL_RIDE = {
    "title": "East Coast Park: beginner-friendly, no-drop morning loop",
    "theme": "parks",
    "description": (
        "A relaxed morning loop for riders who want company without pressure. We ride at a conversational pace, "
        "regroup often, and do not leave anyone behind. The route uses shared park paths with pedestrians, children "
        "and park users; we give way and slow down in busy areas."
    ),
    "meet_area_label": "East Coast Park Area C (approximate area)",
    "meet_area_lat": 1.2993,
    "meet_area_lng": 103.9078,
    "exact_meeting_lat": 1.2995,
    "exact_meeting_lng": 103.9085,
    "exact_meeting_notes": "Meet near the bicycle rental kiosk at Area C. Exact point is visible after your place is approved.",
    "expectations": (
        "This is a no-drop, beginner-friendly ride. We start together, regroup at three points, and choose the slower "
        "option when the group is mixed. Bring water, a spare tube or repair kit, and a charged phone. Give way to "
        "pedestrians, keep left, call hazards calmly, and follow all signs. If you need to leave early, tell the leader "
        "before you go. Do not join if you are unwell. This is a participant-organized ride, not a supervised event."
    ),
    "accessibility_notes": (
        "The demo route is mostly flat shared path with busy crossings and possible crowded sections. If you use a "
        "recumbent cycle, trike, handcycle or have other access needs, message the leader before requesting a place so "
        "the group can discuss the route honestly. No one is promised that the route is accessible."
    ),
    "fallback_route_notes": "If the path is flooded, closed or too crowded, the group turns back at the next safe regroup point. No alternate route is asserted without checking conditions.",
    "regroup_points": [
        "Area C start",
        "Midway shade area (approx.)",
        "Far turnaround (approx.)",
    ],
    "interests": ["parks", "waterways", "beginner-friendly"],
}
