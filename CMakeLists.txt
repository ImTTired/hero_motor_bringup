cmake_minimum_required(VERSION 3.0.2)
project(hero_motor_bringup)

find_package(catkin REQUIRED)

catkin_package()

install(
  DIRECTORY config launch urdf rviz
  DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION}
)
