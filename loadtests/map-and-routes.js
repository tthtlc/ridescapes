import http from "k6/http";
import { check, group, sleep } from "k6";
import { Rate } from "k6/metrics";

const BASE_URL = __ENV.BASE_URL || "http://127.0.0.1:8000";
const TOKEN = __ENV.TOKEN || "";
const AUTH = TOKEN ? { Authorization: `Bearer ${TOKEN}` } : {};

const errorRate = new Rate("ridescapes_error_rate");

export const options = {
  scenarios: {
    map_viewports: {
      executor: "ramping-vus",
      startVUs: 1,
      stages: [
        { duration: "30s", target: 10 },
        { duration: "60s", target: 20 },
        { duration: "30s", target: 0 },
      ],
      gracefulRampDown: "10s",
      exec: "mapExplorer",
    },
    route_previews: {
      executor: "constant-arrival-rate",
      rate: 4,
      timeUnit: "1s",
      duration: "2m",
      preAllocatedVUs: 8,
      maxVUs: 20,
      exec: "routePreview",
    },
  },
  thresholds: {
    "http_req_failed": ["rate<0.02"],
    "http_req_duration{endpoint:map}": ["p(95)<1500"],
    "http_req_duration{endpoint:preview}": ["p(95)<2500"],
    ridescapes_error_rate: ["rate<0.02"],
  },
};

const BBOXES = [
  "103.70000,1.24000,104.02000,1.48000",
  "103.78000,1.27000,103.88000,1.35000",
  "103.82000,1.29000,103.90000,1.36000",
  "103.74000,1.32000,103.83000,1.42000",
];

function record(response, endpoint) {
  errorRate.add(response.status >= 500 || response.status === 429);
  return response;
}

export function mapExplorer() {
  const bbox = BBOXES[Math.floor(Math.random() * BBOXES.length)];
  group("map viewport", () => {
    const res = record(
      http.get(
        `${BASE_URL}/api/v1/map/features?bbox=${bbox}&layers=cycling_paths,lamp_posts,curated_routes,heritage_stops,nature_stops,viewpoints,planned_paths&limit_per_layer=500`,
        { tags: { endpoint: "map" } },
      ),
      "map",
    );
    check(res, {
      "map status 200": (r) => r.status === 200,
      "map returns a feature collection": (r) => {
        try {
          return Array.isArray(r.json("features"));
        } catch (_) {
          return false;
        }
      },
    });
  });
  sleep(0.4);
}

const PREVIEWS = [
  { start: { lat: 1.28, lng: 103.827 }, end: { lat: 1.286, lng: 103.843 } },
  { start: { lat: 1.30, lng: 103.80 }, end: { lat: 1.31, lng: 103.82 } },
  { start: { lat: 1.34, lng: 103.88 }, end: { lat: 1.35, lng: 103.9 } },
];

export function routePreview() {
  const pair = PREVIEWS[Math.floor(Math.random() * PREVIEWS.length)];
  const payload = JSON.stringify({
    start: pair.start,
    end: pair.end,
    preferences: { pace: "conversational", avoid_unverified_connectors: false },
  });
  group("route preview", () => {
    const res = record(
      http.post(`${BASE_URL}/api/v1/routes/preview`, payload, {
        headers: { "Content-Type": "application/json", ...AUTH },
        tags: { endpoint: "preview" },
      }),
      "preview",
    );
    check(res, {
      "preview status 200 or honest no-route": (r) => r.status === 200 || r.status === 422 || r.status === 503,
      "preview has alternatives or a reason": (r) => {
        try {
          const body = r.json();
          return Boolean(body.alternatives) || Boolean(body.error?.code);
        } catch (_) {
          return false;
        }
      },
    });
  });
  sleep(0.2);
}
