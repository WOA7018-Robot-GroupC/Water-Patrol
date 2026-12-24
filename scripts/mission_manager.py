#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""Step 15 - mission_manager: FSM + action server (ROS Melodic / Python 2.7).

Owned in the guide by Luo Jia Chi, implemented here as part of the 8-17
delivery.  All topic names are relative; roslaunch puts this node inside
<group ns="/water_patrol">, so "station" resolves to /water_patrol/station.

  in : station (Station), command (Command), alarm / nav_status / gesture (String)
  out: state, event, say (String), cmd_vel (Twist)
  srv: abort (std_srvs/Trigger), calls get_reading (water_patrol/GetReading)
  act: mission (water_patrol/RunInspectionAction)

Develop with hand-published fake inputs first; Step 19 wires the real nodes.
"""
import json
import os
import sys
import threading

import actionlib
import rospy
from geometry_msgs.msg import Twist
from std_msgs.msg import String
from std_srvs.srv import Trigger, TriggerResponse
from water_patrol.msg import Command, Station
from water_patrol.msg import RunInspectionAction, RunInspectionFeedback, RunInspectionResult
from water_patrol.srv import GetReading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mission_core import MissionCore

DEFAULT_SITE = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "site_data.json"))


def parse_arrival(text):
    """Accept 'arrived: 2', 'arrived:2', 'arrived:<id>' or 'moving'."""
    s = str(text).strip().lower()
    if not s.startswith("arrived"):
        return None
    tail = s[len("arrived"):].lstrip(":").strip()
    return tail


def main():
    rospy.init_node("mission_manager")

    site_file = rospy.get_param("~site_file", DEFAULT_SITE)
    with open(site_file, "r") as fh:
        data = json.load(fh)
    points = data.get("points", [])
    if not points:
        rospy.logerr("no points in %s" % site_file)
        return

    core = MissionCore(points,
                       strict_arrival=rospy.get_param("~strict_arrival", False),
                       default_alarm_index=int(rospy.get_param("~default_alarm_index", 0)))
    speed = float(rospy.get_param("~travel_speed", 0.2))
    service_timeout = float(rospy.get_param("~service_timeout", 0.5))

    pub_state = rospy.Publisher("state", String, queue_size=1, latch=True)
    pub_event = rospy.Publisher("event", String, queue_size=20)
    pub_say = rospy.Publisher("say", String, queue_size=10)
    pub_vel = rospy.Publisher("cmd_vel", Twist, queue_size=1)

    core.state_sink = lambda s: pub_state.publish(s)
    core.event_sink = lambda line: (pub_event.publish(line), rospy.loginfo(line))
    core.say_sink = lambda text: pub_say.publish(text)
    lock = threading.RLock()

    def now():
        try:
            return rospy.get_time()
        except Exception:
            return 0.0

    # ---------- action server ----------
    def execute_cb(goal):
        rospy.loginfo("mission action goal received")
        with lock:
            core.start()
        while not rospy.is_shutdown() and core.active:
            fb = RunInspectionFeedback()
            fb.current_state = core.state
            as_.publish_feedback(fb)
            if core.state == "REPORTING":
                rospy.sleep(1.0)
                with lock:
                    core.to_idle()
                break
            rospy.sleep(0.1)
        res = RunInspectionResult()
        res.summary = core.summary if core.summary else "aborted"
        if core.aborted:
            as_.set_aborted(res, "round aborted")
        else:
            as_.set_succeeded(res, "round complete")

    as_ = actionlib.SimpleActionServer("mission", RunInspectionAction,
                                       execute_cb=execute_cb, auto_start=False)
    as_.start()

    # ---------- subscribers ----------
    def cb_command(msg):
        with lock:
            core.on_command(str(msg.verb), str(msg.target), now())

    def cb_alarm(msg):
        with lock:
            core.on_alarm(str(msg.data), now())

    def cb_gesture(msg):
        with lock:
            core.on_gesture(str(msg.data).strip().lower(), now())

    def cb_nav(msg):
        pid = parse_arrival(msg.data)
        if pid is None:
            return
        with lock:
            core.on_arrival(pid, now())

    def cb_station(msg):
        platform_value = None
        platform_ok = None
        try:
            proxy = rospy.ServiceProxy("get_reading", GetReading)
            resp = proxy(str(msg.id), timeout=service_timeout)
            platform_value = resp.value
            platform_ok = resp.ok
        except Exception as exc:
            rospy.logwarn("get_reading unavailable: %s" % exc)
        with lock:
            core.on_station(str(msg.id), msg.reading, msg.ok,
                            platform_value, platform_ok, now())

    rospy.Subscriber("command", Command, cb_command)
    rospy.Subscriber("alarm", String, cb_alarm)
    rospy.Subscriber("gesture", String, cb_gesture)
    rospy.Subscriber("nav_status", String, cb_nav)
    rospy.Subscriber("station", Station, cb_station)

    # ---------- abort service (dashboard / Step 18) ----------
    def cb_abort(req):
        with lock:
            ok = core.abort()
        if ok:
            return TriggerResponse(True, "mission aborted, FSM is IDLE")
        return TriggerResponse(False, "nothing to abort (already IDLE)")

    rospy.Service("abort", Trigger, cb_abort)

    # ---------- cmd_vel at 10 Hz (identical interface to a real chassis) ----------
    def cb_timer(event):
        with lock:
            moving = core.state in ("TRAVELLING", "ALERTING")
        twist = Twist()
        twist.linear.x = speed if moving else 0.0
        pub_vel.publish(twist)

    rospy.Timer(rospy.Duration(0.1), cb_timer)
    pub_state.publish(core.state)
    rospy.loginfo("mission_manager ready | %d points | site=%s | states=IDLE,TRAVELLING,"
                  "INSPECTING,ALERTING,REPORTING,PAUSED" % (len(points), site_file))
    rospy.spin()


if __name__ == "__main__":
    try:
        main()
    except rospy.ROSInterruptException:
        pass
