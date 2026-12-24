#!/bin/bash
# Prints the copy-paste verification commands for Steps 8-14.
# Run after tools/check_env.sh is all OK. Each line is meant to be executed
# by hand in a sourced terminal (new terminal: source devel/setup.bash).
cat <<'EOF'
===================== Step 8: camera + face detection =====================
# terminal 1
roslaunch water_patrol water_patrol.launch
# terminal 2 (or use launch/vision_speech.launch which already includes it)
roslaunch opencv_apps face_detection.launch image:=/water_patrol/usb_cam/image_raw
# terminal 3
rostopic hz /water_patrol/usb_cam/image_raw
rostopic echo /water_patrol/face_detection/faces      # faces: [x: ...] when a face is in frame
rqt_image_view                                      # save q3_zxy_image_raw.png
# evidence: q3_zxy_face_on.png / q3_zxy_face_off.png

===================== Step 9 + 10: point_reader ============================
# generate and print tags first (no account needed)
python2 tools/generate_aruco_tags.py
# terminal 1
roslaunch water_patrol vision_speech.launch
# terminal 2
rostopic echo /water_patrol/station                   # point at tag 2 -> id=2, name=point_2
# offline calibration on the 20 printed samples (never on the 40 sealed ones)
python2 scripts/calibrate_vision.py config/vision.yaml ~/calib_samples
# evidence: q3_zxy_station_tag2.png

===================== Step 11: hand_detector ===============================
rostopic echo /water_patrol/gesture                   # palm / fist / thumbs_up, 5-frame debounce
# record a short clip of each gesture for the video

===================== Step 12: Vosk offline STT ============================
# (setup_deps.sh already installed venv + model)
$HOME/vosk_env/bin/python3 scripts/transcribe.py /tmp/test.wav   # needs a 16 kHz mono S16_LE wav
arecord -f S16_LE -r 16000 -c 1 -d 2 /tmp/test.wav               # say "start round"
rostopic echo /water_patrol/speech_text              # "start round" within 1-2 s
# 10 trials per command word, keep the count for Step 20 evaluation

===================== Step 13: intent_parser ===============================
python2 scripts/test_intent_parser.py                # 14/14 passed expected
rostopic pub -1 /water_patrol/speech_text std_msgs/String "data: 'start round'"
rostopic echo /water_patrol/command                  # verb: start, target: ''
rostopic echo /water_patrol/event                    # transcript + verb log
# evidence: q3_zxy_command.png

===================== Step 14: speech_output ===============================
rostopic pub -1 /water_patrol/say std_msgs/String "data: 'hello'"   # audible speech
# check: rosnode list | grep soundplay ; VM sound card connected, volume up
# evidence: q3_zxy_say.png

===================== full 8-14 launch ====================================
roslaunch water_patrol vision_speech.launch
rosnode list | grep water_patrol
rostopic list | grep water_patrol
rqt_graph                                           # save q3_zxy_rqt_graph.png
EOF
