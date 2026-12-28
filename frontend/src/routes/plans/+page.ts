// prerender refresh 2026-11-11: fr key-teachings-four-teachers — activated by #7514 (Watchman Nee, the last of its four books in French).
// prerender refresh 2026-09-25: school-of-prayer-31-days (ar) — #3538's web build ran before the API had the
// Arabic plan, so /ar/plans/school-of-prayer-31-days/ shipped as an empty shell. Re-crawl now the API has it.
// prerender refresh 2026-09-25: Arabic jesus-himself-2, the-masters-indwelling and union-and-communion complete
// deeper-life-in-christ's source set, so seed_plans creates its ar row on this deploy; rebuild /ar/plans.
// prerender refresh 2026-09-24 (queue job #2788): sw plan ACTIVATED — first-steps-for-teens ("Hatua
// za Kwanza: Imani kwa Vijana"), backed by around-the-wicket-gate and men-and-women-who-gave-
// everything-2. Shipping men-and-women-who-gave-everything-2.sw completes the sw source-book set, so
// seed_plans creates the (first-steps-for-teens, sw) row; /sw/plans re-crawls to bake the new card.
// prerender refresh 2026-09-24 (queue job #3185): sw plan prose — waiting-on-god-trust ("Kumngojea
// Mungu: Maisha ya Kumtumaini"), the CURATED plan whose third source book, the-secret-of-guidance,
// now ships in sw, so seed_plans creates the plan row in sw. /sw/plans re-crawls to bake the card.
// prerender refresh 2026-09-24 (queue job #2543): Spanish plan ACTIVATED — christ-our-healer
// ("Cristo, nuestro Sanador"), a CURATED_PLANS entry over the-fourfold-gospel, the-gospel-of-healing
// and divine-healing. Shipping the-gospel-of-healing.es completes the es set, so seed_plans creates
// the (christ-our-healer, es) row; /plans is prerendered per locale, so /es/plans re-crawls to bake
// the new card with its translated title and description.
// prerender refresh 2026-09-24 (queue job #3148): sw plan prose — school-of-prayer-31-days ("Siku 31
// katika Shule ya Maombi"), the LAUNCH_PLANS single-book plan backed by the newly-shipped sw edition
// of school-of-prayer, so seed_plans now creates the plan row in sw. /sw/plans re-crawls to bake the
// translated card.
// prerender refresh 2026-09-23: NEW English plan — sons-of-the-king-book-3-30-days ("Sons of the
// King: 30 Days with God — Book 3"), a LAUNCH_PLANS entry over sons-of-the-king-3 reading chapters
// 2–31 (Day 1–30). English only. /plans re-crawls to bake the new card.
// prerender refresh 2026-09-23: NEW English plan — daughters-of-the-king-book-3-30-days ("Daughters
// of the King: 30 Days with God — Book 3"), a LAUNCH_PLANS entry over daughters-of-the-king-3 reading
// chapters 2–31 (Day 1–30). English only. /plans re-crawls to bake the new card.
// prerender refresh 2026-09-23: NEW English plan — sons-of-the-king-book-2-30-days ("Sons of the
// King: 30 Days with God — Book 2"), a LAUNCH_PLANS entry over sons-of-the-king-2 reading chapters
// 2–31 (Day 1–30). English only. /plans re-crawls to bake the new card.
// prerender refresh 2026-09-23: NEW English plan — daughters-of-the-king-book-2-30-days ("Daughters
// of the King: 30 Days with God — Book 2"), a LAUNCH_PLANS entry over daughters-of-the-king-2 reading
// chapters 2–31 (Day 1–30). English only. /plans re-crawls to bake the new card.
// prerender refresh 2026-09-23: NEW English plan — sons-of-the-king-book-1-30-days ("Sons of the
// King: 30 Days with God — Book 1"), a LAUNCH_PLANS entry over sons-of-the-king-1 reading chapters
// 2–31 (Day 1–30). English only. /plans re-crawls to bake the new card.
// prerender refresh 2026-09-23: NEW English plan — daughters-of-the-king-book-1-30-days ("Daughters
// of the King: 30 Days with God — Book 1"), a LAUNCH_PLANS entry over daughters-of-the-king-1 reading
// chapters 2–31 (Day 1–30). English only. /plans re-crawls to bake the new card.
// prerender refresh 2026-09-23: NEW English plan — school-of-prayer-31-days ("31 Days in the School
// of Prayer"), a LAUNCH_PLANS entry over school-of-prayer reading chapters 2–32 (Lessons 1–31).
// English only. /plans re-crawls to bake the new card.
// prerender refresh 2026-09-23: NEW English plan — rooted-book-6-30-days ("Rooted: 30 Days with
// God — Book 6"), a LAUNCH_PLANS entry over rooted-6 reading chapters 2–31 (Day 1–30). English only.
// /plans re-crawls to bake the new card.
// prerender refresh 2026-09-23: NEW English plan — rooted-book-5-30-days ("Rooted: 30 Days with
// God — Book 5"), a LAUNCH_PLANS entry over rooted-5 reading chapters 2–31 (Day 1–30). English only.
// /plans re-crawls to bake the new card.
// prerender refresh 2026-09-23: NEW English plan — rooted-book-4-30-days ("Rooted: 30 Days with
// God — Book 4"), a LAUNCH_PLANS entry over rooted-4 reading chapters 2–31 (Day 1–30). English only.
// /plans re-crawls to bake the new card.
// prerender refresh 2026-09-22: NEW English plan — rooted-book-3-30-days ("Rooted: 30 Days with
// God — Book 3"), a LAUNCH_PLANS entry over rooted-3 reading chapters 2–31 (Day 1–30). English only.
// /plans re-crawls to bake the new card.
// prerender refresh 2026-09-22: NEW English plan — rooted-book-2-30-days ("Rooted: 30 Days with
// God — Book 2"), a LAUNCH_PLANS entry over rooted-2 reading chapters 2–31 (Day 1–30). English only.
// /plans re-crawls to bake the new card.
// prerender refresh 2026-09-22: NEW English plan — rooted-book-1-30-days ("Rooted: 30 Days with
// God — Book 1"), a LAUNCH_PLANS entry over rooted-1 that reads chapters 2–31 (Day 1–30) and skips
// the book's Introduction and Conclusion, so plan day N is the chapter titled "Day N". English only.
// /plans re-crawls to bake the new card.
// prerender refresh 2026-09-21: French plan ACTIVATES — first-steps-for-teens («Premiers pas :
// la foi pour les adolescents»). Shipping men-and-women-who-gave-everything-2 in French (#2784)
// completes the plan's two source books (with around-the-wicket-gate, already fr), so seed_plans
// now creates the (first-steps-for-teens, fr) row from prose already in plan_translations/fr.json.
// /fr/plans re-crawls to bake the translated card.
// prerender refresh 2026-09-20: French plan ACTIVATES — christ-our-healer (« Christ notre
// Guérisseur »). Shipping the-fourfold-gospel and the-gospel-of-healing in French completes the
// plan's three source books (with divine-healing, already fr), so seed_plans now creates the
// (christ-our-healer, fr) row from prose added to plan_translations/fr.json in this PR.
// /fr/plans re-crawls to bake the translated card.
// prerender refresh 2026-09-18: Spanish plan ACTIVATES — faith-in-the-fire
// («El Dios de toda consolación: fe en medio del fuego»). Shipping the-god-of-all-comfort (#1453)
// completes the plan's two source books in es (with he-holds-my-tomorrows, already shipped), so
// seed_plans now creates the (faith-in-the-fire, es) row; /es/plans must rebuild to show it. The
// plan card's title/description were harmonised to the shipped book title in the same PR.
// prerender refresh 2026-09-17: Spanish plan ACTIVATES — grace-for-every-sinner
// («El Camino a Dios: gracia para todo pecador»). Shipping a-call-to-the-unconverted (#1366)
// completes the plan's three source books in es (with the-way-to-god and all-of-grace), so
// seed_plans now creates the (grace-for-every-sinner, es) row; /es/plans must rebuild to show it.
// prerender refresh 2026-09-18: French plan ACTIVATES — faith-in-the-fire (« Le Dieu de toute
// consolation : la foi dans l'épreuve »). Its two source books are now both in French —
// he-holds-my-tomorrows shipped earlier and the-god-of-all-comfort ships in this PR (#2499) —
// so seed_plans now creates the (faith-in-the-fire, fr) row from prose already in
// plan_translations/fr.json. /fr/plans re-crawls to bake the translated card.
// prerender refresh 2026-09-11: French plan ACTIVATES — humility-12-days (« L'humilité en 12
// jours »). Its lone source book humility-2 ships in French in this same batch (#2225), so
// seed_plans now creates the (humility-12-days, fr) row from prose already in
// plan_translations/fr.json (#2004). /fr/plans re-crawls to bake the translated card.
// prerender refresh 2026-09-10: Portuguese plan activates — faith-in-the-fire (A God of
// All Comfort: Faith in the Fire). Its two source books are now both in pt — he-holds-my-
// tomorrows shipped earlier and the-god-of-all-comfort ships in this PR (#1475) — so
// seed_plans now creates the (faith-in-the-fire, pt) row. The pt prose already lived in
// plan_translations/pt.json, so /pt/plans re-crawls to bake the new card.
// prerender refresh 2026-09-10: French plan prose — school-of-prayer (#2003),
// humility-12-days (#2004), deeper-life-in-christ (#2005) ship ahead of their source
// books' French editions (no fr row yet). the-inner-chamber-month is added too because
// the-inner-chamber now has a French edition, so seed_plans creates its fr row now — the
// prose keeps that card from publishing English-titled and rebuilds /fr/plans to show it.
// prerender refresh 2026-09-10: Portuguese plan prose — faith-in-the-fire (#1487) and
// everything-for-christ (#1489). Plans pages are prerendered per locale; the pt rows appear
// once their source books are translated, and /pt/plans rebuilds to show the localized cards.
// prerender refresh 2026-09-07 (faith-in-the-fire completes in sw): the-god-of-all-comfort
// (#1720) ships in Swahili, and it is the second of the two source books of the curated plan
// faith-in-the-fire — he-holds-my-tomorrows.sw already shipped — so seed_plans creates the
// (faith-in-the-fire, sw) row on this deploy from prose that already lives in
// data/plan_translations/sw.json. Without this touch the DB would carry the new plan while
// /sw/plans keeps serving the page it was built with. The other two books in the same PR
// (days-of-heaven-upon-earth, watchman-nee-a-life) feed no plan.
// prerender refresh 2026-09-05 (grace/power complete in pt): the three new pt books
// finish two curated plans. a-call-to-the-unconverted + all-of-grace complete
// grace-for-every-sinner (O Caminho para Deus, 35 days; the-way-to-god was already
// pt); the-person-and-work-of-the-holy-spirit completes power-from-on-high (Poder do
// Alto, 27 days; baptism-with-the-holy-spirit was already pt). The pt prose already
// lived in plan_translations/pt.json, so seed_plans now creates both (slug, pt) rows
// and /pt/plans re-crawls to bake the two new cards.
// prerender refresh 2026-09-05: Luganda plan prose added — deeper-life-in-christ
// (#1212) in data/plan_translations/lg.json. DORMANT (its source books
// the-masters-indwelling / union-and-communion are not yet in Luganda).
// prerender refresh 2026-09-04: Hindi plan prose completed — grace-for-every-sinner
// (#1108) and faith-in-the-fire (#1444) added to data/plan_translations/hi.json,
// which finishes the Hindi set. Both are DORMANT (a curated plan needs every source
// book in the language, and a-call-to-the-unconverted / the-god-of-all-comfort have
// no Hindi edition yet), so this touch is not for them — it rebuilds /hi/plans for
// the three entries that were already shipped but never had their prerender
// follow-up done: school-of-prayer (#1107), humility-12-days (#1126) and
// deeper-life-in-christ (#1127). humility-12-days is the live one.
// prerender refresh 2026-08-28: humility-12-days.hi (job #1103).
// humility-2 is that plan's ONE source book, so shipping the hi edition
// publishes the plan for hi and this shelf has a new card to bake. The two
// other books in the same PR (all-of-grace.hi, the-way-to-god.hi) feed no
// plan at all and owe only the books/ touch.
import { listPlans } from '#lib/library-public.ts';
import { loadShelf } from '#lib/loadShelf.ts';
import { getLang } from '#lib/lang.svelte.ts';
import type { PageLoad } from './$types';

/**
 * Prerender refresh 2026-08-19 (queue jobs #690 + #843): the-inner-chamber
 * ships in Hindi, and it is the sole source book of the-inner-chamber-month, so
 * seed_plans creates that plan row in hi on this deploy. Without this touch the
 * DB would carry the plan and /hi/plans would keep serving the page it was
 * built with — the fix landing invisibly, which reads as the fix not working.
 * The plan prose (PLAN_TRANSLATIONS["hi"]) is in the same commit.
 *
 * Prerender refresh 2026-08-17 (queue job #594, PR #964): the Portuguese
 * Humildade ships, and seed_plans creates "Humildade em 12 Dias" from prose
 * that was already in PLAN_TRANSLATIONS — the plan did not exist in pt before
 * this deploy, so /pt/plans must re-crawl to list it.
 *
 * Prerender refresh 2026-08-14 (queue jobs #519/#520, PR #942): the Spanish
 * Humility ships with its plan prose, so seed_plans creates "Humildad en 12
 * Días" and /es/plans must re-crawl to show the translated card instead of
 * nothing (the plan did not exist in es before this deploy).
 *
 * Prerender refresh 2026-08-08 (follow-up to PR #881): the es and uk prose for
 * "A Month in the Inner Chamber" landed — «Un mes en el aposento interior» and
 * «Місяць у внутрішній кімнаті». Same defect and same shape as the sw entry
 * below, which was the one noticed first; a sweep of every plan x language pair
 * then found these two were the only others, and #881 added the test that stops
 * the class recurring.
 *
 * Prerender refresh 2026-08-08 (queue job #422, follow-up to PR #878): the
 * Swahili prose for "A Month in the Inner Chamber" (Mwezi katika Chumba cha
 * Ndani) landed. Same shape as the Arabic Humility entry below — the sw row
 * already existed, because `the-inner-chamber` is published in Swahili and
 * seed_plans creates a Plan per published language of a LAUNCH_PLANS source
 * book, falling back to the ENGLISH tuple when PLAN_TRANSLATIONS has none. So
 * /sw/plans has been serving an English-titled card; this touch re-crawls it so
 * the static page bakes the Swahili title and description.
 *
 * The same job's other entry, `deeper-life-in-christ`, needs no refresh yet:
 * two of its three source books are still English-only, so seed_plans does not
 * materialize the sw row at all. That card arrives with whichever of
 * `the-masters-indwelling` / `union-and-communion` lands second, and THAT is
 * the commit which needs the touch.
 *
 * Prerender refresh 2026-08-06 (queue job #756, follow-up to PR #855): the
 * Arabic "The God of All Comfort" landed, which was the last source book
 * `faith-in-the-fire` needed in ar — `he-holds-my-tomorrows` was already there.
 * So seed_plans now materializes the (faith-in-the-fire, ar) row, 35 days across
 * the two books, with the Arabic prose #855 added alongside the book. This touch
 * re-crawls /ar/plans so the new card appears with its translated title.
 *
 * Prerender refresh 2026-08-05 (queue job #652, follow-up to PR #834): the
 * Arabic prose for "Humility in 12 Days" (التواضع في اثني عشر يومًا) landed.
 * The row itself already existed — PR #819 published the Arabic Humility, and
 * seed_plans creates a Plan per published language of a LAUNCH_PLANS source
 * book, falling back to the ENGLISH tuple when PLAN_TRANSLATIONS has no entry.
 * So /ar/plans has been serving an English-titled card; this touch re-crawls it
 * so the static page bakes the Arabic title and description.
 *
 * Prerender refresh 2026-07-22 (queue jobs #272/#286): the Swahili prose for
 * "A School of Prayer" (Shule ya Maombi) landed, and the Luganda prose
 * (Essomero ery'Okusaba) is already in place. seed_plans only materializes the
 * localized Plan row once all three source books are published in that
 * language, so this touch forces an ochorus-web rebuild so the /lg|/sw plans
 * pages re-crawl and bake the translated title/description as each language's
 * book set completes.
 *
 * Prerender refresh 2026-07-22 (School of Prayer now live in lg + sw): the last
 * missing source books shipped (PR #351), so seed_plans now materializes both
 * localized rows — Essomero ery'Okusaba (lg) and Shule ya Maombi (sw), 27 days
 * each. This touch re-crawls /lg/plans and /sw/plans so the plan cards appear.
 *
 * Prerender refresh 2026-07-22 (five new curated plans): added The Deeper Life,
 * The Way to God, The God of All Comfort (also live in lg), Power from on High,
 * and Everything for Christ — all English-first, materializing per language as
 * their source books get translated. This touch bakes the new /plans cards.
 *
 * Prerender refresh 2026-07-22 (Power from on High now live in es/lg/sw): the
 * second source book (Torrey's Holy Spirit, PR #365) shipped in all three
 * languages, so seed_plans now materializes the plan everywhere with localized
 * prose. This touch re-crawls /es|/lg|/sw/plans so the plan card appears.
 *
 * Prerender refresh 2026-07-23 (day-one teaser, PR #371): PlanListSerializer
 * gained a `day_one` field, but the web build raced the api and prerendered
 * /plans before it was served, so the baked cards lack the "Day 1 · book —
 * chapter" line (hydration adds it; first paint and no-JS don't). This touch
 * re-crawls once the field is live. Verified 8/8 plans return day_one.
 *
 * Prerender refresh 2026-07-29 (queue job #492): A Month in the Inner Chamber
 * gained its Portuguese prose (Um Mês na Câmara Interior, PR #533). The pt plan
 * row was auto-created when The Inner Chamber shipped in pt and had been
 * falling back to the English title, so /pt/plans re-crawls and bakes it.
 *
 * Prerender refresh 2026-08-05 (queue job #630): A School of Prayer becomes
 * Arabic — مدرسة الصلاة, 27 days. Its three source books (#754, #755, #729)
 * shipped in Arabic in the same change, which is what lets seed_plans create
 * the plan at all: it only creates one in a language where EVERY source book
 * exists. So /ar/plans re-crawls to bake the new card. Portuguese is the
 * counter-example still pending — it has the PLAN_TRANSLATIONS prose but not
 * all three books, so no pt row is created and /pt/plans is unchanged.
 *
 * Prerender refresh 2026-08-05 (queue job #418, the plan side-effect): Andrew
 * Murray's Humility shipped in Swahili, and it is the sole source book of
 * humility-12-days — so seed_plans now creates that plan in sw and /sw/plans
 * re-crawls to bake the new card. It was created with the English title, since
 * a row falls back to the English tuple when PLAN_TRANSLATIONS has no entry.
 *
 * Prerender refresh 2026-08-05 (queue job #421): and now that row's Swahili
 * prose — Unyenyekevu kwa Siku 12. "The root of every virtue" is «mzizi wa kila
 * wema», taken verbatim from the Swahili edition of the book the plan sends
 * readers to, so the card and the book agree. /sw/plans re-crawls again.
 *
 * Prerender refresh 2026-09-05 (issues #926/#928): three new Portuguese books
 * complete two curated plans. prevailing-prayer finishes school-of-prayer
 * (Uma Escola de Oração) — its three source books are now all in pt; and
 * the-masters-indwelling + union-and-communion finish deeper-life-in-christ
 * (A Vida Mais Profunda: Cristo em Vós). The pt prose already lived in
 * plan_translations/pt.json, so seed_plans now creates both (slug, pt) rows and
 * /pt/plans re-crawls to bake the two new cards.
 *
 * Prerender refresh 2026-09-24 (queue job #811, PR #3245, the plan side-effect):
 * Andrew Murray's Humility shipped in Ukrainian with its plan prose, so
 * seed_plans creates humility-12-days in uk as Смирення за 12 днів and /uk/plans
 * re-crawls to bake the new card.
 *
 * Prerender refresh 2026-09-24 (queue job #3152, PR #3272, the plan side-effect):
 * Andrew Murray's With Christ in the School of Prayer shipped in Ukrainian with
 * its plan prose, so seed_plans creates school-of-prayer-31-days in uk as
 * «31 день у школі молитви» and /uk/plans re-crawls to bake the new card.
 *
 * Prerender refresh 2026-09-24 (queue job #2827, PR #3323, the plan side-effect):
 * Growing in Wisdom shipped in Ukrainian with its plan prose, so seed_plans
 * creates growing-in-wisdom-18-days in uk as «Зростати в мудрості за 18 днів»
 * and /uk/plans re-crawls to bake the new card.
 */
export const load: PageLoad = async ({ fetch }) => {
	const { items, loadError } = await loadShelf(listPlans(getLang(), fetch));
	return { plans: items, loadError };
};
// prerender refresh 2026-09-25: Arabic growing-in-wisdom completes growing-in-wisdom-18-days' source,
// so seed_plans creates its ar row on this deploy; rebuild /ar/plans.
// prerender refresh 2026-09-25: Arabic school-of-prayer activates school-of-prayer-31-days; rebuild /ar/plans.
