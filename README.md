# RSS Project – ESP32 Sensor Integration with Dual Kinova Gen3

A ROS 2 project developed for the Robotic Sensor Systems (RSS) course at RWTH Aachen University.

The project connects an ESP32-based sensor system to ROS 2 and demonstrates sensor-driven control of a simulated dual Kinova Gen3 robot.

## 1. Project Structure

```text
RSS-Project/
├── README.md
├── .gitignore
├── rss_ws/
│   └── src/
│       └── rss_sensor/
│           ├── rss_sensor/
│           │   ├── serial_reader.py
│           │   ├── sensor_processor.py
│           │   └── sensor_to_dual_arm.py
│           ├── package.xml
│           └── setup.py
└── kinova_ws/
    └── src/
        └── ros2_kortex/
            └── kortex_description/
                ├── config/
                │   └── dual_gen3_controllers.yaml
                ├── launch/
                │   ├── dual_gen3_control.launch.py
                │   ├── dual_gen3_rviz_control.launch.py
                │   └── dual_view_robot.launch.py
                ├── robots/
                │   └── dual_gen3.urdf.xacro
                └── rviz/
                    └── dual_gen3.rviz
```

The Kinova source is based on the official repository:

https://github.com/Kinovarobotics/ros2_kortex

Upstream revision:
`462dab9aa4732d733be55e1846530dd920c7c7d3`

The dual-arm description, controller configuration and launch files are project-specific additions.

## 2. Environment

Developed and tested with:

- Ubuntu 24.04
- ROS 2 Jazzy
- WSL2 on Windows
- Python 3
- ESP32 DevKit V1
- Kinova Gen3 7-DOF dual-arm model

The Kinova robot currently uses ROS 2 mock hardware. No physical Kinova robot is required.

## 3. Sensor Hardware

### Components

- ESP32 DevKit V1
- FC-51 infrared obstacle sensor
- MPU6050 IMU
- Rotary encoder with push button

### Pin Connections

| Component | ESP32 Pin |
|---|---:|
| FC-51 OUT | GPIO 21 |
| MPU6050 SDA | GPIO 22 |
| MPU6050 SCL | GPIO 23 |
| Encoder CLK | GPIO 4 |
| Encoder DT | GPIO 2 |
| Encoder SW | GPIO 18 |

The sensor system communicates with ROS 2 through USB serial.

Serial settings:

- Baud rate: 115200
- Expected update frequency: approximately 20 Hz
- Data format: CSV

Expected CSV field order:

```text
time,ir,encoder,button,ax,ay,az,gx,gy,gz,temp
```

The ROS 2 serial reader expects 11 fields per data line.

IR sensor convention:

- `1`: no obstacle detected
- `0`: obstacle detected

**Firmware note:** The ESP32 firmware source is not included in this repository. The firmware must be provided separately and configured to output the CSV format above.

## 4. ROS 2 Sensor Package

Package name: `rss_sensor`

### Nodes

| Node | Function |
|---|---|
| `serial_reader` | Reads ESP32 serial data and publishes raw sensor topics |
| `sensor_processor` | Validates and processes sensor data |
| `sensor_to_dual_arm` | Maps IR and encoder input to the simulated left arm |

### Raw Topics

| Topic | Message Type |
|---|---|
| `/ir_raw` | `std_msgs/msg/Int32` |
| `/encoder_data` | `std_msgs/msg/Int32` |
| `/button_data` | `std_msgs/msg/Bool` |
| `/imu_data` | `sensor_msgs/msg/Imu` |
| `/temperature` | `sensor_msgs/msg/Temperature` |

### Processed Topics

| Topic | Message Type |
|---|---|
| `/ir_processed` | `std_msgs/msg/Int32` |
| `/encoder_delta` | `std_msgs/msg/Int32` |
| `/button_pressed` | `std_msgs/msg/Bool` |
| `/imu_processed` | `sensor_msgs/msg/Imu` |
| `/temperature_valid` | `sensor_msgs/msg/Temperature` |

The serial reader publishes raw sensor measurements. The processor performs basic validation, calculates encoder increments and detects button press events.

## 5. Dual Kinova Gen3 Simulation

The project contains a dual Kinova Gen3 7-DOF robot model.

Total: 14 robot joints.

Joint naming:

- `left_joint_1` to `left_joint_7`
- `right_joint_1` to `right_joint_7`

The controller configuration includes:

- `joint_state_broadcaster`
- `left_joint_trajectory_controller`
- `right_joint_trajectory_controller`

Both arms use position command interfaces.

The simulation uses mock hardware and does not control a physical robot.

## 6. Sensor-to-Robot Control

The `sensor_to_dual_arm` node subscribes to:

- `/ir_raw`
- `/encoder_data`
- `/joint_states`

It publishes trajectories to:

`/left_joint_trajectory_controller/joint_trajectory`

Current control behavior:

1. When the IR sensor is covered (`0`), encoder-based control is enabled.
2. Encoder movement changes the target position of `left_joint_1`.
3. Each encoder count corresponds to approximately 0.01 rad.
4. The target movement is limited to ±0.3 rad relative to the initial joint position.
5. When the IR sensor is uncovered (`1`), the current target is held.
6. The remaining six left-arm joints retain their current positions.

The encoder button is published as a ROS 2 topic but is not currently used by the robot control logic.

The sensor-to-arm node subscribes directly to raw sensor topics. The processor node is independent and can be run separately.

## 7. Installation and Build

Install ROS 2 Jazzy first:

https://docs.ros.org/en/jazzy/Installation.html

Install the core dependencies:

```bash
sudo apt update
sudo apt install -y \
  ros-jazzy-xacro \
  ros-jazzy-ros2-control \
  ros-jazzy-ros2-controllers \
  ros-jazzy-robot-state-publisher \
  ros-jazzy-rviz2 \
  python3-serial
```

### Build the sensor workspace

```bash
cd ~/RSS-Project/rss_ws

source /opt/ros/jazzy/setup.bash

colcon build --packages-select rss_sensor --symlink-install

source install/setup.bash
```

### Build the Kinova description package

```bash
cd ~/RSS-Project/kinova_ws

source /opt/ros/jazzy/setup.bash

colcon build --packages-select kortex_description --symlink-install

source install/setup.bash
```

The `kortex_description` package has been built successfully in the development environment. The full Kinova repository contains additional packages and optional integrations that are not required for this mock dual-arm demonstration.

## 8. Running the Demonstration

Open separate terminals for the following processes. Source the relevant workspace in each terminal.

### Terminal 1 – Start the dual-arm controllers

```bash
source /opt/ros/jazzy/setup.bash
source ~/RSS-Project/kinova_ws/install/setup.bash

ros2 launch kortex_description dual_gen3_rviz_control.launch.py
```

This starts the robot description, ros2_control and the joint controllers.

Despite its filename, this launch file does not start RViz.

### Terminal 2 – Start RViz

```bash
source /opt/ros/jazzy/setup.bash
source ~/RSS-Project/kinova_ws/install/setup.bash

rviz2 -d $(ros2 pkg prefix kortex_description)/share/kortex_description/rviz/dual_gen3.rviz
```

### Terminal 3 – Start the ESP32 serial reader

Connect the ESP32 to the computer and make it available to WSL2.

For Windows WSL2 users, USB forwarding can be performed with `usbipd` in PowerShell:

```powershell
usbipd list
usbipd attach --wsl --busid <BUSID>
```

Replace `<BUSID>` with the ESP32 device bus ID shown by `usbipd list`.

Inside WSL2, identify the serial device:

```bash
ls /dev/ttyUSB* /dev/ttyACM* 2>/dev/null
```

The device may be `/dev/ttyUSB0` or `/dev/ttyACM0`; do not assume the name is always the same.

If necessary, add the current user to the serial-access group:

```bash
sudo usermod -aG dialout $USER
```

Log out and back in for the group change to take effect.

Start the reader, replacing the port if necessary:

```bash
source /opt/ros/jazzy/setup.bash
source ~/RSS-Project/rss_ws/install/setup.bash

ros2 run rss_sensor serial_reader --ros-args -p port:=/dev/ttyUSB0 -p baudrate:=115200
```

### Terminal 4 – Start sensor-to-robot control

```bash
source /opt/ros/jazzy/setup.bash
source ~/RSS-Project/rss_ws/install/setup.bash

ros2 run rss_sensor sensor_to_dual_arm
```

### Optional Terminal 5 – Start sensor processing

```bash
source /opt/ros/jazzy/setup.bash
source ~/RSS-Project/rss_ws/install/setup.bash

ros2 run rss_sensor sensor_processor
```

The processor is optional for the current sensor-to-arm demonstration.

Do not start `dual_view_robot.launch.py` at the same time as the dual-arm control launch. It starts a separate robot-state and visualization setup rather than the controller-based simulation.

## 9. Verification

Useful commands:

```bash
ros2 node list
ros2 topic list
ros2 topic echo /ir_raw
ros2 topic echo /encoder_data
ros2 topic echo /joint_states
ros2 control list_controllers
```

To inspect the left-arm trajectory topic:

```bash
ros2 topic info /left_joint_trajectory_controller/joint_trajectory
```

## 10. Current Project Status and Limitations

### Implemented and tested

- ESP32 serial data reception through USB.
- ROS 2 publication of IR, encoder, button, IMU and temperature data.
- Basic sensor data processing and validation.
- Dual Kinova Gen3 7-DOF robot description.
- Mock hardware control for both arms.
- RViz visualization of the dual-arm model.
- Encoder-based control of `left_joint_1`.
- End-to-end demonstration of sensor input changing the simulated joint target.

### Not implemented

- Wi-Fi sensor data transmission; current communication uses USB serial.
- Mapping sensor input to all joints of both arms.
- Gripper control.
- Use of the encoder button in robot control.
- ESP32 firmware source in this repository.
- Physical robot control.

These limitations should be considered when extending or presenting the project.

## 11. Notes for Further Development

The repository is intended as a handover point for the project team.

Suggested next steps for the team include:

- Add and document the ESP32 firmware.
- Verify the setup on another computer.
- Extend the sensor-to-joint mapping.
- Implement gripper control if required.
- Complete the remaining course deliverables and presentation.
# RSS_Project_11-12-26
