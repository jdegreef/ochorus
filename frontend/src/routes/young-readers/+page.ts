import { YOUNG_READERS_HUB } from '#lib/audienceHub.ts';
import { hubLoad } from '#lib/audienceHubData.ts';

// A young-reader hub (#lib/audienceHub) — a browse shelf on the /series model.
// Prerenders to /young-readers/index.html, so its links carry the slash (href.ts
// isSlashedPath) and the crawler reaches every localized copy from the footer.
export const prerender = true;
export const trailingSlash = 'always';

export const load = hubLoad(YOUNG_READERS_HUB);
