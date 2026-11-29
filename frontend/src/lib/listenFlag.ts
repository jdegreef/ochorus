/**
 * The site-wide switch for Listen (read-aloud). OFF since 2026-11-29: the
 * founder pulled every reader-facing Listen / text-to-speech surface until
 * there's a great long-term solution. Everything below stays in place —
 * flipping this back to `true` restores the buttons, the Listen bar, the
 * `?listen` links, "Listen to the whole book" and the Settings voice + speed
 * rows in one line (also undo the copy edits made in the same PR: the /for
 * pages' read-aloud points, and the `home.proofOfflineRead` /
 * `settings.readingSubtitleNoListen` swaps). With it off, `supported` and
 * `offered` are both false, so every `start()`, `preview()` and `init()` is a
 * no-op and no speech engine is ever touched.
 *
 * Its own module so a page that only swaps copy on it (the home page's
 * trust line, the 404's sermon picks) doesn't pull in the Listen engine.
 */
export const LISTEN_ENABLED: boolean = false;
