import os
import sys
from glob import glob

from setuptools import find_packages, setup

package_name = "kids_google_tts_ros"

if "--editable" in sys.argv:
    sys.argv.remove("--editable")

if "--build-directory" in sys.argv:
    i = sys.argv.index("--build-directory")
    del sys.argv[i : i + 2]


def _as_posix(path: str) -> str:
    return path.replace(os.sep, "/")


def _data_files_for_tree(root_dir: str):
    items = []
    if not os.path.isdir(root_dir):
        return items
    for root, _dirs, files in os.walk(root_dir):
        if not files:
            continue
        rel_dir = _as_posix(root)
        install_dir = _as_posix(os.path.join("share", package_name, rel_dir))
        items.append((install_dir, [_as_posix(os.path.join(root, f)) for f in files]))
    return items


setup(
    name=package_name,
    version="0.0.1",
    packages=find_packages(exclude=["test"]),
    data_files=_data_files_for_tree("config")
    + _data_files_for_tree("launch")
    + [
        (
            "share/ament_index/resource_index/packages",
            ["resource/" + package_name],
        ),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/config", glob("config/*.yaml")),
        (os.path.join("share", package_name, "launch"), glob("launch/*.py")),
        (os.path.join("lib", package_name), ["scripts/google_tts_node"]),
    ],
    install_requires=[
        "setuptools",
        "google-cloud-texttospeech",
        "simpleaudio",
    ],
    zip_safe=True,
    maintainer="a304",
    maintainer_email="a304@todo.todo",
    description="Google Cloud TTS playback ROS2 node for Jetson.",
    license="Proprietary",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "google_tts_node = kids_google_tts_ros.google_tts_node:main",
        ],
    },
)
