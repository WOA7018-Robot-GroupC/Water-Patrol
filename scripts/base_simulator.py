#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""Step 17 - base_simulator: kinematic motion inside one site (no Gazebo).

Closes the loop mission_manager -> cmd_vel -> base_simulator -> arrived:
integrates cmd_vel.linear.x at 10 Hz, and when the accumulated distance
reaches the next point's distance_m from site_data.json, publishes
nav_status "arrived:<id>" and resets the accumulator.

~time_scale (x5 for demos) speeds the simulation up; mention the scale in
the video.  In: cmd_vel (Twist).  Out: nav_status (String).  The interface
is identical to a real chassis driver, so swapping hardware changes nothing.
"""
from __future__ import division

import json
import math
import os

import rospy
from geometry_msgs.msg import Twist
from std_msgs.msg import String

DEFAULT_SITE = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "site_data.json"))


def main():
    rospy.init_node("base_simulator")
    site_file = rospy.get_param("~site_file", DEFAULT_SITE)
    with open(site_file, "r") as fh:
        data = json.load(fh)
    points = data.get("points", [])
    rate = float(rospy.get_param("~rate", 10.0))
    scale = float(rospy.get_param("~time_scale", 1.0))
    loop = rospy.get_param("~loop", False)

    pub_nav = rospy.Publisher("nav_status", String, queue_size=1)
    pub_event = rospy.Publisher("event", String, queue_size=20)

    state = {"vx": 0.0, "wz": 0.0, "dist": 0.0, "x": 0.0, "y": 0.0,
             "theta": 0.0, "i": 0, "ticks": 0}

    def cb_vel(msg):
        state["vx"] = float(msg.linear.x)
        state["wz"] = float(msg.angular.z)

    def cb_timer(event):
        dt = 1.0 / rate
        v = state["vx"] * scale
        state["dist"] += abs(v) * dt
        state["x"] += math.cos(state["theta"]) * v * dt
        state["y"] += math.sin(state["theta"]) * v * dt
        state["theta"] += state["wz"] * scale * dt
        state["ticks"] += 1

        if state["ticks"] % int(rate) == 0 and state["i"] < len(points):
            pub_nav.publish("moving")

        if state["i"] >= len(points):
            return
        target = points[state["i"]]
        need = float(target.get("distance_m", 0.0))
        if state["dist"] + 1e-9 < need:
            return
        pid = str(target.get("id", ""))
        pub_nav.publish("arrived:%s" % pid)
        pub_event.publish("base: arrived:%s at (%.2f, %.2f), %.2f m" %
                          (pid, state["x"], state["y"], state["dist"]))
        rospy.loginfo("arrived:%s | travelled %.2f m | pose (%.2f, %.2f, %.2f)" %
                      (pid, state["dist"], state["x"], state["y"], state["theta"]))
        state["dist"] = 0.0
        state["i"] += 1
        if loop and state["i"] >= len(points):
            state["i"] = 0
            state["dist"] = 0.0
            rospy.loginfo("route looped back to the first point")

    rospy.Subscriber("cmd_vel", Twist, cb_vel)
    rospy.Timer(rospy.Duration(1.0 / rate), cb_timer)
    rospy.loginfo("base_simulator ready | %d points | %.1f Hz | time_scale=%.1f | loop=%s" %
                  (len(points), rate, scale, loop))
    rospy.spin()


if __name__ == "__main__":
    try:
        main()
    except rospy.ROSInterruptException:
        pass
