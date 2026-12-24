# montjuicguide.com: build notes

- Rebuild: `pip install markdown pillow && python3 build.py && python3 tools/qa.py public`. Cloudflare output dir is `public`, no build command.
- Bókun channel: montjuicguide.com, id 466339, UUID in `bokun_channel.txt` (created 23 Dec 2026).
- Product: barcelonat3, Bókun experience 884618, 23 stops, €9.99. Start: Plaça d'Espanya, end: Montjuïc Castle. "2.5 hours" in the app data is the walk. The audio is about 1 hour (9,900 words of script at normal speed).
- Guide languages (ID codes sheet, 23 Dec 2026): EN ES DE IT PL RU. No FR, no PT.
- Status 24 Dec 2026: live in EN, ES, DE, IT, PL and RU. Non-English languages need `pc_hint`, `buy_toast` and `close`, because the Bókun window opens with English selected. ES uses "tú", DE "Sie", IT and PL the informal singular. ES, DE, IT and PL have had no native-speaker review yet.
- Before publishing a localization: `python3 tools/check_l10n.py ru` (same H2, tables, links and numbers as EN).
- Cross-sell opens the same Bókun window: Gothic Quarter 791418 (all site languages), Gaudí 1191260 (EN ES DE RU).
- Partners: Tiqets (cable car p974032, Miró p973973, Poble Espanyol l71632), GetYourGuide l45, Booking (Poble-sec).
- The guide script is not reproduced: the texts were checked against it with 7-word shingles (EN), no overlap. The stop order is not published.
- Traveller remarks come from the Montjuïc knowledge base (notes on 26 videos) and are worded as other people's experience, never as "we".

## Facts checked 23 Dec 2026
| Source | What |
|---|---|
| Castle website | €12/€8, under 16 free, Sundays from 15:00 and first Sunday, hours, tours €16/€4 |
| telefericdemontjuic.cat | 2026 fares and hours; 2027 fares not published yet |
| telefericodebarcelona.com | €12.50/€20, from 1 Jan 2027 €14.50/€23; Jaume I tower closed |
| fmirobcn.org | €17/€18, hours, holiday Mondays 2027 |
| museunacional.cat | €12/€2, hours, free Saturday needs a booking, rooftop closed for works |
| barcelona.cat | Magic Fountain, 1 Nov–31 Mar: Thu–Sat 20:00–21:00 |
| Secondary | Poble Espanyol €14.40/€16, Mies €9, funicular winter hours, TMB fares 2027, summer fountain times of 2026 |

## Check again
- From 1 January 2027, all six languages: remove the 2026 Port Cable Car fares (€12.50/€20, tickets article), check the 2027 fares of the Montjuïc Cable Car (17.10/19/12 and children), TMB fares, Poble Espanyol prices, 2027 prices of the castle and the museums. From 10 January: remove the Christmas programme of the fountain. After 6 January: single past dates (28 December 2026, 4 January 2027 at the Miró).
- March 2027: fountain times from April, funicular summer hours, rooftop of the Museu Nacional.
- Every December: everything.

## Deployment (23 Dec 2026)
- Cloudflare Worker `montjuicguide-com` (static assets from ./public), auto-deploys on push to main.
- Zone montjuicguide.com on Cloudflare (NS nile/opal.ns.cloudflare.com set at Namecheap). Namecheap parking A/CNAME removed. Custom domains: montjuicguide.com, www.montjuicguide.com; redirect rule www → root (301); Always Use HTTPS on. AI crawlers allowed, robots.txt not modified by Cloudflare.
- Zaraz: config copied from dubrovnikwalk.com (GA4 G-VT08P699TS with hidden IP, TB click events, consent in 8 languages), banner in the site's blue.
- Search Console: sc-domain:montjuicguide.com verified by DNS TXT; sitemap.xml submitted.

## Audit against the Master Editorial Brief (23 Dec 2026)
- EN articles 1,800+ words, RU shorter by decision of Eugene. At most two text links to the guide per article (quick answer, conclusion); the template adds the product block, hero and sticky buttons.
- Experience notes: travellers from "База знаний Монжуик" (notes on YouTube videos), never "our team".
- Map in `how-to-visit-montjuic`: `<!--MAP-->` in the markdown, places in MAP_PLACES (OpenStreetMap coordinates), Leaflet 1.9.4 in public/lib, tiles load on tap. Places only, no route.
- January 2027: delete the sentence with the 2026 Port Cable Car fares (tickets article, EN and RU).

## External review, 24 Dec 2026
- Applied (EN and RU): real-time plans, holiday hours, last boarding, garden gates, Mies and stadium facts, student concession at the Miró, castle tour prices by day, wheelchair access of the Montjuïc Cable Car, wording.
- Checked at the source and kept: Port Cable Car €14.50/€23 from 1 Jan 2027 (telefericodebarcelona.com/es/horarios/), music added to the Magic Fountain in the 1980s (barcelona.cat).
- Garden hours: Mirador de l'Alcalde 10:00–19:00 Nov–Mar, 10:00–21:00 Apr–Oct; cactus garden and Laribal 8:00–19:00 / 8:00–21:00; both botanical gardens 10:00 to 17:00–20:00, closed 1 Jan, 1 May, 24 Jun, 25 Dec.
- Funicular (tmb.cat): until 20:00 to 28 Mar 2027, until 22:00 from 29 Mar to 24 Oct 2027.

## New articles (from 8 January 2027, every 13 days)
- Plan: `editorial/topic-queue.md`. A new page = `content/<lang>/NN-slug.md` in all languages of `content/`, same English slug.
- Registries for a new slug, all languages: `MENU_LABEL[l][slug] = ...` and `GUIDE_NOTE[l][slug] = ...` (add a block at the end of ui_i18n.py, `_MK` stays as it is), `PLACE[slug]` in build.py (photos by H2 number). New photos also need IMG, `_AK` and ALT.
- Checks: `python3 build.py && python3 tools/qa.py public && python3 tools/check_l10n.py es de it pl ru && python3 tools/brief_check.py en`, phone width: `tools/shot.py`.
- A link to the new page added to EN must be added to every language, otherwise check_l10n reports "links".
- Notes on visits: "База знаний Монжуик", PDF in Drive, id 19FLMetR_Ku0Y2TArX2RSjw32nuLKOELE.
