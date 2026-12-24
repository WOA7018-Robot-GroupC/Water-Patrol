#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""Step 9 + 10 — point_reader (ROS Melodic / Python 2.7, Zhu Xingyu).

Subscribes (relative, inside <group ns="/water_patrol">):
    usb_cam/image_raw   sensor_msgs/Image
Publishes:
    station             water_patrol/Station  (id, name, reading, ok)
    event               std_msgs/String       (dashboard log)

ArUco 4x4_50 tags 0-4 identify the point; the tag corners define a ROI in
which the indicator colour and (for gauge points) the needle angle are read.
Publishes ONLY on an id change, after debounce_frames consecutive frames.
"""
from __future__ import division

import os
import sys

import rospy
from cv_bridge import CvBridge
from sensor_msgs.msg import Image
from std_msgs.msg import String
from water_patrol.msg import Station

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vision_core import (aruco_dictionary, detect_tags, make_roi,
                         analyse_roi, load_config)

DEFAULT_CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "..", "config", "vision.yaml")


class PointReader(object):
    def __init__(self):
        rospy.init_node("point_reader")
        cfg_path = rospy.get_param("~config_file", DEFAULT_CONFIG)
        self.cfg = load_config(cfg_path)
        self.dictionary = aruco_dictionary(self.cfg)
        self.bridge = CvBridge()
        self.pub = rospy.Publisher("station", Station, queue_size=1)
        self.pub_event = rospy.Publisher("event", String, queue_size=10)
        self.debounce = int(self.cfg["point_reader"]["debounce_frames"])
        self.stable_id = None
        self.stable_count = 0
        self.last_published_id = None
        rospy.Subscriber("usb_cam/image_raw", Image, self.cb, queue_size=1)
        rospy.loginfo("point_reader ready | config=%s | dict=%s" %
                      (cfg_path, self.cfg["point_reader"]["aruco_dictionary"]))

    def cb(self, img_msg):
        try:
            frame = self.bridge.imgmsg_to_cv2(img_msg, "bgr8")
        except Exception as exc:
            rospy.logwarn("cv_bridge conversion failed: %s" % exc)
            return
        corners, ids = detect_tags(frame, self.cfg, self.dictionary)
        if not ids:
            self.stable_count = 0
            return
        tag_id = int(ids[0])
        pts = corners[0][0]
        if tag_id == self.stable_id:
            self.stable_count += 1
        else:
            self.stable_id, self.stable_count = tag_id, 1
        if self.stable_count < self.debounce:
            return
        if tag_id == self.last_published_id:
            return                      # debounce: never stream the same id
        roi = make_roi(frame, pts, self.cfg)
        ok, reading = analyse_roi(roi, tag_id, self.cfg)
        msg = Station()
        msg.id = tag_id
        msg.name = "point_%d" % tag_id
        msg.reading = float(reading)
        msg.ok = bool(ok)
        self.pub.publish(msg)
        self.last_published_id = tag_id
        rospy.loginfo("station: id=%d name=%s ok=%s reading=%.3f" %
                      (msg.id, msg.name, msg.ok, msg.reading))
        self.pub_event.publish("vision: tag %d ok=%s reading=%.3f" %
                               (msg.id, msg.ok, msg.reading))


if __name__ == "__main__":
    try:
        PointReader()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
