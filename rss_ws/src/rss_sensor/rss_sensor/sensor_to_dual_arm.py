import rclpy
from rclpy.node import Node

from std_msgs.msg import Int32
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint


class SensorToDualArm(Node):

    def __init__(self):
        super().__init__('sensor_to_dual_arm')

        self.joint_names = [
            'left_joint_1',
            'left_joint_2',
            'left_joint_3',
            'left_joint_4',
            'left_joint_5',
            'left_joint_6',
            'left_joint_7',
        ]

        self.joint_positions = {}
        self.encoder_count = None

        self.enabled = False
        self.encoder_baseline = None
        self.start_position = None
        self.last_target = None

        self.angle_per_count = 0.01
        self.max_angle_change = 0.3

        self.trajectory_pub = self.create_publisher(
            JointTrajectory,
            '/left_joint_trajectory_controller/joint_trajectory',
            10
        )

        self.create_subscription(
            Int32, '/ir_raw', self.ir_callback, 10
        )

        self.create_subscription(
            Int32, '/encoder_data', self.encoder_callback, 10
        )

        self.create_subscription(
            JointState, '/joint_states', self.joint_callback, 10
        )

        self.get_logger().info(
            'Sensor-to-dual-arm controller ready. '
            'Cover IR sensor to enable encoder control.'
        )

    def joint_callback(self, msg):
        for name, position in zip(msg.name, msg.position):
            self.joint_positions[name] = position

    def ir_callback(self, msg):
        should_enable = (msg.data == 0)

        if should_enable and not self.enabled:
            self.enabled = True
            self.reset_baseline()
            self.get_logger().info(
                'IR covered: encoder control enabled.'
            )

        elif not should_enable and self.enabled:
            self.enabled = False
            self.encoder_baseline = None
            self.start_position = None
            self.last_target = None
            self.get_logger().info(
                'IR uncovered: encoder control disabled. '
                'Holding last target.'
            )

    def reset_baseline(self):
        if (
            self.encoder_count is not None
            and 'left_joint_1' in self.joint_positions
        ):
            self.encoder_baseline = self.encoder_count
            self.start_position = self.joint_positions[
                'left_joint_1'
            ]
            self.last_target = self.start_position

    def encoder_callback(self, msg):
        self.encoder_count = msg.data

        if not self.enabled:
            return

        if self.encoder_baseline is None:
            self.reset_baseline()
            return

        if self.start_position is None:
            return

        delta = self.encoder_count - self.encoder_baseline

        target = (
            self.start_position
            + delta * self.angle_per_count
        )

        lower_limit = (
            self.start_position - self.max_angle_change
        )
        upper_limit = (
            self.start_position + self.max_angle_change
        )

        target = max(lower_limit, min(upper_limit, target))

        if target == self.last_target:
            return

        if not all(
            name in self.joint_positions
            for name in self.joint_names
        ):
            return

        self.publish_trajectory(target)
        self.last_target = target

    def publish_trajectory(self, target):
        trajectory = JointTrajectory()
        trajectory.joint_names = self.joint_names

        point = JointTrajectoryPoint()

        positions = [
            self.joint_positions[name]
            for name in self.joint_names
        ]

        positions[0] = target

        point.positions = positions
        point.time_from_start.sec = 0
        point.time_from_start.nanosec = 250000000

        trajectory.points.append(point)

        self.trajectory_pub.publish(trajectory)

        self.get_logger().info(
            f'left_joint_1 target: {target:.3f} rad'
        )


def main(args=None):
    rclpy.init(args=args)
    node = SensorToDualArm()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
