#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""Step 16 - telemetry_bridge: stand-in for the approved web platform.

Loads config/site_data.json (rosparam ~site_file) and offers the get_reading
service so mission_manager can cross-check the camera reading against the
platform value.  Always call the service with its full namespace from a
terminal: rosservice call /water_patrol/get_reading "point_id: '1'".
"""
import json
import os

import rospy
from std_msgs.msg import String
from water_patrol.srv import GetReading, GetReadingResponse

DEFAULT_SITE = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "site_data.json"))


def main():
    rospy.init_node("telemetry_bridge")
    site_file = rospy.get_param("~site_file", DEFAULT_SITE)
    with open(site_file, "r") as fh:
        data = json.load(fh)
    points = data.get("points", [])
    by_id = dict((str(p.get("id", "")), p) for p in points)
    pub_event = rospy.Publisher("event", String, queue_size=20)
    publish_events = rospy.get_param("~publish_events", True)

    def cb(req):
        pid = str(req.point_id).strip()
        p = by_id.get(pid)
        if p is None:
            rospy.logwarn("get_reading: unknown point_id '%s'" % pid)
            if publish_events:
                pub_event.publish("platform: get_reading('%s') -> not found" % pid)
            return GetReadingResponse(0.0, False)
        value = float(p.get("reading", 0.0))
        ok = bool(p.get("ok", False))
        rospy.loginfo("get_reading('%s') -> value=%s ok=%s" % (pid, value, ok))
        if publish_events:
            pub_event.publish("platform: get_reading('%s') -> %s ok=%s" % (pid, value, ok))
        return GetReadingResponse(value, ok)

    rospy.Service("get_reading", GetReading, cb)
    rospy.loginfo("telemetry_bridge ready | %d points | site=%s" % (len(points), site_file))
    rospy.spin()


if __name__ == "__main__":
    try:
        main()
    except rospy.ROSInterruptException:
        pass
