#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""Step 15 - pure finite-state core for mission_manager (no ROS imports).

Kept free of rospy so the whole transition table, alarm re-planning, pause /
resume, abort and round summary can be exercised off the VM by
tools/mission_fsm_selftest.py.  The ROS node only wires publishers,
subscribers, services and the action server to this class.

Transition table (Detailed Design, Step 15):
    IDLE        -> TRAVELLING   on Command start
    TRAVELLING  -> INSPECTING   on nav_status arrived
    INSPECTING  -> TRAVELLING   on Station recorded, queue not empty
    INSPECTING  -> REPORTING    on the last point
    TRAVELLING / INSPECTING -> ALERTING on alarm (alarm point at queue head)
    ALERTING    -> TRAVELLING   on Command ack
    any         -> PAUSED       on stop, PAUSED -> previous on resume
    any         -> IDLE         on the abort service
Every transition emits a state line and an event line.
"""
from __future__ import division

STATES = ["IDLE", "TRAVELLING", "INSPECTING", "ALERTING", "REPORTING", "PAUSED"]

# Gestures produced by hand_detector.py (Step 11); "a palm gesture pauses it"
GESTURE_TO_VERB = {"palm": "stop", "thumbs_up": "ack"}


class MissionCore(object):
    def __init__(self, points, strict_arrival=False, default_alarm_index=0):
        self.all_points = [dict(p) for p in points]
        self.strict_arrival = strict_arrival
        self.default_alarm_index = default_alarm_index
        self.queue = []
        self.target = None
        self.state = "IDLE"
        self.prev_state = "IDLE"
        self.n_points = 0
        self.n_alarms = 0
        self.n_ok = 0
        self.summary = ""
        self.active = False
        self.aborted = False
        self.events = []
        self.say_lines = []
        self.state_sink = None
        self.event_sink = None
        self.say_sink = None
        self._last_verb = None
        self._last_verb_t = -1.0

    # ---------- output helpers ----------
    def emit(self, line):
        self.events.append(line)
        if self.event_sink is not None:
            self.event_sink(line)

    def say(self, text):
        self.say_lines.append(text)
        if self.say_sink is not None:
            self.say_sink(text)

    def set_state(self, new_state):
        old = self.state
        self.state = new_state
        if self.state_sink is not None:
            self.state_sink(new_state)
        self.emit("state: %s -> %s" % (old, new_state))

    def _id(self, point):
        return str(point.get("id", ""))

    def _name(self, point):
        return str(point.get("name", "point_%s" % self._id(point)))

    def summary_text(self):
        return "%d points, %d alarms, %d ok" % (self.n_points, self.n_alarms, self.n_ok)

    # ---------- round control ----------
    def start(self):
        """Start one inspection round. Returns True when a round really began."""
        if self.state not in ("IDLE", "REPORTING"):
            self.emit("start ignored in %s" % self.state)
            return False
        self.queue = [dict(p) for p in self.all_points]
        self.target = self.queue[0] if self.queue else None
        self.n_points = 0
        self.n_alarms = 0
        self.n_ok = 0
        self.summary = ""
        self.active = True
        self.aborted = False
        self.set_state("TRAVELLING")
        self.emit("round started: %d points" % len(self.queue))
        if self.target is not None:
            self.say("next: %s" % self._name(self.target))
        return True

    def to_idle(self):
        """REPORTING -> IDLE, closing the round (called by the action server)."""
        if self.state != "REPORTING":
            return False
        self.set_state("IDLE")
        self.active = False
        self.target = None
        return True

    def abort(self):
        if self.state == "IDLE":
            self.emit("abort ignored in IDLE")
            return False
        self.aborted = True
        self.active = False
        self.queue = []
        self.target = None
        self.set_state("IDLE")
        self.emit("abort: round stopped, summary='%s'" % self.summary)
        return True

    # ---------- inputs ----------
    def on_command(self, verb, target="", now=0.0):
        """Command callback with a 0.5 s guard against duplicate verbs."""
        if verb == self._last_verb and now - self._last_verb_t < 0.5:
            self.emit("duplicate %s ignored" % verb)
            return False
        self._last_verb = verb
        self._last_verb_t = now
        self.emit("command: verb=%s target='%s'" % (verb, target))
        if verb == "start":
            return self.start()
        if verb == "stop":
            return self.pause()
        if verb == "resume":
            return self.resume()
        if verb == "ack":
            return self.ack()
        if verb == "report":
            return self.report()
        self.emit("unhandled verb '%s'" % verb)
        return False

    def on_gesture(self, gesture, now=0.0):
        verb = GESTURE_TO_VERB.get(gesture)
        if verb is None:
            self.emit("gesture: '%s' (no mapping)" % gesture)
            return False
        self.emit("gesture: '%s' -> %s" % (gesture, verb))
        return self.on_command(verb, "", now)

    def pause(self):
        if self.state in ("IDLE", "PAUSED", "REPORTING"):
            self.emit("stop ignored in %s" % self.state)
            return False
        self.prev_state = self.state
        self.set_state("PAUSED")
        self.say("paused")
        return True

    def resume(self):
        if self.state != "PAUSED":
            self.emit("resume ignored in %s" % self.state)
            return False
        back = self.prev_state if self.prev_state in STATES else "TRAVELLING"
        self.set_state(back)
        self.emit("resumed to %s" % back)
        return True

    def ack(self):
        if self.state != "ALERTING":
            self.emit("ack ignored in %s" % self.state)
            return False
        self.emit("alarm acknowledged")
        if self.target is not None:
            self.set_state("TRAVELLING")
        else:
            self._enter_reporting()
        return True

    def report(self):
        if self.state in ("IDLE", "REPORTING"):
            self.emit("report ignored in %s" % self.state)
            return False
        self.emit("report requested by command")
        return self._enter_reporting()

    def on_arrival(self, point_id="", now=0.0):
        """nav_status handler. Returns True when TRAVELLING/ALERTING -> INSPECTING."""
        if self.state not in ("TRAVELLING", "ALERTING"):
            self.emit("arrival ignored in %s" % self.state)
            return False
        if self.strict_arrival and self.target is not None and \
           point_id not in ("", self._id(self.target)):
            self.emit("arrival id '%s' != target '%s', ignored" % (point_id, self._id(self.target)))
            return False
        self.set_state("INSPECTING")
        self.emit("arrived: %s (nav id '%s')" % (self._name(self.target) if self.target else "?", point_id))
        self.say("inspect: %s" % (self._name(self.target) if self.target else "point"))
        return True

    def on_station(self, point_id, reading, ok, platform_value=None,
                   platform_ok=None, now=0.0):
        """Station callback: record one point, cross-check with get_reading, advance."""
        if self.state != "INSPECTING":
            self.emit("station ignored in %s" % self.state)
            return False
        self.n_points += 1
        if ok:
            self.n_ok += 1
        line = "station: id=%s reading=%s ok=%s" % (point_id, reading, ok)
        if platform_value is not None:
            line += " | platform value=%s ok=%s" % (platform_value, platform_ok)
            if abs(float(reading) - float(platform_value)) > 0.01:
                line += " (mismatch)"
        self.emit(line)
        # drop the point we just inspected
        if self.target is not None:
            for i, p in enumerate(self.queue):
                if self._id(p) == self._id(self.target):
                    self.queue.pop(i)
                    break
        if self.queue:
            self.target = self.queue[0]
            self.set_state("TRAVELLING")
            self.say("next: %s" % self._name(self.target))
        else:
            self.target = None
            self._enter_reporting()
        return True

    def on_alarm(self, text, now=0.0):
        """Insert the alarm point at the queue head and enter ALERTING."""
        if self.state in ("IDLE", "PAUSED", "REPORTING"):
            self.emit("alarm ignored in %s" % self.state)
            return False
        point = self._match_point(text)
        if point is None:
            self.emit("alarm '%s' matched no point, using default" % text)
            point = self.all_points[min(self.default_alarm_index, len(self.all_points) - 1)] \
                if self.all_points else None
        self.n_alarms += 1
        if point is not None:
            self.queue = [p for p in self.queue if self._id(p) != self._id(point)]
            self.queue.insert(0, dict(point))
            self.target = self.queue[0]
        self.set_state("ALERTING")
        self.emit("alarm: '%s' -> re-plan to %s (queue %d)" %
                  (text, self._name(point) if point else "?", len(self.queue)))
        self.say("alarm at %s" % (self._name(point) if point else "unknown point"))
        return True

    def _match_point(self, text):
        low = str(text).lower()
        for p in self.all_points:
            if self._name(p).lower() in low:
                return p
        for p in self.all_points:
            if ("point %s" % self._id(p)) in low or ("id %s" % self._id(p)) in low:
                return p
        return None

    def _enter_reporting(self):
        self.summary = self.summary_text()
        self.set_state("REPORTING")
        self.emit("round summary: %s" % self.summary)
        self.say("report: %s" % self.summary)
        return True
