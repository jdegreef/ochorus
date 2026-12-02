/**
 * Generate branded Open Graph share images (1200×630 PNG) for the browse/list
 * pages and the topic/plan detail pages, which otherwise ship no og:image.
 *
 * Output: frontend/static/og/<name>.png — committed to the repo and served as
 * static assets (like the pre-rasterized book covers). This script is NOT part
 * of the build or CI; run it by hand when the card set or branding changes:
 *
 *     cd frontend && npm run og:pages
 *
 * The ground, palette and faces come from ./og-card.mjs, shared with
 * generate-sermon-og.mjs so every Ochorus share card reads as the same family.
 *
 * og:image text is English only (social scrapers rarely read localized cards);
 * the same image serves every locale of a page.
 */
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';

import {
	BACKGROUND,
	GOLD,
	HEIGHT,
	MUTED,
	PAPER,
	WIDTH,
	alpha,
	box,
	renderCard
} from './og-card.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const OUT_DIR = resolve(HERE, '../static/og');

/** One card: gold OCHORUS wordmark, big serif title, muted subtitle. */
function card(title, subtitle) {
	return {
		type: 'div',
		props: {
			style: {
				width: `${WIDTH}px`,
				height: `${HEIGHT}px`,
				display: 'flex',
				flexDirection: 'column',
				justifyContent: 'space-between',
				padding: '80px',
				boxSizing: 'border-box',
				background: BACKGROUND,
				fontFamily: 'sans'
			},
			children: [
				{
					type: 'div',
					props: {
						style: {
							fontSize: 34,
							letterSpacing: 6,
							color: GOLD,
							textTransform: 'uppercase'
						},
						children: 'Ochorus'
					}
				},
				{
					type: 'div',
					props: {
						style: { display: 'flex', flexDirection: 'column', gap: '20px' },
						children: [
							{
								type: 'div',
								props: {
									style: { fontFamily: 'serif', fontSize: 88, lineHeight: 1.05, color: PAPER },
									children: title
								}
							},
							{
								type: 'div',
								props: { style: { fontSize: 32, color: MUTED }, children: subtitle }
							}
						]
					}
				}
			]
		}
	};
}

async function render(name, title, subtitle) {
	await renderCard(card(title, subtitle), resolve(OUT_DIR, `${name}.png`));
	console.log(`  ✓ og/${name}.png  (${title})`);
}

// The fixed card set — one per browse section, plus a generic default that the
// topic/plan detail pages and any other image-less page fall back to.
const CARDS = [
	['default', 'Ochorus', 'Free public-domain Christian classics'],
	['books', 'The Library', 'Free public-domain Christian books'],
	['sermons', 'Sermons', 'Classic sermons, free to read'],
	['plans', 'Reading Plans', 'Guided journeys through the classics'],
	['topics', 'Topics', 'Browse the library by theme'],
	['biographies', 'Biographies', 'The lives behind the classics'],
	['quotes', 'Quotes, with sources', 'Traced to the book, chapter and paragraph'],
	['scripture', 'Scripture in the classics', 'Every Bible reference, and who preached it'],
	// The Bible hub (/bible/): the Open Word Bible's books in canonical order.
	['bible', 'The Bible', 'The Open Word Bible, Genesis to Revelation'],
	// The young-reader hubs (`AudienceHub` points at og/<hub path>.png).
	['young-readers', 'For Young Readers', 'Free Christian classics retold for children'],
	['teens', 'For Teens', 'Free Christian books for the teenage years']
];

for (const [name, title, subtitle] of CARDS) {
	await render(name, title, subtitle);
}

/** New to the Faith (/new/): the house card with the page's morning on it,
 *  a gold sun rising at the far side, the same drawing as the page's hero. */
function dawnCard(title, subtitle) {
	const ring = (size, a) =>
		box({
			position: 'absolute',
			right: `${150 - size / 2}px`,
			bottom: `${-size / 2 + 60}px`,
			width: `${size}px`,
			height: `${size}px`,
			borderRadius: '50%',
			border: `2px solid ${alpha(GOLD, a)}`
		});
	const plain = card(title, subtitle);
	return box({ ...plain.props.style, position: 'relative', overflow: 'hidden' }, [
		box({
			position: 'absolute',
			right: '30px',
			bottom: '-60px',
			width: '240px',
			height: '240px',
			borderRadius: '50%',
			background: alpha(GOLD, 0.5)
		}),
		ring(370, 0.4),
		ring(500, 0.22),
		...plain.props.children
	]);
}
await renderCard(
	dawnCard('Welcome. You’ve just begun.', 'New to the Faith: your first weeks with Jesus'),
	resolve(OUT_DIR, 'new.png')
);
console.log('  ✓ og/new.png  (New to the Faith)');
console.log(`Wrote ${CARDS.length + 1} cards to ${OUT_DIR}`);
