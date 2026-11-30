"""Reusable rounded Tkinter widgets used by the Wavle window."""

import math
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from .theme import MOON_ICON_PNGS_BASE64, THEMES, UI_FONT


def rounded_rectangle_points(x1, y1, x2, y2, radius):
    radius = max(0, min(radius, (x2 - x1) / 2, (y2 - y1) / 2))
    points = []
    corners = (
        (x1 + radius, y1 + radius, 180),
        (x2 - radius, y1 + radius, 270),
        (x2 - radius, y2 - radius, 0),
        (x1 + radius, y2 - radius, 90),
    )
    for center_x, center_y, start_angle in corners:
        for step in range(7):
            angle = math.radians(start_angle + step * 15)
            points.extend(
                (
                    center_x + radius * math.cos(angle),
                    center_y + radius * math.sin(angle),
                )
            )
    return points

class RoundedButton(tk.Canvas):
    def __init__(
        self, parent, text, command, variant="secondary",
        background_key="surface", icon=None,
    ):
        self.label = text
        self.command = command
        self.variant = variant
        self.background_key = background_key
        self.icon = icon
        self.enabled = True
        self.hovered = False
        self.icon_images = {}
        self.button_font = tkfont.Font(
            family=UI_FONT, size=10, weight="bold"
        )
        self.requested_width = self.button_font.measure(text) + 32
        if self.icon:
            self.requested_width += 24
        super().__init__(
            parent,
            width=self.requested_width,
            height=38,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            takefocus=True,
        )
        self.bind("<Configure>", self._draw)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self.bind("<space>", self._on_key)
        self.bind("<Return>", self._on_key)
        self.set_theme(THEMES["dark"])

    def set_theme(self, palette):
        self.palette = palette
        self.configure(background=palette[self.background_key])
        self._draw()

    def set_text(self, text):
        self.label = text
        self._update_requested_width()

    def set_icon(self, icon):
        self.icon = icon
        self._update_requested_width()

    def _update_requested_width(self):
        self.requested_width = self.button_font.measure(self.label) + 32
        if self.icon:
            self.requested_width += 24
        self.configure(width=self.requested_width)
        self._draw()

    def set_enabled(self, enabled):
        self.enabled = enabled
        self.configure(cursor="hand2" if enabled else "arrow")
        self._draw()

    def _on_enter(self, _event):
        self.hovered = True
        self._draw()

    def _on_leave(self, _event):
        self.hovered = False
        self._draw()

    def _on_click(self, _event):
        if self.enabled:
            self.focus_set()
            self.command()

    def _on_key(self, _event):
        if self.enabled:
            self.command()
        return "break"

    def _draw(self, _event=None):
        if not hasattr(self, "palette"):
            return
        self.delete("all")
        width = max(self.winfo_width(), self.requested_width)
        height = max(self.winfo_height(), 38)
        if self.variant == "primary":
            fill = self.palette["accent_hover"] if self.hovered else self.palette["accent"]
            foreground = "#FFFFFF"
            border = fill
        else:
            fill = (
                self.palette["elevated"]
                if self.hovered
                else self.palette["surface"]
            )
            foreground = self.palette["text"]
            border = (
                self.palette["border_hover"]
                if self.hovered
                else self.palette["border"]
            )
        if not self.enabled:
            fill = self.palette["elevated"]
            foreground = self.palette["subtle"]
            border = self.palette["border"]
        self.create_polygon(
            *rounded_rectangle_points(1, 1, width - 1, height - 1, 8),
            fill=fill,
            outline=border,
            width=1,
        )
        text_width = self.button_font.measure(self.label)
        if self.icon:
            content_width = text_width + 24
            content_left = (width - content_width) / 2
            self._draw_theme_icon(
                self.icon, content_left, (height - 16) / 2, foreground
            )
            text_x = content_left + 24 + text_width / 2
        else:
            text_x = width / 2
        self.create_text(
            text_x, height / 2, text=self.label,
            fill=foreground, font=self.button_font,
        )

    def _draw_theme_icon(self, icon, x, y, color):
        center_x = x + 8
        center_y = y + 8
        stroke_width = 1.35
        if icon == "sun":
            self.create_oval(
                center_x - 3.3, center_y - 3.3,
                center_x + 3.3, center_y + 3.3,
                outline=color, width=stroke_width,
            )
            for angle in range(0, 360, 45):
                radians = math.radians(angle)
                inner = 5.2
                outer = 7.3
                self.create_line(
                    center_x + math.cos(radians) * inner,
                    center_y + math.sin(radians) * inner,
                    center_x + math.cos(radians) * outer,
                    center_y + math.sin(radians) * outer,
                    fill=color, width=stroke_width, capstyle=tk.ROUND,
                )
        elif icon == "moon":
            image = self.icon_images.get(color)
            if image is None:
                image = tk.PhotoImage(
                    master=self,
                    data=MOON_ICON_PNGS_BASE64[color],
                    format="png",
                )
                self.icon_images[color] = image
            self.create_image(center_x, center_y, image=image)


class RoundedPanel(ttk.Frame):
    def __init__(self, parent, title):
        super().__init__(parent, style="PanelOuter.TFrame")
        self.canvas = tk.Canvas(
            self, borderwidth=0, highlightthickness=0,
            background=THEMES["dark"]["canvas"],
        )
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.title_label = ttk.Label(
            self, text=title, style="PanelTitle.TLabel"
        )
        self.title_label.grid(
            row=0, column=0, sticky="w", padx=14, pady=(10, 4)
        )
        self.body = ttk.Frame(self, style="Panel.TFrame")
        self.body.grid(row=1, column=0, sticky="nsew", padx=12, pady=(2, 12))
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self.bind("<Configure>", self._draw)
        self.set_theme(THEMES["dark"])

    def set_theme(self, palette):
        self.palette = palette
        self.canvas.configure(background=palette["canvas"])
        self._draw()

    def _draw(self, _event=None):
        if not hasattr(self, "palette"):
            return
        width = self.winfo_width()
        height = self.winfo_height()
        if width < 4 or height < 4:
            return
        self.canvas.delete("panel")
        self.canvas.create_polygon(
            *rounded_rectangle_points(1, 1, width - 1, height - 1, 10),
            fill=self.palette["surface"],
            outline=self.palette["border"],
            width=1,
            tags="panel",
        )


class RoundedEntry(tk.Canvas):
    def __init__(self, parent, textvariable):
        super().__init__(
            parent, width=300, height=38,
            borderwidth=0, highlightthickness=0,
            background=THEMES["dark"]["surface"],
        )
        self.entry = ttk.Entry(
            self, textvariable=textvariable, style="Borderless.TEntry"
        )
        self.entry_window = self.create_window(
            9, 3, anchor="nw", window=self.entry, height=32
        )
        self.bind("<Configure>", self._resize_entry)
        self.entry.bind("<FocusIn>", self._draw)
        self.entry.bind("<FocusOut>", self._draw)
        self.set_theme(THEMES["dark"])

    def set_theme(self, palette):
        self.palette = palette
        self.configure(background=palette["surface"])
        self._draw()

    def _resize_entry(self, event):
        self.itemconfigure(
            self.entry_window,
            width=max(event.width - 18, 1),
            height=max(event.height - 6, 1),
        )
        self._draw()

    def _draw(self, _event=None):
        if not hasattr(self, "palette"):
            return
        self.delete("entry-background")
        focused = self.focus_get() is self.entry
        self.create_polygon(
            *rounded_rectangle_points(
                1, 1, max(self.winfo_width() - 1, 2),
                max(self.winfo_height() - 1, 2), 6,
            ),
            fill=self.palette["entry"],
            outline=(
                self.palette["accent"] if focused else self.palette["border"]
            ),
            width=1,
            tags="entry-background",
        )
        self.tag_lower("entry-background")


class RoundedText(tk.Canvas):
    def __init__(self, parent, height, text_height, font, wrap):
        super().__init__(
            parent, width=500, height=height,
            borderwidth=0, highlightthickness=0,
            background=THEMES["dark"]["surface"],
        )
        self.text = tk.Text(
            self, height=text_height, wrap=wrap,
            relief="flat", borderwidth=0, highlightthickness=0,
            padx=8, pady=7, font=font,
        )
        self.text_window = self.create_window(
            8, 5, anchor="nw", window=self.text
        )
        self.bind("<Configure>", self._resize_text)
        self.text.bind("<FocusIn>", self._draw)
        self.text.bind("<FocusOut>", self._draw)
        self.set_theme(THEMES["dark"])

    def set_theme(self, palette, is_log=False):
        self.palette = palette
        self.is_log = is_log
        self.configure(background=palette["surface"])
        self.text.configure(
            background=palette["entry"] if is_log else palette["surface"],
            foreground=palette["muted"] if is_log else palette["text"],
            insertbackground=palette["text"],
            selectbackground=palette["selection"],
            selectforeground=palette["text"],
        )
        self._draw()

    def _resize_text(self, event):
        self.itemconfigure(
            self.text_window,
            width=max(event.width - 16, 1),
            height=max(event.height - 10, 1),
        )
        self._draw()

    def _draw(self, _event=None):
        if not hasattr(self, "palette"):
            return
        focused = self.focus_get() is self.text
        self.delete("text-background")
        self.create_polygon(
            *rounded_rectangle_points(
                1, 1, max(self.winfo_width() - 1, 2),
                max(self.winfo_height() - 1, 2), 6,
            ),
            fill=self.palette["entry"] if self.is_log else self.palette["surface"],
            outline=(
                self.palette["accent"] if focused else self.palette["border"]
            ),
            width=1,
            tags="text-background",
        )
        self.tag_lower("text-background")


class RoundedScrollbar(tk.Canvas):
    def __init__(self, parent, command, background_key):
        self.command = command
        self.background_key = background_key
        self.first = 0.0
        self.last = 1.0
        self.hovered = False
        self.drag_offset = None
        super().__init__(
            parent, width=14, height=80,
            borderwidth=0, highlightthickness=0,
            background=THEMES["dark"][background_key],
            cursor="arrow",
        )
        self.bind("<Configure>", self._draw)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.set_theme(THEMES["dark"])

    def set_theme(self, palette):
        self.palette = palette
        self.configure(background=palette[self.background_key])
        self._draw()

    def set(self, first, last):
        self.first = float(first)
        self.last = float(last)
        self._draw()

    def _on_enter(self, _event):
        self.hovered = True
        self._draw()

    def _on_leave(self, _event):
        self.hovered = False
        self._draw()

    def _on_press(self, event):
        if self.thumb_top <= event.y <= self.thumb_bottom:
            self.drag_offset = event.y - self.thumb_top
        else:
            self.drag_offset = self.thumb_height / 2
            self._move_to(event.y - self.drag_offset)

    def _on_drag(self, event):
        if self.drag_offset is not None:
            self._move_to(event.y - self.drag_offset)

    def _on_release(self, _event):
        self.drag_offset = None

    def _move_to(self, y):
        track_top = 4
        track_height = max(self.winfo_height() - 8, 1)
        travel = max(track_height - self.thumb_height, 1)
        fraction = min(max((y - track_top) / travel, 0.0), 1.0)
        self.command("moveto", str(fraction))

    def _draw(self, _event=None):
        if not hasattr(self, "palette"):
            return
        self.delete("all")
        height = self.winfo_height()
        track_top = 4
        track_height = max(height - 8, 1)
        visible = min(max(self.last - self.first, 0.0), 1.0)
        thumb_height = min(
            max(track_height * visible, 28),
            track_height,
        )
        self.thumb_height = thumb_height
        self.thumb_top = track_top + (track_height - thumb_height) * self.first
        self.thumb_bottom = self.thumb_top + thumb_height
        if visible >= 0.999 or track_height < 1:
            return
        width = 8 if not self.hovered else 10
        left = (self.winfo_width() - width) / 2
        color = (
            self.palette["scroll_hover"]
            if self.hovered
            else self.palette["scroll_thumb"]
        )
        self.create_polygon(
            *rounded_rectangle_points(
                left, self.thumb_top, left + width, self.thumb_bottom,
                width / 2,
            ),
            fill=color,
            outline="",
        )
