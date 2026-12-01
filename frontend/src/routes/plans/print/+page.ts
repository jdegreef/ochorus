// "Print a booklet" ($lib/planBooklet): a shell, prerendered once per locale
// (the plan pages link it, so the crawl reaches every language), that loads
// the plan named in `?plan=` in the browser. Everything on it is the church's
// own choices and the reader's device, never the build's — and it needs no
// render.yaml rewrite, where the rule count sits near Render's cap.
export const prerender = true;
export const trailingSlash = 'always';
