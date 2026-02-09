import os
import sys
from glob import glob

from setuptools import find_packages, setup

package_name = "kids_ws_ros"

if "--editable" in sys.argv:
    sys.argv.remove("--editable")

if "--build-directory" in sys.argv:
    i = sys.argv.index("--build-directory")
    del sys.argv[i : i + 2]

setup(
    name=package_name,
    version="0.0.1",
    packages=find_packages(exclude=["test"]),
    data_files=[
        (
            "share/ament_index/resource_index/packages",
            [
                "resource/" + package_name,
            ],
        ),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/config", glob("config/*.yaml")),
        (os.path.join("share", package_name, "launch"), glob("launch/*.py")),
        (os.path.join("lib", package_name), [
            "scripts/jetson_ws_chat_node",
            "scripts/jetson_mqtt_bridge_node",
            "scripts/jetson_mqtt_response_node",
        ]),
    ],
    install_requires=[
        "setuptools",
        "websockets>=11.0",
        "paho-mqtt>=1.6",
    ],
    zip_safe=True,
    maintainer='a304',
    maintainer_email='a304@todo.todo',
    description="Jetson WS bridge ROS2 nodes (WebSocket client).",
    license="Proprietary",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "jetson_ws_chat_node = kids_ws_ros.jetson_ws_chat_node:main",
            "jetson_mqtt_bridge_node = kids_ws_ros.jetson_mqtt_bridge_node:main",
            "jetson_mqtt_response_node = kids_ws_ros.jetson_mqtt_response_node:main",
        ],
    },
)
