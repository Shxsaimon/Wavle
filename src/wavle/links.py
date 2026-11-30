"""Validation and import helpers for YouTube URL lists."""

import csv
from pathlib import Path
from urllib.parse import urlparse

from .constants import URL_COLUMN


def is_youtube_url(value):
    try:
        parsed = urlparse(value.strip())
    except ValueError:
        return False
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return False
    host = parsed.hostname.lower().rstrip(".")
    return host == "youtube.com" or host.endswith(".youtube.com") or host == "youtu.be"


def parse_url_lines(text):
    urls = []
    invalid_lines = []
    for number, line in enumerate(text.splitlines(), start=1):
        value = line.strip()
        if not value or value.startswith("#"):
            continue
        if is_youtube_url(value):
            urls.append(value)
        else:
            invalid_lines.append(number)
    return urls, invalid_lines


def read_csv_urls(path):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        fields = reader.fieldnames or []
        column = URL_COLUMN if URL_COLUMN in fields else None
        if column is None:
            candidates = [
                field for field in fields
                if "url" in field.lower() or "link" in field.lower()
            ]
            if len(candidates) == 1:
                column = candidates[0]
            else:
                raise ValueError(
                    f"Não encontrei a coluna '{URL_COLUMN}'. "
                    f"Colunas disponíveis: {', '.join(fields) or '(nenhuma)'}"
                )

        urls = []
        invalid_rows = []
        for row_number, row in enumerate(reader, start=2):
            value = (row.get(column) or "").strip()
            if not value:
                continue
            if is_youtube_url(value):
                urls.append(value)
            else:
                invalid_rows.append(row_number)
        return urls, invalid_rows


def read_text_urls(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    return parse_url_lines(text)
