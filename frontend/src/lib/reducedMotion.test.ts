/**
 * Reduced-motion guards (beauty review #68).
 *
 * A reader who asks their OS for less motion gets it from two places, and a new
 * animation can slip past both without anyone noticing on a normal machine:
 *
 * 1. app.css's kill switch: under `prefers-reduced-motion: reduce` every CSS
 *    animation and transition is cut to 0.01ms. That covers keyframes, CSS
 *    transitions and Svelte's own transitions (they run as CSS animations),
 *    so it must stay.
 *
 * 2. Motion the CSS cannot reach. A `behavior` passed to scrollTo /
 *    scrollBy / scrollIntoView overrides `scroll-behavior`, and the Web
 *    Animations API (`el.animate(...)`) ignores the kill switch. Those must ask
 *    `scrollBehavior()` / `prefersReducedMotion()` (`$lib/reading`) first.
 *
 * Admin is exempt: it is a tool, not a reading surface.
 */
import { describe, expect, it } from 'vitest';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { ADMIN_ROUTE_DIRS } from './adminRoutes';

const SRC = join(process.cwd(), 'src');

function sourceFiles(dir: string, out: string[] = []): string[] {
	for (const name of readdirSync(dir)) {
		const path = join(dir, name);
		if (statSync(path).isDirectory()) {
			if (name === 'paraglide' || name === 'node_modules' || ADMIN_ROUTE_DIRS.includes(name) || name === 'admin') continue;
			sourceFiles(path, out);
		} else if (/\.(svelte|ts)$/.test(name) && !/\.test\.ts$/.test(name)) {
			out.push(path);
		}
	}
	return out;
}

const files = sourceFiles(SRC).map((path) => ({
	path: relative(SRC, path),
	text: readFileSync(path, 'utf8')
}));

describe('reduced motion', () => {
	it('app.css keeps the kill switch for animations and transitions', () => {
		const css = readFileSync(join(SRC, 'app.css'), 'utf8');
		const block = css.match(/@media \(prefers-reduced-motion: reduce\) \{\s*\*,[\s\S]*?\n\}/);
		expect(block, 'the global reduce-motion rule is missing from app.css').toBeTruthy();
		expect(block![0]).toContain('animation-duration: 0.01ms !important');
		expect(block![0]).toContain('transition-duration: 0.01ms !important');
		expect(block![0]).toContain('scroll-behavior: auto !important');
	});

	it("no scroll the app starts hard-codes behavior: 'smooth'", () => {
		const offenders = files
			.filter((f) => /behavior:\s*['"]smooth['"]/.test(f.text))
			.map((f) => f.path);
		// Use `behavior: scrollBehavior()` from $lib/reading instead.
		expect(offenders).toEqual([]);
	});

	it('every Web Animations call checks the reader’s motion setting', () => {
		const offenders = files
			.filter((f) => /\.animate\(/.test(f.text) && !/prefersReducedMotion|reduced-motion/.test(f.text))
			.map((f) => f.path);
		expect(offenders).toEqual([]);
	});
});
