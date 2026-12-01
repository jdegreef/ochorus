/**
 * The home hero's words, shaped for setting (HomeIntro, homepage beauty #13
 * and #17). Pure, so the rules are tested once rather than eyeballed in
 * fourteen languages.
 */

/** Where a headline's sense breaks: a comma in any of the site's scripts, or
 *  a spaced dash (Russian sets the title as "… книги — бесплатно …"). */
const BREAK = /(?<=[,،፣、，])\s*|\s+(?=[—–]\s)/u;

/**
 * The hero title as the lines it should break into: the part up to and
 * including its first comma, then the rest — "Classic Christian books," /
 * "free to read in your language". A title with no break point, or one whose
 * first part would be a single short word, stays one line.
 */
export function heroTitleLines(title: string): string[] {
	const m = BREAK.exec(title);
	if (!m || m.index === 0) return [title];
	const head = title.slice(0, m.index).trim();
	const tail = title.slice(m.index + m[0].length).trim();
	if (!tail || head.length < 6) return [title];
	return [head, tail];
}

export type LedgerRow = { n: string; label: string };

/**
 * The counts line ("{books} books · {sermons} sermons · {languages}
 * languages") as ledger rows — each number over its word. Null when the
 * wording can't be cut that way: a segment that is not exactly one
 * placeholder and a label on ONE side of it (Japanese "本{books}冊", Korean
 * "책 {books}권" wrap the number), so that language keeps the plain line.
 */
export function countsLedger(template: string, values: Record<string, string>): LedgerRow[] | null {
	const segments = template.split(/\s*·\s*/);
	const rows: LedgerRow[] = [];
	for (const seg of segments) {
		const m = /^(.*?)\{(\w+)\}(.*)$/su.exec(seg);
		if (!m || !(m[2] in values)) return null;
		const before = m[1].trim();
		const after = m[3].trim();
		if (before && after) return null;
		// Arabic and Russian name the thing first, with a colon: "الكتب: {books}".
		const label = (before || after).replace(/[:：]$/u, '').trim();
		if (!label || /\{\w+\}/.test(label)) return null;
		rows.push({ n: values[m[2]], label });
	}
	return rows.length ? rows : null;
}
