/** A language's CJK font pack, built from the @fontsource sheets by
 *  vite.config.ts (`cjkFonts`) — see cjk-fonts.js and $lib/cjkFonts. */
declare module 'virtual:cjk-fonts/*' {
	const pack: import('$lib/cjkFonts').CjkPack;
	export default pack;
}
