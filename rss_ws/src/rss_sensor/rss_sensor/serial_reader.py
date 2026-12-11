import rclpy
import serial
from rclpy.node import Node

from sensor_msgs.msg import Imu, Temperature
from std_msgs.msg import Bool, Int32


class SerialReader(Node):

    def __init__(self):
        super().__init__('serial_reader')

        self.declare_parameter('port', '/dev/ttyUSB0')
        self.declare_parameter('baudrate', 115200)

        port = self.get_parameter('port').value
        baudrate = self.get_parameter('baudrate').value

        self.ir_pub = self.create_publisher(Int32, '/ir_raw', 10)
        self.encoder_pub = self.create_publisher(
            Int32, '/encoder_data', 10
        )
        self.button_pub = self.create_publisher(
            Bool, '/button_data', 10
        )
        self.imu_pub = self.create_publisher(Imu, '/imu_data', 10)
        self.temperature_pub = self.create_publisher(
            Temperature, '/temperature', 10
        )

        # Non-blocking serial connection
        self.ser = serial.Serial(
            port=port,
            baudrate=baudrate,
            timeout=0
        )

        self.buffer = bytearray()

        self.get_logger().info(
            f'Connected to ESP32: {port} (non-blocking mode)'
        )

        # Check serial buffer every 10 ms
        self.timer = self.create_timer(0.01, self.read_serial)

    def read_serial(self):
        try:
            available = self.ser.in_waiting

            if available <= 0:
                return

            self.buffer.extend(self.ser.read(available))

            # Prevent unlimited buffer growth if data is malformed
            if len(self.buffer) > 4096:
                self.buffer.clear()
                self.get_logger().warning('Serial buffer cleared')
                return

            # Process complete CSV lines only
            while b'\n' in self.buffer:
                line, _, remaining = self.buffer.partition(b'\n')
                self.buffer = bytearray(remaining)

                self.process_line(line)

        except serial.SerialException as error:
            self.get_logger().error(f'Serial error: {error}')

    def process_line(self, raw_line):
        line = raw_line.decode(
            'utf-8',
            errors='ignore'
        ).strip()

        if not line:
            return

        values = line.split(',')

        if len(values) != 11:
            return

        try:
            ir = int(values[1])
            encoder = int(values[2])
            button = int(values[3])

            ax = float(values[4])
            ay = float(values[5])
            az = float(values[6])

            gx = float(values[7])
            gy = float(values[8])
            gz = float(values[9])

            temperature = float(values[10])

        except ValueError:
            return

        if ir not in (0, 1) or button not in (0, 1):
            return

        ir_msg = Int32()
        ir_msg.data = ir
        self.ir_pub.publish(ir_msg)

        encoder_msg = Int32()
        encoder_msg.data = encoder
        self.encoder_pub.publish(encoder_msg)

        button_msg = Bool()
        button_msg.data = bool(button)
        self.button_pub.publish(button_msg)

        imu_msg = Imu()
        imu_msg.header.stamp = self.get_clock().now().to_msg()
        imu_msg.header.frame_id = 'imu_link'

        imu_msg.linear_acceleration.x = ax
        imu_msg.linear_acceleration.y = ay
        imu_msg.linear_acceleration.z = az

        imu_msg.angular_velocity.x = gx
        imu_msg.angular_velocity.y = gy
        imu_msg.angular_velocity.z = gz

        # Orientation is not estimated by the MPU6050 here.
        imu_msg.orientation_covariance[0] = -1.0

        self.imu_pub.publish(imu_msg)

        temp_msg = Temperature()
        temp_msg.header.stamp = self.get_clock().now().to_msg()
        temp_msg.header.frame_id = 'imu_link'
        temp_msg.temperature = temperature
        self.temperature_pub.publish(temp_msg)


def main(args=None):
    rclpy.init(args=args)
    node = None

    try:
        node = SerialReader()
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    except serial.SerialException as error:
        print(f'Serial connection failed: {error}')

    finally:
        if node is not None:
            node.ser.close()
            node.destroy_node()

        rclpy.shutdown()


if __name__ == '__main__':
    main()
