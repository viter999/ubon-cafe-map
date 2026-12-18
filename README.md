# Ubon Cafe Map · แผนที่คาเฟ่อุบลฯ

A free, toy-style 3D map for finding cafés in **Mueang Ubon Ratchathani and Warin Chamrap**, Thailand. It works in Thai and English, on desktop and phone.

- **120 cafés on the map:** 73 independent cafés and 47 chain branches.
- **Search** in Thai or English. Brand names match in both languages, so "amazon" also finds คาเฟ่ อเมซอน.
- **Filters:** local zones (เมืองเก่า, ชยางกูร–วงแหวน, แจ้งสนิท–ทัพไทย, สนามบิน–ห้วยวังนอง, ในเมืองวารินฯ, ม.อุบลฯ, ชานเมือง), plus Favourites, Near Me and Hide chains.
- **Map controls:** 2D/3D switch, north compass, landmarks, and toy models of the Thung Si Mueang candle monument, a plane, a train and long-tail boats.

## Run it

This is a static site with no build step needed to view it.

- **GitHub Pages:** serve the repository root, and `index.html` is the page.
- **Locally:** run `python3 -m http.server` in this folder and open http://localhost:8000.

The page loads three.js 0.160 from cdn.jsdelivr.net and fonts from Google Fonts. It reads `base.json` and the `p/` tile packs by relative path.

## Folders

| Path | What it is |
|---|---|
| `index.html`, `base.json`, `p/` | The website. `base.json` holds the city-wide layer; `p/` holds detail tiles loaded as you zoom in. |
| `data/cafes.json` | The 120 cafés shown on the map. |
| `data/cafe-database.{json,csv,xlsx}` | The full research database: 716 records, with status, address, address conflicts, coordinate source and evidence for each. |
| `data/zones.json`, `data/landmarks.json` | Zone shapes and landmark points. |
| `build/` | Scripts used to build the site and the database, kept for reference. |

## Where the café positions come from

Every pin comes from an open dataset whose licence allows reuse. No coordinates are copied from Google Maps, Wongnai, plus codes or business map embeds.

| Source | Pins | Licence |
|---|---|---|
| OpenStreetMap | 39 | ODbL 1.0 |
| Overture Maps Places, release 2026-12-16.0 | 81 | CDLA-Permissive-2.0 (underlying records from Meta; some from AllThePlaces, CC0-1.0, and Foursquare, Apache-2.0) |

**How each pin was checked:**
- Every pin was checked against the business's address, using the nearest named OSM road.
- Generic points shared by several businesses and Overture records below 0.5 confidence were rejected. Two exceptions, CHA&COFF and Tafa, were kept because the record's own address matches the road; both are marked in the database.

**Records with no reusable position** are kept in the database as `NEEDS_LOCATION` and are not shown on the map.

**Note on the cafés that once used Google pins:** an earlier version of this map placed 21 cafés using Google Maps positions or rough address guesses. Before release, all 21 were reviewed:

- 18 were replaced with Overture positions.
- 3 were re-added later from Overture, with their addresses confirmed.

Several replacement points lie within a few metres of the old Google points. That's expected, because both services get the location from the business owner. The coordinates used here are the licensed Overture records, each identified by its `coord_source_id`.

**Is it open?** Opening status comes from dated public evidence (Wongnai, Lemon8, official pages, store locators) and is recorded per café in the database. Some cafés are marked `UNCERTAIN` where no 2025–26 evidence was found.

The **Directions** and **Photos** buttons only *link* to Google Maps. No Google data is shown or stored.

## Licences

- **Code** (`index.html` scripts, `build/`): MIT, see `LICENSE`.
- **Map data and café database** (`base.json`, `p/`, `data/`): built from OpenStreetMap data, © OpenStreetMap contributors, and made available under the **Open Database License (ODbL) 1.0**. They also include Overture Maps Places data, CDLA-Permissive-2.0. See `ATTRIBUTION.md`.

Corrections are welcome. Please open an issue with the café name and its address or a source.
