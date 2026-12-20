
Yes. Singapore has two useful official bicycle-parking datasets:

| Dataset | Format / access | What it contains | Update cadence |
|---|---|---|---|
| **LTA DataMall — Bicycle Parking v2** | API: `https://datamall2.mytransport.sg/ltaodataservice/BicycleParkingv2` | Bicycle-parking locations within a radius; description, latitude/longitude, rack type (`Racks` or `Yellow Box`), rack count, and shelter indicator | Monthly  [datamall.lta.gov](https://datamall.lta.gov.sg/content/dam/datamall/datasets/LTA_DataMall_API_User_Guide.pdf) |
| **data.gov.sg — LTA Bicycle Rack (GEOJSON)** | Downloadable GeoJSON / API | Point locations of bicycle racks, with rack count, type, shelter status, and last-update fields | Last updated 6 June 2024  [data.gov](https://data.gov.sg/datasets/d_937424cca6d1617288a82a7aeb89f76d/view) |

## Recommended options

- Use **LTA DataMall Bicycle Parking v2** if you need a current, queryable dataset around a specific coordinate. It takes `Lat`, `Long`, and optional `Dist` (radius in km; default 0.5 km). [datamall.lta.gov](https://datamall.lta.gov.sg/content/dam/datamall/datasets/LTA_DataMall_API_User_Guide.pdf)
- Use the **data.gov.sg LTA Bicycle Rack GeoJSON** if you want a static island-wide file for mapping, analysis, or a one-off download. It is free for personal and commercial use under Singapore’s Open Data Licence. [data.gov](https://data.gov.sg/datasets/d_937424cca6d1617288a82a7aeb89f76d/view)
- The DataMall dataset includes both conventional racks and shared-bike “yellow box” parking zones, but it reports **total capacity**, not live availability. [datamall.lta.gov](https://datamall.lta.gov.sg/content/dam/datamall/datasets/LTA_DataMall_API_User_Guide.pdf)

## Quick API example

```text
GET https://datamall2.mytransport.sg/ltaodataservice/BicycleParkingv2
?Lat=1.364897&Long=103.766094&Dist=0.5
```

The response includes each parking point’s coordinates, `RackType`, `RackCount`, and whether it is sheltered. [datamall.lta.gov](https://datamall.lta.gov.sg/content/dam/datamall/datasets/LTA_DataMall_API_User_Guide.pdf)

For a broader cycling analysis, LTA also publishes a **Cycling Path** dataset, updated quarterly, though it excludes park connectors. [datamall.lta.gov](https://datamall.lta.gov.sg/content/datamall/en/search_datasets.html)
