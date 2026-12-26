/**
 * Today's date in words: "Saturday, December 26" in the page's language.
 *
 * Luganda is written out here because browsers carry no Luganda date names:
 * asked for `lg`, Chrome quietly answers in the device's language, so a page
 * in Luganda was headed with an English date. The spellings are the ones the
 * site's own Luganda text uses (Ssande, Bbalaza, Janwali), and the order is
 * CLDR's for the language.
 */
const LG_DAYS = [
	'Ssande',
	'Bbalaza',
	'Lwakubiri',
	'Lwakusatu',
	'Lwakuna',
	'Lwakutaano',
	'Lwamukaaga'
];
const LG_MONTHS = [
	'Janwali',
	'Febwali',
	'Marisi',
	'Apuli',
	'Maayi',
	'Juuni',
	'Julaayi',
	'Agusito',
	'Sebuttemba',
	'Okitobba',
	'Novemba',
	'Desemba'
];

/** "December 26", in the reader's local time. */
export function dayAndMonth(date: Date, lang: string): string {
	if (lang === 'lg') return `${LG_MONTHS[date.getMonth()]} ${date.getDate()}`;
	return date.toLocaleDateString(lang, { day: 'numeric', month: 'long' });
}

/** "Saturday, December 26", in the reader's local time. */
export function longDate(date: Date, lang: string): string {
	if (lang === 'lg') return `${LG_DAYS[date.getDay()]}, ${dayAndMonth(date, lang)}`;
	return date.toLocaleDateString(lang, { weekday: 'long', day: 'numeric', month: 'long' });
}
