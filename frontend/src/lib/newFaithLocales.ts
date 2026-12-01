import { editionBase } from './edition';

/**
 * The languages the New to the Faith page (/new/) is written in: one file each
 * in $lib/newFaithCopy (newFaith.test.ts checks the two lists agree), and the
 * little that other pages need to know about it. Kept light (no copy, no
 * helpers) so the menus ($lib/contentNav) and /gift can ask it without
 * pulling the page into theirs.
 */
export const NEW_FAITH_LOCALES = [
	'en',
	'es',
	'fr',
	'pt',
	'sw',
	'am',
	'lg',
	'ar',
	'hi',
	'ja',
	'ko',
	'vi',
	'ru',
	'uk'
] as const;

export const NEW_FAITH_PATH = '/new';

/** Whether the page exists in `locale` (no English fallback). */
export const newFaithIn = (locale: string): boolean =>
	(NEW_FAITH_LOCALES as readonly string[]).includes(locale);

/** "Three books to start with", in reading order; the first one the language
 *  has is also the page's "Your first book". */
export const LADDER = [
	'the-way-to-god',
	'all-of-grace',
	'how-to-succeed-in-the-christian-life'
] as const;

/** Whether `book` is one of the page's first books (a ladder book or a
 *  young-reader edition of one, $lib/edition), so a gift of it can lead back
 *  to /new. */
export const isFirstBook = (book: { slug: string; title: string }): boolean =>
	(LADDER as readonly string[]).includes(editionBase(book) ?? book.slug);

/** /gift's way back to the page, in each language it is written in. */
export const NEW_FAITH_RETURN: Record<(typeof NEW_FAITH_LOCALES)[number], string> = {
	en: 'New to the faith? Start here',
	es: '¿Nuevo en la fe? Empieza aquí',
	fr: 'Nouveau dans la foi ? Commencez ici',
	pt: 'Novo na fé? Comece aqui',
	sw: 'Mpya katika imani? Anza hapa',
	am: 'በእምነት አዲስ ነዎት? ከዚህ ይጀምሩ',
	lg: 'Oli muggya mu kukkiriza? Tandikira wano',
	ar: 'جديد في الإيمان؟ ابدأ من هنا',
	hi: 'विश्वास में नए हैं? यहाँ से शुरू करें',
	ja: '信仰の第一歩を踏み出した方へ。ここから始めましょう',
	ko: '이제 막 믿기 시작했나요? 여기서 시작하세요',
	vi: 'Mới tin Chúa? Hãy bắt đầu tại đây',
	ru: 'Недавно уверовали? Начните здесь',
	uk: 'Нещодавно увірували? Почніть тут'
};
