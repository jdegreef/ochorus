"""Admin dashboard API — "My work": what is waiting on the person looking.

With one admin, the queues were the to-do list. With two or more, the useful
question is "what is mine?": feedback assigned to me and the emails I started
and haven't sent. This gathers those from the tables that
already hold them — nothing new is stored, and every item links to the page
where it is worked.

Read-only, and open to anyone with any admin access (``HasAnyAdminAccess``):
each section is filtered to what the viewer's grants open, so a contributor
simply sees fewer sections.
"""

from __future__ import annotations

from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import AdminCapability, AdminVerb
from accounts.permissions import HasAnyAdminAccess, has_capability

from ..audit import actor_email
from ..models import AdminAction

#: Feedback still being worked: not done, declined or a duplicate.
OPEN_FEEDBACK = ("new", "triaging", "planned", "in_progress")
#: Per section — "My work" is a shortlist, the queue pages hold the rest.
LIMIT = 25


class AdminMyWorkView(APIView):
    permission_classes = [HasAnyAdminAccess]

    def get(self, request):
        me = actor_email(request)
        sections = [
            self._feedback(request, me),
            self._my_emails(request, me),
        ]
        sections = [s for s in sections if s is not None]
        return Response(
            {
                "me": me,
                "sections": sections,
                "total": sum(len(s["items"]) for s in sections),
            }
        )

    @staticmethod
    def _feedback(request, me):
        if not me or not has_capability(
            request, AdminCapability.FEEDBACK, AdminVerb.VIEW
        ):
            return None
        from feedback.models import Feedback

        rows = Feedback.objects.filter(
            assignee_email__iexact=me, status__in=OPEN_FEEDBACK
        ).order_by("created_at")[:LIMIT]
        return {
            "key": "feedback",
            "title": "Feedback assigned to you",
            "empty": "No feedback is assigned to you.",
            "href": "/crm/feedback",
            "items": [
                {
                    "id": f"feedback:{f.pk}",
                    "label": (f.body or f.selected_text or "Feedback")[:140],
                    "meta": " · ".join(
                        x
                        for x in (
                            f.get_category_display(),
                            f.content_language,
                            f.get_status_display(),
                        )
                        if x
                    ),
                    "at": f.created_at,
                    "href": "/crm/feedback",
                }
                for f in rows
            ],
        }

    @staticmethod
    def _my_emails(request, me):
        """Broadcasts the viewer created that haven't finished going out."""
        if not me or not has_capability(request, AdminCapability.EMAIL, AdminVerb.VIEW):
            return None
        from emails.models import Broadcast, BroadcastStatus

        mine = {
            t.removeprefix("broadcast:")
            for t in AdminAction.objects.filter(
                action=AdminAction.Action.BROADCAST_CREATE, actor__iexact=me
            ).values_list("target", flat=True)
        }
        ids = [int(x) for x in mine if x.isdigit()]
        rows = Broadcast.objects.filter(
            pk__in=ids,
            status__in=[
                BroadcastStatus.DRAFT,
                BroadcastStatus.SCHEDULED,
                BroadcastStatus.PAUSED,
            ],
        ).order_by("-updated_at")[:LIMIT]
        return {
            "key": "emails",
            "title": "Your emails not sent yet",
            "empty": "You have no unsent emails.",
            "href": "/crm/emails/compose",
            "items": [
                {
                    "id": f"broadcast:{b.pk}",
                    "label": b.name or "Untitled email",
                    "meta": b.get_status_display()
                    + (
                        f" for {b.scheduled_at:%d %b %H:%M} UTC"
                        if b.scheduled_at and b.status == BroadcastStatus.SCHEDULED
                        else ""
                    ),
                    "at": b.updated_at,
                    "href": f"/crm/emails/compose?id={b.pk}",
                }
                for b in rows
            ],
        }
