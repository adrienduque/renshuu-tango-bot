"""Builds the Windows release: python build_exe.py

Creates dist/renshuu-tango-bot, with the program and the data folder that the
user edits, and the same thing as a .zip file for the GitHub releases.
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

NAME = "renshuu-tango-bot"
MIN_PYTHON = (3, 10)
ROOT = Path(__file__).resolve().parent
REQUIREMENTS = ("requirements.txt", "requirements-dev.txt")


def version_numbers(version):
    return [int(number) for number in re.findall(r"\d+", version)]


def environment_problems():
    """What prevents the build here. Newer versions than required are fine."""
    problems = []
    if sys.platform != "win32":
        problems.append("the .exe can only be built on Windows")
    if sys.version_info < MIN_PYTHON:
        problems.append(
            "Python {}.{} or later is required, this is Python {}.{}".format(
                *MIN_PYTHON, *sys.version_info[:2]
            )
        )
        return problems  # the packages cannot be checked with an old Python

    try:
        import tkinter  # noqa: F401
    except ImportError:
        problems.append("tkinter is missing: install Python again with its 'tcl/tk' option")

    from importlib import metadata

    for file in REQUIREMENTS:
        for line in (ROOT / file).read_text(encoding="utf-8").splitlines():
            if "==" not in line:
                continue
            package, required = line.strip().split("==")
            try:
                installed = metadata.version(package)
            except metadata.PackageNotFoundError:
                problems.append(f"{package} {required} or later is required, it is not installed")
                continue
            if version_numbers(installed) < version_numbers(required):
                problems.append(
                    f"{package} {required} or later is required, {installed} is installed"
                )
    return problems


def main():
    problems = environment_problems()
    if problems:
        print("The .exe cannot be built in this environment:")
        for problem in problems:
            print(f"  - {problem}")
        print(f"\nPython used: {sys.executable}")
        print("Activate the virtual environment, then run: pip install -r requirements-dev.txt")
        return 1

    release = ROOT / "dist" / NAME
    shutil.rmtree(release, ignore_errors=True)
    subprocess.run(
        [
            sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
            "--onefile", "--console",
            "--name", NAME,
            "--icon", str(ROOT / "assets" / "icon.ico"),
            "--distpath", str(release),
            str(ROOT / "run.py"),
        ],
        cwd=ROOT,
        check=True,
    )
    shutil.copytree(
        ROOT / "data",
        release / "data",
        ignore=shutil.ignore_patterns("*_kanjis_left.txt"),
        copy_function=shutil.copyfile,
    )
    archive = shutil.make_archive(str(release), "zip", release.parent, NAME)
    print(f"\nDone. Folder: {release}\nFile for the GitHub release: {archive}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
