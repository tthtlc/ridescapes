
For a maps project, start with a **weighted road-network graph** and a **least-cost path search**—usually Dijkstra or A*—then use a production routing engine if you need real-world OpenStreetMap routing at scale. The best implementation path depends on whether you are building the algorithm yourself or integrating an existing engine. [graphhopper](https://www.graphhopper.com/blog/2017/09/18/route-optimization-explained/)

## Core algorithm resources

| Need | Resource | Why it helps |
|---|---|---|
| Understand shortest-path routing | GraphHopper’s routing explanation | Explains “best route” as minimizing a generalized cost such as distance, travel time, safety, or scenery; introduces Dijkstra and A*.  [graphhopper](https://www.graphhopper.com/blog/2017/09/18/route-optimization-explained/) |
| Implement Dijkstra/A* | NetworkX shortest-paths documentation | Provides weighted/unweighted, directed/undirected shortest-path APIs and lets you supply edge weights as an attribute or function.  [networkx](https://networkx.org/documentation/stable/reference/algorithms/shortest_paths.html) |
| Build a graph from OSM | OSMnx documentation | Downloads and models walking, driving, or cycling networks from OpenStreetMap; supports speeds, travel times, elevation, and routing.  [networkx](https://networkx.org/documentation/latest/auto_examples/geospatial/plot_osmnx.html) |
| See a working implementation | OSMnx routing docs | `osmnx.routing.shortest_path()` uses Dijkstra and returns the node sequence for an origin–destination pair; it also supports multiple paths.  [osmnx.readthedocs](https://osmnx.readthedocs.io/_/downloads/en/stable/pdf/) |
| Study production routing internals | GraphHopper technical overview | Explains the graph, path extraction, converting edges to geographic coordinates, and bidirectional routing.  [github](https://github.com/graphhopper/graphhopper/blob/master/docs/core/technical.md) |
| Study scalable routing | OSRM and Valhalla documentation | OSRM supports Contraction Hierarchies and Multi-Level Dijkstra; Valhalla uses A* variants and bidirectional A* for typical routes.  [project-osrm](https://project-osrm.org/docs/v26.5.0/cucumber) |

## Recommended implementation path

### 1. Model the road network

Represent intersections as nodes and road segments as directed edges. Store at least:

- `length_m` — physical segment length
- `travel_time_s` — segment traversal time
- `speed_kph` — allowed or observed speed
- `road_class`, `oneway`, `turn_restrictions`, and access rules
- Coordinates for reconstructing the route geometry

OSMnx can create this graph from OpenStreetMap and add edge speeds and travel times, which makes it a strong starting point for a Python prototype. [networkx](https://networkx.org/documentation/latest/auto_examples/geospatial/plot_osmnx.html)

### 2. Define the cost function

Do not optimize only for distance unless that is genuinely the product requirement. Define an edge cost such as:

\[
cost(e) = travel\_time(e) \times preference(e)
\]

where `preference(e)` can penalize tolls, unsafe roads, steep gradients, unpaved surfaces, or excessive turns. GraphHopper frames this as a “generalized cost” problem, which is the right abstraction for customizable routing. [graphhopper](https://www.graphhopper.com/blog/2017/09/18/route-optimization-explained/)

For a first version, use:

- Driving: travel time
- Walking: distance, with penalties for stairs or unsafe crossings
- Cycling: travel time adjusted for elevation and road type
- Delivery/fleet: travel-time matrix plus business constraints

### 3. Implement the search

Start with **Dijkstra** because it is correct for non-negative edge weights and is easy to test. Then add **A*** using a straight-line travel-time estimate as the heuristic; it can reduce exploration substantially while remaining optimal if the heuristic never overestimates the remaining cost. [graphhopper](https://www.graphhopper.com/blog/2017/09/18/route-optimization-explained/)

A practical priority queue uses:

\[
f(n) = g(n) + h(n)
\]

where \(g(n)\) is the accumulated cost from the origin and \(h(n)\) is an admissible estimate of the remaining cost to the destination. Valhalla describes A* as a guided least-cost search and uses bidirectional A* for most ordinary routes. [valhalla.github](https://valhalla.github.io/valhalla/contributing/architecture/thor/path-algorithm/)

### 4. Add map-matching and geometry

User coordinates rarely fall exactly on a road. Snap each origin and destination to nearby candidate edges, choose the best candidate, run the search, then return a polyline and turn-by-turn steps. OSRM’s route service follows this model: it finds the fastest path between coordinates and returns alternatives and turn-by-turn instructions. [project-osrm](https://project-osrm.org/docs/v26.5.0/)

## Libraries and engines

| Option | Best for | Notes |
|---|---|---|
| **OSMnx + NetworkX** | Python prototypes, research, custom algorithms | OSMnx builds OSM graphs; NetworkX provides shortest-path algorithms and customizable weights.  [networkx](https://networkx.org/documentation/latest/auto_examples/geospatial/plot_osmnx.html) |
| **OSRM** | Fast point-to-point routing on OSM data | Supports CH and MLD, alternative routes, route/table/match/trip services, and APIs including Python and Node.js.  [project-osrm](https://project-osrm.org/docs/v26.5.0/) |
| **Valhalla** | Customizable, offline-capable routing | Open-source OSM-based engine with tiled data, runtime edge costing, isochrones, map matching, matrices, and TSP-style tour optimization.  [valhalla.github](https://valhalla.github.io/valhalla/) |
| **GraphHopper** | Java-based routing and flexible profiles | Open-source engine supporting Dijkstra, A*, bidirectional variants, alternative routes, and round trips.  [github](https://github.com/graphhopper/graphhopper) |
| **Google OR-Tools** | Multi-stop and fleet optimization | Solves TSP, VRP, capacity, time-window, pickup/delivery, and dropped-visit variants; use it after you have a travel-time/distance matrix.  [developers.google](https://developers.google.com/optimization/routing/vrp) |

## When to use which

- **One origin to one destination:** implement or use Dijkstra/A*; OSRM, Valhalla, or GraphHopper are appropriate production choices. [project-osrm](https://project-osrm.org/docs/v26.5.0/cucumber)
- **Several stops in a fixed order:** compute each leg independently, then concatenate the paths.
- **Several stops in an unknown order:** solve a TSP/VRP; OSRM’s trip service uses a greedy farthest-insertion heuristic for 10 or more waypoints and brute force below that. [project-osrm](http://project-osrm.org/docs/v5.22.0/api/)
- **Multiple vehicles, capacities, or delivery windows:** use OR-Tools’ VRP solver with a precomputed distance/time matrix. [developers.google](https://developers.google.com/optimization/routing/vrp)

## Suggested project architecture

```text
User request
   ↓
Geocode / snap origin and destination to road graph
   ↓
Build routing cost (time, distance, preferences)
   ↓
Run Dijkstra or A*
   ↓
Reconstruct path, geometry, ETA, and turn instructions
   ↓
Return route to map frontend
```

For a custom algorithm implementation, begin with **OSMnx + NetworkX + Dijkstra**, validate against known routes, then replace the search with **A*** and add turn penalties. For production-grade maps, deploy **OSRM or Valhalla** and reserve your custom code for cost profiles, constraints, caching, and product-specific route ranking. [networkx](https://networkx.org/documentation/latest/auto_examples/geospatial/plot_osmnx.html)
