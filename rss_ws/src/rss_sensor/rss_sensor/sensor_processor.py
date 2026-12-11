
import math

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu, Temperature
from std_msgs.msg import Bool, Int32


class SensorProcessor(Node):

    def __init__(self):
        super().__init__('sensor_processor')

        # Subscribers
        self.ir_sub = self.create_subscription(
            Int32, '/ir_raw', self.ir_callback, 10
        )

        self.encoder_sub = self.create_subscription(
            Int32, '/encoder_data', self.encoder_callback, 10
        )

        self.button_sub = self.create_subscription(
            Bool, '/button_data', self.button_callback, 10
        )

        self.imu_sub = self.create_subscription(
            Imu, '/imu_data', self.imu_callback, 10
        )

        self.temperature_sub = self.create_subscription(
            Temperature, '/temperature',
            self.temperature_callback, 10
        )

        # Processed data publishers
        self.ir_processed_pub = self.create_publisher(
            Int32, '/ir_processed', 10
        )

        self.encoder_delta_pub = self.create_publisher(
            Int32, '/encoder_delta', 10
        )

        self.button_event_pub = self.create_publisher(
            Bool, '/button_pressed', 10
        )

        self.imu_processed_pub = self.create_publisher(
            Imu, '/imu_processed', 10
        )

        self.temperature_valid_pub = self.create_publisher(
            Temperature, '/temperature_valid', 10
        )

        # Internal states
        self.previous_encoder = None
        self.previous_button = False

        self.get_logger().info(
            'Sensor Processor started.'
        )

    def ir_callback(self, msg):
        if msg.data not in (0, 1):
            self.get_logger().warning(
                'Invalid IR data received.'
            )
            return

        processed_msg = Int32()
        processed_msg.data = msg.data

        self.ir_processed_pub.publish(processed_msg)

    def encoder_callback(self, msg):
        if self.previous_encoder is None:
            self.previous_encoder = msg.data
            return

        delta = msg.data - self.previous_encoder
        self.previous_encoder = msg.data

        delta_msg = Int32()
        delta_msg.data = delta

        self.encoder_delta_pub.publish(delta_msg)

    def button_callback(self, msg):
        if msg.data != self.previous_button:
            self.get_logger().info(
                f'Button state changed: {self.previous_button} -> {msg.data}'
            )

        pressed_event = msg.data and not self.previous_button
        self.previous_button = msg.data

        if pressed_event:
            event_msg = Bool()
            event_msg.data = True
            self.button_event_pub.publish(event_msg)
            self.get_logger().info('Published button press event.')

    def imu_callback(self, msg):
        values = [
            msg.linear_acceleration.x,
            msg.linear_acceleration.y,
            msg.linear_acceleration.z,
            msg.angular_velocity.x,
            msg.angular_velocity.y,
            msg.angular_velocity.z
        ]

        if not all(math.isfinite(value) for value in values):
            self.get_logger().warning(
                'Invalid IMU data received.'
            )
            return

        self.imu_processed_pub.publish(msg)

    def temperature_callback(self, msg):
        if not math.isfinite(msg.temperature):
            self.get_logger().warning(
                'Invalid temperature data received.'
            )
            return

        self.temperature_valid_pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)

    node = SensorProcessor()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
