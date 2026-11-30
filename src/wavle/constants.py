"""Application and tool configuration constants."""

APP_NAME = "Wavle"

ELEVATED_TOOL_INSTALL_ARGUMENT = "--install-tool-files"

URL_COLUMN = "Link Direto YouTube"

OUTPUT_TEMPLATE = "%(title)s [%(id)s].%(ext)s"

QUALITY_VALUES = ("0 (melhor qualidade)", "128K", "192K", "320K")

TOOL_DOWNLOADS = {
    "yt-dlp": {
        "label": "yt-dlp",
        "filename": "yt-dlp.exe",
        "url": "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe",
    },
    "ffmpeg": {
        "label": "FFmpeg",
        "filename": "ffmpeg.exe",
        "url": (
            "https://github.com/BtbN/FFmpeg-Builds/releases/latest/download/"
            "ffmpeg-master-latest-win64-gpl.zip"
        ),
    },
    "deno": {
        "label": "Deno",
        "filename": "deno.exe",
        "url": None,
    },
}

TOOL_DOWNLOAD_CHUNK_SIZE = 1024 * 1024

MAX_TOOL_DOWNLOAD_SIZE = 1024 * 1024 * 1024

MAX_TOOL_EXECUTABLE_SIZE = 512 * 1024 * 1024
