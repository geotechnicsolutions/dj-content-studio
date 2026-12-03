# Coursework industry knowledge exports

Export date: **2026-12-03**. Existing database records only; public websites were not freshly browsed. Dates below are the original saved research dates, not the export date.

| File | Original city / country | Geographic filter | Musical evidence | Research freshness at export | Booking route |
| --- | --- | --- | --- | --- | --- |
| [france_tudo_bem.md](france_tudo_bem.md) | Paris / France | Pass: France | Explicit Afro House; dated organiser listing with named billing. Announcement only. | Checked 2026-11-06, 27 days old; review due 2026-12-06. Older relationship check retained separately. | Invited guests described; no verified public application route or available slot. |
| [germany_elok.md](germany_elok.md) | Jever / Germany | Pass: Germany | Adjacent only: progressive house, melodic techno, trance; three named DJ announcements. Not an established Afro-house/melodic-house match. | Checked 2026-11-03, 30 days old; review due 2026-12-03. | Venue-wide musician intake documented; eLOK/DJ intake remains unverified. |
| No UK venue export | United Kingdom | Country records found through structured fields | No sufficiently documented Afro-house/melodic-house match found. | No candidate selected; no new source checks. | A general contact or broad house/DJ programme was not treated as proof of musical fit or accepted submissions. |

## Geographic check

Matching used the structured Country and City columns in Venues, Event series and Promoters. Country strings were trimmed and compared case-insensitively. UK, United Kingdom and GB normalize to **United Kingdom**; France/FR to **France**; Germany/DE to **Germany**. Original country/city values are retained in each exported profile. Names and website domains were not used to guess location.

The matched rows actually use the original country values United Kingdom, France and Germany. The normalization also supports the requested UK and GB aliases. No city was invented for a blank field.

| Normalized country | Venue records | Event-series records | Promoter records |
| --- | --- | --- | --- |
| United Kingdom | 281 | 213 | 166 |
| France | 179 | 176 | 129 |
| Germany | 153 | 118 | 83 |

Counts describe ID-bearing source rows with matching structured country fields, not numbers of verified opportunities.

## Musical-evidence check

The review used recorded genre fields, relevant venue/research notes, and saved programme, series, promoter, relationship, opportunity and source evidence. No genres were inferred from performer names.

- Tudo Bem? is the strongest exact fit among the reviewed records because Afro House is explicit and the programme has a dated organiser-authored event URL.
- eLOK is retained as a labelled adjacent-genre example. Melodic techno is not melodic house.
- The UK results do not meet the genre-evidence bar for a suitable positive match. Afrobeats and Amapiano were not relabelled Afro house. “Original upbeat melodic material” in a musician intake policy was not treated as melodic-house programming.
- A generic “house programme” can mean a venue's own programme; the wording alone was not used as a musical genre.

## Booking-route check

Each export treats booking access independently. A programme announcement does not establish a vacancy; an artist profile does not identify a buyer; and a venue-wide musician invitation does not automatically apply to a particular club night or DJ submission.

## Recommendation for tonight's demo

Use **france_tudo_bem.md** for the strongest source-grounded musical-context demonstration. It supports explicit Afro-house context and a specific dated event listing.

**Target-region mismatch:** the inspected fictional Luna Vale profile still targets suitable club bookings in the Netherlands. Both exported locations are outside that target. The artist profile was not changed. Neither export is a fully target-compliant positive booking recommendation for that DJ. Show the region warning and human-review requirement; if the demo requires an unqualified Netherlands match, neither record qualifies.

Use germany_elok.md only to demonstrate adjacent-genre uncertainty and the distinction between venue-wide intake and series-specific booking access.

## Source and file handling

Original database: [DJ Assistant — Europe Venue Inventory](https://docs.google.com/spreadsheets/d/1oSsa9HLo4rOoh2-wkPKlj4BBwJRm5M4lU2xmeZLmYiw/edit). Its reported modified timestamp is 2026-11-08T03:15:29.890Z; this is not a research date or evidence of source freshness.

The existing venue_profile.md also describes Tudo Bem?. Treat it as a legacy duplicate of the French series, not an additional venue. Select one country-specific profile per demo; this index is a selection aid, not a venue record.

No production code, source database, DJ target region, private contacts or personal messages were changed or exported.
