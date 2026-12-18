# Directions audit, 19 Dec 2026

All 120 cafés on the map were checked. Coordinates come only from OpenStreetMap and Overture; no Google data was used to change any coordinate.

## Summary

| | Cafés |
|---|---|
| Audited | 120 |
| Pass | 112 |
| Fixed (link changed) | 4 name-search links switched to exact coordinates; 3 Android labels fixed (apostrophe encoding) |
| Need manual check | 2 (Tafa, a-ga-ve) |
| Low-priority notes | 6 |

## What was checked

- Coordinates: numeric, inside the map area, not swapped, map pin matches its own lat/lng, each pin within 3 m of its OpenStreetMap or Overture source record, no two cafés on the same point, address road present near the pin.
- Links: the real page code was run for every café as Android, iPhone and desktop, and each Directions link was parsed and checked (format, coordinates, Thai text encoding).
- Desktop/iPhone name links: each of the 73 independent cafés was opened in Google Maps once to see where the name search lands. This was used only to choose the link type, never to change coordinates.

## Root cause of the phone problem

On the tested Android phone, every google.com/maps link (any format, same or new tab) bounced back to the site without opening Maps. This happened for all cafés, so it was not caused by café data. Only the geo: link opened Maps. Android now uses geo: links for all cafés.

## Fixed

| Café | Coordinates | Problem | Fix |
|---|---|---|---|
| ปาปิลิโอ · All New Papilio (Papilio House) | 15.220661, 104.873582 | Name search opened a different place ("Lovio") 2.9 km away | iPhone/desktop link uses exact coordinates |
| Sarin Coffee & Bakery (สริน) | 15.226076, 104.859042 | Several Sarin branches; name search opened another branch 1.0 km away | iPhone/desktop link uses exact coordinates |
| a-ga-ve café & restaurant (อากาเว่) | 15.230358, 104.864232 | Name search opened a place 1.06 km away | iPhone/desktop link uses exact coordinates |
| Tafa Homemade Cakes & Coffee | 15.22972, 104.85166 | Name search opened a place 1.08 km away | iPhone/desktop link uses exact coordinates |
| 46's BREW specialty coffee | 15.234246, 104.848945 | Apostrophe not encoded in the Android geo: label | Label now fully encoded |
| Hoogah Cafe' สาขาลานดูบัว (Hoogah Academy) · Hoogah Cafe' (Lan Du Bua) | 15.305705, 104.897887 | Apostrophe not encoded in the Android geo: label | Label now fully encoded |
| NAP's Coffee & Roasters | 15.228798, 104.865515 | Apostrophe not encoded in the Android geo: label | Label now fully encoded |

## Needs manual verification

| Café | Coordinates | Reason |
|---|---|---|
| a-ga-ve café & restaurant (อากาเว่) | 15.230358, 104.864232 | Overture has this café at our pin (149/4 Phalorangrit Rd, confidence 0.99) and also an "Agave Vietnamese Cuisine and Cafe" record about 1.06 km east (confidence 0.94); it may have moved or have two sites. Popup shows "location still being verified". |
| Forest Cafe | 15.17915, 104.873777 | rural pin more than 150 m from a named OSM road; sources agree. |
| Tafa Homemade Cakes & Coffee | 15.22972, 104.85166 | only one source record (Overture, confidence 0.48); a name search for this café opens a place about 1.1 km away, so the pin may be wrong. Popup shows "location still being verified". |
| คาเฟ่ อเมซอน · Café Amazon (ม.11 ต.ขามใหญ่ 124) | 15.276299, 104.827781 | rural pin more than 150 m from a named OSM road; sources agree. |
| คาเฟ่ อเมซอน · Café Amazon (ถ.อุบล-ตระการ 127/1) | 15.27724, 104.845972 | address names Ubon–Trakan Rd but OSM has no road with that name near the pin (nearest: outer ring road 107 m); OSM pin is 10 m from an Overture record with the same address. |
| คาเฟ่ อเมซอน · Café Amazon (Kaew Sena Rd) | 15.212395, 104.862039 | address names Kaew Sena Rd, which is not named in OSM here; AllThePlaces store-locator record is 45 m from the pin. |
| จริงใจคาเฟ่ (บ่อตกปลานาคำ) · Jing jai cafe | 15.16887, 104.887022 | rural pin more than 150 m from a named OSM road; sources agree. |
| พันธุ์ไทย · Punthai Coffee (Warin) | 15.173793, 104.857868 | rural pin more than 150 m from a named OSM road; sources agree. |

A GPS pin taken at the café, or an OpenStreetMap edit, is the safe way to resolve these. The two manual-check cafés show "location still being verified" in their popup.
