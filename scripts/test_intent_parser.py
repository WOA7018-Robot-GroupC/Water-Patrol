#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""Step 13 offline self-test: python2 scripts/test_intent_parser.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from intent_rules import VERBS, parse

CASES = [
    ("start round", "start"),
    ("begin", "start"),
    ("please stop", "stop"),
    ("pause now", "stop"),
    ("resume", "resume"),
    ("continue", "resume"),
    ("acknowledged", "ack"),
    ("acknowledge", "ack"),
    ("report", "report"),
    ("summary", "report"),
    ("START ROUND", "start"),
    ("restart the system", None),   # word boundary: no false start
    ("the background is blue", None),
    ("", None),
]


def main():
    failed = 0
    for text, expect in CASES:
        verb, keyword = parse(text)
        ok = verb == expect and (verb is None or verb in VERBS)
        failed += int(not ok)
        print("%-28s -> %-8s (keyword %-14s) %s" %
              (repr(text), verb, keyword, "PASS" if ok else "FAIL"))
    print("-" * 60)
    print("%d/%d passed, verbs=%s" % (len(CASES) - failed, len(CASES), VERBS))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
