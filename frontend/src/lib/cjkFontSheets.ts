import jaFonts from './fonts-ja.css?url';
import koFonts from './fonts-ko.css?url';
import zhFonts from './fonts-zh.css?url';

/**
 * The Korean, Japanese and Chinese script sheets, by locale — the part of
 * `SCRIPT_FONTS` ($lib/fontSheets) the native app does not bundle. The app
 * build loads this module as an empty map (cjk-fonts.js, `cjkFontsPlugin`), so
 * the sheets' ~37 MB of woff2 never enter it; the app downloads those faces
 * on demand instead ($lib/cjkFonts). The website links them as before.
 */
const CJK_SHEETS: Readonly<Record<string, string>> = {
	ko: koFonts,
	ja: jaFonts,
	zh: zhFonts
};
export default CJK_SHEETS;
