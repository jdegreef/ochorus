import { building } from "$app/env";
import {
  listAuthors,
  listBookIndex,
  listHubs,
  type Hub,
} from "#lib/library-public.ts";
import { getLang } from "#lib/lang.svelte.ts";
import { ERAS, eraOf } from "#lib/eras.ts";
import { countWriters } from "#lib/authorIndex.ts";
import type { PageLoad } from "./$types";

// Prerenders to authors/index.html, which the static host serves natively for
// /authors/ — no Render rewrite needed (#lib/canonicalRedirect isSlashedPath).
export const trailingSlash = "always";

/**
 * The library A–Z (#lib/authorIndex). Three lists, fetched together:
 *
 *   * the WRITERS in English — every listed writer, whatever this locale has
 *     translated. Names and dates are language-independent, and a per-locale
 *     list would make the crawl anchor's completeness depend on which bios
 *     happen to be translated. (The page adds any writer the list omits but
 *     who has a book here — see authorIndex.)
 *   * the BOOKS in this locale — no English fallback, so each writer lists
 *     exactly the editions a reader of this language can open.
 *   * the writers in THIS locale too, for what else each one has here: the
 *     list's sermon count and biography are per-language, so the English
 *     list's would promise a Swahili reader English sermons. It also adds
 *     anyone listed only here (a writer with Luganda sermons and nothing in
 *     English). Off English it is a third request; in English it is the
 *     first list again.
 *
 * A failure THROWS during the build, deliberately — the home page's `shelf()`
 * stance, not `loadShelf`'s. This page is the prerender's only seed for every
 * localized `/authors/<slug>/` and `/biographies/era/<id>/` page
 * (kit.config.js); baked empty, all of those would ship as the noindex
 * shell while the sitemap still lists them. A loud build beats that. In the
 * browser a failure is reported (`loadError`), and Try again re-runs this.
 */
export const load: PageLoad = async ({ fetch }) => {
  const lang = getLang();
  try {
    const [authors, books, local, allHubs] = await Promise.all([
      listAuthors("en", fetch),
      listBookIndex(lang, fetch),
      lang === "en" ? null : listAuthors(lang, fetch),
      // The tradition / region chips. Only a filter, so a failure degrades
      // to no chips rather than failing the page (or the build).
      listHubs(lang, fetch).catch(() => [] as Hub[]),
    ]);
    // Only eras that actually contain a writer, matching the era route's own
    // `entries()` — linking an empty era would bake a page the sitemap never
    // advertises.
    const present = new Set(authors.map((a) => eraOf(a.birth_year)));
    const english = new Set(authors.map((a) => a.slug));
    const roster = local
      ? [...authors, ...local.filter((a) => !english.has(a.slug))]
      : authors;
    // `bio`: the author page renders its #bio section for a short bio too.
    // `quotes`: English only. The quote pages are English — lifted from the
    // English works, each citation naming an English chapter — and are never
    // prerendered under a locale prefix (the author and book pages gate their
    // link the same way), so a count off English would link a missing page.
    const works = Object.fromEntries(
      (local ?? authors).map((a) => [
        a.slug,
        {
          sermons: a.sermon_count,
          bio: a.has_long_bio || !!a.bio.trim(),
          quotes: lang === "en" ? (a.quote_count ?? 0) : 0,
        },
      ]),
    );
    // The header's authors number: THIS language's writers, as the home page
    // counts them (`countWriters` over the same two lists) — not the English
    // roster the index lists, which would read ~130 on a ~30-writer locale.
    const people = countWriters(local ?? authors, books);
    // Traditions, then regions — a place (England, Uganda) is too fine a cut
    // for a chip row; its region carries it.
    const hubs = [
      ...allHubs.filter((h) => h.kind === "tradition"),
      ...allHubs.filter((h) => h.kind === "region"),
    ].map((h) => ({ slug: h.slug, label: h.label, members: h.members }));
    return {
      authors: roster,
      books,
      works,
      people,
      hubs,
      eras: ERAS.filter((e) => present.has(e.id)),
      loadError: false,
    };
  } catch (e) {
    if (building) throw e;
    return {
      authors: [],
      books: [],
      works: {},
      people: 0,
      hubs: [],
      eras: [],
      loadError: true,
    };
  }
};
