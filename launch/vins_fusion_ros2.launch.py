from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare
from launch_ros.actions import Node

def generate_launch_description():
    config_file = PathJoinSubstitution([
        FindPackageShare('vins_fusion_ros2'),
        'config',
        'euroc',
        'euroc_mono_imu_config.yaml',
    ])

    return LaunchDescription([
        DeclareLaunchArgument('config_file', default_value=config_file,
                              description='Absolute path to the VINS OpenCV YAML configuration'),
        DeclareLaunchArgument('use_sim_time', default_value='true',
                              description='Use the ROS clock published by bag playback'),
        Node(
            package='vins_fusion_ros2',
            executable='vins_fusion_ros2_node',
            name='vins_fusion_ros2_node',
            output='screen',
            emulate_tty=True,
            parameters=[{
                'use_sim_time': ParameterValue(LaunchConfiguration('use_sim_time'), value_type=bool),
                'config_file': ParameterValue(LaunchConfiguration('config_file'), value_type=str),
            }],
        )
    ])

