import { flushSync } from 'svelte';
import { afterEach, describe, expect, it } from 'vitest';
import { phonePager } from './phonePager.svelte';

const list = Array.from({ length: 65 }, (_, i) => i);
const at = (id: string) => ({ near: 3, far: 41, last: 64 })[id];
let stop: (() => void) | undefined;

function setup(hash = '') {
	location.hash = hash;
	document.body.innerHTML =
		'<a href="#far">far</a><a href="#near">near</a><a href="#last">last</a>';
	let p!: ReturnType<typeof phonePager<number>>;
	stop = $effect.root(() => {
		p = phonePager(
			() => list,
			() => 'k',
			{ at }
		);
	});
	flushSync();
	return p;
}
const tap = (id: string) => document.querySelector<HTMLElement>(`a[href="#${id}"]`)!.click();

afterEach(() => {
	stop?.();
	location.hash = '';
});

describe('phonePager', () => {
	it('shows the first page and offers the rest', () => {
		const p = setup();
		expect([p.later(19), p.later(20)]).toEqual([false, true]);
		p.pages.more();
		expect([p.later(39), p.later(40)]).toEqual([false, true]);
	});

	it('shows the list as far as a jump link reaches', () => {
		const p = setup();
		tap('near');
		expect(p.later(20)).toBe(true);
		tap('far');
		expect([p.later(41), p.later(60)]).toEqual([false, true]);
		tap('last');
		expect(p.pages.remaining).toBe(0);
	});

	it('takes a malformed fragment as no target', () => {
		expect(setup('50%').later(20)).toBe(true);
	});

	it('shows the list as far as the fragment in the address', () => {
		expect(setup('far').later(41)).toBe(false);
	});
});
