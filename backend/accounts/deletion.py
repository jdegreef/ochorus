"""Deleting an account outright: the Supabase sign-in, then every Ochorus row.

Used by both the reader's own "Delete my account" (``DELETE /api/auth/me/``)
and the admin's delete (``/api/admin/users/<uid>/account/``). It is the full
removal, which frees the email for a new sign-up.
"""

from __future__ import annotations

from django.db import transaction

from . import supabase_admin
from .models import AdminGrant, DeletedAccount, UserProfile


def delete_account(profile: UserProfile) -> dict:
    """Delete ``profile``'s Supabase auth user, then its Django ``User`` — which
    owns the profile (CASCADE), which owns the rest — and any scoped admin
    grants on its email. Grants are keyed by email, not by account, so without
    this they would wait for the address and re-arm on its next sign-up.

    Supabase goes first: if it fails, :class:`supabase_admin.SupabaseDeleteError`
    propagates and nothing local is touched, so a retry finds the account whole.
    Returns ``auth_deleted`` (``False`` only where Supabase isn't configured)
    and ``grants_revoked``.
    """
    auth_deleted = supabase_admin.delete_user(profile.supabase_uid)
    email = (profile.email or "").strip()
    with transaction.atomic():
        grants_revoked = (
            AdminGrant.objects.filter(email__iexact=email).delete()[0] if email else 0
        )
        if auth_deleted:
            # First, so no request can slip in between and re-create it. Only
            # once the sign-in is gone: where it survives, the reader may return.
            DeletedAccount.record(profile.supabase_uid)
        profile.user.delete()
    return {"auth_deleted": auth_deleted, "grants_revoked": grants_revoked}
