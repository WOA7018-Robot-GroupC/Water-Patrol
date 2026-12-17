cmake_minimum_required(VERSION 3.0.2)
project(water_patrol)

find_package(catkin REQUIRED COMPONENTS
  rospy
  std_msgs
  std_srvs
  sensor_msgs
  geometry_msgs
  actionlib
  actionlib_msgs
  cv_bridge
  message_generation
)

# ---- custom interfaces (Detailed Design, Step 6) ----
add_message_files(
  FILES
  Station.msg
  Command.msg
)
add_service_files(
  FILES
  GetReading.srv
)
add_action_files(
  FILES
  RunInspection.action
)
generate_messages(
  DEPENDENCIES
  std_msgs
  actionlib_msgs
)

catkin_package(
  CATKIN_DEPENDS
    rospy
    std_msgs
    std_srvs
    sensor_msgs
    geometry_msgs
    actionlib
    actionlib_msgs
    message_runtime
)

catkin_install_python(PROGRAMS
  # scripts/point_reader.py
  # scripts/hand_detector.py
  # scripts/voice_listener.py
  # scripts/intent_parser.py
  # scripts/speech_output.py
  # scripts/mission_manager.py
  # scripts/base_simulator.py
  # scripts/telemetry_bridge.py
  # scripts/alarm_simulator.py
  # scripts/web_dashboard.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)
