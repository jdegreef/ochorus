import { browser } from '$app/environment';
import { getLang } from './lang.svelte';
import { storageHealth } from './storageHealth.svelte';
import { defaultTradition, TRADITIONS, type Tradition } from './liturgical';

/**
 * The reader's church calendar ($lib/liturgical `Tradition`): the one their
 * language's readers mostly keep, unless they chose another in Settings. One
 * choice for the device, kept apart from the language so a Russian reader who
 * keeps the Western calendar (or an Arabic-reading Copt who keeps 7 January)
 * says so once.
 */
export type CalendarChoice = Tradition | 'auto';

const KEY = 'ochorus:church-calendar';

export const CALENDAR_LABEL_KEY: Record<CalendarChoice, string> = {
	auto: 'settings.calendarAuto',
	western: 'settings.calendarWestern',
	orthodox: 'settings.calendarOrthodox',
	ukrainian: 'settings.calendarUkrainian',
	ethiopian: 'settings.calendarEthiopian'
};

export const CALENDAR_CHOICES: readonly CalendarChoice[] = ['auto', ...TRADITIONS];

export function normalizeCalendar(v: string | null | undefined): CalendarChoice {
	return (CALENDAR_CHOICES as readonly string[]).includes(v ?? '') ? (v as CalendarChoice) : 'auto';
}

/** The calendar `choice` keeps for a reader of `lang`. */
export const resolveTradition = (choice: CalendarChoice, lang: string): Tradition =>
	choice === 'auto' ? defaultTradition(lang) : choice;

class ChurchCalendarPref {
	choice = $state<CalendarChoice>('auto');

	constructor() {
		if (!browser) return;
		try {
			this.choice = normalizeCalendar(localStorage.getItem(KEY));
		} catch {
			/* storage blocked: the language's own calendar */
		}
	}

	/** The calendar in force for the page's language. */
	get tradition(): Tradition {
		return resolveTradition(this.choice, getLang());
	}

	set(v: CalendarChoice) {
		this.choice = v;
		if (!browser) return;
		try {
			if (v === 'auto') localStorage.removeItem(KEY);
			else localStorage.setItem(KEY, v);
		} catch {
			storageHealth.fail();
		}
		// The Church-year palette follows the season, which may have moved.
		void import('./palette.svelte').then((m) => m.palette.init());
	}
}

export const churchCalendar = new ChurchCalendarPref();
