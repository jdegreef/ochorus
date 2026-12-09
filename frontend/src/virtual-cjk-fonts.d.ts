/** A language's CJK font pack, built from the @fontsource sheets by
 *  cjk-fonts.js (`cjkFontsPlugin`) — see cjk-font-packs.js and $lib/cjkFonts. */
declare module 'virtual:cjk-fonts/*' {
	const pack: import('../cjk-font-packs.js').CjkPack;
	export default pack;
}
