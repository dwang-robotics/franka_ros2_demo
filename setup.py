from glob import glob

from setuptools import find_packages, setup

package_name = "franka_ros2_demo"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="dwang",
    maintainer_email="you@example.com",
    description="Franka Panda in Isaac Sim driven over ROS 2",
    license="MIT",
    entry_points={
        "console_scripts": [
            "wave = franka_ros2_demo.wave:main",
            "image_saver = franka_ros2_demo.image_saver:main",
        ],
    },
)
