Yes. Singapore has an official, map-based dataset for drone/unmanned-aircraft (UA) flying locations: **OneMap’s UA query service** (`go.gov.sg/dronequery`). It is the authoritative source for where flying is recommended, where permits are needed, and where it is prohibited. [caas.gov](https://www.caas.gov.sg/unmanned-aircraft/no-fly-zones-and-ua-flying-areas/)

## Best official sources

| Source | What it provides | Format / access |
|---|---|---|
| **OneMap UA query** | Interactive map of no-fly zones, areas requiring permits, and recommended UA flying areas; CAAS calls it the only authoritative source for checking Singapore no-fly zones.  [caas.gov](https://www.caas.gov.sg/unmanned-aircraft/no-fly-zones-and-ua-flying-areas/) | Map / query portal |
| **CAAS AIP ENR 5.5** | Published coordinates and altitude limits for designated Unmanned Aircraft Flying Areas (UAFAs), such as Dover Road and Pandan Reservoir.  [aim-sg.caas.gov](https://aim-sg.caas.gov.sg/aim-content/uploads/aip/17-SEP-2026/AIP/2026-09-03-000000/pdf/SG-ENR-5.5.pdf) | PDF / HTML aeronautical publication |
| **data.gov.sg — NParks prohibited drone areas** | Boundary dataset for drone-prohibited NParks nature reserves, parks, and gardens, including Bukit Timah, Sungei Buloh, Singapore Botanic Gardens, Pulau Ubin, and others.  [data.gov](https://data.gov.sg/datasets?agencies=NPARKS&resultId=d_15457a8f67905fb6ed890fca2ebac5f7) | Downloadable dataset (JSON available) |

## Important distinction

Singapore does **not** appear to publish a single downloadable dataset that says “all locations where flying is allowed.” Instead, the official model is:

- **Allowed / recommended:** designated UAFAs and certain parks/open areas, with some locations listed in the AIP. [aim-sg.caas.gov](https://aim-sg.caas.gov.sg/aim-content/uploads/aip/17-SEP-2026/AIP/2026-09-03-000000/pdf/SG-ENR-5.5.pdf)
- **Permit required:** within 5 km of an aerodrome, above 200 ft, restricted/danger areas, protected areas, and special-event areas. [caas.gov](https://www.caas.gov.sg/docs/default-source/docs---srg/ac-anr101-2-1(7)-permits-for-unmanned-aircraft-20jun2025.pdf)
- **Prohibited:** no-fly zones and NParks-listed nature areas. [caas.gov](https://www.caas.gov.sg/unmanned-aircraft/no-fly-zones-and-ua-flying-areas/)

So, for a programmatic “allowed areas” dataset, the closest options are the **UAFA coordinates in ENR 5.5** and the **OneMap layers**, while the NParks dataset gives machine-readable **prohibited-area boundaries**. [caas.gov](https://www.caas.gov.sg/docs/default-source/docs---srg/ac-anr101-2-1(7)-permits-for-unmanned-aircraft-20jun2025.pdf)

## Practical recommendation

Before flying, check the exact point on **OneMap** rather than relying only on a downloaded dataset: temporary restrictions, protected areas, and permit rules can change, and CAAS explicitly warns that third-party drone apps may not show Singapore’s no-fly zones correctly. [caas.gov](https://www.caas.gov.sg/docs/default-source/docs---srg/ac-anr101-2-1(7)-permits-for-unmanned-aircraft-20jun2025.pdf)
