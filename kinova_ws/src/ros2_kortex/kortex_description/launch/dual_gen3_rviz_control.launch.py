from launch import LaunchDescription
from launch.actions import RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.substitutions import Command, FindExecutable, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    robot_description_content = Command([
        FindExecutable(name="xacro"),
        " ",
        PathJoinSubstitution([
            FindPackageShare("kortex_description"),
            "robots",
            "dual_gen3.urdf.xacro",
        ]),
    ])

    robot_description = {
        "robot_description": robot_description_content
    }

    controllers_file = PathJoinSubstitution([
        FindPackageShare("kortex_description"),
        "config",
        "dual_gen3_controllers.yaml",
    ])

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher",
        output="screen",
        parameters=[robot_description],
    )

    control_node = Node(
        package="controller_manager",
        executable="ros2_control_node",
        parameters=[
            robot_description,
            controllers_file,
        ],
        output="screen",
    )

    joint_state_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "joint_state_broadcaster",
            "--controller-manager",
            "/controller_manager",
        ],
        output="screen",
    )

    left_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "left_joint_trajectory_controller",
            "--controller-manager",
            "/controller_manager",
        ],
        output="screen",
    )

    right_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "right_joint_trajectory_controller",
            "--controller-manager",
            "/controller_manager",
        ],
        output="screen",
    )

    start_left_after_broadcaster = RegisterEventHandler(
        OnProcessExit(
            target_action=joint_state_spawner,
            on_exit=lambda event, context: (
                [left_spawner] if event.returncode == 0 else []
            ),
        )
    )

    start_right_after_left = RegisterEventHandler(
        OnProcessExit(
            target_action=left_spawner,
            on_exit=lambda event, context: (
                [right_spawner] if event.returncode == 0 else []
            ),
        )
    )

    return LaunchDescription([
        robot_state_publisher,
        control_node,
        joint_state_spawner,
        start_left_after_broadcaster,
        start_right_after_left,
    ])
