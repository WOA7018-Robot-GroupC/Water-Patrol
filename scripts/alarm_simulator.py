#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""Step 16 - alarm_simulator: stands in for the platform pushing an alarm.

Default mode (per_round=true): on every TRAVELLING state entry, wait
~alarm_delay seconds (20 s for the demo) and publish exactly ONE alarm.
The IDLE / REPORTING state resets the round, PAUSED just cancels the pending
timer so a paused round never fires an alarm behind the scenes.

Set ~once=true to fire a single alarm ~alarm_delay seconds after node start,
which is handy for hand-testing the FSM.
"""
import threading

import rospy
from std_msgs.msg import String


def main():
    rospy.init_node("alarm_simulator")
    delay = float(rospy.get_param("~alarm_delay", 20.0))
    text = rospy.get_param("~alarm_text", "gate hoist stuck")
    once = rospy.get_param("~once", False)
    per_round = rospy.get_param("~per_round", True)

    pub_alarm = rospy.Publisher("alarm", String, queue_size=1)
    pub_event = rospy.Publisher("event", String, queue_size=20)
    lock = threading.RLock()
    fired = [False]
    timer = [None]

    def fire():
        with lock:
            if fired[0]:
                return
            fired[0] = True
            timer[0] = None
        pub_alarm.publish(text)
        pub_event.publish("platform: alarm '%s'" % text)
        rospy.loginfo("alarm published: %s" % text)

    def arm():
        with lock:
            if timer[0] is not None or fired[0]:
                return
            t = threading.Timer(delay, fire)
            t.daemon = True
            timer[0] = t
            t.start()
        rospy.loginfo("alarm armed, firing in %.1f s" % delay)

    def cancel():
        with lock:
            if timer[0] is not None:
                timer[0].cancel()
                timer[0] = None

    def cb_state(msg):
        s = str(msg.data).strip().upper()
        if s == "TRAVELLING":
            arm()
        elif s in ("IDLE", "REPORTING"):
            cancel()
            with lock:
                fired[0] = False
        elif s == "PAUSED":
            cancel()

    if once:
        t = threading.Timer(delay, fire)
        t.daemon = True
        with lock:
            timer[0] = t
        t.start()
        rospy.loginfo("alarm_simulator (once mode): firing in %.1f s" % delay)
    elif per_round:
        rospy.Subscriber("state", String, cb_state)
        rospy.loginfo("alarm_simulator (per_round mode): delay %.1f s, text='%s'" % (delay, text))
    else:
        rospy.logwarn("alarm_simulator idle: set ~once or ~per_round to true")
    rospy.spin()


if __name__ == "__main__":
    try:
        main()
    except rospy.ROSInterruptException:
        pass
