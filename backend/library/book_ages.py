"""The reading age each young-reader book is written for.

A series carries its own ages (``Series.min_age`` / ``max_age``); a book on
the Young Readers hub outside a series — a children's retelling, an old
children's classic — had none, so the hub's "How old is your reader?" buttons
could only narrow the series. This is that age for the books, keyed by slug
and the same in every language (a translation is the same book for the same
child). ``serializers.book_ages`` reads it after the series' own range and
before the audience's default, so the book page's "Ages 6–10" and the hub's
age buttons agree; a book in neither shows at every age.

Set 2026-11-28 from the texts themselves: the retold classics run 3,000-3,700
words in ~12-word sentences, a read-aloud for 6 to 10; the "A Life" stories are
longer (4,200-4,500 words) and sit beside Brave for God's 8-12 lives.
"""

from __future__ import annotations

#: slug -> (min_age, max_age)
BOOK_AGES: dict[str, tuple[int, int]] = {
    # Retold classics, read aloud.
    "pilgrims-progress-children": (6, 10),
    "talks-to-the-farmer-children": (6, 10),
    "the-life-of-trust-children": (6, 10),
    "a-retrospect-children": (6, 10),
    "amanda-smith-autobiography-children": (6, 10),
    "the-practice-of-the-presence-of-god-children": (6, 10),
    "hide-it-post-it-say-it-children": (6, 10),
    # The "A Life" stories: longer, for a reader who can go alone.
    "samuel-ajayi-crowther-a-life-children": (8, 12),
    "mary-slessor-a-life-children": (8, 12),
    "pandita-ramabai-a-life-children": (8, 12),
    "john-hyde-a-life-children": (8, 12),
    "corrie-ten-boom-a-life-children": (8, 12),
    "c-s-lewis-a-life-children": (8, 12),
    "elisabeth-elliot-a-life-children": (8, 12),
    "amy-carmichael-a-life-children": (8, 12),
    "david-livingstone-a-life-children": (8, 12),
    "c-t-studd-a-life-children": (8, 12),
    # Old children's classics.
    "divine-songs-for-children": (4, 8),
    "pilgrims-progress-words-of-one-syllable": (5, 8),
    "hurlbuts-life-of-christ": (8, 12),
    "the-princess-and-the-goblin": (8, 12),
    "at-the-back-of-the-north-wind": (8, 12),
}
