#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""Step 11 — hand_detector (ROS Melodic / Python 2.7, Zhu Xingyu).

HSV skin mask -> largest contour -> convex hull + convexity defects.
palm / fist / thumbs_up, published on "gesture" only after 5 consecutive
frames of the same label, and exactly once per gesture change (no flicker
in the mission_manager PAUSED state).
"""
from __future__ import division

import os
import sys

import rospy
from cv_bridge import CvBridge
from sensor_msgs.msg import Image
from std_msgs.msg import String

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vision_core import classify_hand, load_config

DEFAULT_CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "..", "config", "vision.yaml")


class HandDetector(object):
    def __init__(self):
        rospy.init_node("hand_detector")
        self.cfg = load_config(rospy.get_param("~config_file", DEFAULT_CONFIG))
        p = self.cfg["hand_detector"]
        self.debounce = int(p["debounce_frames"])
        self.reset_frames = int(p["reset_frames"])
        self.bridge = CvBridge()
        self.pub = rospy.Publisher("gesture", String, queue_size=1)
        self.pub_event = rospy.Publisher("event", String, queue_size=10)
        self.candidate = None
        self.count = 0
        self.last_published = None
        self.no_hand = 0
        rospy.Subscriber("usb_cam/image_raw", Image, self.cb, queue_size=1)
        rospy.loginfo("hand_detector ready | debounce=%d frames" % self.debounce)

    def cb(self, img_msg):
        try:
            frame = self.bridge.imgmsg_to_cv2(img_msg, "bgr8")
        except Exception as exc:
            rospy.logwarn("cv_bridge conversion failed: %s" % exc)
            return
        label = classify_hand(frame, self.cfg)
        if label is None:
            self.no_hand += 1
            if self.no_hand >= self.reset_frames:
                self.candidate, self.count = None, 0
                self.last_published = None
            return
        self.no_hand = 0
        if label == self.candidate:
            self.count += 1
        else:
            self.candidate, self.count = label, 1
        if self.count < self.debounce:
            return
        if label == self.last_published:
            return
        self.pub.publish(label)
        self.pub_event.publish("gesture: %s" % label)
        self.last_published = label
        rospy.loginfo("gesture: %s" % label)


if __name__ == "__main__":
    try:
        HandDetector()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
