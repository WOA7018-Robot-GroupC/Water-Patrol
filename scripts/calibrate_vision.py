#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""Step 10 offline calibration helper (no ROS needed).

Run on the VM after printing the 20 calibration samples:

    python2 scripts/calibrate_vision.py config/vision.yaml ~/calib_samples

Expected file names in that directory:
    indicator_ok_01.png  ... indicator_ok_05.png     (expect ok=True)
    indicator_bad_01.png ... indicator_bad_05.png    (expect ok=False)
    gauge_01.png ... gauge_10.png                    (prints a reading)

Tune the numbers in config/vision.yaml until all 20 indicators are correct
and the gauge readings match the printed dials. Do NOT use the 40 sealed
evaluation images here.
"""
from __future__ import division

import glob
import os
import sys

import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vision_core import check_indicator, load_config, read_gauge


def main():
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else "config/vision.yaml"
    folder = sys.argv[2] if len(sys.argv) > 2 else "."
    cfg = load_config(cfg_path)
    total, correct = 0, 0
    print("config: %s" % cfg_path)
    print("samples: %s" % folder)
    print("-" * 68)
    for path in sorted(glob.glob(os.path.join(os.path.expanduser(folder), "*.png"))):
        img = cv2.imread(path)
        if img is None:
            print("SKIP (unreadable): %s" % path)
            continue
        name = os.path.basename(path)
        if name.startswith("indicator_"):
            ok, nr, ng = check_indicator(img, cfg)
            expect = name.startswith("indicator_ok_")
            total += 1
            correct += int(ok == expect)
            print("%-32s expect_ok=%-5s ok=%-5s red=%-6d green=%-6d %s" %
                  (name, expect, ok, nr, ng, "OK" if ok == expect else "** MISS **"))
        elif name.startswith("gauge_"):
            value = read_gauge(img, cfg)
            print("%-32s reading=%.3f" % (name, value))
        else:
            print("SKIP (unknown prefix): %s" % name)
    print("-" * 68)
    if total:
        print("indicator result: %d/%d correct (%d%%)" %
              (correct, total, 100 * correct / total))
    else:
        print("no indicator_* samples found")


if __name__ == "__main__":
    main()
