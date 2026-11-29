# ROS 2 / Gazebo integration scaffold

This folder is an integration plan, not a working ROS 2 or Gazebo launch package. The current desktop simulation is ROS-independent. The target for the documented WSL Ubuntu 24.04 setup is ROS 2 Jazzy with Gazebo Harmonic; confirm official package availability for the machine before installing.

## Recommended data flow

```text
VL53L5CX bridge ──► /tof/zones (custom range-grid message)
HC-SR04 bridge ───► /range/left, /range/front, /range/right (sensor_msgs/Range)
ESP32 encoders ───► /wheel/odometry
MPU6050 bridge ───► /imu/data
NEO-6M bridge ────► /gps/fix
                         │
robot_localization EKF ─► /odometry/filtered + odom→base_link TF
range sensors ──────────► local occupancy/costmap (base_link → map transforms)
global planner ─────────► path
local controller ───────► /cmd_vel
diff_drive_controller ──► wheel joints / motor interface
```

Use `map`, `odom`, `base_link`, `tof_link`, and individual ultrasonic frames consistently. The ToF grid needs a dedicated message or a carefully defined `PointCloud2`/`LaserScan` projection; do not publish an 8×8 image as if it were a planar laser scan without documenting the projection. Use `robot_localization` for the production ROS pose-fusion node rather than treating the Python demonstration EKF as production-ready.

## Port sequence

1. Install ROS 2 Jazzy on a supported Ubuntu 24.04 environment; WSL GUI/Gazebo integration may need separate setup.
2. Add sensor drivers and `tf` mounting transforms; inspect rates, timestamps, units and invalid returns before mapping.
3. Bring up `robot_state_publisher`, `robot_localization` and the differential-drive controller. Verify `/tf`, `/odom`, `/imu/data`, `/gps/fix` and wheel feedback.
4. Add Nav2 costmaps and a baseline planner/controller first. Then port D* Lite as a Nav2 planner plugin and DWA as a controller plugin or evaluate the supported controller plugin architecture.
5. Create the Gazebo Harmonic differential-drive model, sensor plugins, world and ros_gz bridges. Match wheel geometry and sensor poses to the physical platform.
6. Only after simulation tests pass, connect ESP32 hardware. Keep emergency stop and command timeout independent of the desktop navigation stack.

No ROS package, plugin, launch file, Gazebo world, ESP32 bridge or physical driver is claimed as implemented in this starter. The module interfaces in `../simulator.py`, `../sensors.py`, `../mapping.py`, and `../control.py` are the software boundaries to port.

## Official references

- [ROS 2 Jazzy installation guide](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html)
- [Nav2 Jazzy documentation](https://docs.nav2.org/jazzy/)
- [Nav2 sensor mapping/localization guide](https://docs.nav2.org/jazzy/configuration_and_development/first_time_robot_setup_guide/)
- [robot_localization package documentation](https://docs.ros.org/en/rolling/p/robot_localization/)
- [gz_ros2_control compatibility table](https://github.com/ros-controls/gz_ros2_control#compatibility-matrix)

