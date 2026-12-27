"""The API's JSON parser: DRF's, minus characters the database cannot store.

Two things are legal in JSON and fatal in Postgres: ``\\u0000`` (a text column
refuses it) and half of a surrogate pair (what is left when a client cuts a
string through the middle of an emoji; it cannot be encoded as UTF-8). One in a
bookmark or a note used to fail the whole sign-in merge, on every retry.

Neither carries anything a reader wrote on purpose, so they are dropped here,
once, for every endpoint, rather than guarded field by field.
"""

from __future__ import annotations

import io
import re

from rest_framework.parsers import JSONParser

_UNSTORABLE = re.compile("[\x00\ud800-\udfff]")


def strip_unstorable(value):
    """``value`` with NULs and lone surrogates removed from every string in it,
    dict keys included."""
    if isinstance(value, str):
        return _UNSTORABLE.sub("", value)
    if isinstance(value, list):
        return [strip_unstorable(v) for v in value]
    if isinstance(value, dict):
        return {strip_unstorable(k): strip_unstorable(v) for k, v in value.items()}
    return value


class CleanJSONParser(JSONParser):
    def parse(self, stream, media_type=None, parser_context=None):
        raw = stream.read()
        data = super().parse(io.BytesIO(raw), media_type, parser_context)
        # Both can only arrive escaped: raw, they are not valid JSON or not
        # valid UTF-8, and the parser has refused them. Most bodies escape
        # nothing, so most skip the walk.
        return strip_unstorable(data) if b"\\u" in raw else data
