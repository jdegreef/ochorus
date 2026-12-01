# Translation-worker recipe: Email

Part of the `translation-worker` skill (`../SKILL.md`). Read the protocol there first; this file is step 5's how-to for one job of this type.

### `email` — a campaign email's AI draft (no PR)

Filed from the admin email designer's "Draft with AI". A broadcast lives only in
the production database, which this session can't reach — so unlike every other
type, **nothing ships through the repo**: the draft goes back as a comment on the
issue, and the admin pulls it in and approves it there
(`backend/emails/translation_jobs.py`).

1. Claim the issue (`in-progress` label) as usual. Save the issue body to a file.
2. Its JSON block holds `subject`, `preheader` and `texts` — the only words to
   translate (the layout, works and links stay on the server). Translate them
   in-session into the target language with that language's glossary and
   register (`library.translation.system_prompt` holds both; the same rules as
   a book). Keep every merge tag in braces (`{first_name}`, `{name}`,
   `{plan_day}`, `{next}`, …) exactly as written — after a `|` inside one,
   translate only the fallback words — keep the strings in order and the same
   count, keep the subject short.
3. Write your answer to a file as `{"subject": ..., "preheader": ..., "texts": [...]}`
   and run `cd backend && uv run python manage.py translate_email_job <issue file>
   --answer <answer file>`. It checks the answer the way the server will and
   prints the comment. A refusal names what's wrong — fix the answer, don't
   hand-edit the printed JSON.
4. Post the printed text as a comment on the issue **exactly as printed** (it
   starts with `<!-- ochorus:email-translation -->`), remove `in-progress`, and
   close the issue. Post it as the repo's account: the server ignores replies
   from anyone who isn't the repo's owner, a member or a collaborator. No branch, no PR, no review notes file.

The admin sees the draft in the email designer, edits it if needed, and must
press Approve before the email can be sent — never approve or describe it as
reviewed yourself.

All types follow the proven in-session pipeline (no API key — the session is
the translator); they differ only in the source shape and the delivery vehicle.
Read `translate-book` (protocol, glossary, failure modes) and `ship-content-fix`
+ `deploy` (delivery) first.
