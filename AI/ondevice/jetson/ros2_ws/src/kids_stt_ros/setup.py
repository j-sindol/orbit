import os
import sys
from glob import glob
from typing import List, Tuple

from setuptools import find_packages, setup

package_name = "kids_stt_ros"

if "--editable" in sys.argv:
    sys.argv.remove("--editable")

if "--build-directory" in sys.argv:
    i = sys.argv.index("--build-directory")
    del sys.argv[i : i + 2]


def _as_posix(path: str) -> str:
    return path.replace(os.sep, "/")


def _data_files_for_tree(root_dir: str) -> List[Tuple[str, List[str]]]:
    items: List[Tuple[str, List[str]]] = []
    if not os.path.isdir(root_dir):
        return items
    for root, _dirs, files in os.walk(root_dir):
        if not files:
            continue
        resolved_files: List[str] = []
        for f in files:
            src = os.path.join(root, f)
            # Only install regular files. This avoids failing builds when the tree
            # contains broken symlinks or non-file entries.
            try:
                if not os.path.isfile(src) or os.path.islink(src):
                    continue
            except Exception:
                continue
            resolved_files.append(_as_posix(src))

        if not resolved_files:
            continue
        rel_dir = _as_posix(root)
        install_dir = _as_posix(os.path.join("share", package_name, rel_dir))
        items.append(
            (install_dir, resolved_files)
        )
    return items


setup(
    name=package_name,
    version="0.0.1",
    packages=find_packages(exclude=["test"]),
    data_files=_data_files_for_tree("models")
    + _data_files_for_tree("sample")
    + [
        (
            "share/ament_index/resource_index/packages",
            ["resource/" + package_name],
        ),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/config", glob("config/*.yaml")),
        (os.path.join("share", package_name, "launch"), glob("launch/*.py")),
        (os.path.join("lib", package_name), ["scripts/jetson_stt_node"]),
    ],
    install_requires=[
        "setuptools",
        "faster-whisper",
    ],
    zip_safe=True,
    maintainer='a304',
    maintainer_email='a304@todo.todo',
    description="Jetson STT ROS2 nodes (faster-whisper).",
    license="Proprietary",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "jetson_stt_node = kids_stt_ros.jetson_stt_node:main",
        ],
    },
)
