import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { DailyEntry } from '#lib/library-public.ts';

const m = vi.hoisted(() => ({ getDailyShelf: vi.fn(), lookupScripture: vi.fn() }));
vi.mock('#lib/library-public.ts', async (original) => ({
	...(await original<typeof import('#lib/library-public.ts')>()),
	getDailyShelf: m.getDailyShelf
}));
vi.mock('#lib/scripture.svelte.ts', () => ({ lookupScripture: m.lookupScripture }));

import { loadDayVerse } from './todayPicks';

const entry = (slug: string, excerpt: string, verse?: string | null): DailyEntry =>
	({
		book: { slug, language: 'es' },
		date: '12-02',
		requested: '12-02',
		label: '2 de diciembre',
		heading: '',
		excerpt,
		chapter: 12,
		paragraph: 0,
		...(verse === undefined ? {} : { verse })
	}) as unknown as DailyEntry;

const RVR = '«A Jehová he puesto siempre delante de mí; no seré conmovido» Salmos 16:8';
const OWB = 'He colocado al SEÑOR frente a mí en todo momento; nunca tropezaré.';
const day = new Date(2026, 11, 2);

describe('the day verse outside English', () => {
	beforeEach(() => vi.clearAllMocks());

	it("prints the OWB's words, not the devotional's older Bible", async () => {
		m.getDailyShelf.mockResolvedValue({
			readings: [entry('a', 'Prosa.', null), entry('b', RVR, OWB)]
		});
		const v = await loadDayVerse(day, 'es');
		expect(v).toEqual({ text: OWB, ref: 'Salmos 16:8 · OWB', lang: 'es' });
		expect(m.lookupScripture).not.toHaveBeenCalled();
	});

	it('skips a candidate the OWB has no words for, and never falls back to its quotation', async () => {
		m.getDailyShelf.mockResolvedValue({
			readings: [entry('a', 'Prosa.', null), entry('b', RVR, null)]
		});
		expect(await loadDayVerse(day, 'es')).toBeNull();
	});

	it("keeps the devotional's own quotation where the language has no OWB", async () => {
		m.getDailyShelf.mockResolvedValue({ readings: [entry('a', 'Prosa.'), entry('b', RVR)] });
		const v = await loadDayVerse(day, 'lg');
		expect(v?.text).toBe('A Jehová he puesto siempre delante de mí; no seré conmovido');
	});
});

describe('a verse that stands alone', () => {
	beforeEach(() => vi.clearAllMocks());
	const hit = (reference: string, text: string) => ({ reference, verses: [{ number: 1, text }] });

	it('passes over one that starts mid-sentence', async () => {
		m.getDailyShelf.mockResolvedValue({
			readings: [entry('a', '“x y” Matt 28:20'), entry('b', '“x y” Ps 16:8')]
		});
		m.lookupScripture.mockImplementation(async (ref: string) =>
			ref.startsWith('Matt')
				? hit('Matthew 28:20', 'and teach them to keep all I commanded.”')
				: hit('Psalm 16:8', 'I keep the LORD always before me.')
		);
		expect((await loadDayVerse(day, 'en'))?.ref).toBe('Psalm 16:8 · OWB');
	});

	it('still shows it when there is no other, without its stray quote mark', async () => {
		m.getDailyShelf.mockResolvedValue({ readings: [entry('a', '“x y” Matt 28:20')] });
		m.lookupScripture.mockResolvedValue(
			hit('Matthew 28:20', 'and teach them to keep all I commanded.”')
		);
		expect((await loadDayVerse(day, 'en'))?.text).toBe('and teach them to keep all I commanded.');
	});
});
