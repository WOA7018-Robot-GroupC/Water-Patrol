#!/bin/bash
# Prints the copy-paste verification commands for Steps 15-17 (autonomy core).
# Run in the VM after tools/check_env.sh is all OK and the workspace is built:
#     source devel/setup.bash
# Each line is meant for a separate sourced terminal.
cat <<'EOF'
===================== Step 15: mission_manager FSM =========================
# terminal 1 -- launch the autonomy core alone (camera included once)
roslaunch water_patrol autonomy.launch
# if vision_speech.launch is already running, never start usb_cam twice:
# roslaunch water_patrol autonomy.launch include_camera:=false

# terminal 2 -- watch the FSM outputs
rostopic echo /water_patrol/state
rostopic echo /water_patrol/event
rostopic echo /water_patrol/say
rostopic echo /water_patrol/cmd_vel

# terminal 3 -- drive a full round with HAND-PUBLISHED fake inputs
rostopic pub -1 /water_patrol/command water_patrol/Command "verb: 'start' target: ''"
# state: IDLE -> TRAVELLING ; say: next: pressure gauge
rostopic pub -1 /water_patrol/nav_status std_msgs/String "data: 'arrived:1'"
# state: TRAVELLING -> INSPECTING
rostopic pub -1 /water_patrol/station water_patrol/Station \
  "id: 1 name: 'pressure gauge' reading: 0.62 ok: true"
# state: INSPECTING -> TRAVELLING ; say: next: indicator lamp
# repeat arrived:<id> + station for ids 2..5 -> REPORTING -> IDLE
# evidence: q3_zxy_state.png / q3_zxy_event.png / q3_zxy_say.png

# pause / resume / acknowledge / report / stop
rostopic pub -1 /water_patrol/command water_patrol/Command "verb: 'stop' target: ''"
rostopic pub -1 /water_patrol/command water_patrol/Command "verb: 'resume' target: ''"
rostopic pub -1 /water_patrol/gesture std_msgs/String "data: 'palm'"    # pauses the round
rostopic pub -1 /water_patrol/gesture std_msgs/String "data: 'thumbs_up'"

# abort service (dashboard uses this in Step 18)
rosservice call /water_patrol/abort
# expect: success: True, FSM back to IDLE

# three-line action client (checks the mission action server)
python2 - <<'PY'
import rospy, actionlib
from water_patrol.msg import RunInspectionAction, RunInspectionGoal
rospy.init_node('zxy_action_client')
c = actionlib.SimpleActionClient('mission', RunInspectionAction)
c.wait_for_server(); c.send_goal(RunInspectionGoal()); c.wait_for_result()
print('result:', c.get_result().summary)
PY
# evidence: q3_zxy_mission_action.png

# alarm re-plan BEFORE wiring real vision nodes
rostopic pub -1 /water_patrol/alarm std_msgs/String "data: 'gate hoist stuck'"
# expect: TRAVELLING/INSPECTING -> ALERTING, "gate hoist" at queue head,
#         say: alarm at gate hoist ; ack returns to TRAVELLING
rostopic pub -1 /water_patrol/command water_patrol/Command "verb: 'ack' target: ''"

===================== Step 16: telemetry_bridge + alarm_simulator ==========
# ALWAYS use the full namespace for services (classic namespace bug)
rosservice call /water_patrol/get_reading "point_id: '1'"
# expect: value: 0.62  ok: True   (from config/site_data.json)
rosservice call /water_patrol/get_reading "point_id: '99'"
# expect: value: 0.0   ok: False + a warning in the node log
# evidence: q3_zxy_get_reading.png

# manual alarm injection (or wait ~alarm_delay = 20 s after TRAVELLING)
rostopic pub -1 /water_patrol/alarm std_msgs/String "data: 'gate hoist stuck'"
rostopic echo /water_patrol/alarm
# exactly ONE alarm per round; evidence: q3_zxy_alarm.png

===================== Step 17: base_simulator ==============================
# terminal 1 (if not already running)
roslaunch water_patrol autonomy.launch
# terminal 2
rostopic echo /water_patrol/nav_status
# terminal 3 -- publish a Twist continuously; base_simulator integrates at 10 Hz
rostopic pub -r 10 /water_patrol/cmd_vel geometry_msgs/Twist \
  "linear: {x: 0.2, y: 0.0, z: 0.0} angular: {x: 0.0, y: 0.0, z: 0.0}"
# expect: "moving" heartbeat, then arrived:1 ... arrived:5
# time_scale=5 in autonomy.launch -> 5x faster; mention the scale in the video
# evidence: q3_zxy_nav_status.png / q3_zxy_cmd_vel.png

===================== full graph ===========================================
rosnode list | grep water_patrol
rostopic list | grep water_patrol
rqt_graph                                  # save q3_zxy_rqt_graph.png

===================== offline self-test (no VM needed) =====================
python tools/mission_fsm_selftest.py       # 44/44 expected
EOF
