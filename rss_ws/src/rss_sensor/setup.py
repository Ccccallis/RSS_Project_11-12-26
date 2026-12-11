from setuptools import find_packages, setup

package_name = 'rss_sensor'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        (
            'share/ament_index/resource_index/packages',
            ['resource/' + package_name]
        ),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='bixuan',
    maintainer_email='bixuan.jiang@rwth-aachen.de',
    description='ROS 2 package for reading and processing sensor data from ESP32.',
    license='MIT',
    extras_require={
        'test': ['pytest'],
    },
    entry_points={
        'console_scripts': [
            'serial_reader = rss_sensor.serial_reader:main',
            'sensor_processor = rss_sensor.sensor_processor:main',
            'sensor_to_dual_arm = rss_sensor.sensor_to_dual_arm:main',
        ],
    },
)
