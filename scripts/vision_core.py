#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""Step 9/10/11 pure vision algorithms (no rospy dependency).

Used by:
  scripts/point_reader.py       (ROS node)
  scripts/hand_detector.py      (ROS node)
  scripts/calibrate_vision.py   (offline calibration on printed samples)

OpenCV 3.x (ROS Melodic) API: aruco.Dictionary_get / drawMarker / detectMarkers,
cv2.findContours returns 3 values. Kept Python 2.7 compatible on purpose.
"""
from __future__ import division

import math
import os

import cv2
import cv2.aruco as aruco
import numpy as np


# ---------------------------------------------------------------- config ---
def _mini_yaml_load(text):
    """Tiny fallback parser for THIS config file's shape (2-space sections,
    key: scalar / [list]). Only used when python-yaml is missing."""
    cfg = {}
    section = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        if not line.startswith(" ") and line.rstrip().endswith(":"):
            section = line.strip()[:-1]
            cfg[section] = {}
            continue
        if ":" not in line or section is None:
            continue
        key, val = line.strip().split(":", 1)
        val = val.strip()
        if val.startswith("[") and val.endswith("]"):
            parts = [p.strip() for p in val[1:-1].split(",") if p.strip()]
            out = []
            for p in parts:
                try:
                    out.append(float(p) if ("." in p) else int(p))
                except ValueError:
                    out.append(p.strip("'\""))
            cfg[section][key] = out
        else:
            v = val.strip("'\"")
            if v.lower() in ("true", "false"):
                cfg[section][key] = v.lower() == "true"
            else:
                try:
                    cfg[section][key] = float(v) if "." in v else int(v)
                except ValueError:
                    cfg[section][key] = v
    return cfg


def _normalize(cfg):
    """Accept BOTH the team's existing config/vision.yaml (hue_red_low,
    angle_min_deg, ...) and the full zxy config; produce one internal shape.
    Existing team field names are kept in the file, never overwritten."""
    ind = cfg.setdefault("indicator", {})
    if "hue_red_low" in ind:
        lo, hi = ind["hue_red_low"], ind["hue_red_high"]
        gl, gh = ind["hue_green"][0], ind["hue_green"][1]
        sat, val = ind.get("min_sat", 90), ind.get("min_val", 60)
        ind.setdefault("red_low_1", [lo[0], sat, val])
        ind.setdefault("red_high_1", [lo[1], 255, 255])
        ind.setdefault("red_low_2", [hi[0], sat, val])
        ind.setdefault("red_high_2", [min(int(hi[1]), 179), 255, 255])
        ind.setdefault("green_low", [gl, sat, val])
        ind.setdefault("green_high", [gh, 255, 255])
    for k, v in (("min_red_pixels", 30), ("max_green_pixels", 30)):
        ind.setdefault(k, v)

    g = cfg.setdefault("gauge", {})
    if "angle_min_deg" in g:
        g.setdefault("angle_min", g["angle_min_deg"])
        g.setdefault("angle_max", g.get("angle_max_deg", 120))
    for k, v in (("enabled", True), ("gauge_ids", [1]), ("threshold", 100),
                 ("min_contour_area", 100), ("exclude_outer_circle", True),
                 ("angle_min", -135.0), ("angle_max", 135.0),
                 ("value_min", 0.0), ("value_max", 1.0)):
        g.setdefault(k, v)

    pr = cfg.setdefault("point_reader", {})
    for k, v in (("aruco_dictionary", "DICT_4X4_50"),
                 ("tag_ids", [0, 1, 2, 3, 4]), ("debounce_frames", 3),
                 ("roi_expand", 1.8), ("roi_dx", 0.0), ("roi_dy", 0.0)):
        pr.setdefault(k, v)

    hd = cfg.setdefault("hand_detector", {})
    for k, v in (("skin_low", [0, 30, 60]), ("skin_high", [25, 170, 255]),
                 ("min_area", 5000), ("debounce_frames", 5),
                 ("reset_frames", 10), ("defect_depth", 800),
                 ("fist_defects_max", 1), ("palm_defects_min", 2),
                 ("palm_defects_max", 4), ("area_ratio_fist", 0.80)):
        hd.setdefault(k, v)
    return cfg


def load_config(path):
    path = os.path.expanduser(path)
    with open(path, "r") as fh:
        text = fh.read()
    try:
        import yaml
        cfg = yaml.safe_load(text)
    except ImportError:
        cfg = _mini_yaml_load(text)
    return _normalize(cfg)


def aruco_dictionary(cfg):
    name = cfg["point_reader"]["aruco_dictionary"]
    return aruco.Dictionary_get(getattr(aruco, name))


# ------------------------------------------------------------- ArUco / ROI ---
def detect_tags(frame, cfg, dictionary):
    """Return (corners, ids) exactly as aruco.detectMarkers, filtered to tag_ids."""
    corners, ids, _ = aruco.detectMarkers(frame, dictionary)
    if ids is None:
        return [], None
    allowed = set(int(x) for x in cfg["point_reader"]["tag_ids"])
    keep_c, keep_i = [], []
    for c, i in zip(corners, ids.flatten()):
        if int(i) in allowed:
            keep_c.append(c)
            keep_i.append(int(i))
    return keep_c, keep_i


def _contours(binary):
    res = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    return res[1] if len(res) == 3 else res[0]   # OpenCV 3 vs 4


def make_roi(frame, marker_pts, cfg):
    """ROI around the device, defined from the tag corners (Step 10 design)."""
    pts = np.array(marker_pts, dtype=np.float32)
    centre = pts.mean(axis=0)
    side = float(np.linalg.norm(pts[0] - pts[1]))
    if side <= 0:
        side = 40.0
    p = cfg["point_reader"]
    half = side * float(p["roi_expand"]) / 2.0
    cx = centre[0] + side * float(p["roi_dx"])
    cy = centre[1] + side * float(p["roi_dy"])
    x0, y0 = int(max(0, cx - half)), int(max(0, cy - half))
    x1, y1 = int(min(frame.shape[1], cx + half)), int(min(frame.shape[0], cy + half))
    if x1 <= x0 or y1 <= y0:
        return None
    return frame[y0:y1, x0:x1]


# ---------------------------------------------------------- indicator colour ---
def check_indicator(roi, cfg):
    """ok = red present and green absent (Guide Step 10). Returns (ok, red, green)."""
    p = cfg["indicator"]
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    red = cv2.bitwise_or(
        cv2.inRange(hsv, np.array(p["red_low_1"], dtype=np.uint8),
                    np.array(p["red_high_1"], dtype=np.uint8)),
        cv2.inRange(hsv, np.array(p["red_low_2"], dtype=np.uint8),
                    np.array(p["red_high_2"], dtype=np.uint8)))
    green = cv2.inRange(hsv, np.array(p["green_low"], dtype=np.uint8),
                        np.array(p["green_high"], dtype=np.uint8))
    nr, ng = int(cv2.countNonZero(red)), int(cv2.countNonZero(green))
    ok = (nr >= int(p["min_red_pixels"])) and (ng <= int(p["max_green_pixels"]))
    return ok, nr, ng


# ------------------------------------------------------------- gauge needle ---
def read_gauge(roi, cfg):
    """Largest contour that is not the dial circle -> needle angle -> value."""
    p = cfg["gauge"]
    if not p["enabled"]:
        return 0.0
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    _, binary = cv2.threshold(gray, int(p["threshold"]), 255, cv2.THRESH_BINARY_INV)
    contours = [c for c in _contours(binary)
                if cv2.contourArea(c) >= float(p["min_contour_area"])]
    if not contours:
        return 0.0
    contours.sort(key=cv2.contourArea, reverse=True)
    if p["exclude_outer_circle"] and len(contours) > 1:
        # the dial rim is normally the largest contour
        contours = contours[1:]
    needle = contours[0]
    m = cv2.moments(needle)
    if m["m00"] <= 0:
        return 0.0
    cx, cy = m["m10"] / m["m00"], m["m01"] / m["m00"]
    h, w = roi.shape[:2]
    # 0 deg = pointing right, positive = pointing up
    angle = math.degrees(math.atan2(-(cy - h / 2.0), cx - w / 2.0))
    a0, a1 = float(p["angle_min"]), float(p["angle_max"])
    v0, v1 = float(p["value_min"]), float(p["value_max"])
    t = (angle - a0) / (a1 - a0) if a1 != a0 else 0.0
    t = max(0.0, min(1.0, t))
    return v0 + t * (v1 - v0)


def analyse_roi(roi, tag_id, cfg):
    """Full Step 10 result for one tag: (ok, reading)."""
    if roi is None or roi.size == 0:
        return False, 0.0
    ok, _, _ = check_indicator(roi, cfg)
    reading = 0.0
    if int(tag_id) in [int(x) for x in cfg["gauge"]["gauge_ids"]]:
        reading = read_gauge(roi, cfg)
    return ok, reading


# --------------------------------------------------------------- hand rules ---
def classify_hand(frame, cfg):
    """HSV skin mask -> largest contour -> convex hull + defects -> label."""
    p = cfg["hand_detector"]
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array(p["skin_low"], dtype=np.uint8),
                       np.array(p["skin_high"], dtype=np.uint8))
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    mask = cv2.GaussianBlur(mask, (5, 5), 0)
    contours = _contours(mask)
    if not contours:
        return None
    c = max(contours, key=cv2.contourArea)
    area = cv2.contourArea(c)
    if area < float(p["min_area"]):
        return None
    hull_pts = cv2.convexHull(c)
    hull_area = cv2.contourArea(hull_pts)
    ratio = area / hull_area if hull_area > 0 else 0.0
    n_defects, top_defect = 0, False
    try:
        hull_idx = cv2.convexHull(c, returnPoints=False)
        defects = cv2.convexityDefects(c, hull_idx)
        if defects is not None:
            for i in range(defects.shape[0]):
                s, e, d, depth = defects[i, 0]
                if depth > float(p["defect_depth"]):
                    n_defects += 1
                    fx, fy = c[s][0]
                    if fy < frame.shape[0] / 3.0:
                        top_defect = True
    except cv2.error:
        pass
    if n_defects == 1 and top_defect:
        return "thumbs_up"
    if n_defects <= int(p["fist_defects_max"]) and ratio >= float(p["area_ratio_fist"]):
        return "fist"
    if int(p["palm_defects_min"]) <= n_defects <= int(p["palm_defects_max"]):
        return "palm"
    return None
