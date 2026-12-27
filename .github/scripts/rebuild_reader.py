"""Rebuild ochorus-web alone at one commit (.github/workflows/rebuild-reader.yml).

The API dispatches this when content changes in its database and the
prerendered reader has to catch up: a language launch, an import publish, a
review approval (library/golive.trigger_web_deploy). It passes the commit the
API runs. Under the deploy train that is also the reader's commit, so the build
finds the API serving exactly the content it checks out and its prebuild gate
passes at once. A build of main's tip could hold content the API hasn't
released yet, and would wait at that gate and then fail.

This doesn't use the web deploy hook, because Render 500s on a hook carrying
`ref=<sha>` (deploy_train.py has the story). It deploys through Render's REST
API with `commitId`, the way the train does.

Refuses, and fails the run, rather than deploy:
- a commit that isn't on main: a leaked dispatch token must not be able to
  ship an arbitrary branch to readers;
- a commit OLDER than the reader's last deploy: that would roll the reader back.

Known gap: "last deploy" means the last SUCCESSFUL one. A rebuild dispatched
while a train's web deploy is still building can queue the older commit behind
it. That build then waits at the content gate. It takes a content change inside
the train's few-minute window, and the next train corrects it.
"""

from __future__ import annotations

import os
import re
import sys
import urllib.error

from deploy_train import deploy, is_ancestor, last_deployed

SERVICE = "ochorus-web"


def check(commit: str, last: str | None) -> str | None:
    """Why `commit` must not be deployed, or None when it may."""
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        return f"`{commit}` is not a full commit SHA"
    if not is_ancestor(commit, "HEAD"):
        return f"`{commit[:8]}` is not on main"
    # No successful deploy on record leaves nothing to compare against, so the
    # rollback check can't run; deploy anyway (it's still a commit on main).
    if last and commit != last and is_ancestor(commit, last):
        return f"`{commit[:8]}` is older than the reader's `{last[:8]}`; that would roll it back"
    return None


def refusal(commit: str, service_id: str, api_key: str) -> str | None:
    """check() against what the reader is serving, as Render tells it."""
    try:
        return check(commit, last_deployed(service_id, api_key))
    except RuntimeError as e:
        return f"could not ask Render which commit it is serving ({e})"


def main() -> int:
    commit = os.environ.get("COMMIT", "").strip().lower()
    api_key = os.environ.get("RENDER_API_KEY", "").strip()
    service_id = os.environ.get("RENDER_SERVICE_ID_WEB", "").strip()
    failed = True
    if not (api_key and service_id):
        text = "Not configured: RENDER_API_KEY and RENDER_SERVICE_ID_WEB are both needed."
    elif why := refusal(commit, service_id, api_key):
        text = f"Not rebuilding {SERVICE}: {why}."
    elif os.environ.get("DRY_RUN"):
        failed = False
        text = f"Would rebuild {SERVICE} at `{commit[:8]}` (dry run)."
    else:
        try:
            text = f"Rebuilding {SERVICE} at `{commit[:8]}`: deploy `{deploy(service_id, commit, api_key)}` started."
            failed = False
        except OSError as e:  # URLError / HTTPError / timeout
            body = ""
            if isinstance(e, urllib.error.HTTPError):
                body = e.read(300).decode("utf-8", "replace").strip()
            text = f"**Deploy failed** ({e})" + (f": `{body}`" if body else "")

    print(text)
    if path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(path, "a") as f:
            f.write("## Rebuild reader\n\n" + text + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
