#
# pyside6_setup.py
#
# Configure PySide6 wheel-cache paths and native Qt loading for a ZEISS INSPECT App.
#
# Carl Zeiss GOM Metrology GmbH, 2026
#
# This App is part of the ZEISS INSPECT Python API Examples:
# https://zeiss.github.io/zeiss-inspect-app-api/2027/python_examples/examples_overview.html
# ---

import glob
import os
import sys

import gom.api.addons

_pyside6_dll_handles = []
_setup_complete = False

_WHEEL_DISTRIBUTIONS = (
    "pyside6",
    "pyside6-essentials",
    "pyside6-addons",
    "shiboken6",
)
_CACHE_DIRECTORY = "gom_python_wheel_cache"


def _app_wheel_paths(addon):
    """Return wheel paths from the current AddOn's scripts/modules folder."""
    if addon.is_edited():
        addon_dir = addon.get_file()
        return glob.glob(
            os.path.join(addon_dir, "scripts", "modules", "*.whl")
        )

    # Packaged Apps expose their wheel paths through the AddOn file list.
    paths = []
    for path in addon.get_file_list():
        normalized_path = path.replace("\\", "/").casefold()
        if (
            "/scripts/modules/" in f"/{normalized_path}"
            and normalized_path.endswith(".whl")
        ):
            paths.append(path)
    return paths


def _find_wheels(addon):
    """Find the required PySide6 wheels and verify that their versions match."""
    paths = _app_wheel_paths(addon)
    wheels = {}

    # Select one wheel for each distribution before resolving cache locations.
    for distribution in _WHEEL_DISTRIBUTIONS:
        matches = []
        for path in paths:
            filename = os.path.basename(path.replace("\\", os.sep).replace("/", os.sep))
            if not filename.casefold().endswith(".whl"):
                continue
            name_parts = filename[:-4].split("-")
            wheel_distribution = name_parts[0].replace("_", "-").casefold()
            if wheel_distribution == distribution:
                matches.append((filename, name_parts))

        if not matches:
            raise RuntimeError(
                f"Required {distribution} wheel not found in App's scripts/modules/. "
                "Install all four PySide6 wheels using Install Python Packages."
            )
        if len(matches) > 1:
            names = ", ".join(sorted(filename for filename, _ in matches))
            raise RuntimeError(
                f"Multiple {distribution} wheels found in App's scripts/modules/: {names}. "
                "Keep one compatible wheel per package."
            )

        filename, name_parts = matches[0]
        if len(name_parts) < 5:
            raise RuntimeError(f"Invalid wheel filename: {filename}")
        wheels[distribution] = {
            "filename": filename,
            "stem": filename[:-4],
            "version": name_parts[1],
        }

    # All four packages must come from the same PySide6 release.
    versions = {wheel["version"] for wheel in wheels.values()}
    if len(versions) != 1:
        version_list = ", ".join(
            f"{distribution}={wheels[distribution]['version']}"
            for distribution in _WHEEL_DISTRIBUTIONS
        )
        raise RuntimeError(
            "PySide6 and Shiboken wheel versions must match; found " + version_list
        )

    return wheels


def _active_cache_roots(wheel_stem):
    """Return this wheel's cache roots that are already exposed on sys.path."""
    roots = set()
    for entry in sys.path:
        # A cache root or one of its subdirectories may be present on sys.path.
        path_parts = os.path.normpath(entry).split(os.sep)
        for index, part in enumerate(path_parts[:-1]):
            if (
                part.casefold() == _CACHE_DIRECTORY.casefold()
                and path_parts[index + 1].casefold() == wheel_stem.casefold()
            ):
                root = os.sep.join(path_parts[:index + 2])
                if os.path.isdir(root):
                    roots.add(os.path.normcase(os.path.abspath(root)))

    return roots


def _find_cache_root(wheel_stem):
    """Resolve a wheel cache root, requiring a unique match for the active App."""
    roots = _active_cache_roots(wheel_stem)
    if not roots:
        # Use AppData only when active paths do not identify the cache.
        appdata = os.environ.get("APPDATA")
        if not appdata:
            raise RuntimeError(
                "APPDATA is not set and the active PySide6 wheel cache could not be found."
            )

        roots = {
            os.path.normcase(os.path.abspath(path))
            for path in glob.glob(
                os.path.join(
                    appdata,
                    "gom",
                    "*",
                    _CACHE_DIRECTORY,
                    wheel_stem,
                )
            )
            if os.path.isdir(path)
        }

    if not roots:
        raise RuntimeError(
            f"Wheel cache directory not found for {wheel_stem}. "
            "Confirm the wheel is installed in this App and restart ZEISS INSPECT."
        )
    if len(roots) > 1:
        paths = ", ".join(sorted(roots))
        raise RuntimeError(
            f"Multiple wheel cache directories found for {wheel_stem}: {paths}. "
            "The active ZEISS INSPECT installation could not be determined."
        )

    return next(iter(roots))


def setup_pyside6():
    """Configure PySide6 imports, DLL search paths, and Qt plugin paths.

    Call this before importing PySide6. The setup creates placeholder
    ``shiboken6`` directories in the wheel cache and retains DLL directory
    handles for the lifetime of the process.

    Raises:
        RuntimeError: If required wheels or cache files are missing, ambiguous,
            incompatible, or PySide6 was already imported.
    """
    global _setup_complete

    # Keep repeated calls safe, but reject setup after a PySide6 import.
    if _setup_complete:
        return
    if any(
        name == "PySide6" or name.startswith("PySide6.")
        for name in sys.modules
    ):
        raise RuntimeError(
            "PySide6 was imported before setup_pyside6(). "
            "Call setup_pyside6() before importing any PySide6 module."
        )

    # Resolve the App's wheel set and the matching cache roots.
    addon = gom.api.addons.get_current_addon()
    wheels = _find_wheels(addon)
    cache_roots = {
        distribution: _find_cache_root(wheel["stem"])
        for distribution, wheel in wheels.items()
    }
    # Refuse to combine wheels resolved from different ZEISS INSPECT installations.
    cache_parents = {
        os.path.normcase(os.path.abspath(os.path.dirname(cache_root)))
        for cache_root in cache_roots.values()
    }
    if len(cache_parents) != 1:
        paths = ", ".join(sorted(cache_parents))
        raise RuntimeError(
            "The PySide6 wheels resolve to different ZEISS INSPECT wheel caches: "
            f"{paths}. Restart the intended ZEISS INSPECT installation and run the App there."
        )

    shiboken_dll_dir = os.path.join(
        cache_roots["shiboken6"], "shiboken6"
    )
    if not os.path.isdir(shiboken_dll_dir):
        raise RuntimeError(
            f"Shiboken DLL directory not found: {shiboken_dll_dir}. "
            "Reinstall the matching shiboken6 wheel."
        )

    # Some base wheels contain metadata only; Essentials must supply QtWidgets.
    package_dirs = []
    for distribution in ("pyside6", "pyside6-essentials", "pyside6-addons"):
        cache_root = cache_roots[distribution]
        package_dir = os.path.join(cache_root, "PySide6")
        if os.path.isdir(package_dir):
            package_dirs.append(package_dir)
        elif distribution == "pyside6-essentials":
            # Essentials must provide the core modules, including QtWidgets.
            raise RuntimeError(
                f"PySide6 Essentials package directory not found in wheel cache: {package_dir}. "
                "Reinstall the matching PySide6 wheels."
            )
    if not package_dirs:
        raise RuntimeError(
            "No PySide6 package directories were found in the wheel cache. "
            "Reinstall the matching PySide6 wheels."
        )

    # PySide6's initializer expects shiboken6 beside each package directory.
    for package_dir in package_dirs:
        cache_root = os.path.dirname(package_dir)
        placeholder_dir = os.path.join(cache_root, "shiboken6")
        try:
            os.makedirs(placeholder_dir, exist_ok=True)
        except OSError as error:
            raise RuntimeError(
                f"Could not create the Shiboken placeholder directory {placeholder_dir}. "
                "Check write access to the ZEISS INSPECT wheel cache."
            ) from error

    # Register the real binding DLL before importing PySide6; keep its handle alive.
    _pyside6_dll_handles.append(os.add_dll_directory(shiboken_dll_dir))

    # Locate Qt's runtime DLLs and plugins across the split package directories.
    qt_runtime_dirs = []
    qt_plugin_dirs = []
    platform_plugin_dirs = []
    for package_dir in package_dirs:
        if os.path.isfile(os.path.join(package_dir, "Qt6Core.dll")):
            qt_runtime_dirs.append(package_dir)

        plugin_dir = os.path.join(package_dir, "plugins")
        if os.path.isdir(plugin_dir):
            qt_plugin_dirs.append(plugin_dir)
            platform_dir = os.path.join(plugin_dir, "platforms")
            if os.path.isfile(os.path.join(platform_dir, "qwindows.dll")):
                platform_plugin_dirs.append(platform_dir)

    if not qt_runtime_dirs:
        raise RuntimeError(
            "Qt runtime DLLs were not found in the PySide6 wheel cache. "
            "Reinstall the matching pyside6_essentials wheel."
        )
    if len(platform_plugin_dirs) != 1:
        raise RuntimeError(
            "Expected one Qt Windows platform plugin (qwindows.dll) in the PySide6 "
            f"wheel cache, found {len(platform_plugin_dirs)}. "
            "Reinstall matching PySide6 wheels."
        )

    for directory in qt_runtime_dirs:
        _pyside6_dll_handles.append(os.add_dll_directory(directory))

    # Set plugin paths before any Qt module or QApplication initializes Qt.
    existing_plugin_dirs = [
        path
        for path in os.environ.get("QT_PLUGIN_PATH", "").split(os.pathsep)
        if path
    ]
    os.environ["QT_PLUGIN_PATH"] = os.pathsep.join(
        dict.fromkeys(qt_plugin_dirs + existing_plugin_dirs)
    )
    os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = platform_plugin_dirs[0]

    # Import the top-level package only after the Shiboken sibling check can pass.
    import PySide6

    # PySide6 starts with one wheel's package path; add the other split directories.
    for package_dir in package_dirs:
        if package_dir not in PySide6.__path__:
            PySide6.__path__.append(package_dir)

    _setup_complete = True
