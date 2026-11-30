"""Wavle application entry point."""

import sys
import tkinter as tk
from pathlib import Path

if __package__ in (None, "") and not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from wavle.app import WavleApp
from wavle.constants import ELEVATED_TOOL_INSTALL_ARGUMENT
from wavle.services.tools import run_elevated_tool_install
from wavle.ui.theme import APP_ICON_PNGS_BASE64


def main():
    if sys.argv[1:2] == [ELEVATED_TOOL_INSTALL_ARGUMENT]:
        raise SystemExit(run_elevated_tool_install(sys.argv[2:]))

    window = tk.Tk()
    window.app_icons = tuple(
        tk.PhotoImage(data=image_data)
        for _, image_data in APP_ICON_PNGS_BASE64
    )
    window.iconphoto(True, *window.app_icons)
    WavleApp(window)
    window.mainloop()


if __name__ == "__main__":
    main()
