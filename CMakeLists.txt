cmake_minimum_required(VERSION 3.0.2)
project(project_ulgen)

find_package(catkin REQUIRED COMPONENTS
  rospy
  std_msgs
  sensor_msgs
  message_generation
)

## Ortak mesajlar (msg/ klasoru)
add_message_files(
  FILES
  TargetInfo.msg
)

generate_messages(
  DEPENDENCIES
  std_msgs
)

catkin_package(
  CATKIN_DEPENDS rospy std_msgs sensor_msgs message_runtime
)
