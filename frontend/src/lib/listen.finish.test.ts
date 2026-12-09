import { describe, it, expect, vi, afterEach } from 'vitest';

// Listen is switched off site-wide (`$lib/listenFlag`); these tests keep the
// engine itself working so turning it back on is one line.
vi.mock('./listenFlag', () => ({ LISTEN_ENABLED: true }));

/**
 * The `onFinish` hook drives audiobook roll-over: it must fire exactly once when
 * playback runs off the end on its own, and never on a user stop. Verified with
 * a fake speech engine installed BEFORE the store module loads (its `supported`
 * flag is read at construction), whose `speak` records the utterance without
 * ending it — so the test advances paragraph-by-paragraph by hand.
 */

class FakeUtterance {
	text: string;
	rate = 1;
	lang = '';
	voice: unknown = null;
	onend: ((e: Event) => void) | null = null;
	onerror: ((e: Event) => void) | null = null;
	constructor(text: string) {
		this.text = text;
	}
}

function makeSynth() {
	const state: { last: FakeUtterance | null } = { last: null };
	return {
		state,
		getVoices: () => [
			{ name: 'Test EN', lang: 'en-US', localService: true, default: true, voiceURI: 'test-en' }
		],
		speak(u: FakeUtterance) {
			state.last = u; // hold it; the test ends it explicitly
		},
		cancel() {},
		resume() {},
		pause() {},
		addEventListener() {},
		removeEventListener() {}
	};
}

async function freshListen() {
	vi.resetModules();
	const synth = makeSynth();
	vi.stubGlobal('speechSynthesis', synth);
	vi.stubGlobal('SpeechSynthesisUtterance', FakeUtterance);
	const mod = await import('./listen.svelte');
	return { listen: mod.listen, synth };
}

/** Fire the pending utterance's onend — advances to the next paragraph. */
function endParagraph(synth: ReturnType<typeof makeSynth>) {
	synth.state.last?.onend?.(new Event('end'));
}

describe('listen onFinish (audiobook roll-over hook)', () => {
	afterEach(() => vi.unstubAllGlobals());

	it('fires onFinish once when playback runs off the end', async () => {
		const { listen, synth } = await freshListen();
		const cb = vi.fn();
		listen.start(['one', 'two', 'three'], 0, { onFinish: cb });
		expect(listen.status).toBe('playing');
		endParagraph(synth); // -> two
		endParagraph(synth); // -> three
		expect(cb).not.toHaveBeenCalled();
		endParagraph(synth); // -> past the end
		expect(cb).toHaveBeenCalledTimes(1);
		expect(listen.status).toBe('idle');
	});

	it('does not fire onFinish on a user stop mid-chapter', async () => {
		const { listen, synth } = await freshListen();
		const cb = vi.fn();
		listen.start(['a', 'b', 'c', 'd'], 0, { onFinish: cb });
		endParagraph(synth); // -> b
		listen.stop();
		expect(cb).not.toHaveBeenCalled();
		expect(listen.status).toBe('idle');
	});

	it('does not carry a finish callback from a stopped run into the next', async () => {
		const { listen, synth } = await freshListen();
		const first = vi.fn();
		listen.start(['a', 'b'], 0, { onFinish: first });
		listen.stop(); // retires `first`
		// A second run with no callback must not resurrect the first one.
		listen.start(['x', 'y'], 0, {});
		endParagraph(synth); // -> y
		endParagraph(synth); // -> past the end
		expect(first).not.toHaveBeenCalled();
		expect(listen.status).toBe('idle');
	});

	it('fires onAdvance with each paragraph index as the audio reaches it', async () => {
		const { listen, synth } = await freshListen();
		const seen: number[] = [];
		listen.start(['a', 'b', 'c'], 1, { onAdvance: (i) => seen.push(i) });
		expect(seen).toEqual([1]); // started at index 1
		endParagraph(synth); // -> 2
		expect(seen).toEqual([1, 2]);
		endParagraph(synth); // past the end — no advance for a non-existent paragraph
		expect(seen).toEqual([1, 2]);
	});

	it('does not fire onAdvance after a user stop', async () => {
		const { listen } = await freshListen();
		const seen: number[] = [];
		listen.start(['a', 'b', 'c'], 0, { onAdvance: (i) => seen.push(i) });
		listen.stop();
		expect(seen).toEqual([0]); // only the paragraph that had begun before stop
	});
});

describe('listen gentle speed (children’s editions)', () => {
	afterEach(() => {
		vi.unstubAllGlobals();
		localStorage.clear();
	});

	it('reads a children’s edition a little slower until the listener picks a speed', async () => {
		localStorage.clear();
		const { listen, synth } = await freshListen();
		listen.start(['One.'], 0, { defaultRate: 0.9 });
		expect(listen.rate).toBe(0.9);
		expect(synth.state.last?.rate).toBe(0.9);
		listen.start(['One.'], 0);
		expect(listen.rate).toBe(1);
	});

	it('never overrides a speed the listener chose, nor saves the gentle one as theirs', async () => {
		localStorage.clear();
		const { listen } = await freshListen();
		listen.start(['One.'], 0, { defaultRate: 0.9 });
		listen.setVoice('test-en');
		expect(JSON.parse(localStorage.getItem('ochorus:listen') || '{}').rate).toBeUndefined();
		listen.setRate(1.5);
		listen.start(['One.'], 0, { defaultRate: 0.9 });
		expect(listen.rate).toBe(1.5);
	});

	it('syncs the listener’s own speed, and takes the account’s plain 1 without calling it chosen', async () => {
		localStorage.clear();
		const { listen } = await freshListen();
		listen.applySyncedRate(1);
		listen.start(['One.'], 0, { defaultRate: 0.9 });
		expect(listen.rate).toBe(0.9);
		expect(listen.ownRate).toBe(1); // what the account sync sends
		listen.stop();
		expect(listen.rate).toBe(1); // Settings shows plain speed again
		listen.applySyncedRate(1.25);
		expect(listen.ownRate).toBe(1.25);
	});

	it('does not count an old saved plain speed as chosen', async () => {
		localStorage.setItem('ochorus:listen', JSON.stringify({ rate: 1, voiceURI: 'test-en' }));
		const { listen } = await freshListen();
		listen.start(['One.'], 0, { defaultRate: 0.9 });
		expect(listen.rate).toBe(0.9);
	});
});
