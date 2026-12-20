"""Build the DeckSmith Windows installer executable using Pynsist and NSIS."""

import shutil
import subprocess
from pathlib import Path

import toml
from packaging.markers import Marker, default_environment

TARGET_PYTHON_VERSION = "3.11.0"
TARGET_PYTHON_SHORT_VERSION = ".".join(TARGET_PYTHON_VERSION.split(".")[:2])


def build_target_marker_environment():
    """Return a PEP 508 marker environment describing the bundled Windows Python."""
    environment = default_environment()
    environment.update(
        {
            "implementation_name": "cpython",
            "implementation_version": TARGET_PYTHON_VERSION,
            "os_name": "nt",
            "platform_machine": "AMD64",
            "platform_python_implementation": "CPython",
            "platform_system": "Windows",
            "python_full_version": TARGET_PYTHON_VERSION,
            "python_version": TARGET_PYTHON_SHORT_VERSION,
            "sys_platform": "win32",
        }
    )
    return environment


def marker_applies(marker_text, marker_environment):
    """Return whether a PEP 508 marker applies to the target build environment."""
    if not marker_text:
        return True
    return Marker(marker_text).evaluate(marker_environment)


def get_dependencies():
    """Export locked runtime dependencies applicable to the bundled Python and Windows."""
    print("Extracting dependencies from uv...")
    result = subprocess.run(
        [
            "uv",
            "export",
            "--no-dev",
            "--format",
            "requirements-txt",
            "--no-hashes",
            "--no-annotate",
            "--no-emit-project",
        ],
        capture_output=True,
        text=True,
        check=True,
    )

    marker_environment = build_target_marker_environment()
    dependencies = []
    for output_line in result.stdout.splitlines():
        requirement = output_line.strip()
        if not requirement or requirement.startswith("#") or requirement.startswith("-e"):
            continue
        if ";" in requirement:
            requirement, marker_text = requirement.split(";", 1)
            if not marker_applies(marker_text.strip(), marker_environment):
                continue
            requirement = requirement.strip()
        if requirement:
            dependencies.append(requirement)

    return dependencies


def write_installer_config(dependencies):
    """Generate installer.cfg for Pynsist from the project metadata and dependencies."""
    version = toml.load("pyproject.toml")["project"]["version"]
    print(f"Using version from pyproject.toml: {version}")
    pypi_wheels = "\n    ".join(dependencies)

    cfg_content = f"""[Application]
name=DeckSmith
version={version}
entry_point=decksmith.gui.app:main
icon=docs/assets/decksmith.ico
console=false

[Python]
version={TARGET_PYTHON_VERSION}
bitness=64

[Include]
pypi_wheels = {pypi_wheels}

packages = decksmith

[Build]
directory=build_nsis
installer_name=DeckSmith_Setup.exe
"""
    Path("installer.cfg").write_text(cfg_content, encoding="utf-8")
    print("Generated installer.cfg")


def find_makensis():
    """Locate the NSIS makensis executable, returning None when it is not installed."""
    makensis_paths = [
        r"C:\Program Files (x86)\NSIS\makensis.exe",
        r"C:\Program Files\NSIS\makensis.exe",
        "makensis",
    ]
    for makensis_path in makensis_paths:
        if shutil.which(makensis_path) or Path(makensis_path).exists():
            return makensis_path
    return None


def main():
    """Build the DeckSmith installer executable."""
    if Path("build_nsis").exists():
        shutil.rmtree("build_nsis")

    dependencies = get_dependencies()
    write_installer_config(dependencies)

    print("Running Pynsist (prepare)...")
    subprocess.check_call(["pynsist", "--no-makensis", "installer.cfg"])

    print("Running Makensis...")
    makensis_exe = find_makensis()
    if not makensis_exe:
        raise FileNotFoundError(
            "makensis.exe not found. Install NSIS and run makensis manually on "
            "build_nsis/installer.nsi"
        )
    subprocess.check_call([makensis_exe, str(Path("build_nsis") / "installer.nsi")])
    print("Build complete!")


if __name__ == "__main__":
    main()
