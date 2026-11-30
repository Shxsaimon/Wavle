"""Main Tkinter application window and event orchestration."""

import ctypes
import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
import urllib.error
import zipfile
from ctypes import wintypes
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .config import settings_file
from .constants import OUTPUT_TEMPLATE, QUALITY_VALUES, TOOL_DOWNLOADS
from .links import is_youtube_url, parse_url_lines, read_csv_urls, read_text_urls
from .services.tools import (
    download_tool_file,
    extract_tool_executables,
    install_tool_files_with_permission,
    latest_deno_download_url,
    managed_tools_root,
    saved_or_found_executable,
    validate_tool_executable,
)
from .ui.theme import CODE_FONT, THEMES, UI_FONT
from .ui.widgets import (
    RoundedButton,
    RoundedEntry,
    RoundedPanel,
    RoundedScrollbar,
    RoundedText,
)


class WavleApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Wavle")
        self.root.geometry("980x800")
        self.root.minsize(720, 540)

        self.messages = queue.Queue()
        self.process_lock = threading.Lock()
        self.process = None
        self.worker_running = False
        self.cancel_requested = False
        self.close_when_done = False
        self.tool_download_running = False
        self.tool_download_buttons = {}
        self.temp_batch_file = None
        self.config_warning = None

        saved = self._load_settings()
        saved_theme = saved.get("theme", "dark")
        self.theme = (
            saved_theme
            if isinstance(saved_theme, str) and saved_theme in THEMES
            else "dark"
        )
        self.style = ttk.Style(self.root)
        self.style.theme_use("clam")
        self._apply_theme()
        saved_urls = saved.get("urls", [])
        if isinstance(saved_urls, list):
            self.urls = [
                url for url in saved_urls
                if isinstance(url, str) and is_youtube_url(url)
            ]
            if len(self.urls) != len(saved_urls):
                self.config_warning = (
                    "Preferências: links inválidos foram removidos da fila salva."
                )
        else:
            self.urls = []
            self.config_warning = "Preferências: a fila salva não tem formato válido."
        self.ytdlp_path = tk.StringVar(
            value=saved_or_found_executable(
                saved, "ytdlp_path", "yt-dlp.exe", "yt-dlp"
            )
        )
        self.ffmpeg_path = tk.StringVar(
            value=saved_or_found_executable(
                saved, "ffmpeg_path", "ffmpeg.exe", "ffmpeg"
            )
        )
        self.deno_path = tk.StringVar(
            value=saved_or_found_executable(
                saved, "deno_path", "deno.exe", "deno"
            )
        )
        saved_output_dir = saved.get("output_dir", "")
        self.output_dir = tk.StringVar(
            value=saved_output_dir
            if isinstance(saved_output_dir, str) and Path(saved_output_dir).is_dir()
            else str(Path.home() / "Downloads")
        )
        saved_quality = saved.get("audio_quality", QUALITY_VALUES[0])
        self.audio_quality = tk.StringVar(
            value=saved_quality if saved_quality in QUALITY_VALUES else QUALITY_VALUES[0]
        )
        self.include_playlists = tk.BooleanVar(
            value=saved.get("include_playlists", True)
        )
        self.status = tk.StringVar(value="Pronto")

        self._build_ui()
        self._apply_theme()
        self._apply_native_titlebar_theme()
        self._refresh_queue()
        if self.config_warning:
            self._append_log(self.config_warning)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(100, self._poll_messages)


    def _load_settings(self):
        path = settings_file()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            self.config_warning = f"Não foi possível carregar as preferências: {error}"
            return {}
        if not isinstance(data, dict):
            self.config_warning = "O arquivo de preferências não tem um formato válido."
            return {}
        return data

    def _save_settings(self):
        path = settings_file()
        data = {
            "urls": self.urls,
            "ytdlp_path": self.ytdlp_path.get(),
            "ffmpeg_path": self.ffmpeg_path.get(),
            "deno_path": self.deno_path.get(),
            "output_dir": self.output_dir.get(),
            "audio_quality": self.audio_quality.get(),
            "include_playlists": self.include_playlists.get(),
            "theme": self.theme,
        }
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError as error:
            messagebox.showwarning(
                "Preferências não salvas",
                f"Não foi possível salvar as preferências:\n{error}",
            )

    def _theme_button_text(self):
        return "Modo Claro" if self.theme == "dark" else "Modo Escuro"

    def _toggle_theme(self):
        self.theme = "light" if self.theme == "dark" else "dark"
        self._apply_theme()
        self._apply_native_titlebar_theme()
        self.theme_button.set_text(self._theme_button_text())
        self.theme_button.set_icon(
            "sun" if self.theme == "dark" else "moon"
        )
        self._save_settings()

    def _apply_theme(self):
        palette = THEMES[self.theme]
        self.root.configure(bg=palette["canvas"])
        if hasattr(self, "main_canvas"):
            self.main_canvas.configure(background=palette["canvas"])
        self.style.configure(
            ".",
            font=(UI_FONT, 10),
            background=palette["canvas"],
            foreground=palette["text"],
        )
        self.style.configure("TFrame", background=palette["canvas"])
        self.style.configure("App.TFrame", background=palette["canvas"])
        self.style.configure("Card.TFrame", background=palette["surface"])
        self.style.configure("PanelOuter.TFrame", background=palette["canvas"])
        self.style.configure("Panel.TFrame", background=palette["surface"])
        self.style.configure(
            "TLabel", background=palette["canvas"], foreground=palette["text"]
        )
        self.style.configure(
            "Title.TLabel",
            background=palette["canvas"],
            foreground=palette["text"],
            font=(UI_FONT, 21, "bold"),
        )
        self.style.configure(
            "Subtitle.TLabel",
            background=palette["canvas"],
            foreground=palette["muted"],
            font=(UI_FONT, 10),
        )
        self.style.configure(
            "Intro.TLabel",
            background=palette["canvas"],
            foreground=palette["muted"],
            font=(UI_FONT, 10),
        )
        self.style.configure(
            "Body.TLabel",
            background=palette["surface"],
            foreground=palette["text"],
        )
        self.style.configure(
            "Muted.TLabel",
            background=palette["surface"],
            foreground=palette["muted"],
        )
        self.style.configure(
            "Status.TLabel",
            background=palette["surface"],
            foreground=palette["muted"],
            font=(UI_FONT, 10, "bold"),
        )
        self.style.configure(
            "PanelTitle.TLabel",
            background=palette["surface"],
            foreground=palette["text"],
            font=(UI_FONT, 10, "bold"),
        )
        self.style.configure(
            "Card.TLabelframe",
            background=palette["surface"],
            bordercolor=palette["border"],
            relief="solid",
            borderwidth=1,
            padding=10,
        )
        self.style.configure(
            "Card.TLabelframe.Label",
            background=palette["surface"],
            foreground=palette["text"],
            font=(UI_FONT, 10, "bold"),
        )
        self.style.configure(
            "App.TEntry",
            fieldbackground=palette["entry"],
            foreground=palette["text"],
            insertcolor=palette["text"],
            bordercolor=palette["border"],
            lightcolor=palette["border"],
            darkcolor=palette["border"],
            padding=(9, 6),
        )
        self.style.configure(
            "Borderless.TEntry",
            fieldbackground=palette["entry"],
            foreground=palette["text"],
            insertcolor=palette["text"],
            bordercolor=palette["entry"],
            lightcolor=palette["entry"],
            darkcolor=palette["entry"],
            borderwidth=0,
            relief="flat",
            padding=(4, 5),
        )
        self.style.map(
            "App.TEntry",
            bordercolor=[("focus", palette["accent"])],
            lightcolor=[("focus", palette["accent"])],
            darkcolor=[("focus", palette["accent"])],
        )
        self.style.configure(
            "TCombobox",
            fieldbackground=palette["entry"],
            background=palette["surface"],
            foreground=palette["text"],
            arrowcolor=palette["muted"],
            bordercolor=palette["border"],
            lightcolor=palette["border"],
            darkcolor=palette["border"],
            padding=(8, 5),
        )
        self.style.map(
            "TCombobox",
            fieldbackground=[("readonly", palette["entry"])],
            foreground=[("readonly", palette["text"])],
            selectbackground=[("readonly", palette["selection"])],
            selectforeground=[("readonly", palette["text"])],
        )
        self.style.configure(
            "TCheckbutton",
            background=palette["surface"],
            foreground=palette["muted"],
            font=(UI_FONT, 10),
            indicatorcolor=palette["entry"],
        )
        self.style.map(
            "TCheckbutton",
            background=[("active", palette["surface"])],
            foreground=[("active", palette["text"])],
            indicatorcolor=[
                ("selected", palette["accent"]),
                ("active", palette["elevated"]),
            ],
        )
        def update_widget(widget):
            if isinstance(widget, RoundedButton):
                widget.set_theme(palette)
            elif isinstance(widget, RoundedPanel):
                widget.set_theme(palette)
            elif isinstance(widget, RoundedEntry):
                widget.set_theme(palette)
            elif isinstance(widget, RoundedText):
                widget.set_theme(palette, widget is getattr(self, "log_surface", None))
            elif isinstance(widget, RoundedScrollbar):
                widget.set_theme(palette)
            elif isinstance(widget, tk.Text):
                is_log = widget is getattr(self, "log", None)
                widget.configure(
                    bg=palette["entry"] if is_log else palette["surface"],
                    fg=palette["muted"] if is_log else palette["text"],
                    insertbackground=palette["text"],
                    selectbackground=palette["selection"],
                    selectforeground=palette["text"],
                    highlightthickness=0,
                )
            elif isinstance(widget, tk.Listbox):
                widget.configure(
                    bg=palette["entry"],
                    fg=palette["text"],
                    selectbackground=palette["selection"],
                    selectforeground=palette["text"],
                    highlightthickness=0,
                )
            for child in widget.winfo_children():
                update_widget(child)

        update_widget(self.root)

    def _apply_native_titlebar_theme(self):
        if os.name != "nt":
            return

        self.root.update_idletasks()
        window_handle = int(self.root.wm_frame(), 0)
        dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)
        set_window_attribute = dwmapi.DwmSetWindowAttribute
        set_window_attribute.argtypes = [
            wintypes.HWND,
            wintypes.DWORD,
            ctypes.c_void_p,
            wintypes.DWORD,
        ]
        set_window_attribute.restype = ctypes.c_long

        failures = []

        def set_attribute(attribute, value):
            result = set_window_attribute(
                window_handle,
                attribute,
                ctypes.byref(value),
                ctypes.sizeof(value),
            )
            if result != 0:
                failures.append(
                    f"{attribute}: HRESULT 0x{result & 0xFFFFFFFF:08X}"
                )

        build = sys.getwindowsversion().build
        dark_mode = wintypes.BOOL(self.theme == "dark")
        set_attribute(20 if build >= 22000 else 19, dark_mode)

        if build >= 22621:
            palette = THEMES[self.theme]
            colors = (
                (35, palette["canvas"]),
                (36, palette["text"]),
                (34, palette["border"]),
            )
            for attribute, color in colors:
                rgb = int(color.lstrip("#"), 16)
                colorref = wintypes.DWORD(
                    ((rgb & 0xFF) << 16)
                    | (rgb & 0xFF00)
                    | (rgb >> 16)
                )
                set_attribute(attribute, colorref)

        if failures:
            self._append_log(
                "O Windows não aplicou todas as cores da barra de título: "
                + ", ".join(failures)
            )

    def _resize_scroll_content(self, event):
        requested_height = self.content_frame.winfo_reqheight()
        self.main_canvas.itemconfigure(
            self.canvas_window,
            width=event.width,
            height=max(requested_height, event.height),
        )
        self._update_scroll_region()

    def _update_scroll_region(self, _event=None):
        self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all"))

    def _on_mousewheel(self, event):
        target = event.widget
        units = -int(event.delta / 120)
        if units == 0:
            units = -1 if event.delta > 0 else 1
        if target in (self.input_text, self.queue_list, self.log):
            target.yview_scroll(units, "units")
        else:
            self.main_canvas.yview_scroll(units, "units")
        return "break"

    def _unbind_scroll_bindings(self):
        self.root.unbind_all("<MouseWheel>")

    def _destroy_window(self):
        self._unbind_scroll_bindings()
        self.root.destroy()

    def _build_ui(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        viewport = ttk.Frame(self.root, style="App.TFrame")
        viewport.grid(row=0, column=0, sticky="nsew")
        viewport.columnconfigure(0, weight=1)
        viewport.rowconfigure(0, weight=1)
        footer_panel = RoundedPanel(self.root, "Progresso do download")
        footer_panel.grid(
            row=1, column=0, sticky="ew", padx=16, pady=(4, 14)
        )
        footer = footer_panel.body
        footer.columnconfigure(0, weight=1)
        footer.rowconfigure(1, weight=1)

        self.main_canvas = tk.Canvas(
            viewport, borderwidth=0, highlightthickness=0,
            background=THEMES[self.theme]["canvas"],
        )
        self.main_scroll = RoundedScrollbar(
            viewport,
            command=self.main_canvas.yview,
            background_key="canvas",
        )
        self.main_canvas.configure(yscrollcommand=self.main_scroll.set)
        self.main_canvas.grid(row=0, column=0, sticky="nsew")
        self.main_scroll.grid(row=0, column=1, sticky="ns")

        outer = ttk.Frame(self.main_canvas, padding=20, style="App.TFrame")
        self.content_frame = outer
        self.canvas_window = self.main_canvas.create_window(
            (0, 0), window=outer, anchor="nw"
        )
        outer.bind("<Configure>", self._update_scroll_region)
        self.main_canvas.bind("<Configure>", self._resize_scroll_content)
        self.root.bind_all("<MouseWheel>", self._on_mousewheel)

        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(3, weight=1)

        header = ttk.Frame(outer, style="App.TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        header.columnconfigure(0, weight=1)
        ttk.Label(
            header,
            text="Wavle",
            style="Title.TLabel",
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text="Fila de downloads e playlists",
            style="Subtitle.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))
        self.theme_button = RoundedButton(
            header,
            self._theme_button_text(),
            self._toggle_theme,
            background_key="canvas",
            icon="sun" if self.theme == "dark" else "moon",
        )
        self.theme_button.grid(row=0, column=1, rowspan=2, sticky="e")

        ttk.Label(
            outer,
            text="Adicione vídeos ou playlists do YouTube, ou importe os links do CSV.",
            style="Intro.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(0, 10))

        source_panel = RoundedPanel(outer, "Adicionar fontes")
        source_panel.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        source = source_panel.body
        source.columnconfigure(0, weight=1)
        input_surface = RoundedText(
            source, height=90, text_height=3, wrap="word", font=(CODE_FONT, 10)
        )
        self.input_surface = input_surface
        self.input_text = input_surface.text
        input_surface.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        RoundedButton(
            source, "Adicionar à fila", self._add_typed_urls, variant="primary"
        ).grid(
            row=0, column=1, sticky="ns"
        )

        source_buttons = ttk.Frame(source, style="Panel.TFrame")
        source_buttons.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        RoundedButton(
            source_buttons, "Importar CSV", self._import_csv
        ).pack(
            side="left", padx=(0, 8)
        )
        RoundedButton(
            source_buttons, "Importar lista .txt", self._import_txt
        ).pack(
            side="left"
        )
        ttk.Label(
            source_buttons,
            text="URLs do YouTube; playlists também são aceitas.",
            style="Muted.TLabel",
        ).pack(side="left", padx=10)

        queue_panel = RoundedPanel(outer, "Fila de downloads")
        queue_panel.grid(row=3, column=0, sticky="nsew", pady=(0, 10))
        queue_frame = queue_panel.body
        queue_frame.columnconfigure(0, weight=1)
        queue_frame.rowconfigure(0, weight=1)
        self.queue_list = tk.Listbox(
            queue_frame, selectmode="extended", height=6, exportselection=False,
            relief="flat", borderwidth=0, highlightthickness=1,
            font=(CODE_FONT, 10),
        )
        queue_scroll = RoundedScrollbar(
            queue_frame, command=self.queue_list.yview, background_key="entry"
        )
        self.queue_list.configure(yscrollcommand=queue_scroll.set)
        self.queue_list.grid(row=0, column=0, sticky="nsew")
        queue_scroll.grid(row=0, column=1, sticky="ns")
        queue_actions = ttk.Frame(queue_frame, style="Panel.TFrame")
        queue_actions.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.queue_count = ttk.Label(
            queue_actions, text="0 fontes", style="Muted.TLabel"
        )
        self.queue_count.pack(side="left")
        RoundedButton(
            queue_actions, "Remover selecionadas", self._remove_selected
        ).pack(side="right", padx=(8, 0))
        RoundedButton(
            queue_actions, "Limpar fila", self._clear_queue
        ).pack(side="right")

        settings_panel = RoundedPanel(outer, "Configurações de download")
        settings_panel.grid(row=4, column=0, sticky="ew", pady=(0, 10))
        settings = settings_panel.body
        settings.columnconfigure(1, weight=1)
        self._path_row(
            settings, 0, "yt-dlp:", self.ytdlp_path, "Selecionar yt-dlp.exe",
            self._choose_ytdlp, "yt-dlp",
        )
        self._path_row(
            settings, 1, "FFmpeg:", self.ffmpeg_path, "Selecionar ffmpeg.exe",
            self._choose_ffmpeg, "ffmpeg",
        )
        self._path_row(
            settings, 2, "Deno (opcional):", self.deno_path, "Selecionar deno.exe",
            self._choose_deno, "deno",
        )
        self._path_row(
            settings, 3, "Pasta de saída:", self.output_dir, "Selecionar pasta",
            self._choose_output_dir,
        )

        ttk.Label(
            settings, text="Qualidade MP3:", style="Body.TLabel"
        ).grid(
            row=4, column=0, sticky="w", padx=(0, 8), pady=6,
        )
        quality = ttk.Combobox(
            settings,
            textvariable=self.audio_quality,
            values=QUALITY_VALUES,
            state="readonly",
            width=24,
            style="App.TCombobox",
        )
        quality.grid(row=4, column=1, sticky="w", pady=4)
        ttk.Checkbutton(
            settings,
            text="Baixar a playlist completa quando o link apontar para uma",
            variable=self.include_playlists,
            style="TCheckbutton",
        ).grid(row=5, column=1, sticky="w", pady=(2, 4))

        controls = ttk.Frame(footer, style="Panel.TFrame")
        controls.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        controls.columnconfigure(0, weight=1)
        ttk.Label(
            controls, textvariable=self.status, style="Status.TLabel"
        ).grid(row=0, column=0, sticky="w")
        self.stop_button = RoundedButton(
            controls, "Parar downloads", self._stop, background_key="surface"
        )
        self.stop_button.grid(row=0, column=1, padx=(0, 8))
        self.stop_button.set_enabled(False)
        self.start_button = RoundedButton(
            controls, "Iniciar downloads", self._start, variant="primary",
            background_key="surface",
        )
        self.start_button.grid(row=0, column=2)

        log_surface = RoundedText(
            footer, height=144, text_height=6, wrap="word", font=(CODE_FONT, 9)
        )
        self.log_surface = log_surface
        self.log = log_surface.text
        self.log.configure(state="disabled")
        log_scroll = RoundedScrollbar(
            footer, command=self.log.yview, background_key="surface"
        )
        self.log.configure(yscrollcommand=log_scroll.set)
        log_surface.grid(row=1, column=0, sticky="ew")
        log_scroll.grid(row=1, column=1, sticky="ns", padx=(4, 0))

    def _path_row(
        self, parent, row, label, variable, button_text, command, tool=None
    ):
        ttk.Label(parent, text=label, style="Body.TLabel").grid(
            row=row, column=0, sticky="w", padx=(0, 10), pady=5,
        )
        RoundedEntry(parent, variable).grid(
            row=row, column=1, sticky="ew", pady=4
        )
        select_column = 2
        if tool is not None:
            download_button = RoundedButton(
                parent, "Baixar", lambda tool=tool: self._download_tool(tool)
            )
            download_button.grid(
                row=row, column=2, sticky="ew", padx=(10, 6), pady=4
            )
            self.tool_download_buttons[tool] = download_button
            select_column = 3
        RoundedButton(parent, button_text, command).grid(
            row=row, column=select_column, sticky="ew", padx=(10, 0), pady=4
        )

    def _refresh_queue(self):
        self.queue_list.delete(0, "end")
        for url in self.urls:
            self.queue_list.insert("end", url)
        count = len(self.urls)
        self.queue_count.configure(text=f"{count} fonte(s) na fila")

    def _add_urls(self, urls):
        known = set(self.urls)
        added = 0
        for url in urls:
            if url not in known:
                self.urls.append(url)
                known.add(url)
                added += 1
        self._refresh_queue()
        return added, len(urls) - added

    def _add_typed_urls(self):
        urls, invalid = parse_url_lines(self.input_text.get("1.0", "end"))
        if invalid:
            messagebox.showerror(
                "Links inválidos",
                "Confira as linhas do campo de texto: "
                + ", ".join(map(str, invalid[:20])),
            )
            return
        if not urls:
            messagebox.showinfo("Nenhum link", "Cole um ou mais links do YouTube.")
            return
        added, duplicates = self._add_urls(urls)
        self.input_text.delete("1.0", "end")
        self.status.set(f"{added} fonte(s) adicionada(s); {duplicates} duplicada(s).")

    def _import_csv(self):
        path = filedialog.askopenfilename(
            title="Importar links de um CSV",
            filetypes=(("Arquivos CSV", "*.csv"), ("Todos os arquivos", "*.*")),
        )
        if not path:
            return
        try:
            urls, invalid_rows = read_csv_urls(path)
        except (OSError, UnicodeError, csv.Error, ValueError) as error:
            messagebox.showerror("Falha ao importar CSV", str(error))
            return
        if invalid_rows:
            rows = ", ".join(map(str, invalid_rows[:20]))
            extra = " ..." if len(invalid_rows) > 20 else ""
            messagebox.showerror(
                "CSV contém links inválidos",
                f"Corrija as linhas: {rows}{extra}. Nenhum link foi adicionado.",
            )
            return
        if not urls:
            messagebox.showinfo("CSV sem links", "Não encontrei URLs na coluna de links.")
            return
        added, duplicates = self._add_urls(urls)
        self.status.set(f"CSV importado: {added} adicionado(s), {duplicates} duplicado(s).")
        self._append_log(
            f"Importado: {Path(path).name} — {len(urls)} URL(s) reconhecida(s)."
        )

    def _import_txt(self):
        path = filedialog.askopenfilename(
            title="Importar uma lista de URLs",
            filetypes=(("Arquivos de texto", "*.txt"), ("Todos os arquivos", "*.*")),
        )
        if not path:
            return
        try:
            urls, invalid_lines = read_text_urls(path)
        except (OSError, UnicodeError) as error:
            messagebox.showerror("Falha ao importar lista", str(error))
            return
        if invalid_lines:
            rows = ", ".join(map(str, invalid_lines[:20]))
            extra = " ..." if len(invalid_lines) > 20 else ""
            messagebox.showerror(
                "Lista contém links inválidos",
                f"Confira as linhas: {rows}{extra}. Nenhum link foi adicionado.",
            )
            return
        if not urls:
            messagebox.showinfo("Lista vazia", "Não encontrei URLs no arquivo.")
            return
        added, duplicates = self._add_urls(urls)
        self.status.set(
            f"Lista importada: {added} adicionado(s), {duplicates} duplicado(s)."
        )
        self._append_log(
            f"Importado: {Path(path).name} — {len(urls)} URL(s) reconhecida(s)."
        )

    def _remove_selected(self):
        selected = set(self.queue_list.curselection())
        if not selected:
            return
        self.urls = [url for index, url in enumerate(self.urls) if index not in selected]
        self._refresh_queue()
        self.status.set("Itens selecionados removidos.")

    def _clear_queue(self):
        if not self.urls:
            return
        if not messagebox.askyesno("Limpar fila", "Remover todos os links da fila?"):
            return
        self.urls.clear()
        self._refresh_queue()
        self.status.set("Fila limpa.")

    def _choose_ytdlp(self):
        self._choose_executable(self.ytdlp_path, "yt-dlp.exe")

    def _choose_ffmpeg(self):
        self._choose_executable(self.ffmpeg_path, "ffmpeg.exe")

    def _choose_deno(self):
        self._choose_executable(self.deno_path, "deno.exe")

    def _download_tool(self, tool):
        if self.worker_running:
            messagebox.showwarning(
                "Download em andamento",
                "Aguarde os downloads atuais terminarem antes de instalar uma ferramenta.",
            )
            return
        if self.tool_download_running:
            return

        self.tool_download_running = True
        for button in self.tool_download_buttons.values():
            button.set_enabled(False)
        self.start_button.set_enabled(False)
        label = TOOL_DOWNLOADS[tool]["label"]
        self.status.set(f"Preparando download de {label}...")
        self._append_log(f"Preparando a instalação de {label}.")
        threading.Thread(
            target=self._download_tool_worker,
            args=(tool,),
            daemon=True,
        ).start()

    def _download_tool_worker(self, tool):
        details = TOOL_DOWNLOADS[tool]
        temporary_directory = None
        installed_path = None
        error_message = None
        cleanup_warnings = []
        try:
            temporary_directory = Path(
                tempfile.mkdtemp(prefix=f"wavle-{tool}-")
            )
            tools_root = managed_tools_root()
            download_url = details["url"]
            if tool == "deno":
                download_url = latest_deno_download_url()
            if not download_url:
                raise ValueError(f"URL de download não configurada para {tool}.")

            if tool == "yt-dlp":
                downloaded_file = temporary_directory / details["filename"]
                download_tool_file(
                    download_url,
                    downloaded_file,
                    lambda downloaded, total: self.messages.put(
                        ("tool_progress", (tool, downloaded, total))
                    ),
                )
                validate_tool_executable(downloaded_file)
                files = {details["filename"]: downloaded_file}
            else:
                archive_path = temporary_directory / f"{tool}.zip"
                download_tool_file(
                    download_url,
                    archive_path,
                    lambda downloaded, total: self.messages.put(
                        ("tool_progress", (tool, downloaded, total))
                    ),
                )
                extracted_directory = temporary_directory / "extracted"
                extracted_directory.mkdir()
                filenames = (
                    ("ffmpeg.exe", "ffprobe.exe")
                    if tool == "ffmpeg"
                    else (details["filename"],)
                )
                files = extract_tool_executables(
                    archive_path, filenames, extracted_directory
                )

            installed_path, cleanup_warnings = install_tool_files_with_permission(
                files,
                tools_root / tool,
                tool,
                lambda: self.messages.put(("tool_elevation", tool)),
            )
        except (
            OSError,
            urllib.error.URLError,
            UnicodeError,
            ValueError,
            RuntimeError,
            zipfile.BadZipFile,
        ) as error:
            error_message = str(error)
        finally:
            if temporary_directory is not None:
                try:
                    shutil.rmtree(temporary_directory)
                except OSError as error:
                    cleanup_warnings.append(
                        f"Não foi possível limpar os arquivos temporários: {error}"
                    )

        self.messages.put(
            (
                "tool_done",
                (
                    tool,
                    str(installed_path) if installed_path else None,
                    error_message,
                    cleanup_warnings,
                ),
            )
        )

    def _finish_tool_download(
        self, tool, installed_path, error_message, cleanup_warnings
    ):
        self.tool_download_running = False
        for button in self.tool_download_buttons.values():
            button.set_enabled(True)
        self.start_button.set_enabled(not self.worker_running)

        label = TOOL_DOWNLOADS[tool]["label"]
        if error_message:
            self.status.set(f"Falha ao instalar {label}")
            self._append_log(f"Falha ao instalar {label}: {error_message}")
            for warning in cleanup_warnings:
                self._append_log(f"Aviso de limpeza: {warning}")
            messagebox.showerror(
                f"Falha ao instalar {label}",
                error_message,
            )
            return

        variable = {
            "yt-dlp": self.ytdlp_path,
            "ffmpeg": self.ffmpeg_path,
            "deno": self.deno_path,
        }[tool]
        variable.set(installed_path)
        self._save_settings()
        self.status.set(f"{label} instalado.")
        self._append_log(f"{label} instalado em: {installed_path}")
        for warning in cleanup_warnings:
            self._append_log(f"Aviso de limpeza: {warning}")

    @staticmethod
    def _choose_executable(variable, name):
        path = filedialog.askopenfilename(
            title=f"Selecione {name}",
            filetypes=(("Executáveis", "*.exe"), ("Todos os arquivos", "*.*")),
        )
        if path:
            variable.set(path)

    def _choose_output_dir(self):
        path = filedialog.askdirectory(
            title="Selecione a pasta de destino",
            initialdir=self.output_dir.get() or str(Path.home()),
        )
        if path:
            self.output_dir.set(path)

    def _start(self):
        if self.tool_download_running:
            messagebox.showwarning(
                "Instalação em andamento",
                "Aguarde a instalação da ferramenta terminar antes de iniciar os downloads.",
            )
            return
        if self.worker_running:
            return
        if not self.urls:
            messagebox.showerror("Fila vazia", "Adicione links ou importe um CSV primeiro.")
            return

        ytdlp = Path(self.ytdlp_path.get().strip())
        ffmpeg = Path(self.ffmpeg_path.get().strip())
        output = Path(self.output_dir.get().strip())
        if not ytdlp.is_file():
            messagebox.showerror("yt-dlp não encontrado", "Selecione yt-dlp.exe.")
            return
        if not ffmpeg.is_file():
            messagebox.showerror(
                "FFmpeg não encontrado",
                "A conversão para MP3 precisa de ffmpeg.exe. Selecione esse arquivo.",
            )
            return
        if not output.is_dir():
            messagebox.showerror("Pasta inválida", "Selecione uma pasta de saída existente.")
            return

        deno = self.deno_path.get().strip()
        if deno and not Path(deno).is_file():
            messagebox.showerror("Deno não encontrado", "O caminho informado não existe.")
            return

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="\n",
                suffix=".txt",
                prefix="wavle-download-",
                delete=False,
            ) as batch:
                batch.write("\n".join(self.urls) + "\n")
                self.temp_batch_file = batch.name
        except OSError as error:
            messagebox.showerror("Não foi possível preparar a fila", str(error))
            return

        command = [
            str(ytdlp),
            "--ignore-errors",
            "--no-overwrites",
            "--newline",
            "--extract-audio",
            "--audio-format",
            "mp3",
            "--audio-quality",
            self.audio_quality.get().split(" ", 1)[0],
            "--ffmpeg-location",
            str(ffmpeg),
            "--output",
            str(output / OUTPUT_TEMPLATE),
            "--windows-filenames",
        ]
        command.append(
            "--yes-playlist" if self.include_playlists.get() else "--no-playlist"
        )
        if deno:
            command.extend(["--js-runtimes", f"deno:{deno}"])
        command.extend(["--batch-file", self.temp_batch_file])

        self.cancel_requested = False
        self.worker_running = True
        self.start_button.set_enabled(False)
        self.stop_button.set_enabled(True)
        self.status.set(f"Processando {len(self.urls)} fonte(s)...")
        self._append_log(
            f"Iniciando {len(self.urls)} fonte(s).\n"
            f"Destino: {output}\n"
            "Erros serão exibidos aqui; a fila continuará para os próximos links."
        )
        threading.Thread(
            target=self._run_downloads,
            args=(command, self.temp_batch_file),
            daemon=True,
        ).start()

    def _run_downloads(self, command, batch_file):
        return_code = -1
        error_count = 0
        launch_error = None
        try:
            if self.cancel_requested:
                return_code = None
                return

            options = {
                "stdout": subprocess.PIPE,
                "stderr": subprocess.STDOUT,
                "stdin": subprocess.DEVNULL,
                "text": True,
                "encoding": "utf-8",
                "errors": "replace",
                "bufsize": 1,
            }
            if os.name == "nt":
                options["creationflags"] = subprocess.CREATE_NO_WINDOW

            process = subprocess.Popen(command, **options)
            with self.process_lock:
                self.process = process
            if self.cancel_requested:
                process.terminate()

            if process.stdout is not None:
                for line in process.stdout:
                    cleaned = line.rstrip()
                    if cleaned:
                        if "ERROR:" in cleaned.upper():
                            error_count += 1
                        self.messages.put(("line", cleaned))
            return_code = process.wait()
        except OSError as error:
            launch_error = str(error)
        finally:
            with self.process_lock:
                self.process = None
            try:
                Path(batch_file).unlink(missing_ok=True)
            except OSError as error:
                self.messages.put(("line", f"Não foi possível limpar a fila temporária: {error}"))
            self.messages.put(
                (
                    "done",
                    (
                        return_code,
                        error_count,
                        self.cancel_requested,
                        launch_error,
                    ),
                )
            )

    def _stop(self):
        if not self.worker_running:
            return
        self.cancel_requested = True
        self.status.set("Solicitando interrupção...")
        with self.process_lock:
            process = self.process
        if process is not None and process.poll() is None:
            try:
                process.terminate()
            except OSError as error:
                self._append_log(f"Não foi possível parar o processo: {error}")

    def _poll_messages(self):
        try:
            while True:
                kind, payload = self.messages.get_nowait()
                if kind == "line":
                    self._append_log(payload)
                elif kind == "done":
                    self._finish(*payload)
                    if self.close_when_done:
                        return
                elif kind == "tool_progress":
                    tool, downloaded, total = payload
                    label = TOOL_DOWNLOADS[tool]["label"]
                    downloaded_mb = downloaded / (1024 * 1024)
                    if total:
                        percent = min(100, downloaded * 100 // total)
                        self.status.set(
                            f"Baixando {label}: {percent}% "
                            f"({downloaded_mb:.1f} MiB)"
                        )
                    else:
                        self.status.set(
                            f"Baixando {label}: {downloaded_mb:.1f} MiB"
                        )
                elif kind == "tool_done":
                    self._finish_tool_download(*payload)
                elif kind == "tool_elevation":
                    label = TOOL_DOWNLOADS[payload]["label"]
                    self.status.set(
                        f"Aguardando permissão do Windows para instalar {label}..."
                    )
                    self._append_log(
                        "A pasta do Wavle exige permissão. Confirme a solicitação "
                        "do Windows para instalar a ferramenta ao lado do executável."
                    )
        except queue.Empty:
            pass
        if self.root.winfo_exists():
            self.root.after(100, self._poll_messages)

    def _finish(self, return_code, error_count, cancelled, launch_error):
        self.worker_running = False
        self.start_button.set_enabled(True)
        self.stop_button.set_enabled(False)
        self.temp_batch_file = None

        if launch_error:
            self.status.set("Falha ao iniciar yt-dlp")
            self._append_log(f"Falha ao iniciar yt-dlp: {launch_error}")
        elif cancelled:
            self.status.set("Download interrompido")
        elif return_code == 0 and error_count == 0:
            self.status.set("Concluído")
            self._append_log("Processamento concluído.")
        else:
            self.status.set(f"Concluído com {error_count} erro(s)")
            self._append_log(
                f"yt-dlp terminou com código {return_code}; "
                f"erros reportados: {error_count}."
            )

        if self.close_when_done:
            self._save_settings()
            self._destroy_window()

    def _append_log(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _on_close(self):
        if self.tool_download_running:
            messagebox.showwarning(
                "Instalação em andamento",
                "Aguarde a instalação da ferramenta terminar antes de fechar o Wavle.",
            )
            return
        if self.worker_running:
            should_stop = messagebox.askyesno(
                "Download em andamento",
                "Deseja interromper o processo e fechar o aplicativo?",
            )
            if not should_stop:
                return
            self.close_when_done = True
            self._stop()
            return
        self._save_settings()
        self._destroy_window()
