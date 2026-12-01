import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from wavle.app import WavleApp
from wavle.config import settings_file
from wavle.services import tools


class SettingsPathTests(unittest.TestCase):
    def test_settings_use_wavle_folder(self):
        with patch.dict("os.environ", {"LOCALAPPDATA": r"C:\Users\Tester\AppData\Local"}):
            self.assertEqual(
                settings_file(),
                Path(r"C:\Users\Tester\AppData\Local\Wavle\settings.json"),
            )

    def test_existing_wavle_preferences_are_loaded(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            current = root / "Wavle" / "settings.json"
            current.parent.mkdir()
            current.write_text(
                json.dumps({"theme": "light"}),
                encoding="utf-8",
            )
            app = SimpleNamespace(
                config_warning=None,
            )

            with patch("wavle.app.settings_file", return_value=current):
                settings = WavleApp._load_settings(app)

        self.assertEqual(settings, {"theme": "light"})


class ToolInstallationTests(unittest.TestCase):
    def test_reinstall_replaces_the_existing_executable_without_duplicates(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "downloaded.exe"
            destination = root / "tools" / "yt-dlp"
            destination.mkdir(parents=True)
            target = destination / "yt-dlp.exe"
            target.write_bytes(b"old executable")
            source.write_bytes(b"new executable")

            installed, warnings = tools.install_tool_files(
                {"yt-dlp.exe": source}, destination
            )

            self.assertEqual(installed, target)
            self.assertEqual(target.read_bytes(), b"new executable")
            self.assertEqual(
                sorted(path.name for path in destination.iterdir()),
                ["yt-dlp.exe"],
            )
            self.assertEqual(warnings, [])

    def test_elevated_installer_targets_tools_beside_app(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_dir = root / "staged"
            source_dir.mkdir()
            executable = source_dir / "yt-dlp.exe"
            executable.write_bytes(b"MZ" + b"\0" * (1024 * 1024 - 2))
            app_dir = root / "Wavle"

            with patch.object(tools, "APP_DIR", app_dir):
                installed, warnings = tools.install_tool_files_elevated(
                    "yt-dlp", source_dir
                )

            self.assertEqual(
                installed, app_dir / "tools" / "yt-dlp" / "yt-dlp.exe"
            )
            self.assertEqual(installed.read_bytes(), executable.read_bytes())
            self.assertEqual(warnings, [])

    @unittest.skipUnless(os.name == "nt", "Windows elevation helper is platform-specific")
    def test_source_elevation_relaunches_the_package_entry_point(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_dir = root / "staged"
            source_dir.mkdir()
            executable = source_dir / "yt-dlp.exe"
            executable.write_bytes(b"MZ" + b"\0" * (1024 * 1024 - 2))
            app_dir = root / "Wavle"
            original_install = tools.install_tool_files
            install_attempts = 0

            def deny_first_install(files, target):
                nonlocal install_attempts
                install_attempts += 1
                if install_attempts == 1:
                    raise PermissionError("synthetic folder permission error")
                return original_install(files, target)

            def run_elevated(arguments):
                self.assertEqual(
                    Path(arguments[0]),
                    Path(tools.__file__).resolve().parents[1] / "__main__.py",
                )
                return tools.run_elevated_tool_install(arguments[2:])

            with (
                patch.object(tools, "APP_DIR", app_dir),
                patch.object(
                    tools, "install_tool_files", side_effect=deny_first_install
                ),
                patch.object(tools, "_shell_execute_elevated", side_effect=run_elevated),
                patch.object(tools.sys, "frozen", False, create=True),
            ):
                installed, warnings = tools.install_tool_files_with_permission(
                    {"yt-dlp.exe": executable},
                    app_dir / "tools" / "yt-dlp",
                    "yt-dlp",
                    lambda: None,
                )
                self.assertEqual(
                    installed, app_dir / "tools" / "yt-dlp" / "yt-dlp.exe"
                )
                self.assertTrue(installed.is_file())
                self.assertEqual(warnings, [])

        self.assertEqual(
            installed, app_dir / "tools" / "yt-dlp" / "yt-dlp.exe"
        )
        self.assertEqual(install_attempts, 2)

    def test_installed_files_match_requires_identical_contents(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.exe"
            target_dir = root / "tools"
            target_dir.mkdir()
            target = target_dir / "tool.exe"
            source.write_bytes(b"same contents")
            target.write_bytes(b"same contents")
            self.assertTrue(
                tools.installed_files_match({"tool.exe": source}, target_dir)
            )

            target.write_bytes(b"different data")
            self.assertFalse(
                tools.installed_files_match({"tool.exe": source}, target_dir)
            )

    def test_latest_deno_download_url_builds_and_validates_version(self):
        class FakeResponse:
            def __init__(self, payload, url="https://dl.deno.land/release-latest.txt"):
                self._data = payload
                self._offset = 0
                self._url = url

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def geturl(self):
                return self._url

            def read(self, size=-1):
                if size < 0:
                    chunk = self._data[self._offset:]
                    self._offset = len(self._data)
                    return chunk
                chunk = self._data[self._offset:self._offset + size]
                self._offset += len(chunk)
                return chunk

        with patch("urllib.request.urlopen", return_value=FakeResponse(b"v2.1.4\n")):
            url = tools.latest_deno_download_url()
        self.assertEqual(
            url,
            "https://dl.deno.land/release/v2.1.4/deno-x86_64-pc-windows-msvc.zip",
        )

        with patch("urllib.request.urlopen", return_value=FakeResponse(b"v2.1.4/bad\n")):
            with self.assertRaises(OSError):
                tools.latest_deno_download_url()


if __name__ == "__main__":
    unittest.main()
