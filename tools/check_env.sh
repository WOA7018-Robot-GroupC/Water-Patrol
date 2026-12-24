#!/bin/bash
# Read-only environment self-check for Steps 8-14. Prints OK/FAIL per item.
pass=0; fail=0
chk() { if eval "$2" >/dev/null 2>&1; then echo "  OK   $1"; pass=$((pass+1));
        else echo "  FAIL $1  -> $3"; fail=$((fail+1)); fi; }

echo "== Python / libraries =="
chk "Python 2.7 (rospy)"        "python --version 2>&1 | grep -q '2\.7'"        "use python2, ROS Melodic is Python 2.7"
chk "cv2 + cv2.aruco"           "python -c 'import cv2, cv2.aruco'"             "sudo apt install ros-melodic-desktop-full"
chk "python-yaml"               "python -c 'import yaml'"                       "sudo apt install -y python-yaml"
chk "cv_bridge"                 "python -c 'from cv_bridge import CvBridge'"    "source ~/catkin_ws/devel/setup.bash"
chk "rospy"                     "python -c 'import rospy'"                      "source /opt/ros/melodic/setup.bash"
chk "generated Station/Command" "python -c 'from water_patrol.msg import Station, Command'" "catkin_make && source devel/setup.bash"

echo "== ROS packages =="
for p in usb_cam opencv_apps sound_play water_patrol; do
    chk "rospack find $p" "rospack find $p" "sudo apt install ros-melodic-$p (or missing catkin package)"
done

echo "== audio / camera tools =="
chk "arecord"        "which arecord"     "sudo apt install -y alsa-utils"
chk "festival"       "which festival"    "sudo apt install -y festival"
chk "v4l2-ctl"       "which v4l2-ctl"    "sudo apt install -y v4l-utils"
chk "camera device"  "ls /dev/video*"    "VM > Removable Devices > connect built-in camera"

echo "== Vosk (Step 12) =="
chk "vosk venv python3" "$HOME/vosk_env/bin/python3 -c 'import vosk'" "run tools/setup_deps.sh"
chk "vosk model"        "test -d $HOME/models/vosk-model-small-en-us-0.15" "run tools/setup_deps.sh"

echo "== this delivery =="
chk "vision.yaml"       "test -f config/vision.yaml"          "copy config/ into the repo"
chk "point_reader.py"   "test -f scripts/point_reader.py"     "copy scripts/ into the repo"
chk "executable bits"   "test -x scripts/point_reader.py"     "chmod +x scripts/*.py"

echo "----------------------------------------"
echo "OK=$pass FAIL=$fail"
[ "$fail" -eq 0 ] || echo "Fix the FAIL items before starting Step 8."
