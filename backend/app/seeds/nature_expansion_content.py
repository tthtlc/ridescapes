"""Curated nature-route expansion content.

The routes follow the itineraries documented in ``nature_path.md``, the
west-side and canal itineraries in ``nature_path2.md``, the Sungei Buloh
access notes in ``nature_path3.md``, and the nature places listed in
``nature.md``. Every stop is a designated stopping place, not a wildlife
location. Coordinates are approximate and hand-curated; the route line is
generated from OpenStreetMap cycling routing by
``scripts/build_nature_expansion.py`` and is not field verified.

Bicycles are not allowed on every trail mentioned in the source documents.
Routes that visit a reserve, wetland or canopy walk use a park-and-walk
access mode: the ride ends at the entrance or bicycle racks and the
observation stop is reached on foot. The seed stores that guidance with the
route stop.
"""

from __future__ import annotations

from typing import Any

ACCESSED = "2026-11-24"

NPARKS = "https://www.nparks.gov.sg/visit/parks"

# ---------------------------------------------------------------------------
# Places. Coordinates are [lng, lat] in WGS84, matching the route content.
# ---------------------------------------------------------------------------

PLACES: dict[str, dict[str, Any]] = {
    # East Singapore
    "bedok-reservoir-park": {
        "name": "Bedok Reservoir Park",
        "location": [103.9253, 1.3430],
        "habitat": "Reservoir edge, open water and secondary forest",
        "prompt": (
            "Stop clear of the shared path and scan the reservoir edge for waterbirds, dragonflies and "
            "ripples that show fish or insects near the surface. Record what you see from the path, not "
            "from the water's edge."
        ),
        "seasonal": (
            "Early morning is often quieter. After heavy rain the reservoir can rise and the shoreline may "
            "be muddy or closed; check park notices."
        ),
        "conservation": "Observe from the path with binoculars where possible. Do not feed wildlife, fish or enter the water.",
        "public_area_label": "Bedok Reservoir Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bedok-reservoir-park",
    },
    "bedok-reservoir-dam": {
        "name": "Bedok Reservoir Dam",
        "location": [103.9315, 1.3395],
        "habitat": "Dam crest, open water and city-edge skyline",
        "prompt": (
            "From a clear spot on the dam, look along the water for birds, insects and the way wind moves "
            "the surface. Keep the path clear for runners and cyclists."
        ),
        "seasonal": "Open and exposed in sun or rain. Carry water and check the forecast before setting out.",
        "conservation": "Stay behind the barriers and do not climb onto the dam structures or into the water.",
        "public_area_label": "Bedok Reservoir Park, dam",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bedok-reservoir-park",
    },
    "bedok-reservoir-forest-walk": {
        "name": "Bedok Reservoir Forest Edge",
        "location": [103.9200, 1.3400],
        "habitat": "Secondary forest edge and reservoir shoreline",
        "prompt": (
            "Listen for bird calls in the forest edge and watch the canopy rather than looking for nests. "
            "Note how the vegetation changes between the path and the water."
        ),
        "seasonal": "Bird activity is often higher in the early morning; weather and fruiting cycles change what you notice.",
        "conservation": "Do not leave the path, clear vegetation or publish a nest or roost location. Observe from a distance.",
        "public_area_label": "Bedok Reservoir Park, forest edge",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bedok-reservoir-park",
    },
    "sungei-bedok": {
        "name": "Sungei Bedok",
        "location": [103.9360, 1.3250],
        "habitat": "Canal and riverbank corridor",
        "prompt": (
            "Stop on a safe section of the shared path and watch the canal for kingfishers, egrets and "
            "dragonflies. Note the water level and any litter or debris moving downstream."
        ),
        "seasonal": "Water levels rise quickly after heavy rain. Stay back from the edge and heed closure signs.",
        "conservation": "Keep the path clear and do not feed birds or fish. Never enter the canal.",
        "public_area_label": "Sungei Bedok corridor",
        "source_url": "https://pcn.nparks.gov.sg/",
    },
    "bedok-jetty": {
        "name": "Bedok Jetty",
        "location": [103.9421, 1.3057],
        "habitat": "Open sea, jetty structure and coastal sky",
        "prompt": (
            "From the shore end of the jetty area, look for seabirds, fish and the tide line. Watch without "
            "approaching anglers or their lines, and keep the jetty access clear."
        ),
        "seasonal": "The coast is exposed to sun, wind and rain. Check tide and weather before stopping at the water's edge.",
        "conservation": "Do not feed birds, touch fishing lines or leave the jetty walkway. Observe from the public area.",
        "public_area_label": "East Coast Park, Bedok Jetty",
        "source_url": "https://www.nparks.gov.sg/visit/parks/east-coast-park",
    },
    "east-coast-park": {
        "name": "East Coast Park",
        "location": [103.9271, 1.3050],
        "habitat": "Coastal parkland, casuarina trees and open sea",
        "prompt": (
            "Stop away from the main path and look at the coastal trees, the sea and the people using the "
            "park. Note which birds use the trees and which use the beach."
        ),
        "seasonal": "Weekends and evenings are busier. The coast is hot and exposed at midday.",
        "conservation": "Give way to pedestrians and keep clear of picnic areas when stopping. Do not feed wildlife.",
        "public_area_label": "East Coast Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/east-coast-park",
    },
    "east-coast-park-west": {
        "name": "East Coast Park Western Shore",
        "location": [103.8850, 1.3000],
        "habitat": "Western coastal parkland, beach edge and sea",
        "prompt": (
            "From a clear spot on the park path, look along the western beach and tree line. Note the tide, "
            "the wind and which birds are using the sand and the trees."
        ),
        "seasonal": "The coast is exposed; early morning and late afternoon are cooler and quieter.",
        "conservation": "Stay on the path or public beach area and do not disturb birds resting on the sand.",
        "public_area_label": "East Coast Park, western shore",
        "source_url": "https://www.nparks.gov.sg/visit/parks/east-coast-park",
    },
    "east-coast-park-east": {
        "name": "East Coast Park Eastern Shore",
        "location": [103.9600, 1.3050],
        "habitat": "Eastern coastal parkland, sea wall and open sea",
        "prompt": (
            "Stop clear of the path and look at the sea wall and the open water. Watch for seabirds, fish "
            "and boats, and note how the coast changes toward Changi."
        ),
        "seasonal": "The eastern shore is exposed to sun and wind; check the weather before setting out.",
        "conservation": "Do not climb the sea wall or leave the path for the rocks. Observe from the public park area.",
        "public_area_label": "East Coast Park, eastern shore",
        "source_url": "https://www.nparks.gov.sg/visit/parks/east-coast-park",
    },
    "marine-cove": {
        "name": "Marine Cove",
        "location": [103.9128, 1.3018],
        "habitat": "Beach edge, coastal trees and open sea",
        "prompt": (
            "Look along the beach and tree line for shorebirds and insects. Record the tide and the weather "
            "rather than trying to get close to any animal."
        ),
        "seasonal": "Tide and wind change the beach edge through the day. Check conditions before walking on the sand.",
        "conservation": "Stay on the path or the public beach area and do not disturb birds resting on the sand.",
        "public_area_label": "East Coast Park, Marine Cove",
        "source_url": "https://www.nparks.gov.sg/visit/parks/east-coast-park",
    },
    "east-coast-area-d": {
        "name": "East Coast Park Eastern Shore",
        "location": [103.9440, 1.3050],
        "habitat": "Quieter coastal parkland and sea edge",
        "prompt": (
            "This is a quieter stretch of the coast. Stop clear of the path and watch the water for seabirds, "
            "fish and boats. Note what the tide is doing."
        ),
        "seasonal": "Early morning and late afternoon are cooler; the sea can be rough in the monsoon season.",
        "conservation": "Do not leave the path for the rocks or breakwater. Observe from the public park area.",
        "public_area_label": "East Coast Park, eastern shore",
        "source_url": "https://www.nparks.gov.sg/visit/parks/east-coast-park",
    },
    "tampines-eco-green": {
        "name": "Tampines Eco Green",
        "location": [103.9482, 1.3637],
        "habitat": "Grassland, secondary forest and freshwater edge",
        "prompt": (
            "Stand clear of the path and listen for bird calls in the grassland and forest edge. Look for "
            "butterflies and dragonflies without leaving the trail."
        ),
        "seasonal": "Grassland flowers and insect activity vary through the year; early morning is usually quieter.",
        "conservation": "Keep bicycles on the designated paths and do not walk into the grassland or planting.",
        "public_area_label": "Tampines Eco Green",
        "source_url": "https://www.nparks.gov.sg/visit/parks/tampines-eco-green",
    },
    "tampines-eco-green-pond": {
        "name": "Tampines Eco Green Pond",
        "location": [103.9470, 1.3645],
        "habitat": "Freshwater pond and wetland planting",
        "prompt": (
            "Watch the pond from the path for dragonflies, water insects and birds. Note the water level and "
            "what is flowering or fruiting nearby."
        ),
        "seasonal": "After rain the pond edge can be soft or flooded. Check footing and stay on hard paths.",
        "conservation": "Do not approach the water edge, net insects or pick plants. Observe from the path.",
        "public_area_label": "Tampines Eco Green, pond",
        "source_url": "https://www.nparks.gov.sg/visit/parks/tampines-eco-green",
    },
    "tampines-eco-green-forest": {
        "name": "Tampines Eco Green Forest Edge",
        "location": [103.9490, 1.3628],
        "habitat": "Secondary forest and shrub layer",
        "prompt": (
            "Look into the forest edge from the path and listen for birds and insects. Note the layered "
            "vegetation rather than trying to find a nest."
        ),
        "seasonal": "Shaded in the middle of the day; mosquito activity can be higher after rain.",
        "conservation": "Stay on the trail and do not publish nest, roost or sensitive species coordinates.",
        "public_area_label": "Tampines Eco Green, forest edge",
        "source_url": "https://www.nparks.gov.sg/visit/parks/tampines-eco-green",
    },
    "sungei-tampines": {
        "name": "Sungei Tampines",
        "location": [103.9445, 1.3700],
        "habitat": "Riverbank, park connector and mangrove-adjacent greenery",
        "prompt": (
            "Stop on the park connector and watch the river for kingfishers, egrets and dragonflies. Note "
            "how the banks change as you get closer to the coast."
        ),
        "seasonal": "The river can rise after heavy rain; stay back from the edge and check closure signs.",
        "conservation": "Keep the path clear and do not enter the river or the mangrove planting.",
        "public_area_label": "Sungei Tampines",
        "source_url": "https://pcn.nparks.gov.sg/",
    },
    "pasir-ris-park": {
        "name": "Pasir Ris Park",
        "location": [103.9505, 1.3791],
        "habitat": "Coastal parkland, mangrove edge and beach",
        "prompt": (
            "From a clear stopping place, look at the mix of parkland, mangrove and beach. Note which birds "
            "use the trees and which use the mud and sand."
        ),
        "seasonal": "The park is busy at weekends; early morning is quieter for wildlife observation.",
        "conservation": "Stay on paths and boardwalks. Do not feed monkeys or birds or leave food unattended.",
        "public_area_label": "Pasir Ris Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/pasir-ris-park",
    },
    "pasir-ris-mangrove": {
        "name": "Pasir Ris Mangrove Boardwalk",
        "location": [103.9490, 1.3760],
        "habitat": "Mangrove roots, mudflat and tidal creek",
        "prompt": (
            "From the boardwalk, look for mudskippers, crabs, archerfish and roosting birds. Keep your voice "
            "low and do not lean over the railings."
        ),
        "seasonal": "Low tide exposes the mudflat and changes what you can see. Check the tide before visiting.",
        "conservation": "Never leave the boardwalk, touch animals or publish a nest or roost location.",
        "public_area_label": "Pasir Ris Park, mangrove boardwalk",
        "source_url": "https://www.nparks.gov.sg/visit/parks/pasir-ris-park",
    },
    "pasir-ris-beach": {
        "name": "Pasir Ris Beach",
        "location": [103.9530, 1.3810],
        "habitat": "Sandy beach, sea edge and coastal trees",
        "prompt": (
            "Stop on the park side of the beach and watch the tide line for shorebirds and fish. Note the "
            "wind and wave direction without entering the water."
        ),
        "seasonal": "Tide, wind and weather change the beach through the day. Do not walk out on the mud or rocks.",
        "conservation": "Give resting birds space and keep clear of any nesting area marked by signs.",
        "public_area_label": "Pasir Ris Beach",
        "source_url": "https://www.nparks.gov.sg/visit/parks/pasir-ris-park",
    },
    "loyang-pc": {
        "name": "Loyang Park Connector",
        "location": [103.9706, 1.3701],
        "habitat": "Coastal connector, secondary greenery and road edge",
        "prompt": (
            "Stop at a safe point off the connector and watch the trees and sky for birds. Note how the "
            "connector links the park and the coast."
        ),
        "seasonal": "The connector is exposed and can be hot; carry water and check conditions after rain.",
        "conservation": "Keep left, give way to pedestrians and do not stop in the path or at road crossings.",
        "public_area_label": "Loyang Park Connector",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/eastern-corridor/",
    },
    "changi-village": {
        "name": "Changi Village",
        "location": [103.9881, 1.3897],
        "habitat": "Coastal village, food centre and waterfront",
        "prompt": (
            "From the village waterfront, watch the strait for seabirds and boats. Notice how the village "
            "sits between the beach park and the ferry terminal."
        ),
        "seasonal": "Busy at meal times and weekends; the waterfront is exposed to sun and rain.",
        "conservation": "Keep bicycles clear of walkways and queues. Do not feed birds around the food centre.",
        "public_area_label": "Changi Village",
        "source_url": "https://www.nparks.gov.sg/visit/parks/changi-beach-park",
    },
    "changi-point-ferry": {
        "name": "Changi Point Ferry Terminal",
        "location": [103.9876, 1.3911],
        "habitat": "Jetty, strait and bumboat landing",
        "prompt": (
            "Watch the water and the ferry traffic from the public terminal area. Note how the bumboats "
            "cross to Pulau Ubin and what birds use the jetty edge."
        ),
        "seasonal": "Ferry queues and operating hours vary; check the terminal information before you travel.",
        "conservation": "Keep the landing area clear and do not feed birds or leave food on the jetty.",
        "public_area_label": "Changi Point Ferry Terminal",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/pulau-ubin",
    },
    "changi-beach-park": {
        "name": "Changi Beach Park",
        "location": [103.9915, 1.3912],
        "habitat": "Sandy beach, casuarina trees and open strait",
        "prompt": (
            "Find a clear spot away from the path and look along the beach and tree line for shorebirds. "
            "Note the tide, the wind and any boats crossing to the islands."
        ),
        "seasonal": "The beach is exposed; early morning and late afternoon are cooler. Check tide and weather.",
        "conservation": "Keep clear of nesting areas and do not feed birds or leave food on the beach.",
        "public_area_label": "Changi Beach Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/changi-beach-park",
    },
    "changi-bay-pc": {
        "name": "Changi Bay Park Connector",
        "location": [104.0034, 1.3788],
        "habitat": "Coastal boardwalk, sea edge and regenerating greenery",
        "prompt": (
            "Stop at a designated viewpoint and watch the sea and shoreline. Notice the boardwalk, the "
            "bridges and how the coast changes between the city and Changi."
        ),
        "seasonal": "The coastal section is exposed to sun, wind and rain; carry water and check the forecast.",
        "conservation": "Stay on the boardwalk and paths. Do not climb barriers or approach the water edge.",
        "public_area_label": "Changi Bay Park Connector",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/eastern-corridor/",
    },
    "gardens-by-the-bay": {
        "name": "Gardens by the Bay",
        "location": [103.8650, 1.2811],
        "habitat": "Waterfront gardens, lake edge and planted landscapes",
        "prompt": (
            "From the public waterfront, watch dragonflies, waterbirds and insects around the planting. "
            "Notice how the gardens use water and shade in a dense city."
        ),
        "seasonal": "The waterfront is exposed at midday; evenings are busier with visitors and events.",
        "conservation": "Stay on public paths, do not pick plants or enter planting beds, and keep clear of event areas.",
        "public_area_label": "Gardens by the Bay",
        "source_url": "https://www.gardensbythebay.com.sg/",
    },
    "marina-barrage": {
        "name": "Marina Barrage",
        "location": [103.8726, 1.2814],
        "habitat": "Reservoir outlet, open sea and rooftop green space",
        "prompt": (
            "From the public rooftop area, look at the reservoir on one side and the sea on the other. "
            "Note birds, fish and the flow of water, and keep clear of the railings."
        ),
        "seasonal": "The roof is very exposed; avoid the hottest part of the day and check weather warnings.",
        "conservation": "Stay on public paths and do not enter restricted plant or water areas.",
        "public_area_label": "Marina Barrage",
        "source_url": "https://www.pub.gov.sg/Public/Places-of-Interest/Marina-Barrage",
    },
    "bay-east-garden": {
        "name": "Bay East Garden",
        "location": [103.8695, 1.2893],
        "habitat": "Waterfront lawn, promenade and city skyline",
        "prompt": (
            "Stop on the promenade and watch the water and skyline. Look for waterbirds and insects in the "
            "waterfront planting, and note the tide or flow."
        ),
        "seasonal": "Open and hot at midday; evenings are popular and can be crowded.",
        "conservation": "Keep the promenade clear and do not enter planting beds or the water.",
        "public_area_label": "Bay East Garden",
        "source_url": "https://www.gardensbythebay.com.sg/",
    },
    # Islands
    "pulau-ubin-village": {
        "name": "Pulau Ubin Village",
        "location": [103.9602, 1.4037],
        "habitat": "Kampong edge, secondary forest and jetty",
        "prompt": (
            "From the village edge, listen for birds and look at the mix of kampong gardens and forest. "
            "Notice how the island's human and natural spaces meet."
        ),
        "seasonal": "Island paths can be muddy after rain; check ferry times and the weather before crossing.",
        "conservation": "Ride only on designated cycling paths and give way to pedestrians. Do not feed monkeys or birds.",
        "public_area_label": "Pulau Ubin village",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/pulau-ubin",
    },
    "pulau-ubin-east": {
        "name": "Pulau Ubin Eastern Coast",
        "location": [103.9850, 1.4100],
        "habitat": "Coastal forest, rocky shore and sea edge",
        "prompt": (
            "Stop clear of the path and look at the coastal forest and shore. Watch for hornbills, sea eagles "
            "and shorebirds without leaving the trail or approaching the water."
        ),
        "seasonal": "The coast is exposed and the island can be hot; carry water and check the return ferry time.",
        "conservation": "Stay on the designated path and do not enter the forest or shore except at signed areas.",
        "public_area_label": "Pulau Ubin eastern coast",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/pulau-ubin",
    },
    "chek-jawa": {
        "name": "Chek Jawa Wetlands",
        "location": [103.9908, 1.4087],
        "habitat": "Mangrove, seagrass lagoon, coral rubble and coastal forest",
        "prompt": (
            "Walk the boardwalk and look for mudskippers, crabs, sea stars and roosting birds. Keep your "
            "voice low and stay behind the railings; the intertidal flat is fragile."
        ),
        "seasonal": "Low tide is best for intertidal life. Check tide tables and boardwalk opening hours before visiting.",
        "conservation": "Never leave the boardwalk or touch animals. Do not publish precise locations for sensitive species.",
        "public_area_label": "Chek Jawa Wetlands, Pulau Ubin",
        "source_url": "https://pulau-ubin.nparks.gov.sg/biodiversity/placesofinterest/chek-jawa-wetlands/",
    },
    "coney-island-west": {
        "name": "Coney Island West",
        "location": [103.9160, 1.4087],
        "habitat": "Casuarina woodland, grassland and coastal edge",
        "prompt": (
            "From the main path, look into the casuarina woodland and grassland for birds and insects. "
            "Notice how the island's narrow shape brings different habitats close together."
        ),
        "seasonal": "The island is exposed and can be hot; carry water and check the weather before crossing the bridge.",
        "conservation": "Stay on the main paths and do not enter the forest or beach except where signed.",
        "public_area_label": "Coney Island Park, west",
        "source_url": "https://www.nparks.gov.sg/visit/parks/coney-island-park",
    },
    "coney-island-beach": {
        "name": "Coney Island Beach",
        "location": [103.9220, 1.4070],
        "habitat": "Sandy beach, casuarina trees and sea edge",
        "prompt": (
            "Stop on the path and look at the beach and tree line. Watch for shorebirds and butterflies "
            "without walking onto the sand or disturbing resting animals."
        ),
        "seasonal": "Tide and weather change the beach; the island is exposed to sun and rain.",
        "conservation": "Do not leave the path for the beach unless a signed access point allows it. Do not feed wildlife.",
        "public_area_label": "Coney Island Park, beach",
        "source_url": "https://www.nparks.gov.sg/visit/parks/coney-island-park",
    },
    "coney-island-east": {
        "name": "Coney Island East",
        "location": [103.9290, 1.4070],
        "habitat": "Coastal forest, scrub and quiet parkland",
        "prompt": (
            "Near the eastern end, stop and listen for birds in the scrub and coastal forest. Note the "
            "difference between the wooded section and the open beach."
        ),
        "seasonal": "Early morning is quieter and cooler; the island can be busy at weekends.",
        "conservation": "Keep to the main path, give way to walkers and do not collect plants or disturb animals.",
        "public_area_label": "Coney Island Park, east",
        "source_url": "https://www.nparks.gov.sg/visit/parks/coney-island-park",
    },
    # North-east
    "punggol-waterway-park": {
        "name": "Punggol Waterway Park",
        "location": [103.9075, 1.4094],
        "habitat": "Waterway, wetland planting and open parkland",
        "prompt": (
            "From a clear spot on the promenade, watch the waterway for birds, dragonflies and fish. Note "
            "how the planting and the water edge change along the corridor."
        ),
        "seasonal": "The waterway is popular at weekends; early morning is quieter for observation.",
        "conservation": "Stay on the promenade and paths. Do not enter the water or planting, and do not feed wildlife.",
        "public_area_label": "Punggol Waterway Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/punggol-waterway-park",
    },
    "punggol-point-park": {
        "name": "Punggol Point Park",
        "location": [103.9112, 1.4210],
        "habitat": "Jetty, sea edge and coastal parkland",
        "prompt": (
            "From the jetty area, look across the water for seabirds and boats. Notice the mangroves and "
            "the parkland behind you, and keep the jetty access clear."
        ),
        "seasonal": "The point is exposed to sun and wind; check tide and weather before stopping near the water.",
        "conservation": "Do not feed birds, fish or leave food on the jetty. Stay on the public paths.",
        "public_area_label": "Punggol Point Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/punggol-waterway-park",
    },
    "punggol-park": {
        "name": "Punggol Park",
        "location": [103.8985, 1.3771],
        "habitat": "Lake edge, parkland and mature trees",
        "prompt": (
            "Stop by the lake and watch the water for birds and fish. Note the shade trees and the way "
            "people use the park, and keep the path clear."
        ),
        "seasonal": "The lake edge is popular with families and anglers; observe from the path.",
        "conservation": "Do not enter the lake, feed wildlife or disturb anglers' lines.",
        "public_area_label": "Punggol Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/punggol-park",
    },
    "sengkang-riverside": {
        "name": "Sengkang Riverside Park",
        "location": [103.8841, 1.3981],
        "habitat": "Riverine parkland, freshwater wetland and open lawns",
        "prompt": (
            "From the riverside path, look for birds, dragonflies and fish in the water. Note the floating "
            "wetland planting and the difference between the open lawn and the river edge."
        ),
        "seasonal": "The river can rise after heavy rain; stay back from the edge and check closure signs.",
        "conservation": "Stay on paths and do not enter the water or wetland planting. Do not feed wildlife.",
        "public_area_label": "Sengkang Riverside Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/sengkang-riverside-park",
    },
    "sengkang-floating-wetland": {
        "name": "Sengkang Floating Wetland",
        "location": [103.8850, 1.3958],
        "habitat": "Floating wetland, river edge and reed planting",
        "prompt": (
            "Watch the floating wetland from the path for dragonflies, waterbirds and insects. Note which "
            "plants the animals use and how the structure sits in the river."
        ),
        "seasonal": "Warm, still weather often brings more insect activity; after rain the river is murkier.",
        "conservation": "Do not climb onto the wetland structure or pick plants. Observe from the path.",
        "public_area_label": "Sengkang Floating Wetland",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/sengkang-riverside-park",
    },
    "serangoon-riverside": {
        "name": "Serangoon Riverside",
        "location": [103.8720, 1.3690],
        "habitat": "Riverine park connector, open water and parkland",
        "prompt": (
            "Stop on a safe section of the river path and watch the water for birds, fish and insects. Note "
            "how the river corridor changes between the housing estates."
        ),
        "seasonal": "The river can rise after heavy rain; stay back from the edge and check closure signs.",
        "conservation": "Keep the path clear, do not enter the water or planting, and do not feed wildlife.",
        "public_area_label": "Serangoon riverside",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
    },
    "hougang-riverside": {
        "name": "Hougang Riverside",
        "location": [103.8890, 1.3720],
        "habitat": "Riverine connector, reeds and urban parkland",
        "prompt": (
            "From the path, look at the reeds and the water edge for birds and dragonflies. Note the mix of "
            "open water, planting and housing estate."
        ),
        "seasonal": "Water levels and insect activity change with weather; early morning is usually quieter.",
        "conservation": "Stay on the path, keep back from the water and do not disturb birds or anglers.",
        "public_area_label": "Hougang riverside",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
    },
    # Central
    "bishan-pond-gardens": {
        "name": "Bishan-Ang Mo Kio Park, Pond Gardens",
        "location": [103.8458, 1.3587],
        "habitat": "Garden planting, pond edges and open water",
        "prompt": (
            "Find a designated stopping place away from the narrow path. Look for birds, insects or "
            "flowering plants, and keep your distance from the water."
        ),
        "seasonal": "Flowering and insect activity vary through the year. Heavy rain can change pond levels and visibility.",
        "conservation": "Stay on designated paths and keep bicycles off planted areas and pond edges.",
        "public_area_label": "Bishan-Ang Mo Kio Park, Pond Gardens",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bishan-ang-mo-kio-park/special-features",
    },
    "bishan-river-plains": {
        "name": "Bishan-Ang Mo Kio Park, River Plains",
        "location": [103.8477, 1.3611],
        "habitat": "Naturalised river corridor and open lawns",
        "prompt": (
            "Stop clear of the path and watch the river for a few quiet minutes without approaching the "
            "bank. What do you notice about water flow, bank vegetation, birds or insects?"
        ),
        "seasonal": (
            "After heavy rain the river can rise quickly. Heed NParks/PUB warning lights and sirens and "
            "move away from the water edge."
        ),
        "conservation": "Observe from a distance with binoculars if available. Do not feed or approach wildlife.",
        "public_area_label": "Bishan-Ang Mo Kio Park, River Plains",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bishan-ang-mo-kio-park/special-features",
    },
    "bishan-dragonfly-pond": {
        "name": "Bishan-Ang Mo Kio Park, Dragonfly Pond",
        "location": [103.8500, 1.3595],
        "habitat": "Freshwater pond and wetland planting",
        "prompt": (
            "Watch dragonflies from the path, not the water edge. Note behaviour and habitat rather than "
            "trying to get close. Do not net, handle or bait insects."
        ),
        "seasonal": "Dragonflies are most noticeable in warm daylight; activity changes with weather and season.",
        "conservation": "Never publish a precise location for a nest, roost or sensitive species. Use the approximate workflow.",
        "public_area_label": "Bishan-Ang Mo Kio Park, Dragonfly Pond",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bishan-ang-mo-kio-park/special-features",
    },
    "bishan-recycle-hill": {
        "name": "Bishan-Ang Mo Kio Park, Recycle Hill",
        "location": [103.8470, 1.3623],
        "habitat": "Reused canal concrete, open views and urban park edge",
        "prompt": (
            "From a designated stopping place, look across the park and note how the old canal material has "
            "been reused. Observe birds and people moving through the landscape without blocking the path."
        ),
        "seasonal": "Open and exposed in strong sun or rain. Carry water and check the forecast before setting out.",
        "conservation": "Stay on paths; do not climb barriers or disturb vegetation.",
        "public_area_label": "Bishan-Ang Mo Kio Park, Recycle Hill",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bishan-ang-mo-kio-park/special-features",
    },
    "kallang-riverside": {
        "name": "Kallang Riverside Park",
        "location": [103.8684, 1.3073],
        "habitat": "River edge, city-fringe parkland and seawall",
        "prompt": (
            "Stop clear of the path and watch the river for waterbirds, fish and boats. Notice how the "
            "river corridor brings greenery into the city."
        ),
        "seasonal": "The riverside is exposed and busy with path users; early morning is quieter.",
        "conservation": "Stay behind the railings and do not enter the water or disturb anglers.",
        "public_area_label": "Kallang Riverside Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/kallang-riverside-park",
    },
    "tanjong-rhu": {
        "name": "Tanjong Rhu Promenade",
        "location": [103.8708, 1.2982],
        "habitat": "Waterfront promenade, river mouth and skyline",
        "prompt": (
            "From the promenade, look at the river mouth and the city skyline. Watch for waterbirds and "
            "fish, and note the tide or flow."
        ),
        "seasonal": "The promenade is exposed; evenings are popular and can be crowded.",
        "conservation": "Keep the path clear and do not enter the water or climbing structures.",
        "public_area_label": "Tanjong Rhu Promenade",
        "source_url": "https://pcn.nparks.gov.sg/",
    },
    # North
    "yishun-park": {
        "name": "Yishun Park",
        "location": [103.8428, 1.4248],
        "habitat": "Secondary forest, parkland and freshwater edge",
        "prompt": (
            "From the path, listen for birds and look at the mix of mature trees and open parkland. Note "
            "which animals use the forest edge and which use the open grass."
        ),
        "seasonal": "Early morning is often best for bird activity; the park is busier at weekends.",
        "conservation": "Keep to paths, do not feed monkeys or birds and do not leave food unattended.",
        "public_area_label": "Yishun Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/yishun-park",
    },
    "khatib-bongsu-pc": {
        "name": "Khatib Bongsu Park Connector",
        "location": [103.8438, 1.4319],
        "habitat": "River edge, mangrove fringe and secondary greenery",
        "prompt": (
            "Stop on a safe section of the connector and watch the river for kingfishers, egrets and "
            "mangrove birds. Note the water level and the condition of the bank."
        ),
        "seasonal": "After heavy rain the river can rise; stay back from the edge and check closure signs.",
        "conservation": "Do not enter the mangroves or water. Observe from the path and keep the connector clear.",
        "public_area_label": "Khatib Bongsu Park Connector",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/khatib-bongsu",
    },
    "yishun-dam": {
        "name": "Yishun Dam",
        "location": [103.8575, 1.4251],
        "habitat": "Dam crest, reservoir and sea edge",
        "prompt": (
            "From the public dam area, look at the reservoir on one side and the sea on the other. Watch "
            "for birds and fish, and keep clear of the road and barriers."
        ),
        "seasonal": "The dam is exposed to sun and wind; check the weather and avoid stopping in traffic areas.",
        "conservation": "Stay behind barriers, do not enter the water and do not block the road or path.",
        "public_area_label": "Yishun Dam",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/lower-seletar-reservoir-park",
    },
    "sembawang-park": {
        "name": "Sembawang Park",
        "location": [103.8361, 1.4614],
        "habitat": "Coastal parkland, beach edge and mature trees",
        "prompt": (
            "From the park paths, look at the beach, the mature trees and the strait. Watch for birds and "
            "insects without entering the water or disturbing people using the park."
        ),
        "seasonal": "The park is popular at weekends and on public holidays; early morning is quieter.",
        "conservation": "Stay on paths and public beach areas. Do not feed monkeys or birds or leave food unattended.",
        "public_area_label": "Sembawang Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/sembawang-park",
    },
    "woodlands-waterfront": {
        "name": "Woodlands Waterfront Park",
        "location": [103.7805, 1.4531],
        "habitat": "Waterfront promenade, jetty and straits views",
        "prompt": (
            "From the promenade, look across the strait and watch the jetty area for seabirds and boats. "
            "Notice the coastal trees and the way the park meets the water."
        ),
        "seasonal": "The waterfront is exposed and popular at sunset; carry water and check the weather.",
        "conservation": "Keep the promenade and jetty access clear. Do not feed birds or leave food behind.",
        "public_area_label": "Woodlands Waterfront Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/woodlands-waterfront-park",
    },
    "woodlands-jetty": {
        "name": "Woodlands Jetty",
        "location": [103.7777, 1.4540],
        "habitat": "Jetty, strait and coastal parkland",
        "prompt": (
            "Stop at the public jetty area and watch the water for fish, birds and boats. Keep clear of "
            "people fishing and do not lean over the railings."
        ),
        "seasonal": "The jetty is exposed to sun and rain; check conditions before stopping near the edge.",
        "conservation": "Do not feed birds, touch fishing lines or enter the water. Stay on the public jetty.",
        "public_area_label": "Woodlands Jetty",
        "source_url": "https://www.nparks.gov.sg/visit/parks/woodlands-waterfront-park",
    },
    "admiralty-park": {
        "name": "Admiralty Park",
        "location": [103.7806, 1.4464],
        "habitat": "Secondary forest, mangrove edge and parkland",
        "prompt": (
            "From the park paths, look for birds and insects in the forest edge and mangrove planting. "
            "Note the different habitats packed into a small park."
        ),
        "seasonal": "The park is shaded in places but humid; early morning is usually quieter.",
        "conservation": "Keep to paths and do not enter the mangrove planting or feed wildlife.",
        "public_area_label": "Admiralty Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/admiralty-park",
    },
    "simpang-kiri-pc": {
        "name": "Simpang Kiri Park Connector",
        "location": [103.8337, 1.4494],
        "habitat": "Riverine connector, reed beds and secondary greenery",
        "prompt": (
            "Stop at a safe point off the connector and watch the river for kingfishers, egrets and "
            "migratory shorebirds. Note the water level and the reed beds."
        ),
        "seasonal": "Migratory birds are more likely at certain times of year; water levels change after rain.",
        "conservation": "Keep the connector clear, stay back from the water and do not disturb birds on the banks.",
        "public_area_label": "Simpang Kiri Park Connector",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
    },
    "sungei-simpang-kiri": {
        "name": "Sungei Simpang Kiri",
        "location": [103.8330, 1.4480],
        "habitat": "Riverbank, tidal influence and mangrove-adjacent greenery",
        "prompt": (
            "From the path, watch the river for fish, birds and insects. Note how the water and banks "
            "change with the tide and recent rain."
        ),
        "seasonal": "Tide and rainfall change the river edge; check conditions before walking near the bank.",
        "conservation": "Stay on the path, do not enter the water and do not feed or disturb wildlife.",
        "public_area_label": "Sungei Simpang Kiri",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
    },
    # Central catchment / west
    "mandai-t15": {
        "name": "Mandai T15 Trailhead",
        "location": [103.7782, 1.4109],
        "habitat": "Forest edge, mixed-use trail and reservoir catchment",
        "prompt": (
            "Stop at the trailhead and check the trail status board. From the edge, listen for forest birds "
            "and note the trail surface and weather."
        ),
        "seasonal": "The trail can be muddy and slippery after rain. Check NParks notices and avoid night riding.",
        "conservation": "Ride only on the designated mixed-use trail, give way to hikers and keep a respectful distance from wildlife.",
        "public_area_label": "Mandai T15 (Gangsa Trail)",
        "source_url": "https://www.nparks.gov.sg/visit/parks/central-catchment-nature-reserve",
    },
    "central-catchment-edge": {
        "name": "Central Catchment Forest Edge",
        "location": [103.7800, 1.3950],
        "habitat": "Rainforest fringe, stream and secondary forest",
        "prompt": (
            "Stop clear of the trail and listen for forest birds and insects. Look at the stream and the "
            "forest edge without leaving the path or approaching wildlife."
        ),
        "seasonal": "The forest is humid and can be slippery after rain; check the trail status before riding.",
        "conservation": "Stay on the designated trail, do not enter the forest or publish sensitive locations.",
        "public_area_label": "Central Catchment Nature Reserve fringe",
        "source_url": "https://www.nparks.gov.sg/visit/parks/central-catchment-nature-reserve",
    },
    "chestnut-nature-park": {
        "name": "Chestnut Nature Park",
        "location": [103.7805, 1.3773],
        "habitat": "Secondary forest, stream and nature-park edge",
        "prompt": (
            "From the park entrance, look at the forest edge and listen for birds. Check the trail status "
            "board before walking or riding into the park."
        ),
        "seasonal": "Trails can be muddy after rain; check NParks notices and opening hours before visiting.",
        "conservation": "Keep to signed trails, do not enter closed areas and give way to hikers.",
        "public_area_label": "Chestnut Nature Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/chestnut-nature-park",
    },
    "chestnut-north-loop": {
        "name": "Chestnut Nature Park North Loop",
        "location": [103.7810, 1.3810],
        "habitat": "Forest trail and mountain-bike terrain",
        "prompt": (
            "Stop at a signed trail junction and check the trail rating and status. Listen for forest birds "
            "and note the surface before continuing."
        ),
        "seasonal": "Wet weather makes the trails slippery. Check NParks trail status and ride within your ability.",
        "conservation": "Ride only on signed mountain-bike trails; hiking trails are separate. Do not cut switchbacks.",
        "public_area_label": "Chestnut Nature Park, north loop",
        "source_url": "https://www.nparks.gov.sg/visit/parks/chestnut-nature-park",
    },
    "chestnut-south-loop": {
        "name": "Chestnut Nature Park South Loop",
        "location": [103.7780, 1.3735],
        "habitat": "Forest trail, stream and mountain-bike terrain",
        "prompt": (
            "Stop clear of the trail and listen for birds and running water. Check the trail status board "
            "and note the surface before continuing."
        ),
        "seasonal": "The south loop can be muddy and busy at weekends; check conditions and ride within your ability.",
        "conservation": "Stay on signed trails, do not enter closed areas and give way to other trail users.",
        "public_area_label": "Chestnut Nature Park, south loop",
        "source_url": "https://www.nparks.gov.sg/visit/parks/chestnut-nature-park",
    },
    "bukit-timah-nr": {
        "name": "Bukit Timah Nature Reserve",
        "location": [103.7794, 1.3541],
        "habitat": "Primary rainforest, hill dipterocarp forest and summit",
        "prompt": (
            "From the visitor area, look at the rainforest edge and listen for birds. The reserve trails are "
            "walking-only, so park and walk; do not approach or feed monkeys."
        ),
        "seasonal": "Trails can be slippery after rain and the summit climb is steep. Check opening hours and notices.",
        "conservation": "Stay on walking trails, do not enter closed areas and never feed or approach wildlife.",
        "public_area_label": "Bukit Timah Nature Reserve",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bukit-timah-nature-reserve",
    },
    "old-fire-station": {
        "name": "Old Bukit Timah Fire Station",
        "location": [103.7708, 1.3492],
        "habitat": "Heritage building edge, secondary forest and road corridor",
        "prompt": (
            "From the public forecourt, note the heritage building and the forest edge behind it. Observe "
            "birds and insects without entering planted or closed areas."
        ),
        "seasonal": "The forecourt is exposed; check current tenant opening hours before planning a stop.",
        "conservation": "Keep the forecourt and road clear, and do not enter closed buildings or planting.",
        "public_area_label": "Old Bukit Timah Fire Station",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bukit-timah-nature-reserve",
    },
    "bukit-batok-np": {
        "name": "Bukit Batok Nature Park",
        "location": [103.7646, 1.3500],
        "habitat": "Secondary forest, quarry lake and hill trails",
        "prompt": (
            "From the park entrance, look at the forest and quarry edge. The trails are walking terrain; "
            "park and walk to the viewpoints, and observe wildlife from a distance."
        ),
        "seasonal": "Trails can be muddy after rain; check park notices and allow time for the hill.",
        "conservation": "Stay on walking trails, do not enter the quarry water or closed areas, and do not feed wildlife.",
        "public_area_label": "Bukit Batok Nature Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bukit-batok-nature-park",
    },
    "bukit-batok-quarry": {
        "name": "Bukit Batok Quarry View",
        "location": [103.7650, 1.3487],
        "habitat": "Quarry lake, cliff edge and secondary forest",
        "prompt": (
            "From the viewing area, look at the quarry lake and cliffs. Note the vegetation on the cliff "
            "and the birds using the water, without approaching the edge."
        ),
        "seasonal": "The quarry is best seen in clear weather; paths can be slippery after rain.",
        "conservation": "Stay behind barriers and do not enter the water, climb the cliffs or disturb wildlife.",
        "public_area_label": "Bukit Batok Nature Park, quarry",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bukit-batok-nature-park",
    },
    "bukit-batok-corridor": {
        "name": "Bukit Batok Nature Corridor",
        "location": [103.7580, 1.3520],
        "habitat": "Forest corridor, secondary greenery and urban edge",
        "prompt": (
            "Stop at a safe point and look at the forest corridor connecting the parks. Listen for birds "
            "and note how the greenery narrows through the built-up area."
        ),
        "seasonal": "The corridor is a planning area with changing access; check current signs before riding.",
        "conservation": "Use signed roads and connectors only. Do not enter forest, planting or closed areas.",
        "public_area_label": "Bukit Batok Nature Corridor",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bukit-batok-nature-park",
    },
    "zhenghua-nature-park": {
        "name": "Zhenghua Nature Park",
        "location": [103.7750, 1.3830],
        "habitat": "Secondary forest, stream and nature-park edge",
        "prompt": (
            "From the park paths, listen for forest birds and look at the stream and forest edge. Keep to "
            "the path and observe wildlife from a distance."
        ),
        "seasonal": "Paths can be muddy after rain; check park notices and opening hours.",
        "conservation": "Stay on trails, do not enter closed areas and do not feed or approach wildlife.",
        "public_area_label": "Zhenghua Nature Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/zhenghua-nature-park",
    },
    # West
    "jurong-lake-gardens": {
        "name": "Jurong Lake Gardens",
        "location": [103.7273, 1.3346],
        "habitat": "Lake edge, wetland planting and landscaped gardens",
        "prompt": (
            "From the lakeside path, watch the water for birds, fish and dragonflies. Note the wetland "
            "planting and how the gardens frame the lake."
        ),
        "seasonal": "The gardens are exposed in places; early morning and late afternoon are cooler.",
        "conservation": "Stay on paths, do not enter planting beds or the lake, and do not feed wildlife.",
        "public_area_label": "Jurong Lake Gardens",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/jurong-lake-gardens",
    },
    "japanese-garden": {
        "name": "Japanese Garden",
        "location": [103.7312, 1.3350],
        "habitat": "Lakeside garden, mature planting and water edge",
        "prompt": (
            "From the garden paths, look at the lake and the planting. Watch for birds and insects without "
            "leaving the path or entering the water."
        ),
        "seasonal": "Flowering and leaf colour vary through the year; check opening hours before visiting.",
        "conservation": "Stay on paths, do not pick plants or enter the water, and keep noise low.",
        "public_area_label": "Japanese Garden, Jurong Lake Gardens",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/jurong-lake-gardens",
    },
    "chinese-garden": {
        "name": "Chinese Garden",
        "location": [103.7290, 1.3386],
        "habitat": "Lakeside garden, pavilions and water edge",
        "prompt": (
            "From the public garden paths, look across the lake and note the pavilions and planting. Watch "
            "for waterbirds and insects, and keep the paths clear."
        ),
        "seasonal": "The garden is exposed in places; check opening hours and event closures.",
        "conservation": "Stay on paths, do not enter the water or planting, and do not feed wildlife.",
        "public_area_label": "Chinese Garden, Jurong Lake Gardens",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/jurong-lake-gardens",
    },
    # Central reservoirs
    "botanic-gardens": {
        "name": "Singapore Botanic Gardens",
        "location": [103.8156, 1.3146],
        "habitat": "Heritage trees, lakes, gardens and rainforest edge",
        "prompt": (
            "From the public paths, look at the mature trees, lake edge and planting. Note which birds and "
            "insects use the different layers of the garden."
        ),
        "seasonal": "The gardens are busy at weekends; early morning is quieter for wildlife observation.",
        "conservation": "Stay on paths, do not pick plants or enter planting beds, and do not feed wildlife.",
        "public_area_label": "Singapore Botanic Gardens",
        "source_url": "https://www.nparks.gov.sg/sbg",
    },
    "tanglin-gate": {
        "name": "Botanic Gardens Tanglin Gate",
        "location": [103.8200, 1.3080],
        "habitat": "Garden entrance, heritage trees and city edge",
        "prompt": (
            "From the gate area, note the heritage trees and the garden edge. Observe birds and insects "
            "without blocking the entrance or the paths."
        ),
        "seasonal": "The entrance is busy at peak times; check garden opening hours.",
        "conservation": "Keep the gate and paths clear, and stay out of planting beds.",
        "public_area_label": "Singapore Botanic Gardens, Tanglin Gate",
        "source_url": "https://www.nparks.gov.sg/sbg",
    },
    "macritchie": {
        "name": "MacRitchie Reservoir Park",
        "location": [103.8359, 1.3432],
        "habitat": "Reservoir edge, mature rainforest and parkland",
        "prompt": (
            "From the reservoir park, look at the water and the rainforest edge. The TreeTop Walk and "
            "reservoir trails are walking-only; park and walk, and observe monkeys from a distance."
        ),
        "seasonal": "Trails can be muddy and the reservoir can rise after rain. Check park notices and opening hours.",
        "conservation": "Stay on walking trails, do not feed or approach monkeys, and do not publish sensitive locations.",
        "public_area_label": "MacRitchie Reservoir Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/macritchie-reservoir-park",
    },
    "lower-peirce": {
        "name": "Lower Peirce Reservoir Park",
        "location": [103.8261, 1.3692],
        "habitat": "Reservoir edge, mature forest and freshwater margin",
        "prompt": (
            "From the park edge, look across the reservoir and listen for forest birds. Note the water "
            "level and the forest canopy, without leaving the path."
        ),
        "seasonal": "The reservoir edge can be slippery after rain; check park notices.",
        "conservation": "Stay on paths, do not enter the water or forest, and do not feed wildlife.",
        "public_area_label": "Lower Peirce Reservoir Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/lower-peirce-reservoir-park",
    },
    "upper-peirce": {
        "name": "Upper Peirce Reservoir Park",
        "location": [103.8125, 1.3728],
        "habitat": "Reservoir edge, catchment forest and quiet road",
        "prompt": (
            "From the public reservoir edge, watch the water and the forest. Note the quiet and the bird "
            "calls, and keep clear of the road and barriers."
        ),
        "seasonal": "The area is exposed in places and access can change; check park notices before visiting.",
        "conservation": "Stay on public paths, do not enter the water or forest, and do not feed wildlife.",
        "public_area_label": "Upper Peirce Reservoir Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/upper-peirce-reservoir-park",
    },
    # South
    "mount-faber": {
        "name": "Mount Faber Park",
        "location": [103.8175, 1.2718],
        "habitat": "Hill forest, harbour views and parkland",
        "prompt": (
            "From the lookout, look over the harbour and the hill forest. Note the birds and insects in "
            "the canopy, and keep the path clear for other visitors."
        ),
        "seasonal": "The hill is exposed in places; early morning and late afternoon are cooler.",
        "conservation": "Stay on paths and do not feed monkeys or birds. Do not leave the path for the slopes.",
        "public_area_label": "Mount Faber Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/mount-faber-park",
    },
    "henderson-waves": {
        "name": "Henderson Waves",
        "location": [103.8154, 1.2761],
        "habitat": "Canopy bridge, secondary forest and harbour view",
        "prompt": (
            "Park and walk onto the bridge. Look at the canopy and the harbour, and note how the bridge "
            "connects two patches of forest."
        ),
        "seasonal": "The bridge is exposed and busy at sunset; check crowds and weather.",
        "conservation": "Dismount and push on the bridge and crowded sections. Do not climb the structure or feed wildlife.",
        "public_area_label": "Henderson Waves",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/southern-ridges",
    },
    "telok-blangah-hill": {
        "name": "Telok Blangah Hill Park",
        "location": [103.8126, 1.2778],
        "habitat": "Secondary forest, ridge trail and garden terraces",
        "prompt": (
            "From the ridge path, look into the secondary forest and listen for birds. Note the mix of "
            "forest, garden and city edge."
        ),
        "seasonal": "The ridge is humid and can be slippery after rain; check conditions.",
        "conservation": "Stay on paths, do not enter planting or forest, and do not feed wildlife.",
        "public_area_label": "Telok Blangah Hill Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/telok-blangah-hill-park",
    },
    "forest-walk": {
        "name": "Forest Walk",
        "location": [103.8095, 1.2783],
        "habitat": "Elevated canopy walkway and secondary forest",
        "prompt": (
            "Park and walk the elevated walkway. Look at the canopy and the forest floor below, and listen "
            "for birds and insects without leaning over the railings."
        ),
        "seasonal": "The walkway can be slippery when wet and is busy at weekends.",
        "conservation": "No cycling on the walkway; park and walk. Do not feed wildlife or leave the walkway.",
        "public_area_label": "Forest Walk, Southern Ridges",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/southern-ridges",
    },
    "hortpark": {
        "name": "HortPark",
        "location": [103.7991, 1.2791],
        "habitat": "Garden displays, butterflies and horticultural planting",
        "prompt": (
            "From the garden paths, look for butterflies and insects around the flowering plants. Note "
            "which plants attract which visitors without picking or disturbing anything."
        ),
        "seasonal": "Flowering and butterfly activity vary through the year; early morning is often best.",
        "conservation": "Stay on paths, do not pick plants or enter planting beds, and do not feed wildlife.",
        "public_area_label": "HortPark",
        "source_url": "https://www.nparks.gov.sg/visit/parks/hortpark",
    },
    "alexandra-arch": {
        "name": "Alexandra Arch",
        "location": [103.8024, 1.2802],
        "habitat": "Canopy bridge, garden edge and city corridor",
        "prompt": (
            "Park and walk across the arch. Look at the planted edges and the city corridor, and note how "
            "the bridge links HortPark and the Southern Ridges."
        ),
        "seasonal": "The arch is exposed; check weather and crowds before stopping.",
        "conservation": "Dismount and push on the bridge. Do not climb the structure or enter planting.",
        "public_area_label": "Alexandra Arch",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/southern-ridges",
    },
    "kent-ridge": {
        "name": "Kent Ridge Park",
        "location": [103.7909, 1.2832],
        "habitat": "Secondary forest, ridge trail and former military landscape",
        "prompt": (
            "From the ridge, look into the forest canopy and over the city. Note the birds and insects in "
            "the trees, and keep to the path on the slopes."
        ),
        "seasonal": "The ridge is humid and can be slippery after rain; carry water.",
        "conservation": "Stay on paths, do not enter closed areas and do not feed wildlife.",
        "public_area_label": "Kent Ridge Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/kent-ridge-park",
    },
    "labrador-nr": {
        "name": "Labrador Nature Reserve",
        "location": [103.8027, 1.2662],
        "habitat": "Coastal forest, sea cliffs and historic defences",
        "prompt": (
            "From the reserve paths, look at the coastal forest and the sea. Note the birds and insects "
            "around the cliffs and the historic structures, without leaving the path."
        ),
        "seasonal": "The coastal section is exposed; check tide and weather before visiting.",
        "conservation": "Stay on paths, do not climb the cliffs or enter closed areas, and do not feed wildlife.",
        "public_area_label": "Labrador Nature Reserve",
        "source_url": "https://www.nparks.gov.sg/visit/parks/labrador-nature-reserve",
    },
    "berlayer-creek": {
        "name": "Berlayer Creek",
        "location": [103.8043, 1.2687],
        "habitat": "Mangrove creek, boardwalk and coastal forest",
        "prompt": (
            "Walk the boardwalk and look for mudskippers, crabs and roosting birds. Keep your voice low, "
            "stay behind the railings and do not leave the boardwalk."
        ),
        "seasonal": "Low tide exposes more of the creek; check the tide before visiting.",
        "conservation": "Never leave the boardwalk or touch animals. Do not publish a nest or roost location.",
        "public_area_label": "Berlayer Creek",
        "source_url": "https://www.nparks.gov.sg/visit/parks/labrador-nature-reserve",
    },
    # North-west wetlands
    "rowers-bay": {
        "name": "Rower's Bay Park",
        "location": [103.8630, 1.4210],
        "habitat": "Reservoir edge, parkland and wetlands",
        "prompt": (
            "From the reservoir edge, watch the water for birds, fish and dragonflies. Note the wetland "
            "planting and the quiet compared with the nearby waterway."
        ),
        "seasonal": "The reservoir edge is exposed; check weather and water-level notices.",
        "conservation": "Stay on paths, do not enter the water or planting, and do not feed wildlife.",
        "public_area_label": "Rower's Bay Park",
        "source_url": "https://pcn.nparks.gov.sg/explore-park-connectors/rowers-bay/",
    },
    "sungei-buloh-vc": {
        "name": "Sungei Buloh Visitor Centre",
        "location": [103.7290, 1.4465],
        "habitat": "Mangrove reserve entrance, freshwater ponds and mudflats",
        "prompt": (
            "Park bicycles at the racks and continue on foot. From the visitor area, look at the ponds and "
            "mangroves for birds and insects; the reserve trails are walking-only."
        ),
        "seasonal": "Migratory season and low tide bring different birds. Check opening hours and tide tables.",
        "conservation": "Bicycles are not allowed on reserve trails. Stay on boardwalks and paths, and do not feed wildlife.",
        "public_area_label": "Sungei Buloh Wetland Reserve, Visitor Centre",
        "source_url": "https://www.nparks.gov.sg/visit/parks/sungei-buloh-wetland-reserve",
    },
    "sungei-buloh-coastal": {
        "name": "Sungei Buloh Coastal Trail Entrance",
        "location": [103.7353, 1.4402],
        "habitat": "Coastal trail, mudflat and mangrove edge",
        "prompt": (
            "Park and walk the coastal trail. Look across the mudflat for migratory shorebirds and "
            "mangrove wildlife, and keep behind the barriers."
        ),
        "seasonal": "Low tide and the migratory season are the best times for shorebirds; check tide tables.",
        "conservation": "Bicycles are not allowed on the trail. Do not approach birds, enter the mudflat or leave the path.",
        "public_area_label": "Sungei Buloh Wetland Reserve, Coastal Trail",
        "source_url": "https://www.nparks.gov.sg/visit/parks/sungei-buloh-wetland-reserve",
    },
    "sungei-buloh-reserve": {
        "name": "Sungei Buloh Wetland Reserve",
        "location": [103.7310, 1.4420],
        "habitat": "Mangrove forest, mudflat and freshwater wetland",
        "prompt": (
            "From the reserve entrance area, look at the mangroves and mudflat. Note the birds, crabs and "
            "mudskippers without leaving the path or approaching the water."
        ),
        "seasonal": "Tide and migration shape what you can see. Check the reserve's notices and tide tables.",
        "conservation": "Bicycles stay at the entrance. Do not feed wildlife, enter the mudflat or publish sensitive locations.",
        "public_area_label": "Sungei Buloh Wetland Reserve",
        "source_url": "https://www.nparks.gov.sg/visit/parks/sungei-buloh-wetland-reserve",
    },
    "kranji-marshes": {
        "name": "Kranji Marshes",
        "location": [103.7301, 1.4192],
        "habitat": "Freshwater marsh, reed beds and bird habitat",
        "prompt": (
            "Park and walk to the marsh viewing points. Look for waterbirds and raptors from the hides, "
            "and keep your voice low so you do not disturb the birds."
        ),
        "seasonal": "Bird activity changes with migration and water levels. Check opening hours and tide or water conditions.",
        "conservation": "Bicycles are not allowed on the marsh trails. Stay in hides and on paths, and do not feed wildlife.",
        "public_area_label": "Kranji Marshes",
        "source_url": "https://www.nparks.gov.sg/visit/parks/kranji-marshes",
    },
    "kranji-marshes-gate": {
        "name": "Kranji Marshes Gate",
        "location": [103.7300, 1.4185],
        "habitat": "Marsh entrance, freshwater wetland and reed beds",
        "prompt": (
            "Park at the gate and walk in. From the entrance, look at the reed beds and listen for marsh "
            "birds; check the opening hours and the path conditions."
        ),
        "seasonal": "The marsh is best in the cooler morning; check opening hours and weather.",
        "conservation": "Bicycles stay at the gate. Stay on paths and in hides, and do not feed or disturb wildlife.",
        "public_area_label": "Kranji Marshes, gate",
        "source_url": "https://www.nparks.gov.sg/visit/parks/kranji-marshes",
    },
    "kranji-reservoir-park": {
        "name": "Kranji Reservoir Park",
        "location": [103.7376, 1.4396],
        "habitat": "Reservoir edge, parkland and freshwater margin",
        "prompt": (
            "From the reservoir park, look at the water and the far shore. Watch for birds and fish, and "
            "keep clear of anglers and the water edge."
        ),
        "seasonal": "The park is exposed; check weather and water-level notices.",
        "conservation": "Stay on public paths, do not enter the water and do not disturb anglers or wildlife.",
        "public_area_label": "Kranji Reservoir Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/kranji-reservoir-park",
    },

    # -----------------------------------------------------------------------
    # West-side, canal and coastal additions from ``nature_path2.md``.
    # Stop coordinates come from OneMap search results and OSM, not field work.
    # -----------------------------------------------------------------------
    "lim-chu-kang-farm-road": {
        "name": "Lim Chu Kang Farm Road",
        "location": [103.69928, 1.40521],
        "habitat": "Vegetable farms, roadside trees and open rural sky",
        "prompt": (
            "Stop at a clear farm-road pull-off and look along the vegetable plots and roadside trees. "
            "Note the open sky, the farm structures and which birds use the fields; stay off private farm "
            "land and out of the carriageway."
        ),
        "seasonal": (
            "Midday is exposed and hot. Weekday traffic includes heavy vehicles; early morning is cooler "
            "and usually quieter."
        ),
        "conservation": (
            "Do not enter farms, touch crops or block farm access. Keep clear of the road and give way to "
            "vehicles."
        ),
        "public_area_label": "Lim Chu Kang farm area",
        "source_url": "https://pcn.nparks.gov.sg/",
    },
    "lim-chu-kang-jetty": {
        "name": "Lim Chu Kang Jetty",
        "location": [103.70585, 1.44579],
        "habitat": "Jetty, sea edge, mudflat and coastal sky",
        "prompt": (
            "From the public jetty area, look along the water and mudflat for shorebirds, fish and boats. "
            "Watch the tide and weather rather than approaching the edge, and keep the jetty access clear "
            "for other users."
        ),
        "seasonal": (
            "Low tide and early morning bring different birds. The coast is exposed to sun, wind and rain."
        ),
        "conservation": (
            "Do not feed wildlife, walk onto the mudflat or leave litter. Observe from the public area and "
            "keep clear of fishing lines."
        ),
        "public_area_label": "Lim Chu Kang Jetty",
        "source_url": "https://pcn.nparks.gov.sg/",
    },
    "jalan-bahar-rural-edge": {
        "name": "Jalan Bahar Rural Edge",
        "location": [103.69424, 1.35909],
        "habitat": "Rural road, secondary vegetation and open sky",
        "prompt": (
            "Stop only where it is clear of the carriageway and look at the vegetation and open land along "
            "Jalan Bahar. Note how the farms give way to Jurong's built-up edge; do not stop on the road or "
            "in farm entrances."
        ),
        "seasonal": (
            "The road is exposed; carry water and check the forecast. Traffic picks up on weekdays."
        ),
        "conservation": (
            "Stay on public ground, do not enter farms or construction areas, and keep clear of the road."
        ),
        "public_area_label": "Jalan Bahar",
        "source_url": "https://pcn.nparks.gov.sg/",
    },
    "lakeside-garden": {
        "name": "Lakeside Garden",
        "location": [103.72678, 1.33367],
        "habitat": "Lake edge, aquatic planting and open lawns",
        "prompt": (
            "Stop clear of the shared path and look across the lake and aquatic planting for waterbirds, "
            "dragonflies and fish. Note the wind and water level, and keep the path clear for walkers and "
            "runners."
        ),
        "seasonal": (
            "Early morning and late afternoon are cooler. The lakeside is exposed at midday; check the "
            "weather."
        ),
        "conservation": (
            "Stay on paths and lawns, do not enter the water or planting, and do not feed wildlife."
        ),
        "public_area_label": "Jurong Lake Gardens, Lakeside Garden",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/jurong-lake-gardens",
    },
    "ulu-pandan-canal": {
        "name": "Ulu Pandan Canal",
        "location": [103.76065, 1.32326],
        "habitat": "Canal corridor, rain trees and park connector",
        "prompt": (
            "Stop fully clear of the park connector and watch the canal for kingfishers, egrets and "
            "dragonflies. Note the water level and the shade along the corridor; the canal is not a "
            "swimming or fishing spot."
        ),
        "seasonal": (
            "Water levels rise after heavy rain. Stay back from the edge and heed closure signs."
        ),
        "conservation": (
            "Keep the path clear, do not enter the canal, and do not feed birds or fish."
        ),
        "public_area_label": "Ulu Pandan Park Connector",
        "source_url": "https://pcn.nparks.gov.sg/",
    },
    "holland-village": {
        "name": "Holland Village",
        "location": [103.79501, 1.31021],
        "habitat": "Neighbourhood edge, street trees and food stops",
        "prompt": (
            "Use this as a rest and food stop rather than a wildlife stop. From a clear spot, notice the "
            "street trees and the canal corridor behind the neighbourhood, and keep the pavement clear for "
            "residents."
        ),
        "seasonal": (
            "The village is busier at meal times and weekends; ride slowly through the narrow streets."
        ),
        "conservation": (
            "Park bicycles considerately, do not block walkways, and keep noise low in residential areas."
        ),
        "public_area_label": "Holland Village",
        "source_url": "https://pcn.nparks.gov.sg/",
    },
    "buona-vista": {
        "name": "Buona Vista",
        "location": [103.79036, 1.30722],
        "habitat": "Urban transport hub and canal-edge greenery",
        "prompt": (
            "Use this as a transport or rest stop at the end of the canal corridor. From a clear spot, look "
            "at the street trees and the way the park connector meets the built-up area; do not stop on the "
            "road or in bus stops."
        ),
        "seasonal": "Busy at commute times; ride slowly and give way to pedestrians.",
        "conservation": (
            "Keep the pavement and crossings clear, and do not leave bicycles blocking access."
        ),
        "public_area_label": "Buona Vista",
        "source_url": "https://pcn.nparks.gov.sg/",
    },
    "queenstown-mrt": {
        "name": "Queenstown MRT",
        "location": [103.80608, 1.29455],
        "habitat": "Urban transport hub and canal approach",
        "prompt": (
            "Use this as the transport start for the Alexandra Canal ride. From a clear spot, orient "
            "yourself toward the canal and Alexandra Canal Linear Park; keep the station entrances and bus "
            "stops clear."
        ),
        "seasonal": "Busy at commute times; allow extra time to cross roads.",
        "conservation": (
            "Park bicycles considerately and do not block station or bus-stop access."
        ),
        "public_area_label": "Queenstown",
        "source_url": "https://pcn.nparks.gov.sg/",
    },
    "alexandra-canal-linear-park": {
        "name": "Alexandra Canal Linear Park",
        "location": [103.81016, 1.29491],
        "habitat": "Canal corridor, rain trees and residential edge",
        "prompt": (
            "Stop clear of the path and watch the canal and trees for kingfishers, egrets and dragonflies. "
            "Note how the corridor cools the ride; keep clear of cyclists and pedestrians at blind corners."
        ),
        "seasonal": (
            "After heavy rain the canal runs high; stay back from the edge and check path closures."
        ),
        "conservation": (
            "Do not enter the canal, feed wildlife or leave the path for the banks."
        ),
        "public_area_label": "Alexandra Canal Linear Park",
        "source_url": "https://pcn.nparks.gov.sg/",
    },
    "clarke-quay": {
        "name": "Clarke Quay Riverfront",
        "location": [103.84673, 1.29031],
        "habitat": "Urban riverfront, shophouses and river edge",
        "prompt": (
            "Dismount and push through the crowded riverfront. From a clear spot by the river, look for "
            "waterbirds and fish and notice the contrast between the canal corridor and the historic "
            "shophouses; keep the promenade clear."
        ),
        "seasonal": (
            "Evenings and weekends are busy; the riverfront is exposed to sun and rain."
        ),
        "conservation": (
            "Give way to pedestrians, keep the promenade clear, and do not feed wildlife."
        ),
        "public_area_label": "Clarke Quay",
        "source_url": "https://pcn.nparks.gov.sg/",
    },
    "boat-quay": {
        "name": "Boat Quay",
        "location": [103.84934, 1.28774],
        "habitat": "Historic riverfront, river edge and city skyline",
        "prompt": (
            "Dismount and push along the crowded quay. From a clear spot, look at the river, the shophouses "
            "and the bridges; watch for pedestrians, service vehicles and tour groups."
        ),
        "seasonal": (
            "Busy in the evening; avoid peak meal times if you want space to stop."
        ),
        "conservation": (
            "Keep the promenade clear, do not block restaurant frontage, and do not feed wildlife."
        ),
        "public_area_label": "Boat Quay",
        "source_url": "https://pcn.nparks.gov.sg/",
    },
    "tanah-merah-ferry-terminal": {
        "name": "Tanah Merah Ferry Terminal",
        "location": [103.98854, 1.31399],
        "habitat": "Coastal road, sea edge and ferry terminal",
        "prompt": (
            "Start or finish here and use the coastal route toward East Coast Park. From a clear spot away "
            "from terminal traffic, look at the sea and the coastal vegetation; do not stop on the "
            "carriageway or in the terminal drop-off."
        ),
        "seasonal": "The coast is exposed; check weather and ferry-terminal traffic.",
        "conservation": (
            "Stay on public paths and crossings, and do not disturb birds on the shore."
        ),
        "public_area_label": "Tanah Merah",
        "source_url": "https://pcn.nparks.gov.sg/",
    },
    "lower-seletar-reservoir-park": {
        "name": "Lower Seletar Reservoir Park",
        "location": [103.83119, 1.40965],
        "habitat": "Reservoir edge, parkland and open water",
        "prompt": (
            "Stop clear of the shared path and look across the reservoir for waterbirds, dragonflies and "
            "fish. Note the wind and water level, and keep clear of anglers and water users."
        ),
        "seasonal": "Early morning is quieter; the reservoir is exposed at midday.",
        "conservation": (
            "Stay on public paths, do not enter the water, and do not disturb anglers or wildlife."
        ),
        "public_area_label": "Lower Seletar Reservoir Park",
        "source_url": (
            "https://www.nparks.gov.sg/visit/parks/park-detail/lower-seletar-reservoir-park"
        ),
    },

    # -----------------------------------------------------------------------
    # Sungei Buloh additions from ``nature_path3.md``. Cycling is prohibited
    # inside the reserve; both entries are bicycle racks and walking access.
    # -----------------------------------------------------------------------
    "sungei-buloh-visitor-centre": {
        "name": "Sungei Buloh Visitor Centre (Kranji Way)",
        "location": [103.73532, 1.44018],
        "habitat": "Mangrove boardwalk, mudflat and coastal trail",
        "prompt": (
            "Park bicycles at the Visitor Centre racks and continue on foot. Walk the Migratory Bird Trail "
            "and Coastal Trail; from the boardwalks and hides, look for bulbuls, herons, egrets, "
            "kingfishers and sunbirds. From August to April, migratory waders include Whimbrels, Common "
            "Greenshanks, Common Redshanks and Pacific Golden Plovers. Eagle Point, the Aerie Tower and the "
            "Kingfisher Pod are along the Coastal Trail and are reached on foot."
        ),
        "seasonal": (
            "The migratory season runs August–April. Check tide tables, opening hours and reserve notices; "
            "last entry is 6:30 pm."
        ),
        "conservation": (
            "Bicycles are not allowed on reserve trails. Do not feed wildlife, approach crocodiles or "
            "monitors, use drones, fish or make loud noise. Keep pets out."
        ),
        "public_area_label": "Sungei Buloh Wetland Reserve, Visitor Centre",
        "source_url": (
            "https://www.nparks.gov.sg/visit/parks/park-detail/sungei-buloh-wetland-reserve"
        ),
    },
    "sungei-buloh-wetland-centre": {
        "name": "Sungei Buloh Wetland Centre (Neo Tiew)",
        "location": [103.72882, 1.44625],
        "habitat": "Mangrove forest, freshwater wetland and mudflat",
        "prompt": (
            "Park bicycles at the Wetland Centre racks and walk the mangrove boardwalk and Junior Wetland. "
            "Look for Api-api Putih, Mangrove Apple, Bakau Minyak, Bakau Putih and Sea Holly, and watch the "
            "freshwater pond for dragonflies, birds and fish. Keep to the boardwalk and do not enter the "
            "mudflat."
        ),
        "seasonal": (
            "Tide and weather affect the trails; some low-lying areas may flood and close. Check reserve "
            "notices before walking."
        ),
        "conservation": (
            "Bicycles stay at the racks. Do not feed wildlife or enter the mudflat, and keep well away from "
            "estuarine crocodiles and water monitors."
        ),
        "public_area_label": "Sungei Buloh Wetland Reserve, Wetland Centre",
        "source_url": (
            "https://www.nparks.gov.sg/visit/parks/park-detail/sungei-buloh-wetland-reserve"
        ),
    },
}

# ---------------------------------------------------------------------------
# Routes. Stop entries are either a place key or a dict with ``place`` plus
# overrides for name / prompt / habitat / etc.
# ---------------------------------------------------------------------------

NATURE_EXPANSION_ROUTES: list[dict[str, Any]] = [
    {
        "slug": "bedok-reservoir-loop",
        "title": "Bedok Reservoir Loop",
        "themes": ["reservoirs", "waterways", "birds", "parks", "family-friendly"],
        "summary": (
            "A relaxed reservoir loop on shared paths, with stop-and-observe prompts at the dam, the "
            "forest edge and the open water."
        ),
        "description": (
            "This demo route circles Bedok Reservoir Park on shared paths. Stop clear of walkers and runners, "
            "and watch the water from the path rather than the shoreline. The route line is generated from "
            "OpenStreetMap cycling routing and is not field verified."
        ),
        "is_loop": True,
        "area_label": "Bedok Reservoir Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bedok-reservoir-park",
        "stops": ["bedok-reservoir-park", "bedok-reservoir-dam", "bedok-reservoir-forest-walk"],
    },
    {
        "slug": "bedok-reservoir-to-east-coast-park",
        "title": "Bedok Reservoir to East Coast Park",
        "themes": ["reservoirs", "coastal", "waterways", "birds", "parks"],
        "summary": (
            "A reservoir-to-sea ride that follows the Bedok corridor from open water to the beach at "
            "Bedok Jetty."
        ),
        "description": (
            "This demo route links Bedok Reservoir Park to East Coast Park through the Bedok corridor. The "
            "transition from reservoir to coast is the point: notice how the water, vegetation and bird life "
            "change. Check current park connector notices and dismount where signed."
        ),
        "is_loop": False,
        "area_label": "Bedok and East Coast",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/eastern-corridor/",
        "stops": ["bedok-reservoir-park", "sungei-bedok", "bedok-jetty"],
    },
    {
        "slug": "eastern-corridor-bedok-to-pasir-ris",
        "title": "Eastern Corridor: Bedok to Pasir Ris",
        "themes": ["rivers", "parks", "wetlands", "birds", "family-friendly"],
        "summary": (
            "A riverine corridor ride from Bedok Reservoir through Tampines Eco Green to Pasir Ris Park."
        ),
        "description": (
            "This demo route follows the Eastern Corridor through Tampines Eco Green and on to Pasir Ris "
            "Park. Keep speeds low on shared paths and give way at crossings. The generated line is a "
            "planning approximation; check current PCN signs."
        ),
        "is_loop": False,
        "area_label": "Eastern Corridor",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/eastern-corridor/",
        "stops": ["bedok-reservoir-park", "tampines-eco-green", "pasir-ris-park"],
    },
    {
        "slug": "eastern-corridor-full-ride",
        "title": "Eastern Corridor Full Ride",
        "themes": ["rivers", "parks", "wetlands", "coastal", "long-ride"],
        "summary": (
            "One continuous east-side ride linking Pasir Ris, Tampines Eco Green, Bedok Reservoir and East "
            "Coast Park."
        ),
        "description": (
            "A longer demo ride that strings together the eastern corridor's parks and waterways. Treat it as "
            "a full-day plan: carry water, check the weather and plan a bail-out point. Some links follow roads "
            "and shared paths and are not field verified."
        ),
        "is_loop": False,
        "area_label": "Eastern Corridor",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
        "stops": ["pasir-ris-park", "tampines-eco-green", "bedok-reservoir-park", "bedok-jetty"],
    },
    {
        "slug": "tampines-eco-green-loop",
        "title": "Tampines Eco Green Loop",
        "themes": ["parks", "grassland", "birds", "urban-habitats", "short-ride"],
        "summary": (
            "A quiet loop through grassland, secondary forest and freshwater edge inside Tampines Eco Green."
        ),
        "description": (
            "This demo loop stays inside Tampines Eco Green. The park is a small patch of grassland and "
            "secondary forest; observe from the path and keep bicycles off planting and soft ground. The "
            "generated line is not field verified."
        ),
        "is_loop": True,
        "area_label": "Tampines Eco Green",
        "source_url": "https://www.nparks.gov.sg/visit/parks/tampines-eco-green",
        "stops": ["tampines-eco-green", "tampines-eco-green-pond", "tampines-eco-green-forest"],
    },
    {
        "slug": "tampines-eco-green-to-pasir-ris-park",
        "title": "Tampines Eco Green to Pasir Ris Park",
        "themes": ["rivers", "parks", "mangroves", "birds"],
        "summary": (
            "A riverbank ride from Tampines Eco Green along Sungei Tampines to the mangroves and beach at "
            "Pasir Ris Park."
        ),
        "description": (
            "This demo route follows Sungei Tampines toward Pasir Ris Park. The riverbank is shared with "
            "walkers; slow down and keep left. The mangrove edge is sensitive, so observe from the boardwalk "
            "and never leave the path."
        ),
        "is_loop": False,
        "area_label": "Tampines and Pasir Ris",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/eastern-corridor/",
        "stops": ["tampines-eco-green", "sungei-tampines", "pasir-ris-park"],
    },
    {
        "slug": "pasir-ris-park-coastal-loop",
        "title": "Pasir Ris Park Coastal Loop",
        "themes": ["coastal", "beaches", "mangroves", "parks", "family-friendly"],
        "summary": (
            "A family-paced loop between Pasir Ris Beach, the mangrove boardwalk and the park's open lawns."
        ),
        "description": (
            "This demo loop uses Pasir Ris Park's shared paths. Dismount at the mangrove boardwalk if signs "
            "require it, and keep clear of beach areas marked for nesting. The line is generated and not "
            "field verified."
        ),
        "is_loop": True,
        "area_label": "Pasir Ris Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/pasir-ris-park",
        "stops": ["pasir-ris-park", "pasir-ris-mangrove", "pasir-ris-beach"],
    },
    {
        "slug": "pasir-ris-to-changi-village",
        "title": "Pasir Ris to Changi Village via Loyang Park Connector",
        "themes": ["coastal", "parks", "villages", "food-stops", "birds"],
        "summary": (
            "A coastal connector ride from Pasir Ris Park to Changi Village, with a food stop at the village."
        ),
        "description": (
            "This demo route follows the Loyang Park Connector to Changi Village. Watch for pedestrians, park "
            "users and vehicles at the village edge. The route line is a generated approximation; check "
            "current PCN notices."
        ),
        "is_loop": False,
        "area_label": "Pasir Ris and Changi",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/eastern-corridor/",
        "stops": ["pasir-ris-park", "loyang-pc", "changi-village"],
    },
    {
        "slug": "loyang-park-connector-ride",
        "title": "Loyang Park Connector Ride",
        "themes": ["coastal", "short-ride", "birds", "urban-habitats"],
        "summary": (
            "A short coastal connector ride from Loyang to Changi Village, useful as an evening or "
            "shoulder-of-day link."
        ),
        "description": (
            "This demo route follows the Loyang Park Connector between Pasir Ris and Changi Village. Carry "
            "lights if riding near dusk, check the connector's opening conditions, and keep left for faster "
            "traffic."
        ),
        "is_loop": False,
        "area_label": "Loyang",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/eastern-corridor/",
        "stops": ["loyang-pc", "changi-village"],
    },
    {
        "slug": "changi-bay-park-connector",
        "title": "Changi Bay Park Connector",
        "themes": ["coastal", "boardwalks", "beaches", "birds", "short-ride"],
        "summary": (
            "A waterfront connector ride between East Coast Park and Changi Beach Park, with bridges and "
            "boardwalk views."
        ),
        "description": (
            "This demo route uses the Changi Bay Park Connector, including the approach from East Coast Park. "
            "The connector itself is about 3.6 km; the rest of the line is the coastal approach. The exposed "
            "section can be hot and windy; carry water and sun protection. Keep clear of the path when "
            "stopping to look at the water."
        ),
        "is_loop": False,
        "area_label": "Changi Bay",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/eastern-corridor/",
        "stops": ["east-coast-park-east", "changi-bay-pc", "changi-beach-park"],
    },
    {
        "slug": "east-coast-park-to-changi-beach",
        "title": "East Coast Park to Changi Beach",
        "themes": ["coastal", "beaches", "parks", "long-ride"],
        "summary": (
            "A long seafront ride from East Coast Park to Changi Beach Park, with sunrise and sunset options."
        ),
        "description": (
            "A longer coastal demo route linking East Coast Park, Changi Bay and Changi Beach Park. Plan "
            "around the heat, carry water and check the return option. The line is generated and not field "
            "verified."
        ),
        "is_loop": False,
        "area_label": "East Coast and Changi",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/eastern-corridor/",
        "stops": ["east-coast-park", "changi-bay-pc", "changi-beach-park"],
    },
    {
        "slug": "east-coast-park-full-coastal-ride",
        "title": "East Coast Park Full Coastal Ride",
        "themes": ["coastal", "beaches", "parks", "family-friendly"],
        "summary": (
            "A flat coastal ride through the length of East Coast Park, with stopping points at the beach "
            "and jetty."
        ),
        "description": (
            "This demo route follows East Coast Park's shared paths from Marine Cove to the eastern end. The "
            "path is popular with families, runners and skaters; keep left and slow down. The generated line "
            "is not a safety or traffic assessment."
        ),
        "is_loop": False,
        "area_label": "East Coast Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/east-coast-park",
        "stops": ["east-coast-park-west", "marine-cove", "bedok-jetty", "east-coast-park-east"],
    },
    {
        "slug": "east-coast-park-to-marina-bay",
        "title": "East Coast Park to Marina Bay",
        "themes": ["coastal", "city-edge", "waterways", "sunset", "parks"],
        "summary": (
            "A city-meets-coast ride from East Coast Park to Marina Barrage and Gardens by the Bay."
        ),
        "description": (
            "This demo route follows the coast and the Marina Bay waterfront. The final section is busy with "
            "pedestrians and event traffic; dismount where signed. The route line is generated and not field "
            "verified."
        ),
        "is_loop": False,
        "area_label": "East Coast and Marina Bay",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
        "stops": ["east-coast-park", "marina-barrage", "gardens-by-the-bay"],
    },
    {
        "slug": "bedok-to-gardens-by-the-bay",
        "title": "Bedok to Gardens by the Bay",
        "themes": ["reservoirs", "coastal", "city-edge", "parks", "long-ride"],
        "summary": (
            "A reservoir-to-city ride linking Bedok Reservoir, East Coast Park and the Gardens by the Bay "
            "waterfront."
        ),
        "description": (
            "A longer demo route from Bedok Reservoir to Gardens by the Bay. Use it as a planning line, not "
            "a turn-by-turn guide; check current PCN and venue notices. Carry water and plan a train bail-out."
        ),
        "is_loop": False,
        "area_label": "Bedok and Marina Bay",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
        "stops": ["bedok-reservoir-park", "east-coast-park", "gardens-by-the-bay"],
    },
    {
        "slug": "changi-beach-to-changi-point-ferry",
        "title": "Changi Beach to Changi Point: Pulau Ubin Ferry Approach",
        "themes": ["coastal", "beaches", "islands", "villages", "short-ride"],
        "summary": (
            "A short coastal ride to the Changi Point ferry terminal, the departure point for Pulau Ubin "
            "bumboats."
        ),
        "description": (
            "This demo route links Changi Beach Park and Changi Village to the Changi Point Ferry Terminal. "
            "The Pulau Ubin ferry crossing is not part of the route line; the island rides are separate "
            "routes. Check the current bumboat operating hours and fares at the terminal."
        ),
        "is_loop": False,
        "area_label": "Changi",
        "source_url": "https://www.nparks.gov.sg/visit/parks/changi-beach-park",
        "stops": ["changi-beach-park", "changi-village", "changi-point-ferry"],
    },
    {
        "slug": "pulau-ubin-eastern-loop",
        "title": "Pulau Ubin Eastern Loop",
        "themes": ["islands", "coastal", "wildlife", "mangroves", "boardwalks"],
        "summary": (
            "A rustic island loop from Ubin village toward the eastern coast and Chek Jawa, with a "
            "park-and-walk finish."
        ),
        "description": (
            "This demo route follows Pulau Ubin's kampong roads and designated cycling paths. The island is "
            "reached by bumboat from Changi Point; the ferry is not included. Chek Jawa's boardwalk and "
            "trails are walking-only, so park and walk there. Check tide times and NParks notices before "
            "setting out."
        ),
        "is_loop": True,
        "area_label": "Pulau Ubin",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/pulau-ubin",
        "access_mode": "park_and_walk",
        "stops": ["pulau-ubin-village", "pulau-ubin-east", "chek-jawa"],
    },
    {
        "slug": "pulau-ubin-to-chek-jawa",
        "title": "Pulau Ubin to Chek Jawa",
        "themes": ["islands", "mangroves", "boardwalks", "birds", "wildlife"],
        "summary": (
            "A short island ride from Ubin village to the Chek Jawa wetlands, with a park-and-walk finish."
        ),
        "description": (
            "This demo route rides from Ubin village to the Chek Jawa entrance. Bicycles are not allowed on "
            "the Chek Jawa boardwalk or trails; park at the racks and continue on foot. Check tide times and "
            "the boardwalk's opening status before you go."
        ),
        "is_loop": False,
        "area_label": "Pulau Ubin, Chek Jawa",
        "source_url": "https://pulau-ubin.nparks.gov.sg/biodiversity/placesofinterest/chek-jawa-wetlands/",
        "access_mode": "park_and_walk",
        "stops": ["pulau-ubin-village", "chek-jawa"],
    },
    {
        "slug": "coney-island-loop",
        "title": "Coney Island Loop",
        "themes": ["islands", "coastal", "beaches", "wildlife", "family-friendly"],
        "summary": (
            "A rustic island loop through casuarina woodland, beach edges and quiet coastal forest."
        ),
        "description": (
            "This demo route follows Coney Island Park's shared paths. The island is narrow and popular with "
            "walkers; slow down and give way. Observe wildlife from the path and do not leave the trail for "
            "the beach unless signed."
        ),
        "is_loop": True,
        "area_label": "Coney Island",
        "source_url": "https://www.nparks.gov.sg/visit/parks/coney-island-park",
        "stops": ["coney-island-west", "coney-island-beach", "coney-island-east"],
    },
    {
        "slug": "punggol-to-coney-island",
        "title": "Punggol to Coney Island",
        "themes": ["islands", "waterways", "parks", "coastal", "family-friendly"],
        "summary": (
            "A waterfront ride from Punggol Waterway and Punggol Point to the western entrance of Coney "
            "Island."
        ),
        "description": (
            "This demo route links Punggol's waterway and point parks to Coney Island. The final approach "
            "uses the Punggol Promenade and the Coney Island bridge; dismount if signs require. The generated "
            "line is not field verified."
        ),
        "is_loop": False,
        "area_label": "Punggol and Coney Island",
        "source_url": "https://www.nparks.gov.sg/visit/parks/coney-island-park",
        "stops": ["punggol-park", "punggol-waterway-park", "punggol-point-park", "coney-island-west"],
    },
    {
        "slug": "punggol-waterway-to-punggol-park",
        "title": "Punggol Waterway to Punggol Park",
        "themes": ["waterways", "parks", "birds", "family-friendly", "short-ride"],
        "summary": (
            "A riverine ride from Punggol Waterway through Sengkang's riverside park to Punggol Park."
        ),
        "description": (
            "This demo route follows the waterway and riverine park connectors. Keep speeds low around "
            "families and watch for anglers at the water's edge. The route line is generated and not field "
            "verified."
        ),
        "is_loop": False,
        "area_label": "Punggol and Sengkang",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
        "stops": ["punggol-waterway-park", "sengkang-riverside", "punggol-park"],
    },
    {
        "slug": "north-eastern-riverine-loop",
        "title": "North Eastern Riverine Loop",
        "themes": ["rivers", "waterways", "parks", "long-ride"],
        "summary": (
            "A long riverine loop through Punggol, Sengkang and Hougang's park connectors."
        ),
        "description": (
            "This demo route approximates the North Eastern Riverine Loop. The full signed loop is about 26 "
            "km; the generated line may differ. Carry water, check the weather and use the park connectors' "
            "signs rather than the app alone."
        ),
        "is_loop": True,
        "area_label": "North Eastern Riverine Loop",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
        "stops": ["punggol-waterway-park", "sengkang-riverside", "serangoon-riverside", "hougang-riverside", "punggol-park"],
    },
    {
        "slug": "punggol-to-sengkang-riverside",
        "title": "Punggol to Sengkang Riverside Ride",
        "themes": ["waterways", "parks", "birds", "family-friendly"],
        "summary": (
            "A relaxed waterway ride between Punggol Waterway Park and Sengkang Riverside Park."
        ),
        "description": (
            "This demo route follows the waterway and riverine paths. Stop at the floating wetland and "
            "observe from the path; do not climb over planting or railings. The line is generated and not "
            "field verified."
        ),
        "is_loop": False,
        "area_label": "Punggol and Sengkang",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
        "stops": ["punggol-waterway-park", "sengkang-floating-wetland", "sengkang-riverside"],
    },
    {
        "slug": "sengkang-to-punggol-park",
        "title": "Sengkang to Punggol Park",
        "themes": ["rivers", "parks", "birds", "short-ride"],
        "summary": "A short riverside link from Sengkang Riverside Park to Punggol Park.",
        "description": (
            "This demo route follows the riverine park connector between Sengkang and Punggol Park. Watch "
            "for pedestrians and anglers; keep the path clear when stopping. The route line is generated."
        ),
        "is_loop": False,
        "area_label": "Sengkang and Hougang",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
        "stops": ["sengkang-riverside", "punggol-park"],
    },
    {
        "slug": "yishun-to-sembawang-coastal-ride",
        "title": "Yishun to Sembawang Coastal Ride",
        "themes": ["coastal", "parks", "birds", "mangroves"],
        "summary": (
            "A northern ride from Yishun Park through the Khatib Bongsu river edge to Sembawang Park."
        ),
        "description": (
            "This demo route links Yishun Park, the Khatib Bongsu park connector and Sembawang Park. The "
            "river edge is sensitive; observe from the path and do not enter the mangroves. Check current "
            "park connector notices."
        ),
        "is_loop": False,
        "area_label": "Yishun and Sembawang",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
        "stops": ["yishun-park", "khatib-bongsu-pc", "sembawang-park"],
    },
    {
        "slug": "sembawang-woodlands-yishun-loop",
        "title": "Sembawang-Woodlands-Yishun Loop",
        "themes": ["coastal", "parks", "long-ride", "birds"],
        "summary": (
            "A long northern loop linking Sembawang Park, Woodlands Waterfront and Yishun Park."
        ),
        "description": (
            "This demo route approximates a 25 km loop across northern Singapore. It uses park connectors and "
            "roads; check each link on site and plan for exposed, hot sections. The generated line is a "
            "planning approximation."
        ),
        "is_loop": True,
        "area_label": "Northern Singapore",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
        "stops": ["sembawang-park", "woodlands-waterfront", "yishun-park"],
    },
    {
        "slug": "simpang-kiri-riverside-ride",
        "title": "Simpang Kiri Riverside Ride",
        "themes": ["rivers", "mangroves", "birds", "short-ride"],
        "summary": (
            "A short riverside ride along Sungei Simpang Kiri, with a mangrove-edge stop and a finish at "
            "Sembawang Park."
        ),
        "description": (
            "This demo route follows the Simpang Kiri Park Connector. Look for kingfishers and egrets from "
            "the path, and keep away from the water edge. The line is generated and not field verified."
        ),
        "is_loop": False,
        "area_label": "Simpang Kiri",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
        "stops": ["simpang-kiri-pc", "sungei-simpang-kiri", "sembawang-park"],
    },
    {
        "slug": "yishun-to-khatib-nature-corridor",
        "title": "Yishun to Khatib Nature Corridor",
        "themes": ["rivers", "mangroves", "birds", "wildlife", "urban-habitats"],
        "summary": (
            "A ride from Yishun Park along the Khatib Bongsu corridor to Yishun Dam."
        ),
        "description": (
            "This demo route follows the Khatib Bongsu park connector and nearby roads. The corridor is an "
            "ecological link, not a formal nature reserve trail; stay on the signed route and observe wildlife "
            "from a distance. The line is generated."
        ),
        "is_loop": False,
        "area_label": "Khatib Bongsu",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/khatib-bongsu",
        "stops": ["yishun-park", "khatib-bongsu-pc", "yishun-dam"],
    },
    {
        "slug": "admiralty-west-to-woodlands-waterfront",
        "title": "Admiralty West to Woodlands Waterfront",
        "themes": ["coastal", "parks", "short-ride", "family-friendly"],
        "summary": (
            "A short ride from Admiralty Park to the Woodlands Waterfront jetty and straits views."
        ),
        "description": (
            "This demo route links Admiralty Park with Woodlands Waterfront Park. The waterfront is popular "
            "at sunset; slow down and keep clear of pedestrians. The generated line is not field verified."
        ),
        "is_loop": False,
        "area_label": "Admiralty and Woodlands",
        "source_url": "https://www.nparks.gov.sg/visit/parks/woodlands-waterfront-park",
        "stops": ["admiralty-park", "woodlands-waterfront"],
    },
    {
        "slug": "woodlands-waterfront-to-sembawang-park",
        "title": "Woodlands Waterfront to Sembawang Park",
        "themes": ["coastal", "parks", "birds", "sunset"],
        "summary": (
            "A northern coastal ride from Woodlands Waterfront to Sembawang Park, with straits views and "
            "quiet park edges."
        ),
        "description": (
            "This demo route follows the northern coastline through Woodlands Waterfront and on to Sembawang "
            "Park. Some sections use roads and park connectors; check the line on site. The route line is "
            "generated and not field verified."
        ),
        "is_loop": False,
        "area_label": "Woodlands and Sembawang",
        "source_url": "https://www.nparks.gov.sg/visit/parks/sembawang-park",
        "stops": ["woodlands-waterfront", "woodlands-jetty", "sembawang-park"],
    },
    {
        "slug": "mandai-t15-gangsa-trail",
        "title": "Mandai T15 (Gangsa Trail): Forest Edge Ride",
        "themes": ["rainforest", "mountain-biking", "wildlife", "long-ride"],
        "summary": (
            "A mixed-use forest trail ride along the Mandai T15 (Gangsa Trail) from Mandai Road toward "
            "Chestnut Nature Park."
        ),
        "description": (
            "This demo route follows the Mandai T15 mixed-use trail, also known as the Gangsa Trail. It is "
            "shared with hikers, has rocky sections and is not a casual city ride; a mountain bike and helmet "
            "are sensible. Check NParks trail status and do not ride at night. The generated line is a "
            "planning approximation."
        ),
        "is_loop": False,
        "area_label": "Mandai T15",
        "source_url": "https://www.nparks.gov.sg/visit/parks/central-catchment-nature-reserve",
        "access_mode": "mixed_use_trail",
        "stops": ["mandai-t15", "central-catchment-edge", "chestnut-nature-park"],
    },
    {
        "slug": "bukit-timah-to-bukit-batok-nature-park",
        "title": "Bukit Timah to Bukit Batok Nature Park",
        "themes": ["rainforest", "parks", "quarry", "hills"],
        "summary": (
            "A forest-edge ride from Bukit Timah Nature Reserve to Bukit Batok Nature Park via the old fire "
            "station."
        ),
        "description": (
            "This demo route links Bukit Timah Nature Reserve, the Old Bukit Timah Fire Station and Bukit "
            "Batok Nature Park. Bicycles are not allowed on the reserve's hiking trails; park and walk for "
            "the rainforest loop. The generated line follows roads and connectors."
        ),
        "is_loop": False,
        "area_label": "Bukit Timah and Bukit Batok",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bukit-timah-nature-reserve",
        "access_mode": "park_and_walk",
        "stops": ["bukit-timah-nr", "old-fire-station", "bukit-batok-np"],
    },
    {
        "slug": "bukit-batok-nature-park-loop",
        "title": "Bukit Batok Nature Park Loop",
        "themes": ["parks", "quarry", "rainforest", "hills", "short-ride"],
        "summary": "A short loop around Bukit Batok Nature Park's quarry views and forest edge.",
        "description": (
            "This demo route circles Bukit Batok Nature Park. The quarry lake and forest trails are walking "
            "terrain; park and walk to the viewpoints. The generated line uses nearby paths and roads and is "
            "not field verified."
        ),
        "is_loop": True,
        "area_label": "Bukit Batok Nature Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bukit-batok-nature-park",
        "access_mode": "park_and_walk",
        "stops": ["bukit-batok-np", "bukit-batok-quarry", "bukit-batok-corridor"],
    },
    {
        "slug": "bukit-batok-nature-corridor-ride",
        "title": "Bukit Batok Nature Corridor Ride",
        "themes": ["rainforest", "parks", "urban-habitats", "wildlife"],
        "summary": (
            "A forest-corridor ride linking Bukit Batok's nature park edge with Zhenghua Nature Park."
        ),
        "description": (
            "This demo route follows the Bukit Batok nature corridor area. It is a planning line rather than "
            "a formal trail; use signed roads and park connectors and do not enter closed planting or forest. "
            "The generated line is not field verified."
        ),
        "is_loop": False,
        "area_label": "Bukit Batok and Zhenghua",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bukit-batok-nature-park",
        "stops": ["bukit-batok-corridor", "bukit-batok-np", "zhenghua-nature-park"],
    },
    {
        "slug": "jurong-lake-gardens-to-chinese-garden",
        "title": "Jurong Lake Gardens to Chinese Garden",
        "themes": ["gardens", "lakes", "birds", "family-friendly"],
        "summary": (
            "A lakeside loop through Jurong Lake Gardens, the Japanese Garden and the Chinese Garden."
        ),
        "description": (
            "This demo route circles Jurong Lake's gardens on shared paths. Dismount where signs require and "
            "keep clear of planting beds. The generated line is a planning approximation."
        ),
        "is_loop": True,
        "area_label": "Jurong Lake Gardens",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/jurong-lake-gardens",
        "stops": ["jurong-lake-gardens", "japanese-garden", "chinese-garden"],
    },
    {
        "slug": "jurong-lake-gardens-to-bukit-batok",
        "title": "Jurong Lake Gardens to Bukit Batok",
        "themes": ["gardens", "parks", "rainforest", "lakes"],
        "summary": (
            "A lake-and-forest ride from Jurong Lake Gardens to the edge of Bukit Batok Nature Park."
        ),
        "description": (
            "This demo route links Jurong Lake Gardens with Bukit Batok Nature Park. The route uses roads and "
            "park connectors; check the busier junctions on site. The generated line is not field verified."
        ),
        "is_loop": False,
        "area_label": "Jurong and Bukit Batok",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/jurong-lake-gardens",
        "stops": ["jurong-lake-gardens", "bukit-batok-np"],
    },
    {
        "slug": "coast-to-coast-jurong-to-coney",
        "title": "Coast-to-Coast: Jurong Lake Gardens to Coney Island",
        "themes": ["long-ride", "parks", "waterways", "islands", "city-edge"],
        "summary": (
            "A cross-island ride from Jurong Lake Gardens to Coney Island along the Coast-to-Coast corridor."
        ),
        "description": (
            "This demo route approximates the 36 km Coast-to-Coast Trail from west to northeast. It is a "
            "long day out: carry water, plan food stops and check each park connector link. The generated line "
            "may differ from the signed trail."
        ),
        "is_loop": False,
        "area_label": "Coast-to-Coast Trail",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/c2c/",
        "stops": ["jurong-lake-gardens", "bishan-river-plains", "punggol-waterway-park", "coney-island-west"],
    },
    {
        "slug": "coast-to-coast-western-half",
        "title": "Coast-to-Coast: Western Half",
        "themes": ["long-ride", "parks", "waterways", "city-edge"],
        "summary": (
            "The western half of the Coast-to-Coast corridor, from Jurong Lake Gardens toward Bishan."
        ),
        "description": (
            "This demo route follows the western Coast-to-Coast links through Jurong, Bukit Batok and Bishan. "
            "Use it as a planning line and check current signs; some links cross busy roads."
        ),
        "is_loop": False,
        "area_label": "Coast-to-Coast Trail, west",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/c2c/",
        "stops": ["jurong-lake-gardens", "bukit-batok-np", "bishan-river-plains"],
    },
    {
        "slug": "coast-to-coast-eastern-half",
        "title": "Coast-to-Coast: Eastern Half",
        "themes": ["long-ride", "parks", "waterways", "islands", "city-edge"],
        "summary": (
            "The eastern half of the Coast-to-Coast corridor, from Bishan through Punggol to Coney Island."
        ),
        "description": (
            "This demo route follows the eastern Coast-to-Coast links from Bishan-Ang Mo Kio Park to Coney "
            "Island. The final island section is narrow and shared; slow down and give way. The generated "
            "line is not field verified."
        ),
        "is_loop": False,
        "area_label": "Coast-to-Coast Trail, east",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/c2c/",
        "stops": ["bishan-river-plains", "punggol-waterway-park", "coney-island-west"],
    },
    {
        "slug": "bishan-ang-mo-kio-park-loop",
        "title": "Bishan-Ang Mo Kio Park Loop",
        "themes": ["rivers", "parks", "birds", "urban-habitats", "family-friendly"],
        "summary": (
            "A park loop along the naturalised Kallang River, with pond, river and hill stops."
        ),
        "description": (
            "This demo route circles Bishan-Ang Mo Kio Park on shared paths. The river can rise quickly after "
            "heavy rain; heed warning lights and stay back from the water. The generated line is a planning "
            "approximation."
        ),
        "is_loop": True,
        "area_label": "Bishan-Ang Mo Kio Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/bishan-ang-mo-kio-park/special-features",
        "stops": ["bishan-pond-gardens", "bishan-river-plains", "bishan-recycle-hill", "bishan-dragonfly-pond"],
    },
    {
        "slug": "bishan-to-kallang-riverside-park",
        "title": "Bishan to Kallang Riverside Park",
        "themes": ["rivers", "parks", "city-edge", "birds"],
        "summary": (
            "A river ride from Bishan-Ang Mo Kio Park down the Kallang River to Kallang Riverside Park."
        ),
        "description": (
            "This demo route follows the Kallang River corridor south. The city-fringe sections are busy; "
            "slow down and dismount where signed. The generated line is not field verified."
        ),
        "is_loop": False,
        "area_label": "Kallang River",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
        "stops": ["bishan-river-plains", "kallang-riverside"],
    },
    {
        "slug": "central-heartlands-loop",
        "title": "Central Heartlands 36 km Loop",
        "themes": ["long-ride", "parks", "rivers", "city-edge"],
        "summary": (
            "A long loop linking Bishan-Ang Mo Kio Park, Kallang Riverside Park and Punggol Park."
        ),
        "description": (
            "This demo route approximates a 36 km heartlands loop. It uses park connectors and roads across "
            "central and north-eastern Singapore; check each link and plan food and water stops. The "
            "generated line may differ from the signed route."
        ),
        "is_loop": True,
        "area_label": "Central and north-eastern Singapore",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
        "stops": ["bishan-river-plains", "kallang-riverside", "punggol-park"],
    },
    {
        "slug": "singapore-botanic-gardens-to-macritchie",
        "title": "Singapore Botanic Gardens to MacRitchie",
        "themes": ["gardens", "rainforest", "reservoirs", "heritage"],
        "summary": (
            "A heritage-garden-to-rainforest ride from the Botanic Gardens to MacRitchie Reservoir."
        ),
        "description": (
            "This demo route links the Botanic Gardens with MacRitchie Reservoir Park. The gardens are shared "
            "with walkers and are not a through-route for fast riding; dismount where signed. The generated "
            "line is not field verified."
        ),
        "is_loop": False,
        "area_label": "Botanic Gardens and MacRitchie",
        "source_url": "https://www.nparks.gov.sg/sbg",
        "stops": ["botanic-gardens", "tanglin-gate", "macritchie"],
    },
    {
        "slug": "macritchie-reservoir-perimeter-ride",
        "title": "MacRitchie Reservoir Perimeter Ride",
        "themes": ["reservoirs", "rainforest", "wildlife", "hills"],
        "summary": (
            "A reservoir ride around MacRitchie and the Peirce reservoirs on roads and park connectors."
        ),
        "description": (
            "This demo route follows the reservoir perimeter on public roads and connectors. The MacRitchie "
            "hiking trails, including the TreeTop Walk, are walking-only; park and walk there. Do not ride on "
            "closed trails or approach wildlife."
        ),
        "is_loop": True,
        "area_label": "MacRitchie and Peirce reservoirs",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/macritchie-reservoir-park",
        "access_mode": "park_and_walk",
        "stops": ["macritchie", "lower-peirce"],
    },
    {
        "slug": "macritchie-to-bukit-timah",
        "title": "MacRitchie to Bukit Timah",
        "themes": ["reservoirs", "rainforest", "hills", "wildlife"],
        "summary": (
            "A reservoir-to-hill ride from MacRitchie to the Bukit Timah Nature Reserve edge."
        ),
        "description": (
            "This demo route links MacRitchie Reservoir Park with Bukit Timah Nature Reserve. The reserve's "
            "trails are walking-only; park and walk for the summit. The generated line follows roads and "
            "connectors and is not field verified."
        ),
        "is_loop": False,
        "area_label": "MacRitchie and Bukit Timah",
        "source_url": "https://www.nparks.gov.sg/visit/parks/central-catchment-nature-reserve",
        "access_mode": "park_and_walk",
        "stops": ["macritchie", "bukit-timah-nr"],
    },
    {
        "slug": "chestnut-nature-park-mountain-bike-loops",
        "title": "Chestnut Nature Park Mountain-Bike Loops",
        "themes": ["mountain-biking", "rainforest", "wildlife", "hills"],
        "summary": (
            "A mountain-bike session on Chestnut Nature Park's designated MTB trails."
        ),
        "description": (
            "This demo route is a planning line for Chestnut Nature Park's designated mountain-bike trails. "
            "The trails are rated for experienced riders and are separate from the hiking trails; ride only "
            "where MTB access is signed. Check trail status and closures before you travel."
        ),
        "is_loop": True,
        "area_label": "Chestnut Nature Park",
        "source_url": "https://www.nparks.gov.sg/visit/parks/chestnut-nature-park",
        "access_mode": "mountain_bike",
        "stops": ["chestnut-nature-park", "chestnut-north-loop", "chestnut-south-loop"],
    },
    {
        "slug": "southern-ridges-ride",
        "title": "Southern Ridges Ride",
        "themes": ["hills", "forest", "city-edge", "heritage", "viewpoints"],
        "summary": (
            "A ridge ride across Mount Faber, Henderson Waves, Telok Blangah Hill and HortPark."
        ),
        "description": (
            "This demo route follows the Southern Ridges corridor. Several bridges and canopy walks are "
            "walking-only or require dismounting; check signs and push your bicycle where required. The "
            "generated line is a planning approximation."
        ),
        "is_loop": False,
        "area_label": "Southern Ridges",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/southern-ridges",
        "access_mode": "dismount_sections",
        "stops": ["mount-faber", "henderson-waves", "telok-blangah-hill", "hortpark"],
    },
    {
        "slug": "hortpark-to-labrador-nature-reserve",
        "title": "HortPark to Labrador Nature Reserve",
        "themes": ["gardens", "coastal", "forest", "butterflies"],
        "summary": (
            "A garden-to-coast ride from HortPark across Alexandra Arch to Labrador Nature Reserve."
        ),
        "description": (
            "This demo route links HortPark, Alexandra Arch and Labrador Nature Reserve. The canopy walk and "
            "reserve trails are walking terrain; dismount and park where signs require. The generated line is "
            "not field verified."
        ),
        "is_loop": False,
        "area_label": "HortPark and Labrador",
        "source_url": "https://www.nparks.gov.sg/visit/parks/hortpark",
        "access_mode": "park_and_walk",
        "stops": ["hortpark", "alexandra-arch", "labrador-nr"],
    },
    {
        "slug": "labrador-nature-reserve-coastal-loop",
        "title": "Labrador Nature Reserve Coastal Loop",
        "themes": ["coastal", "forest", "heritage", "birds", "short-ride"],
        "summary": (
            "A short coastal loop around Labrador Nature Reserve and Berlayer Creek."
        ),
        "description": (
            "This demo route follows the Labrador coastal paths and the Berlayer Creek boardwalk area. Some "
            "sections are walking-only; dismount and push where signed. The generated line is a planning "
            "approximation."
        ),
        "is_loop": True,
        "area_label": "Labrador Nature Reserve",
        "source_url": "https://www.nparks.gov.sg/visit/parks/labrador-nature-reserve",
        "access_mode": "park_and_walk",
        "stops": ["labrador-nr", "berlayer-creek"],
    },
    {
        "slug": "southern-ridges-to-labrador",
        "title": "Southern Ridges to Labrador",
        "themes": ["hills", "coastal", "forest", "long-ride", "viewpoints"],
        "summary": (
            "A ridge-to-coast ride from Telok Blangah Hill through Kent Ridge and HortPark to Labrador."
        ),
        "description": (
            "This demo route links the Southern Ridges with Labrador Nature Reserve. Expect shared paths, road "
            "crossings and walking-only canopy sections; dismount where signed. The generated line is not "
            "field verified."
        ),
        "is_loop": False,
        "area_label": "Southern Ridges and Labrador",
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/southern-ridges",
        "access_mode": "dismount_sections",
        "stops": ["telok-blangah-hill", "kent-ridge", "hortpark", "labrador-nr"],
    },
    {
        "slug": "round-island-route-rowers-bay-to-berlayer-creek",
        "title": "Round Island Route: Rower's Bay to Berlayer Creek",
        "themes": ["long-ride", "coastal", "parks", "waterways", "islands"],
        "summary": (
            "A long cross-island ride from Rower's Bay in the north to Berlayer Creek in the south, following "
            "the Round Island Route corridor."
        ),
        "description": (
            "This demo route approximates the Round Island Route between Rower's Bay and Berlayer Creek. It is "
            "a long, exposed day out: carry water, plan food stops and check each connector. The generated "
            "line may differ from the signed route and is not a safety assessment."
        ),
        "is_loop": False,
        "area_label": "Round Island Route",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/rir/",
        "stops": ["rowers-bay", "punggol-waterway-park", "changi-beach-park", "marina-barrage", "berlayer-creek"],
    },
    {
        "slug": "sungei-buloh-wetland-reserve-approach",
        "title": "Sungei Buloh Wetland Reserve: Mangrove and Mudflat Approach",
        "themes": ["wetlands", "mangroves", "birds", "boardwalks", "wildlife"],
        "summary": (
            "A park-and-walk approach to Sungei Buloh's mangroves, mudflats and migratory-bird habitats."
        ),
        "description": (
            "This demo route rides to the Sungei Buloh entrances and then continues on foot. Bicycles are not "
            "allowed on the reserve trails; park at the racks and walk. Check tide times, opening hours and "
            "the migratory season before you go."
        ),
        "is_loop": True,
        "area_label": "Sungei Buloh Wetland Reserve",
        "source_url": "https://www.nparks.gov.sg/visit/parks/sungei-buloh-wetland-reserve",
        "access_mode": "park_and_walk",
        "stops": ["sungei-buloh-vc", "sungei-buloh-coastal", "sungei-buloh-reserve"],
    },
    {
        "slug": "kranji-marshes-and-reservoir",
        "title": "Kranji Marshes and Kranji Reservoir",
        "themes": ["wetlands", "birds", "reservoirs", "wildlife", "short-ride"],
        "summary": (
            "A short ride to Kranji Marshes' freshwater marsh and the nearby Kranji Reservoir Park."
        ),
        "description": (
            "This demo route rides to the Kranji Marshes gate and Kranji Reservoir Park. The marsh trails and "
            "raptor tower are walking-only; park and walk. Check opening hours and bird activity before you "
            "travel."
        ),
        "is_loop": False,
        "area_label": "Kranji Marshes",
        "source_url": "https://www.nparks.gov.sg/visit/parks/kranji-marshes",
        "access_mode": "park_and_walk",
        "stops": ["kranji-marshes-gate", "kranji-reservoir-park"],
    },
    {
        "slug": "kranji-wetlands-link",
        "title": "Kranji Wetlands Link: Kranji Marshes to Sungei Buloh",
        "themes": ["wetlands", "birds", "mangroves", "wildlife"],
        "summary": (
            "A wetland link ride from Kranji Marshes to Sungei Buloh via Kranji Reservoir Park."
        ),
        "description": (
            "This demo route links Kranji Marshes with Sungei Buloh Wetland Reserve. Both reserves are "
            "park-and-walk destinations; bicycles stay at the entrances. Check the rural-road conditions and "
            "reserve opening hours before setting out."
        ),
        "is_loop": False,
        "area_label": "Kranji and Sungei Buloh",
        "source_url": "https://www.nparks.gov.sg/visit/parks/sungei-buloh-wetland-reserve",
        "access_mode": "park_and_walk",
        "stops": ["kranji-marshes-gate", "kranji-reservoir-park", "sungei-buloh-vc"],
    },
    # -----------------------------------------------------------------------
    # West-side, canal and coastal routes from ``nature_path2.md``.
    # -----------------------------------------------------------------------
    {
        "slug": "kranji-lim-chu-kang-jetty-ride",
        "title": "Kranji to Lim Chu Kang Jetty: Rural West Ride",
        "themes": ["rural", "farmland", "birds", "parks", "long-ride"],
        "summary": (
            "A rural west-side ride from Kranji Reservoir Park through Lim Chu Kang's farm roads to the "
            "jetty, with open skies and long views."
        ),
        "description": (
            "This demo route follows the rural road corridor from Kranji toward Lim Chu Kang Jetty. Expect "
            "trucks on weekdays, long stretches without shade and few public toilets or shops; ride on "
            "weekends if you prefer lighter traffic, carry water and plan rests. Do not enter farms or stop "
            "on the carriageway. The generated line is a planning approximation and is not field verified."
        ),
        "is_loop": False,
        "area_label": "Kranji and Lim Chu Kang",
        "source_url": "https://pcn.nparks.gov.sg/",
        "stops": ["kranji-reservoir-park", "lim-chu-kang-farm-road", "lim-chu-kang-jetty"],
    },
    {
        "slug": "lim-chu-kang-jetty-to-lakeside",
        "title": "Lim Chu Kang Jetty to Lakeside: Rural to Lake Ride",
        "themes": ["rural", "farmland", "lakes", "birds", "long-ride"],
        "summary": (
            "A long rural-to-lake ride from Lim Chu Kang Jetty through Jalan Bahar to Lakeside Garden."
        ),
        "description": (
            "This demo itinerary continues the west-side rural route from the jetty through Jalan Bahar to "
            "Lakeside Garden. A documented account of this route notes a possible 20 km gap in public "
            "toilets and coffeeshops between Kranji and Jalan Bahar; carry water and food, start early and "
            "check the weather. The rural roads have trucks, slopes, limited shade and few pavements. The "
            "generated line is a planning approximation and is not field verified."
        ),
        "is_loop": False,
        "area_label": "Lim Chu Kang and Jurong Lake",
        "source_url": "https://pcn.nparks.gov.sg/",
        "stops": ["lim-chu-kang-jetty", "jalan-bahar-rural-edge", "lakeside-garden"],
    },
    {
        "slug": "lakeside-to-ulu-pandan-canal",
        "title": "Lakeside and Chinese Garden to Ulu Pandan",
        "themes": ["lakes", "waterways", "parks", "birds", "family-friendly"],
        "summary": (
            "A lake-and-canal ride from Chinese Garden and Lakeside Garden to the Ulu Pandan Park "
            "Connector."
        ),
        "description": (
            "This demo route starts in Jurong Lake Gardens and follows the canal corridor toward Ulu Pandan. "
            "Shared paths are busy with walkers and runners; slow down, call before overtaking and keep "
            "clear when stopping. After heavy rain the canal can run high and paths can close. The generated "
            "line is not field verified."
        ),
        "is_loop": False,
        "area_label": "Jurong Lake and Ulu Pandan",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
        "stops": ["chinese-garden", "lakeside-garden", "ulu-pandan-canal"],
    },
    {
        "slug": "ulu-pandan-to-buona-vista",
        "title": "Ulu Pandan Canal to Buona Vista",
        "themes": ["waterways", "city-edge", "birds", "food-stops", "short-ride"],
        "summary": (
            "A short canal ride from the Ulu Pandan Park Connector through Holland Village to Buona Vista."
        ),
        "description": (
            "This demo route follows the Ulu Pandan canal corridor and finishes at Buona Vista. Slow down "
            "through Holland Village, give way at the many small crossings and keep the park connector clear "
            "when stopping. The line is generated from OpenStreetMap cycling routing and is not field "
            "verified."
        ),
        "is_loop": False,
        "area_label": "Ulu Pandan and Buona Vista",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
        "stops": ["ulu-pandan-canal", "holland-village", "buona-vista"],
    },
    {
        "slug": "alexandra-canal-to-clarke-quay",
        "title": "Alexandra Canal to Clarke Quay",
        "themes": ["waterways", "rivers", "city-edge", "birds", "heritage"],
        "summary": (
            "A river ride from Queenstown through Alexandra Canal Linear Park to Clarke Quay and Boat Quay."
        ),
        "description": (
            "This demo route follows the Alexandra Canal corridor into the Singapore River. Expect "
            "pedestrians, small road crossings and crowded quays; dismount and push where signs require. The "
            "riverfront is exposed and busy in the evening. The generated line is a planning approximation, "
            "not a field check."
        ),
        "is_loop": False,
        "area_label": "Queenstown and Singapore River",
        "source_url": "https://pcn.nparks.gov.sg/",
        "stops": [
            "queenstown-mrt",
            "alexandra-canal-linear-park",
            "clarke-quay",
            "boat-quay",
        ],
    },
    {
        "slug": "tanah-merah-coast-to-east-coast-park",
        "title": "Tanah Merah Coastal Road to East Coast Park",
        "themes": ["coastal", "beaches", "parks", "family-friendly", "short-ride"],
        "summary": (
            "A coastal ride from Tanah Merah Ferry Terminal along the coastal road to East Coast Park."
        ),
        "description": (
            "This demo route uses the coastal approach from Tanah Merah toward East Coast Park. The eastern "
            "coastal road has a dedicated bike lane in places, but traffic, heat and wind still need "
            "attention; keep left, signal turns and do not stop in the lane. Check conditions and park "
            "notices before setting out. The generated line is not field verified."
        ),
        "is_loop": False,
        "area_label": "Tanah Merah and East Coast",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
        "stops": ["tanah-merah-ferry-terminal", "east-coast-park-east", "marine-cove"],
    },
    {
        "slug": "sengkang-west-loop-80km",
        "title": "Sengkang West Loop: Kranji, Lim Chu Kang and the City Return",
        "themes": ["long-ride", "rural", "farmland", "waterways", "city-edge", "birds"],
        "summary": (
            "A long west-side loop of roughly 95 km from Sengkang through the northern parks, Kranji, Lim "
            "Chu Kang, Jurong Lake, the Ulu Pandan and Alexandra canals, the city riverfront and Kallang."
        ),
        "description": (
            "This is a long, demanding demo itinerary, not a beginner ride. The rural section has trucks, "
            "slopes, limited shade, few pavements and long gaps between amenities; ride on weekends if you "
            "prefer lighter traffic, carry water and tools, plan bail-out points and check closures. The city "
            "legs mix park connectors, roads and crowded promenades; dismount and push where signed. The "
            "generated line is a planning approximation and is not field verified."
        ),
        "is_loop": True,
        "area_label": "Western Singapore loop",
        "source_url": "https://pcn.nparks.gov.sg/recreational-connectivity/",
        "stops": [
            "sengkang-riverside",
            "lower-seletar-reservoir-park",
            "yishun-park",
            "woodlands-waterfront",
            "kranji-reservoir-park",
            "lim-chu-kang-jetty",
            "lakeside-garden",
            "holland-village",
            "clarke-quay",
        ],
    },
    # -----------------------------------------------------------------------
    # Sungei Buloh walk-in route from ``nature_path3.md``.
    # -----------------------------------------------------------------------
    {
        "slug": "sungei-buloh-wetland-centres-walk",
        "title": "Sungei Buloh Wetland Reserve: Visitor Centre and Wetland Centre Walk-In",
        "themes": ["wetlands", "mangroves", "birds", "boardwalks", "wildlife"],
        "summary": (
            "A park-and-walk visit to Sungei Buloh's two entrances, with walking-only trails to mangroves, "
            "mudflats and migratory-bird habitat."
        ),
        "description": (
            "This demo route rides between the Visitor Centre and Wetland Centre, where bicycle racks let "
            "you continue on foot. Bicycles are not allowed on the reserve trails. The reserve is open 7 am "
            "to 7 pm with last entry at 6:30 pm; check tide, weather and reserve notices. From Kranji MRT, "
            "buses 925 and 925M serve the reserve. Wildlife to watch includes estuarine crocodiles, Malayan "
            "water monitors, smooth-coated otters and migratory shorebirds; keep well away, do not feed or "
            "approach animals, and never walk onto the mudflat. The generated line connects the two "
            "entrances; all observation trails are on foot."
        ),
        "is_loop": False,
        "area_label": "Sungei Buloh Wetland Reserve",
        "source_url": (
            "https://www.nparks.gov.sg/visit/parks/park-detail/sungei-buloh-wetland-reserve"
        ),
        "access_mode": "park_and_walk",
        "stops": ["sungei-buloh-visitor-centre", "sungei-buloh-wetland-centre"],
    },
]

# Guidance that applies to the new routes. Global rows are created once; the
# seeder skips existing slugs, so this is safe to run more than once.
EXTRA_GUIDANCE: list[dict[str, Any]] = [
    {
        "slug": "park-and-walk-reserves",
        "title": "Park and walk in reserves and wetlands",
        "category": "park_rules",
        "body": (
            "Bicycles are not allowed on many nature-reserve, wetland and canopy-walk trails. Park at the "
            "entrance racks and continue on foot. The route line may end at the entrance; the observation "
            "stop is reached on foot."
        ),
        "source_url": "https://www.nparks.gov.sg/visit/when-visiting-parks/etiquette/nature-parks-reserve-dos-donts",
        "publisher": "National Parks Board",
    },
    {
        "slug": "mixed-use-trail-etiquette",
        "title": "Mixed-use trail etiquette",
        "category": "park_rules",
        "body": (
            "On shared forest trails, keep left, slow down at blind corners and give way to hikers. Ride "
            "within your ability, check trail status before departure, and do not ride closed or unauthorised "
            "trails. Night riding is not recommended."
        ),
        "source_url": "https://www.nparks.gov.sg/visit/parks/central-catchment-nature-reserve",
        "publisher": "National Parks Board",
    },
    {
        "slug": "mountain-bike-trail-rules",
        "title": "Mountain-bike trail rules",
        "category": "park_rules",
        "body": (
            "Ride only on signed mountain-bike trails and check the trail rating and closure status. Hiking "
            "trails are separate. Wear a helmet, ride within your ability and do not cut switchbacks or "
            "create new lines."
        ),
        "source_url": "https://www.nparks.gov.sg/visit/parks/chestnut-nature-park",
        "publisher": "National Parks Board",
    },
    {
        "slug": "dismount-and-push",
        "title": "Dismount and push where required",
        "category": "park_rules",
        "body": (
            "On bridges, canopy walks and crowded shared paths, dismount and push your bicycle. Follow signs "
            "and give way to pedestrians; do not ride across structures where bicycles are not permitted."
        ),
        "source_url": "https://www.nparks.gov.sg/visit/parks/park-detail/southern-ridges",
        "publisher": "National Parks Board",
    },
    {
        "slug": "coastal-tide-awareness",
        "title": "Coastal tide and weather awareness",
        "category": "safety",
        "body": (
            "Tide, wind and rain change coastal paths and mudflats quickly. Check the tide and weather "
            "before visiting, stay on signed paths and boardwalks, and never walk out onto exposed mud or "
            "rocks."
        ),
        "source_url": "https://www.nparks.gov.sg/visit/when-visiting-parks/etiquette/nature-parks-reserve-dos-donts",
        "publisher": "National Parks Board",
    },
]

# Access-mode specific guidance attached to a route (not globally).
ACCESS_GUIDANCE = {
    "park_and_walk": "park-and-walk-reserves",
    "mixed_use_trail": "mixed-use-trail-etiquette",
    "mountain_bike": "mountain-bike-trail-rules",
    "dismount_sections": "dismount-and-push",
}

TIDE_GUIDANCE_SLUG = "coastal-tide-awareness"
TIDE_THEMES = {"coastal", "beaches", "mangroves", "wetlands", "islands", "boardwalks"}
