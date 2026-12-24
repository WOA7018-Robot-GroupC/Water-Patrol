#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""Step 13 keyword rules, deliberately ROS-free so they can be unit-tested.

Five verbs only, longest keyword first, word-boundary matching, no fuzzy match.
"""
import re

TABLE = {
    "start round": "start",     # phrase must win over the single word
    "start": "start",
    "begin": "start",
    "round": "start",
    "stop": "stop",
    "pause": "stop",
    "resume": "resume",
    "continue": "resume",
    "acknowledge": "ack",
    "acknowledged": "ack",
    "report": "report",
    "summary": "report",
}

VERBS = ["start", "stop", "resume", "ack", "report"]

_ORDERED = sorted(TABLE.items(), key=lambda kv: -len(kv[0]))
_PATTERNS = [(kw, verb, re.compile(r"\b%s\b" % re.escape(kw), re.IGNORECASE))
             for kw, verb in _ORDERED]


def parse(text):
    """Return (verb, matched_keyword) or (None, None)."""
    if text is None:
        return None, None
    for kw, verb, pattern in _PATTERNS:
        if pattern.search(text):
            return verb, kw
    return None, None
