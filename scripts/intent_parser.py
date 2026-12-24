#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""Step 13 — intent_parser (ROS Melodic / Python 2.7, Zhu Xingyu).

Subscribes speech_text, publishes Command(verb, target="") on command,
and logs every transcript + parsed verb on event (used by video and report).
No fuzzy matching on purpose: a misfiring command is worse than a missed one.
"""
import os
import sys

import rospy
from std_msgs.msg import String
from water_patrol.msg import Command

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from intent_rules import parse


def main():
    rospy.init_node("intent_parser")
    pub_cmd = rospy.Publisher("command", Command, queue_size=1)
    pub_event = rospy.Publisher("event", String, queue_size=10)

    def cb(msg):
        text = msg.data
        verb, keyword = parse(text)
        if verb is None:
            pub_event.publish("speech: '%s' -> (no command)" % text)
            rospy.loginfo("no keyword in '%s'" % text)
            return
        cmd = Command()
        cmd.verb = verb
        cmd.target = ""
        pub_cmd.publish(cmd)
        pub_event.publish("speech: '%s' -> %s (keyword '%s')" % (text, verb, keyword))
        rospy.loginfo("command: verb=%s target='' (from '%s')" % (verb, text))

    rospy.Subscriber("speech_text", String, cb)
    rospy.loginfo("intent_parser ready | 5 verbs: start stop resume ack report")
    rospy.spin()


if __name__ == "__main__":
    try:
        main()
    except rospy.ROSInterruptException:
        pass
