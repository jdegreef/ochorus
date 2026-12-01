import { editionBase } from './edition';
import type { NEW_FAITH_LOCALES } from './newFaithLocales';

type NewFaithLocale = (typeof NEW_FAITH_LOCALES)[number];

/**
 * What /gift needs to know about New to the Faith (/new/): which books are the
 * page's first books, and the line that leads a gift of one back to the page.
 * Its own module so neither the menus ($lib/newFaithLocales, on every page) nor
 * /gift carry more of the page than that.
 */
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

/** /gift's way back to the page, in each language it is written in. Shown on
 *  any gift of a first book, wherever it was sent from: whoever is given one
 *  of these may well be starting out. */
export const NEW_FAITH_RETURN: Record<NewFaithLocale, string> = {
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
