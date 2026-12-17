# PySide6Setup

This example shows how to launch a small PySide6 GUI from a ZEISS INSPECT App. It uses the PySide6 wheels installed in the App and configures Python package discovery, Windows DLL loading, and Qt platform-plugin discovery.

## Requirements

- ZEISS INSPECT 2027
- The four matching `PySide6`, `pyside6_essentials`, `pyside6_addons`, and `shiboken6` wheels installed in the App's `scripts/modules/` folder
- Windows, because this workaround configures Windows DLL directories and the `qwindows.dll` platform plugin

The [requirements file](../scripts/modules/requirements.txt) pins `PySide6` to 6.12.1, a version smoke-tested with Python 3.14.10. Install the packages through the App Editor's **Install Python Packages** dialog (right-click the App's `scripts` or `modules` folder and choose **Install Python Packages**). The App Editor selects wheels compatible with the Python runtime. All four required wheels must be present and their PySide6/Shiboken versions must match.

Wheel filenames contain Python, ABI, and platform tags. The tags vary with the Python runtime and target platform; they are not fixed by this example. For example, the shape of a filename is:

```text
PySide6-<version>-<python-tag>-<abi>-<platform>.whl
```

Use the wheel set selected for the target ZEISS INSPECT environment rather than copying a wheel filename from another Python version.

## Tested environment

The setup and greeting GUI were smoke-tested with the ZEISS INSPECT 2027 Python 3.14.10 executable against matching PySide6/Shiboken 6.10.3 and 6.12.1 wheel caches. For each wheel set, `PySide6.QtWidgets` imported, `QApplication` initialized, and the greeting button was exercised with Qt's offscreen platform.

The smoke tests used a mocked App file listing with the target Python executable and cache. They validate the setup and GUI behavior but do not replace launching this example from the App Editor on the intended ZEISS INSPECT installation.

## Why the workaround is needed

PySide6 is distributed across four wheels. Depending on the PySide6 release, the base `PySide6` wheel may contain package files or only distribution metadata, so its cache directory may not contain a `PySide6` package directory. Essentials contains the core Qt modules (including `QtWidgets`), runtime DLLs, and platform plugins; Addons provides additional Qt modules; Shiboken provides the C++ binding layer and its DLL.

In a regular `pip` installation, the wheels are installed into one `site-packages` directory. That makes the `shiboken6` package directory a sibling of the `PySide6` package directory. During import, PySide6's `_additional_dll_directories()` looks for that sibling and raises `ImportError` if it is missing.

ZEISS INSPECT's wheel cache extracts each wheel into its own cache directory and exposes those directories separately. As a result, the `shiboken6` directory is not next to the cached `PySide6` package directory, so the import-time sibling check fails even though the required wheel is installed. The split package paths also mean Python may not find modules such as `PySide6.QtWidgets` by looking only in the first cached package directory.

## How the workaround works

Call `setup_pyside6()` before importing any PySide6 module. The setup script:

1. Gets the four wheel filenames from the current App, using the edited-App directory API or the packaged-App file-list API, and checks that there is one matching wheel per package and that their versions agree.
2. Resolves each wheel's cache directory from the active ZEISS INSPECT paths (or from the AppData cache when unambiguous). It reports missing or ambiguous wheel/cache state instead of silently choosing a cache from another installation.
3. Registers the real Shiboken DLL directory and the Qt runtime DLL directory with `os.add_dll_directory()`. It retains the returned handles for the life of the Python process so Windows continues to search those directories.
4. Creates empty `shiboken6` placeholder directories beside the cached PySide6 package directories. This satisfies PySide6's sibling-directory check; the real Shiboken binaries remain in the Shiboken wheel's cache directory and are loaded from the separately registered DLL directory. Creating these placeholders writes to ZEISS INSPECT's wheel cache.
5. Imports only the top-level `PySide6` package, then adds the cached `PySide6` package directories that exist to `PySide6.__path__` so split modules can be found. A base wheel with no package directory is skipped.
6. Sets `QT_PLUGIN_PATH` and `QT_QPA_PLATFORM_PLUGIN_PATH`, including the directory containing `qwindows.dll`, before the application creates a `QApplication`.

The order in the application script is important:

```python
from pyside6_setup import setup_pyside6

setup_pyside6()

from PySide6.QtWidgets import QApplication, QLabel
```

Do not import `PySide6`, `PySide6.QtCore`, or another PySide6 module before calling the setup function.

## Example GUI

`pyside6_app.py` creates a `QMainWindow` with a name input and a **Greet** button. Enter a name and activate the button to show a greeting. An empty input displays “Hello, World!”.

## Troubleshooting

### `ModuleNotFoundError: No module named 'PySide6.QtWidgets'`

- Confirm all four wheels are installed in the App's `scripts/modules/` folder.
- Confirm they are compatible with the target Python runtime and have matching PySide6/Shiboken versions.
- Ensure `setup_pyside6()` runs before importing any PySide6 module.
- Restart ZEISS INSPECT after installing or changing wheels so its active paths match the App.

### `This application failed to start because no Qt platform plugin could be initialized`

- Confirm that the Essentials wheel is installed and its cache contains `plugins/platforms/qwindows.dll`.
- Confirm the setup function ran before creating `QApplication`.
- Check that the selected wheels belong to the same PySide6 version and target environment.

### A required wheel or cache directory is reported missing

- Install the `PySide6`, `pyside6_essentials`, `pyside6_addons`, and `shiboken6` wheels in the App.
- Check that the wheel versions match and that the package cache has been created by launching the App in ZEISS INSPECT.
- If multiple cache directories make the active installation ambiguous, restart the intended ZEISS INSPECT installation and run the App there.

## Limitations and alternative

This example relies on the current ZEISS INSPECT wheel-cache layout and on PySide6's import-time sibling-directory check. It is an educational workaround, not a supported replacement for a runtime feature; a change to either behavior may require updating the setup code. It targets the Windows Qt platform and does not modify the global Python installation or bundle Qt binaries into the App.

For applications that need to package or control their own dependency layout instead of using the App's wheel cache, see the [Using Python wheelhouses](https://zeiss.github.io/zeiss-inspect-app-api/2027/howtos/using_wheelhouses/using_wheelhouses.html) guide.
