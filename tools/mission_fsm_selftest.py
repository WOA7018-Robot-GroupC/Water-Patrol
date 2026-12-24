#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Offline self-test for the Step 15 FSM core (no ROS / no VM required).

Run on any machine:  python tools/mission_fsm_selftest.py
The core lives in scripts/mission_core.py and is pure Python 2.7/3 code, so
the full transition table, alarm re-plan, pause/resume, abort and round
summary can be verified before touching the VM.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from mission_core import MissionCore, STATES  # noqa: E402

SITE = os.path.join(HERE, "..", "config", "site_data.json")
with open(SITE, "r") as fh:
    POINTS = json.load(fh)["points"]

PASSED = [0]
FAILED = [0]


def check(label, cond):
    if cond:
        PASSED[0] += 1
        print("  ok   %s" % label)
    else:
        FAILED[0] += 1
        print("  FAIL %s" % label)


def fresh(**kw):
    return MissionCore(POINTS, **kw)


def test_full_round():
    print("[1] full round IDLE -> ... -> REPORTING -> IDLE")
    c = fresh()
    t = [1.0]

    def tick():
        t[0] += 0.6
        return t[0]

    check("starts IDLE", c.state == "IDLE")
    check("start -> TRAVELLING", c.on_command("start", now=tick()) and c.state == "TRAVELLING")
    check("duplicate start ignored", not c.on_command("start", now=t[0] + 0.1))
    for i, p in enumerate(POINTS):
        pid = str(p["id"])
        c.on_arrival(pid, now=tick())
        check("arrival %s -> INSPECTING" % pid, c.state == "INSPECTING")
        c.on_station(pid, 0.5, True, platform_value=0.5, platform_ok=True, now=tick())
        check("station %s -> %s" % (pid, "TRAVELLING" if i < len(POINTS) - 1 else "REPORTING"),
              c.state == ("TRAVELLING" if i < len(POINTS) - 1 else "REPORTING"))
    check("summary = 5 points, 0 alarms, 5 ok", c.summary == "5 points, 0 alarms, 5 ok")
    check("to_idle -> IDLE", c.to_idle() and c.state == "IDLE")
    check("state published on every transition",
          len([e for e in c.events if e.startswith("state:")]) >= 12)
    check("event log kept", any("round summary" in e for e in c.events))
    check("say lines emitted", any(s.startswith("next:") for s in c.say_lines))


def test_alarm_replan():
    print("[2] alarm re-plan during TRAVELLING")
    c = fresh()
    c.on_command("start", now=1.0)
    check("alarm -> ALERTING", c.on_alarm("gate hoist stuck", now=2.0) and c.state == "ALERTING")
    check("alarm point (gate hoist / id 3) at queue head", str(c.target["id"]) == "3")
    check("queue still 5 points", len(c.queue) == 5)
    check("alarm counted", c.n_alarms == 1)
    check("alarm announced on say", any("alarm at" in s for s in c.say_lines))
    c.on_arrival("3", now=3.0)
    check("arrived -> INSPECTING", c.state == "INSPECTING")
    c.on_station("3", 0.0, False, now=4.0)
    check("after alarm point -> TRAVELLING", c.state == "TRAVELLING")
    check("remaining queue 4", len(c.queue) == 4)
    c.on_alarm("valve position broken", now=5.0)
    check("second alarm -> ALERTING", c.state == "ALERTING")
    check("second alarm point at head", str(c.target["id"]) == "5")
    check("ack -> TRAVELLING", c.on_command("ack", now=6.0) and c.state == "TRAVELLING")


def test_pause_resume_abort():
    print("[3] pause / resume / abort / gesture")
    c = fresh()
    c.on_command("start", now=1.0)
    check("palm gesture -> PAUSED", c.on_gesture("palm", now=2.0) and c.state == "PAUSED")
    check("resume -> TRAVELLING", c.on_command("resume", now=3.0) and c.state == "TRAVELLING")
    check("stop -> PAUSED", c.on_command("stop", now=4.0) and c.state == "PAUSED")
    check("alarm ignored while PAUSED", not c.on_alarm("gate hoist stuck", now=5.0))
    c.on_command("resume", now=6.0)
    check("abort -> IDLE", c.abort() and c.state == "IDLE")
    check("abort clears queue", len(c.queue) == 0)
    check("aborted flag set", c.aborted)
    check("abort ignored in IDLE", not c.abort())


def test_report_and_strict():
    print("[4] report verb, strict arrival, cross-check log")
    c = fresh()
    c.on_command("start", now=1.0)
    check("report verb -> REPORTING", c.on_command("report", now=2.0) and c.state == "REPORTING")
    check("summary present", c.summary == "0 points, 0 alarms, 0 ok")

    s = fresh(strict_arrival=True)
    s.on_command("start", now=1.0)
    check("strict: wrong id ignored", not s.on_arrival("99", now=2.0))
    check("strict: still TRAVELLING", s.state == "TRAVELLING")
    check("strict: right id accepted", s.on_arrival("1", now=3.0))
    s.on_station("1", 0.62, True, platform_value=0.62, platform_ok=True, now=4.0)
    check("platform cross-check logged", any("platform value" in e for e in s.events))
    check("STATES complete", set(STATES) == set(["IDLE", "TRAVELLING", "INSPECTING",
                                                 "ALERTING", "REPORTING", "PAUSED"]))


def main():
    test_full_round()
    test_alarm_replan()
    test_pause_resume_abort()
    test_report_and_strict()
    print("\n%d passed, %d failed" % (PASSED[0], FAILED[0]))
    return 0 if FAILED[0] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
