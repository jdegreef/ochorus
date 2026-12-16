import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest';

// The app's side, with the Capacitor plugins stood in for: what each platform
// function asks of the phone.
const m = vi.hoisted(() => ({
	backButton: undefined as undefined | ((e: { canGoBack: boolean }) => void),
	urlOpen: undefined as undefined | ((e: { url: string }) => void),
	launchUrl: 'https://ochorus.com/books/humility/3/' as string | undefined,
	widgetSet: vi.fn(),
	share: vi.fn(),
	writeFile: vi.fn(),
	fs: {
		readFile: vi.fn(),
		downloadFile: vi.fn(),
		mkdir: vi.fn(),
		deleteFile: vi.fn(),
		rename: vi.fn(),
		getUri: vi.fn(),
		stat: vi.fn()
	},
	browserOpen: vi.fn(),
	prefs: { get: vi.fn(), set: vi.fn(), remove: vi.fn() },
	exitApp: vi.fn(),
	setStyle: vi.fn(),
	setBackgroundColor: vi.fn(),
	// Never reset: the splash is hidden on a frame, which can land at any point.
	hide: vi.fn(() => Promise.resolve()),
	social: { initialize: vi.fn(), login: vi.fn() },
	platform: 'ios'
}));

vi.mock('@capacitor/share', () => ({ Share: { share: m.share } }));
vi.mock('@capacitor/filesystem', () => ({
	Directory: { Cache: 'CACHE', LibraryNoCloud: 'LIBRARY_NO_CLOUD' },
	Encoding: { UTF8: 'utf8' },
	Filesystem: { writeFile: m.writeFile, ...m.fs }
}));
vi.mock('@capacitor/preferences', () => ({ Preferences: m.prefs }));
vi.mock('@capacitor/browser', () => ({ Browser: { open: m.browserOpen } }));
vi.mock('@capacitor/app', () => ({
	App: {
		addListener: vi.fn((event: string, fn: never) => {
			if (event === 'backButton') m.backButton = fn;
			if (event === 'appUrlOpen') m.urlOpen = fn;
			return Promise.resolve({ remove: vi.fn() });
		}),
		getLaunchUrl: () => Promise.resolve(m.launchUrl ? { url: m.launchUrl } : undefined),
		exitApp: m.exitApp
	}
}));
vi.mock('@capacitor/status-bar', () => ({
	Style: { Dark: 'DARK', Light: 'LIGHT' },
	StatusBar: { setStyle: m.setStyle, setBackgroundColor: m.setBackgroundColor }
}));
vi.mock('@capgo/capacitor-social-login', () => ({ SocialLogin: m.social }));
vi.mock('@capacitor/splash-screen', () => ({ SplashScreen: { hide: m.hide } }));
vi.mock('@capacitor/core', () => ({
	registerPlugin: (name: string) => (name === 'OchorusWidgets' ? { setSnapshot: m.widgetSet } : {}),
	Capacitor: {
		getPlatform: () => m.platform,
		convertFileSrc: (uri: string) => uri.replace('file://', 'capacitor://localhost/_capacitor_file_')
	}
}));

import { backStack } from './back';
import {
	googleIdToken,
	offlineDelete,
	offlineFileBase,
	offlineReadText,
	offlineSaveFile,
	offlineWriteText,
	openExternal,
	prefsGet,
	prefsRemove,
	prefsSet,
	setStatusBar,
	setWidgetSnapshot,
	share,
	shareFile,
	startAppShell
} from './native';

beforeEach(() => {
	for (const f of [m.share, m.writeFile, m.browserOpen, m.exitApp, m.setStyle, m.setBackgroundColor]) {
		f.mockReset();
	}
	m.platform = 'ios';
	for (const f of Object.values(m.fs)) f.mockReset().mockResolvedValue({});
});

describe('native share', () => {
	it('opens the share sheet', async () => {
		m.share.mockResolvedValue({});
		expect(await share({ title: 'T', url: 'https://ochorus.com/x/' })).toBe('shared');
		expect(m.share).toHaveBeenCalledWith({ title: 'T', url: 'https://ochorus.com/x/' });
	});
	it('reads a dismissed sheet as aborted, anything else as unavailable', async () => {
		m.share.mockRejectedValue(new Error('Share canceled'));
		expect(await share({ url: 'u' })).toBe('aborted');
		m.share.mockRejectedValue(new Error('boom'));
		expect(await share({ url: 'u' })).toBe('unavailable');
	});
});

describe('native shareFile', () => {
	it('writes the file to the cache, then shares it by path', async () => {
		m.writeFile.mockResolvedValue({ uri: 'file:///cache/card.png' });
		m.share.mockResolvedValue({});
		const blob = new Blob(['png'], { type: 'image/png' });
		expect(await shareFile(blob, 'card.png', 'a quote')).toBe('shared');
		expect(m.writeFile).toHaveBeenCalledWith({ path: 'card.png', data: btoa('png'), directory: 'CACHE' });
		expect(m.share).toHaveBeenCalledWith({ files: ['file:///cache/card.png'], text: 'a quote' });
	});
	it('is unavailable when the file cannot be written', async () => {
		m.writeFile.mockRejectedValue(new Error('disk'));
		expect(await shareFile(new Blob(['x']), 'c.png', '')).toBe('unavailable');
		expect(m.share).not.toHaveBeenCalled();
	});
});

describe('native offline files', () => {
	const NC = 'LIBRARY_NO_CLOUD';
	it('reads and writes texts under offline/, kept out of iCloud backups', async () => {
		m.writeFile.mockResolvedValue({ uri: 'x' });
		expect(await offlineWriteText('api/k.json', '{"a":1}')).toBe(true);
		expect(m.writeFile).toHaveBeenCalledWith({
			path: 'offline/api/k.json',
			data: '{"a":1}',
			directory: NC,
			encoding: 'utf8',
			recursive: true
		});
		m.fs.readFile.mockResolvedValue({ data: '{"a":1}' });
		expect(await offlineReadText('api/k.json')).toBe('{"a":1}');
		expect(m.fs.readFile).toHaveBeenCalledWith({ path: 'offline/api/k.json', directory: NC, encoding: 'utf8' });
	});
	it('reads a missing file as null and a failed write as false', async () => {
		m.fs.readFile.mockRejectedValue(new Error('File does not exist'));
		expect(await offlineReadText('api/none.json')).toBeNull();
		m.writeFile.mockRejectedValue(new Error('disk full'));
		expect(await offlineWriteText('api/k.json', '')).toBe(false);
	});
	it('downloads an image natively into the cache, then moves it into place', async () => {
		expect(await offlineSaveFile('img/covers/a.webp', 'https://ochorus.com/covers/a.webp')).toBe(true);
		const [dl] = m.fs.downloadFile.mock.calls[0];
		expect(dl).toMatchObject({ url: 'https://ochorus.com/covers/a.webp', directory: 'CACHE', recursive: true });
		expect(m.fs.mkdir).toHaveBeenCalledWith({ path: 'offline/img/covers', directory: NC, recursive: true });
		expect(m.fs.rename).toHaveBeenCalledWith({
			from: dl.path,
			directory: 'CACHE',
			to: 'offline/img/covers/a.webp',
			toDirectory: NC
		});
	});
	it('makes each folder once, before many downloads into it at once', async () => {
		// Several downloads creating the same folder at once can fail on it.
		const files = ['a', 'b', 'c', 'd'].map((n) => `fonts/x-${n}.woff2`);
		await Promise.all(files.map((f) => offlineSaveFile(f, `https://ochorus.com/${f}`)));
		const made = m.fs.mkdir.mock.calls.map(([o]) => `${o.directory}:${o.path}`);
		expect(made.filter((d) => d === `${NC}:offline/fonts`)).toHaveLength(1);
		// (made already, by an earlier save, at most once a launch)
		expect(made.filter((d) => d === 'CACHE:offline-incoming').length).toBeLessThanOrEqual(1);
		const firstDownload = m.fs.downloadFile.mock.invocationCallOrder[0];
		expect(Math.max(...m.fs.mkdir.mock.invocationCallOrder)).toBeLessThan(firstDownload);
	});
	it('asks again for a folder it could not make', async () => {
		m.fs.mkdir.mockRejectedValueOnce(new Error('already exists')); // offline-incoming, say
		m.fs.mkdir.mockRejectedValueOnce(new Error('disk busy'));
		m.fs.stat.mockRejectedValue(new Error('no such folder'));
		await offlineSaveFile('retry/a.webp', 'https://ochorus.com/a.webp');
		await offlineSaveFile('retry/b.webp', 'https://ochorus.com/b.webp');
		const asked = m.fs.mkdir.mock.calls.filter(([o]) => o.path === 'offline/retry');
		expect(asked).toHaveLength(2);
	});
	it('puts back the file already there when the new one cannot take its place', async () => {
		// The same cover saved by another edition: a kept download still shows it.
		m.fs.rename
			.mockResolvedValueOnce({}) // set aside
			.mockRejectedValueOnce(new Error('move failed')) // the new one in
			.mockResolvedValueOnce({}); // put back
		expect(await offlineSaveFile('img/covers/a.webp', 'https://ochorus.com/covers/a.webp')).toBe(false);
		const dest = 'offline/img/covers/a.webp';
		expect(m.fs.rename).toHaveBeenNthCalledWith(1, { from: dest, to: `${dest}.old`, directory: NC });
		expect(m.fs.rename).toHaveBeenNthCalledWith(3, { from: `${dest}.old`, to: dest, directory: NC });
		expect(m.fs.deleteFile).not.toHaveBeenCalledWith({ path: dest, directory: NC });
	});
	it('reports a failed download and leaves nothing in the cache', async () => {
		m.fs.downloadFile.mockRejectedValue(new Error('offline'));
		expect(await offlineSaveFile('img/covers/a.webp', 'https://ochorus.com/covers/a.webp')).toBe(false);
		expect(m.fs.rename).not.toHaveBeenCalled();
		expect(m.fs.deleteFile).toHaveBeenLastCalledWith(expect.objectContaining({ directory: 'CACHE' }));
	});
	it('deletes each file, a missing one included', async () => {
		m.fs.deleteFile.mockRejectedValueOnce(new Error('gone'));
		await expect(offlineDelete(['api/a.json', 'img/covers/a.webp'])).resolves.toBeUndefined();
		expect(m.fs.deleteFile).toHaveBeenCalledWith({ path: 'offline/img/covers/a.webp', directory: NC });
	});
	it('serves the folder from the app’s own origin, resolved each time', async () => {
		m.fs.getUri.mockResolvedValue({ uri: 'file:///var/app/Library/NoCloud/offline/' });
		expect(await offlineFileBase()).toBe('capacitor://localhost/_capacitor_file_/var/app/Library/NoCloud/offline');
		m.fs.getUri.mockRejectedValue(new Error('no'));
		expect(await offlineFileBase()).toBeNull();
	});
});

describe('native key-value store (the sign-in session)', () => {
	it('reads, writes and removes through Preferences', async () => {
		m.prefs.get.mockResolvedValue({ value: 'v' });
		expect(await prefsGet('k')).toBe('v');
		expect(m.prefs.get).toHaveBeenCalledWith({ key: 'k' });
		m.prefs.get.mockResolvedValue({ value: null });
		expect(await prefsGet('k')).toBeNull();
		await prefsSet('k', 'v');
		expect(m.prefs.set).toHaveBeenCalledWith({ key: 'k', value: 'v' });
		await prefsRemove('k');
		expect(m.prefs.remove).toHaveBeenCalledWith({ key: 'k' });
	});
});

describe('native openExternal / setStatusBar', () => {
	it('opens the system browser', async () => {
		await openExternal('https://example.org/');
		expect(m.browserOpen).toHaveBeenCalledWith({ url: 'https://example.org/' });
	});
	it('styles the bar for the theme; colours it only on Android, in the nav’s colour', async () => {
		await setStatusBar('#16130f', true);
		expect(m.setStyle).toHaveBeenCalledWith({ style: 'DARK' });
		expect(m.setBackgroundColor).not.toHaveBeenCalled();
		m.platform = 'android';
		await setStatusBar('#faf6ef', false);
		expect(m.setStyle).toHaveBeenLastCalledWith({ style: 'LIGHT' });
		// No nav colour to read: the theme's ground.
		expect(m.setBackgroundColor).toHaveBeenLastCalledWith({ color: '#faf6ef' });
		document.documentElement.style.setProperty('--surface-2', '#f4eee3');
		await setStatusBar('#faf6ef', false);
		expect(m.setBackgroundColor).toHaveBeenLastCalledWith({ color: '#f4eee3' });
		document.documentElement.style.removeProperty('--surface-2');
	});
	it('never throws where the bar cannot be changed', async () => {
		m.platform = 'android';
		m.setBackgroundColor.mockRejectedValue(new Error('Not available on Android 15+'));
		await expect(setStatusBar('#faf6ef', false)).resolves.toBeUndefined();
	});
});

describe('native setWidgetSnapshot', () => {
	it('hands the JSON to the widgets plugin', async () => {
		m.widgetSet.mockResolvedValueOnce(undefined);
		expect(await setWidgetSnapshot('{"v":1}')).toBe(true);
		expect(m.widgetSet).toHaveBeenCalledWith({ json: '{"v":1}' });
	});

	it('is a "no" on a build without the plugin', async () => {
		m.widgetSet.mockRejectedValueOnce(new Error('"OchorusWidgets" plugin is not implemented on ios'));
		expect(await setWidgetSnapshot('{}')).toBe(false);
	});
});

describe('native googleIdToken', () => {
	const signedIn = (idToken: string | null) => ({
		provider: 'google',
		result: { responseType: 'online', idToken, accessToken: null, profile: {} }
	});
	const cancelled = Object.assign(new Error('The user canceled the sign-in flow.'), { code: 'USER_CANCELLED' });

	beforeEach(() => {
		m.social.initialize.mockReset().mockResolvedValue(undefined);
		m.social.login.mockReset().mockResolvedValue(signedIn('id-token'));
	});

	// Runs first: the plugin is set up once per launch, then reused.
	it('sets Google up once with the web client, then signs in with the nonce’s hash', async () => {
		expect(await googleIdToken('web.apps.googleusercontent.com', 'hash-1')).toEqual({ idToken: 'id-token' });
		expect(await googleIdToken('web.apps.googleusercontent.com', 'hash-2')).toEqual({ idToken: 'id-token' });
		expect(m.social.initialize).toHaveBeenCalledTimes(1);
		expect(m.social.initialize).toHaveBeenCalledWith({
			google: { webClientId: 'web.apps.googleusercontent.com', skipAuthOnlyAuthorizationAfterSignIn: true }
		});
		expect(m.social.login).toHaveBeenNthCalledWith(1, { provider: 'google', options: { nonce: 'hash-1' } });
		expect(m.social.login).toHaveBeenNthCalledWith(2, { provider: 'google', options: { nonce: 'hash-2' } });
	});

	it('tells a closed sheet from a failure', async () => {
		m.social.login.mockRejectedValue(cancelled);
		expect(await googleIdToken('w', 'h')).toBe('cancelled');
		m.social.login.mockRejectedValue(new Error('[28444] Developer console is not set up correctly'));
		expect(await googleIdToken('w', 'h')).toBe('failed');
		m.social.login.mockResolvedValue(signedIn(null));
		expect(await googleIdToken('w', 'h')).toBe('failed');
	});
});

describe('startAppShell', () => {
	const navigate = vi.fn();
	let root = false;
	let routerSaw: boolean[] = [];
	// Stands in for SvelteKit's router (on <html>, after <body>): notes whether
	// the shell claimed the click, then keeps jsdom from following the link.
	const routerSpy = (e: Event) => {
		routerSaw.push(e.defaultPrevented);
		e.preventDefault();
	};
	// Every navigation, in a plain list: the launch URL's lands as the shell
	// starts, before any test's mock state is its own.
	const navigated: string[] = [];
	const hooks = {
		navigate: (path: string) => {
			navigated.push(path);
			navigate(path);
		},
		isRoot: () => root,
		siteUrl: 'https://ochorus.com'
	};

	beforeAll(() => {
		startAppShell(hooks);
		startAppShell(hooks); // idempotent: one set of listeners, one splash hide
		document.documentElement.addEventListener('click', routerSpy);
	});

	afterEach(() => {
		document.body.innerHTML = '';
		navigate.mockReset();
		routerSaw = [];
		root = false;
		while (backStack.size) backStack.pop();
		vi.restoreAllMocks();
	});

	const tap = (html: string, init: MouseEventInit = {}) => {
		document.body.innerHTML = html;
		document.querySelector('a')!.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, ...init }));
	};

	it('opens the page a widget launched the app on, once per launch', () => {
		expect(navigated[0]).toBe('/books/humility/3/');
		expect(navigated.filter((p) => p === '/books/humility/3/')).toHaveLength(1);
		expect(sessionStorage.getItem('ochorus:launch-url')).toBe('https://ochorus.com/books/humility/3/');
	});

	it('opens a widget tap while running in the app, and ignores anything else', () => {
		m.urlOpen!({ url: 'https://ochorus.com/es/today/' });
		expect(navigate).toHaveBeenCalledWith('/es/today/');
		m.urlOpen!({ url: 'https://example.org/today/' });
		m.urlOpen!({ url: 'https://ochorus.com/feed.xml' });
		expect(navigate).toHaveBeenCalledTimes(1);
		// Noted, so a reload's getLaunchUrl (iOS: the last URL) does not follow it again.
		m.urlOpen!({ url: 'https://ochorus.com/today/' });
		expect(sessionStorage.getItem('ochorus:launch-url')).toBe('https://ochorus.com/today/');
		expect(navigate).toHaveBeenCalledTimes(2);
	});

	it('hides the splash once, on the first frame', async () => {
		await new Promise((r) => requestAnimationFrame(() => r(null)));
		expect(m.hide).toHaveBeenCalledTimes(1);
		expect(m.backButton).toBeTypeOf('function');
	});

	it('opens another origin in the system browser and keeps the router out', () => {
		tap('<a href="https://en.wikipedia.org/wiki/Prayer">w</a>');
		expect(m.browserOpen).toHaveBeenCalledTimes(1);
		expect(m.browserOpen).toHaveBeenCalledWith({ url: 'https://en.wikipedia.org/wiki/Prayer' });
		expect(routerSaw).toEqual([true]);
	});

	it('opens a website-only file, and a download, on the website', () => {
		tap('<a href="/feed.xml">feed</a>');
		expect(m.browserOpen).toHaveBeenLastCalledWith({ url: 'https://ochorus.com/feed.xml' });
		tap('<a href="/pdfs/humility.pdf" download>pdf</a>');
		expect(m.browserOpen).toHaveBeenLastCalledWith({ url: 'https://ochorus.com/pdfs/humility.pdf' });
	});

	it('routes an absolute ochorus.com page link inside the app', () => {
		tap('<a href="https://ochorus.com/books/humility/">h</a>');
		expect(navigate).toHaveBeenCalledWith('/books/humility/');
		expect(m.browserOpen).not.toHaveBeenCalled();
	});

	it('opens an app page asked for in a new tab here', () => {
		tap('<a href="/books/humility/" target="_blank">h</a>');
		expect(navigate).toHaveBeenCalledWith('/books/humility/');
		expect(routerSaw).toEqual([true]);
	});

	it('gives a data-sveltekit-reload link a full load', () => {
		const assign = vi.fn();
		vi.spyOn(window, 'location', 'get').mockReturnValue({ ...window.location, href: location.href, assign });
		tap('<div data-sveltekit-reload><a href="https://ochorus.com/ar/books/">ar</a></div>');
		expect(assign).toHaveBeenCalledWith('/ar/books/');
		expect(navigate).not.toHaveBeenCalled();
	});

	it('leaves in-app links, modified clicks and handled clicks alone', () => {
		tap('<a href="/books/">b</a>');
		tap('<a href="https://example.org/">x</a>', { metaKey: true });
		// A component that handled the click itself (Svelte delegates to the
		// app's root element, inside <body>).
		document.body.innerHTML = '<div id="root"><a href="https://example.org/">x</a></div>';
		document.getElementById('root')!.addEventListener('click', (e) => e.preventDefault());
		document.querySelector('a')!.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
		expect(m.browserOpen).not.toHaveBeenCalled();
		expect(navigate).not.toHaveBeenCalled();
	});

	it('Back closes the topmost open overlay first, one per press', () => {
		const sheet = vi.fn();
		const menuInSheet = vi.fn();
		backStack.push(sheet);
		backStack.push(menuInSheet);
		const back = vi.spyOn(history, 'back').mockImplementation(() => {});
		m.backButton!({ canGoBack: true });
		expect(menuInSheet).toHaveBeenCalledTimes(1);
		expect(sheet).not.toHaveBeenCalled();
		m.backButton!({ canGoBack: true });
		expect(sheet).toHaveBeenCalledTimes(1);
		expect(back).not.toHaveBeenCalled();
		m.backButton!({ canGoBack: true });
		expect(back).toHaveBeenCalledTimes(1);
	});

	it('Back goes back in history, and leaves the app at the root or with no history', () => {
		const back = vi.spyOn(history, 'back').mockImplementation(() => {});
		m.backButton!({ canGoBack: true });
		expect(back).toHaveBeenCalledTimes(1);
		m.backButton!({ canGoBack: false });
		expect(m.exitApp).toHaveBeenCalledTimes(1);
		root = true;
		m.backButton!({ canGoBack: true });
		expect(m.exitApp).toHaveBeenCalledTimes(2);
		expect(back).toHaveBeenCalledTimes(1);
	});
});
