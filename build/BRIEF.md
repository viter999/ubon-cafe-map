# Zone agent brief: Ubon Cafe Map

You are one of 5 zone agents. Your job is to settle, for your zone, which cafés and coffee shops are open now and where they are. Every position you give must come from a source we are allowed to reuse.

## Your files
- **Input (read only):** `pack_<N>.json`
  - `existing`: records already in our database. Each has `db_id`, `name`, `status`, `list` (mapped / verified_unplaced / unverified / closed), `lat`/`lon`, `coord_source` and `flag`. `flag` contains REPLACE if the pin must be replaced.
    - `overture_matches`: pre-computed possible matches in Overture, with a name score, distance from the current pin, confidence and `shared_point`.
  - `overture_candidates`: café-like places from Overture Maps Places (release 2026-12-16.0), already de-duplicated by name and distance. Each has a name, lat/lon, confidence, addresses, websites, socials, phones, brand, and sources with licences.
  - `new_candidates_not_in_db`: the Overture ids that did not match any existing record.
- **Helper:** `python3 whereis.py LAT LON` prints the nearest named OSM roads and the map zone. Use it to check that a pin agrees with the address.
- **Output:** write ONLY `result_<N>.json` and a short `result_<N>.md` (your notes and counts). Do not edit any other file.

## Coordinate rules (strict)
A coordinate may come ONLY from:
1. OpenStreetMap (ODbL). This means an existing record whose `coord_source` starts with "OpenStreetMap".
2. An Overture Maps Places record in your pack. Allowed licences: meta = CDLA-Permissive-2.0, AllThePlaces = CC0-1.0, Foursquare = Apache-2.0.

Never use coordinates from Google Maps, Wongnai, plus codes, Wanderlog, booking sites, or a business's own map embed. Never invent, average, shift or approximate a position. Never use a city-centre point.

Reject an Overture point when any of these is true:
- `shared_point` is true, meaning several places share it (a generic pin).
- confidence < 0.5.
- It contradicts the address you verified. Check with whereis.py: if the named road is more than about 300 m away, reject it.

If no allowed position fits, set `coord` to null and use status NEEDS_LOCATION.

**Flagged pins.** Records with REPLACE in `flag` are the 21 pins that came from Google, or were approximate. For each one, either give an allowed replacement position that you are confident is the same business (`replaces_flagged_pin: true`), or set `coord` to null, NEEDS_LOCATION, and explain why. Never keep the old coordinate.

**Existing pins.** Records whose current pin is already OSM-sourced and not flagged keep that OSM position, unless you find it is wrong.

## Status (one per business)
- **VERIFIED_ACTIVE:** dated evidence from 2025 or 2026 that it operates. Examples: Facebook or Instagram posts, dated Wongnai reviews, news, the official site. Overture's own `operating_status` alone is not enough. For chain branches (Café Amazon, Inthanin, Starbucks, Punthai, Black Canyon and so on), a current store-locator or branch page, or recent posts or reviews of that branch, counts.
- **UNCERTAIN:** not enough recent evidence.
- **CLOSED:** evidence of closure.
- **DUPLICATE:** the same business as another record. Set `duplicate_of`.
- **OUTSIDE_AREA:** outside the map (lat 15.1175–15.338, lon 104.7725–104.9454).
- **NEEDS_LOCATION:** verified active, but there is no allowed position.

Search in Thai and English. Use WebSearch and WebFetch; you may open any website. Prefer facts dated 2025–2026.

Include all of these: independent cafés, specialty coffee, roasteries, slow bars, café-bakeries, and chain coffee branches. Do NOT include restaurants, bars, tea-only, bubble tea, or juice shops unless the place is mainly a café.

## Priorities and budget
Stay around 120 tool calls in total. Work in this order:
1. Every record in `existing`, starting with the REPLACE-flagged ones and the verified_unplaced ones.
2. New Overture candidates with confidence ≥ 0.8 and `shared_point` false, in confidence order. Batch your searches: one search can often check several shops.
3. Any lower-confidence candidates that time allows.

Do not output Overture candidates you never examined; the coordinator counts those as unchecked leads.

## Output format
`result_<N>.json` is a JSON list with one object per business you examined:
```json
{
 "key": "db:<db_id>" or "ov:<overture_id>",
 "also_keys": ["ov:...", "db:..."],
 "name_th": "...", "name_en": "...",
 "kind": "independent" or "chain", "brand": "Café Amazon" or null,
 "status": "VERIFIED_ACTIVE|UNCERTAIN|CLOSED|DUPLICATE|OUTSIDE_AREA|NEEDS_LOCATION",
 "duplicate_of": null,
 "address": "...",
 "evidence": [{"url": "...", "what": "IG post / review / store page ...", "date": "2026-11"}],
 "coord": {"lat": 15.0, "lon": 104.0, "source": "Overture Maps Places 2026-12-16.0 (meta)" or "OpenStreetMap",
           "source_id": "<overture id or node/123>", "license": "CDLA-Permissive-2.0|ODbL|CC0-1.0|Apache-2.0",
           "accuracy": "poi|building|street", "confidence": 0.9, "date_checked": "2026-12-18",
           "check": "whereis: on <road> 20 m, matches address"} or null,
 "replaces_flagged_pin": false,
 "notes": "..."
}
```
- `also_keys` lists every other key for the same business, such as the Overture match of a db record.
- `coord.accuracy` uses `street` only when the point is reliably on the right road but not on the building. The coordinator will NOT put street-accuracy points on the map as exact.

Finish with a 3–5 line summary: how many records you examined, the counts per status, and how many flagged pins you replaced.
