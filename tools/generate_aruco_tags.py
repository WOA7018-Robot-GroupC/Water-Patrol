#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""Generate ArUco 4x4_50 tags 0-4 for printing (Step 9).

Run inside the VM (any Python with cv2.aruco):
    python2 tools/generate_aruco_tags.py

Output: ~/water_patrol_tags/aruco_4x4_50_<id>.png, 600 px square + 60 px
white border. Print at 100% scale (no "fit to page"): the black marker must
be 6 cm on MATTE paper. Then check with the camera that station shows id 0-4.
Equivalent to https://chev.me/arucogen/ (no account / no signup).
"""
import os

import cv2
import cv2.aruco as aruco

OUT = os.path.expanduser("~/water_patrol_tags")
SIDE = 600
BORDER = 60

if not os.path.isdir(OUT):
    os.makedirs(OUT)

dictionary = aruco.Dictionary_get(aruco.DICT_4X4_50)
for tag_id in range(5):
    marker = aruco.drawMarker(dictionary, tag_id, SIDE)
    img = cv2.copyMakeBorder(marker, BORDER, BORDER, BORDER, BORDER,
                             cv2.BORDER_CONSTANT, value=255)
    path = os.path.join(OUT, "aruco_4x4_50_%d.png" % tag_id)
    cv2.imwrite(path, img)
    print("wrote %s" % path)

print("Print at 100%% scale, matte paper, black marker = %d px / 100 px/cm = 6 cm" % SIDE)
