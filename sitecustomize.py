import os
import sys

pkg_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".local_packages")
if os.path.isdir(pkg_dir) and pkg_dir not in sys.path:
    sys.path.append(pkg_dir)
