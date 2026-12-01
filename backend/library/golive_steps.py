"""The go-live steps that happen OUTSIDE the app, per language.

Readiness (`readiness.py`) answers "is the content there". It can't answer the
rest of a launch, because those steps live in other people's dashboards: the
edge rule, Search Console, a native reader for the post-launch review, telling
readers. They used to live in a chat thread or someone's head. Here each one is
a row the language page shows, with where to do it, ticked by hand.

A tick is an `AdminAction` row (the language-settings action, target
`language:<code>`, detail `{"golive_step": <id>, "done": <bool>}`), so the
activity log already says who ticked what and when, and no table is needed.
The latest row per step wins, so unticking is just another row.

None of these gate `go_live`: they are the founder's checklist, not a bar the
content must clear, and several (the edge rule) can only be done after launch.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Step:
    id: str
    title: str
    why: str
    where: str
    #: Text to copy, with ``{code}`` filled in for the language. Optional.
    copy: str = ""


# The edge rule's per-locale path list, as `docs/seo-edge-rules.md` rule 1 has
# it for every other locale. The API image can't read docs/, so the list lives
# here too; `tests_golive_steps` keeps it matched to the doc.
EDGE_RULE_PATHS = (
    "advent",
    "articles",
    "authors",
    "bible",
    "for",
    "gift",
    "glossary",
    "new",
    "new-testament-in-a-year",
    "open-word-bible",
    "originals",
    "quotes",
    "rss",
    "scripture",
    "series",
    "teens",
    "young-readers",
)

STEPS: tuple[Step, ...] = (
    Step(
        id="edge-rule",
        title="Add this language to the no-slash redirect rule",
        why=(
            "The edge rule 301s /{code}/books → /{code}/books/ for crawlers. There is no "
            "Cloudflare zone for ochorus.com yet (DNS is at GoDaddy), so today this means "
            "adding the paths below to rule 1 in docs/seo-edge-rules.md. Paste the rule "
            "in Cloudflare only once the zone exists (section 0 of that doc)."
        ),
        where="docs/seo-edge-rules.md, rule 1 (and Cloudflare → Rules → Redirect Rules once the zone exists)",
        copy=" ".join(f'"/{{code}}/{p}"' for p in EDGE_RULE_PATHS),
    ),
    Step(
        id="search-console",
        title="Resubmit the sitemap in Google Search Console",
        why="Google finds the new /{code}/ pages days sooner when it is told the sitemap changed.",
        where="Search Console → ochorus.com → Sitemaps → resubmit sitemap.xml",
        copy="https://ochorus.com/sitemap.xml",
    ),
    Step(
        id="native-reviewer",
        title="Line up a native reader for the post-launch review",
        why=(
            "Translations launch unreviewed and are approved later through the review "
            "queue. Someone fluent has to be asked, and asking takes time."
        ),
        where="Admin → Team, then grant them review access for this language",
    ),
    Step(
        id="announce",
        title="Tell readers it is live",
        why="A broadcast or a post in the language's own words is how readers who need it hear.",
        where="Admin → Email → Broadcasts, or the channels you use for this language",
    ),
)

_BY_ID = {s.id: s for s in STEPS}


def by_id(step_id: str) -> Step | None:
    return _BY_ID.get(step_id)


def target_for(code: str) -> str:
    return f"language:{code}"


def ticks(code: str) -> dict[str, dict]:
    """The latest tick per step for one language: {id: {"done", "by", "at"}}."""
    from .models import AdminAction

    out: dict[str, dict] = {}
    rows = AdminAction.objects.filter(
        action=AdminAction.Action.LANGUAGE_SETTINGS, target=target_for(code)
    ).order_by("-at", "-id")
    for row in rows.values("detail", "actor", "at"):
        detail = row["detail"] or {}
        sid = detail.get("golive_step")
        if sid in _BY_ID and sid not in out:
            out[sid] = {
                "done": bool(detail.get("done")),
                "by": row["actor"],
                "at": row["at"],
            }
    return out


def report(code: str) -> list[dict]:
    """Every step for ``code`` with its tick, in the order they are done."""
    state = ticks(code)
    out = []
    for s in STEPS:
        tick = state.get(s.id) or {"done": False, "by": "", "at": None}
        out.append(
            {
                "id": s.id,
                "title": s.title,
                "why": s.why.replace("{code}", code),
                "where": s.where,
                "copy": s.copy.replace("{code}", code),
                **tick,
            }
        )
    return out
