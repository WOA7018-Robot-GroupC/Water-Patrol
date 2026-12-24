#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""Step 14 — speech_output (ROS Melodic / Python 2.7, Zhu Xingyu).

Subscribes "say" and speaks the string through sound_play's SoundClient.
Requires soundplay_node.py to be running (add it to the launch file).
"""
import rospy
from std_msgs.msg import String
from sound_play.libsoundplay import SoundClient


def main():
    rospy.init_node("speech_output")
    sound = SoundClient()

    def cb(msg):
        if msg.data:
            sound.say(msg.data)
            rospy.loginfo("say: %s" % msg.data)

    rospy.Subscriber("say", String, cb)
    rospy.loginfo("speech_output ready (sound_play / festival)")
    rospy.spin()


if __name__ == "__main__":
    try:
        main()
    except rospy.ROSInterruptException:
        pass
