# Recheck brief: Ubon Cafe Map

You are an independent checker. Another agent placed these café pins, and your job is to catch its mistakes. Do not trust the `status_given` and `pin_check_given` fields: check them again yourself.

## Files
- **Input:** `recheck_<X>.json`. Each item has `id`, `name`, `kind`, `address`, `lat`/`lon`, `coord_source`, `coord_source_id` and the evidence given.
- **Helpers:**
  - `python3 whereis.py LAT LON` prints the nearest named OSM roads and the map zone.
  - The Overture records, with addresses, websites, socials, confidence and sources, are in `pack_1.json` to `pack_5.json`, under the key `overture_candidates`. Look one up by `overture_id` = `coord_source_id`.
- **Output:** write only `recheck_<X>_out.json` and save it after every ~10 items. Write no other files.

## For each item, check three things
1. **Identity.** Is the Overture or OSM record behind the pin really this business? Compare its name, address and website or socials. A same-brand record at a different branch counts as a failure.
2. **Location.** Does the pin agree with the business's real address? Find the address on Wongnai, the official page, Lemon8 or news if it is missing. Then run whereis.
   - Wrong road or wrong area: more than about 300 m off, or in another tambon or zone.
   - Exception: inside a mall, campus or village with unnamed lanes, check that the pin lies inside that place.
3. **Open now.** Look for dated evidence from 2025 or 2026: Wongnai reviews, Lemon8 posts, official pages, news. Facebook usually can't be fetched.
   - Lemon8 tip: post id >> 32 = Unix time of the post.
   - Watch for "ปิดกิจการ", "closed permanently", or the shop moving.
   - Chain branches: AllThePlaces store-locator records in Overture, updated 2026-12-02, count as current listings for Café Amazon.

Coordinate rules: never take positions from Google, Wongnai, plus codes, or a business's own map embed. If the pin is wrong but another Overture record in the packs is the right one, give its `overture_id`, and only if it passes: shared_point false, confidence ≥ 0.5, whereis agrees.

## Verdicts (one per item)
- **PASS:** identity and location OK, with dated 2025–26 evidence that it is open.
- **PASS_NO_RECENT:** identity and location OK, but no 2025–26 evidence was found (not proof of closure).
- **FAIL_LOCATION:** the pin is in the wrong place or belongs to another branch or business. Add `better_overture_id` if there is one.
- **FAIL_CLOSED:** evidence it has closed or moved away.
- **FAIL_NOT_CAFE:** mainly not a café: a restaurant, bar, bubble tea or tea shop, or similar.

## Output
`recheck_<X>_out.json` is a list with one object per item:
`{"id": <id>, "name": "...", "verdict": "...", "identity_ok": true, "location_ok": true, "found_address": "...", "whereis": "...", "evidence": [{"url": "...", "date": "2026-05", "what": "..."}], "better_overture_id": null, "notes": "..."}`

Budget: around 110 tool calls. Batch your searches; one search can often cover several shops. Do chains in bulk using the Overture source fields. Every item must get a verdict. If you run short of budget, give PASS_NO_RECENT only after at least checking identity and location from the packs plus whereis, and say so in `notes`.

Finish with a short summary: the count per verdict, and the names of every FAIL.
