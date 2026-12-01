"""Download, validate, and install the external media tools."""

import ctypes
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from ctypes import wintypes
from pathlib import Path
from urllib.parse import urlparse

from ..config import APP_DIR
from ..constants import (
    ELEVATED_TOOL_INSTALL_ARGUMENT,
    MAX_TOOL_DOWNLOAD_SIZE,
    MAX_TOOL_EXECUTABLE_SIZE,
    TOOL_DOWNLOAD_CHUNK_SIZE,
    TOOL_DOWNLOADS,
)


def tool_search_roots():
    return (APP_DIR / "tools", APP_DIR)


def find_executable(*names):
    roots = tool_search_roots()
    for name in names:
        for root in roots:
            candidates = [root / name]
            candidates.extend(
                root / tool / name
                for tool, details in TOOL_DOWNLOADS.items()
                if details["filename"].casefold() == name.casefold()
            )
            for local in candidates:
                if local.is_file():
                    return str(local)
        found = shutil.which(name)
        if found:
            return found
    return ""


def saved_or_found_executable(settings, key, *names):
    configured = settings.get(key)
    if isinstance(configured, str) and Path(configured).is_file():
        return configured
    return find_executable(*names)


def managed_tools_root():
    return APP_DIR / "tools"


def download_tool_file(url, destination, progress):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Wavle", "Accept": "application/octet-stream"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        if urlparse(response.geturl()).scheme != "https":
            raise OSError("O servidor de download não manteve uma conexão HTTPS.")

        content_length = response.headers.get("Content-Length")
        total_size = int(content_length) if content_length else None
        if total_size is not None and total_size > MAX_TOOL_DOWNLOAD_SIZE:
            raise OSError("O arquivo excede o limite de tamanho permitido.")

        downloaded = 0
        last_reported_percent = -1
        with destination.open("wb") as output:
            while chunk := response.read(TOOL_DOWNLOAD_CHUNK_SIZE):
                downloaded += len(chunk)
                if downloaded > MAX_TOOL_DOWNLOAD_SIZE:
                    raise OSError("O arquivo excede o limite de tamanho permitido.")
                output.write(chunk)
                if total_size:
                    percent = min(100, downloaded * 100 // total_size)
                    if percent >= last_reported_percent + 2:
                        progress(downloaded, total_size)
                        last_reported_percent = percent
                elif downloaded % (10 * TOOL_DOWNLOAD_CHUNK_SIZE) < len(chunk):
                    progress(downloaded, None)

            output.flush()
            os.fsync(output.fileno())

    if total_size is not None and downloaded != total_size:
        raise OSError(
            f"Download incompleto: recebidos {downloaded} de {total_size} bytes."
        )
    progress(downloaded, total_size)


def latest_deno_download_url():
    url = "https://dl.deno.land/release-latest.txt"
    request = urllib.request.Request(url, headers={"User-Agent": "Wavle"})
    with urllib.request.urlopen(request, timeout=30) as response:
        if urlparse(response.geturl()).scheme != "https":
            raise OSError("O servidor do Deno não manteve uma conexão HTTPS.")
        version = response.read(128).decode("ascii").strip()
        if response.read(1):
            raise OSError("A versão informada pelo servidor do Deno é inválida.")

    if not re.fullmatch(r"[A-Za-z0-9.+_-]+", version):
        raise OSError(f"A versão informada pelo servidor do Deno é inválida: {version!r}")
    return (
        f"https://dl.deno.land/release/{version}/"
        "deno-x86_64-pc-windows-msvc.zip"
    )


def validate_tool_executable(path):
    size = path.stat().st_size
    if size < 1024 * 1024 or size > MAX_TOOL_EXECUTABLE_SIZE:
        raise OSError(f"O executável baixado tem tamanho inesperado: {size} bytes.")
    with path.open("rb") as executable:
        if executable.read(2) != b"MZ":
            raise OSError("O arquivo baixado não parece ser um executável do Windows.")


def extract_tool_executables(archive_path, names, destination):
    extracted = {}
    with zipfile.ZipFile(archive_path) as archive:
        for name in names:
            matches = [
                member for member in archive.infolist()
                if Path(member.filename.replace("\\", "/")).name.casefold()
                == name.casefold()
                and not member.is_dir()
            ]
            if len(matches) != 1:
                raise OSError(
                    f"O arquivo {name} não foi encontrado de forma única no pacote."
                )
            member = matches[0]
            if member.file_size > MAX_TOOL_EXECUTABLE_SIZE:
                raise OSError(f"O arquivo {name} excede o tamanho permitido.")
            output_path = destination / name
            with archive.open(member) as source, output_path.open("wb") as output:
                shutil.copyfileobj(source, output, TOOL_DOWNLOAD_CHUNK_SIZE)
                output.flush()
                os.fsync(output.fileno())
            validate_tool_executable(output_path)
            extracted[name] = output_path
    return extracted


def install_tool_files(files, install_directory):
    install_directory.mkdir(parents=True, exist_ok=True)
    staged = {}
    backups = {}
    installed = []
    try:
        for name, source in files.items():
            with tempfile.NamedTemporaryFile(
                prefix=f".{name}.",
                suffix=".part",
                dir=install_directory,
                delete=False,
            ) as output:
                staged_path = Path(output.name)
                with source.open("rb") as input_file:
                    shutil.copyfileobj(input_file, output, TOOL_DOWNLOAD_CHUNK_SIZE)
                output.flush()
                os.fsync(output.fileno())
            staged[name] = staged_path

        for name, staged_path in staged.items():
            target = install_directory / name
            if target.exists():
                with tempfile.NamedTemporaryFile(
                    prefix=f".{name}.",
                    suffix=".backup",
                    dir=install_directory,
                    delete=False,
                ) as backup_file:
                    backup_path = Path(backup_file.name)
                os.replace(target, backup_path)
                backups[target] = backup_path
            os.replace(staged_path, target)
            installed.append(target)
    except OSError as install_error:
        rollback_errors = []
        for target in reversed(installed):
            try:
                target.unlink(missing_ok=True)
            except OSError as error:
                rollback_errors.append(f"{target}: {error}")
        for target, backup_path in backups.items():
            if backup_path.exists():
                try:
                    os.replace(backup_path, target)
                except OSError as error:
                    rollback_errors.append(f"{target}: {error}")
        if rollback_errors:
            raise OSError(
                f"{install_error}; não foi possível restaurar todos os arquivos: "
                + " | ".join(rollback_errors)
            ) from install_error
        raise
    finally:
        for staged_path in staged.values():
            staged_path.unlink(missing_ok=True)

    cleanup_warnings = []
    for backup_path in backups.values():
        try:
            backup_path.unlink(missing_ok=True)
        except OSError as error:
            cleanup_warnings.append(f"{backup_path}: {error}")
    return install_directory / next(iter(files)), cleanup_warnings


def install_tool_files_elevated(tool, source_directory):
    source_directory = Path(source_directory)
    if tool not in TOOL_DOWNLOADS:
        raise ValueError(f"Ferramenta inválida para instalação: {tool}")

    filenames = (
        ("ffmpeg.exe", "ffprobe.exe")
        if tool == "ffmpeg"
        else (TOOL_DOWNLOADS[tool]["filename"],)
    )
    files = {name: source_directory / name for name in filenames}
    for path in files.values():
        validate_tool_executable(path)

    return install_tool_files(files, APP_DIR / "tools" / tool)


def installed_files_match(files, install_directory):
    for name, source in files.items():
        target = install_directory / name
        if not target.is_file() or source.stat().st_size != target.stat().st_size:
            return False
        with source.open("rb") as source_file, target.open("rb") as target_file:
            while True:
                source_chunk = source_file.read(TOOL_DOWNLOAD_CHUNK_SIZE)
                target_chunk = target_file.read(TOOL_DOWNLOAD_CHUNK_SIZE)
                if source_chunk != target_chunk:
                    return False
                if not source_chunk:
                    break
    return True


def _shell_execute_elevated(arguments):
    class ShellExecuteInfo(ctypes.Structure):
        _fields_ = (
            ("cbSize", wintypes.DWORD),
            ("fMask", wintypes.ULONG),
            ("hwnd", wintypes.HWND),
            ("lpVerb", wintypes.LPCWSTR),
            ("lpFile", wintypes.LPCWSTR),
            ("lpParameters", wintypes.LPCWSTR),
            ("lpDirectory", wintypes.LPCWSTR),
            ("nShow", ctypes.c_int),
            ("hInstApp", wintypes.HINSTANCE),
            ("lpIDList", ctypes.c_void_p),
            ("lpClass", wintypes.LPCWSTR),
            ("hkeyClass", wintypes.HKEY),
            ("dwHotKey", wintypes.DWORD),
            ("hIcon", wintypes.HANDLE),
            ("hProcess", wintypes.HANDLE),
        )

    info = ShellExecuteInfo()
    info.cbSize = ctypes.sizeof(info)
    info.fMask = 0x00000040
    info.lpVerb = "runas"
    info.lpFile = sys.executable
    info.lpParameters = subprocess.list2cmdline(arguments)
    info.lpDirectory = str(APP_DIR)
    info.nShow = 0

    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    shell32.ShellExecuteExW.argtypes = [ctypes.POINTER(ShellExecuteInfo)]
    shell32.ShellExecuteExW.restype = wintypes.BOOL
    if not shell32.ShellExecuteExW(ctypes.byref(info)):
        error = ctypes.get_last_error()
        if error == 1223:
            raise PermissionError("A solicitação de permissão do Windows foi cancelada.")
        raise ctypes.WinError(error)

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.GetExitCodeProcess.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(wintypes.DWORD),
    ]
    kernel32.GetExitCodeProcess.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    try:
        if kernel32.WaitForSingleObject(info.hProcess, 0xFFFFFFFF) != 0:
            raise ctypes.WinError(ctypes.get_last_error())
        exit_code = wintypes.DWORD()
        if not kernel32.GetExitCodeProcess(
            info.hProcess, ctypes.byref(exit_code)
        ):
            raise ctypes.WinError(ctypes.get_last_error())
        return exit_code.value
    finally:
        kernel32.CloseHandle(info.hProcess)


def install_tool_files_with_permission(files, install_directory, tool, on_elevation):
    try:
        return install_tool_files(files, install_directory)
    except PermissionError:
        source_directory = next(iter(files.values())).parent
        if any(path.parent != source_directory for path in files.values()):
            raise ValueError(
                "Os arquivos da ferramenta devem compartilhar a pasta temporária."
            )
        if os.name != "nt":
            raise

        if getattr(sys, "frozen", False):
            arguments = [
                ELEVATED_TOOL_INSTALL_ARGUMENT,
                tool,
                str(source_directory),
            ]
        else:
            arguments = [
                str(Path(__file__).resolve().parents[1] / "__main__.py"),
                ELEVATED_TOOL_INSTALL_ARGUMENT,
                tool,
                str(source_directory),
            ]

        on_elevation()
        exit_code = _shell_execute_elevated(arguments)
        if exit_code != 0 or not installed_files_match(files, install_directory):
            raise OSError(
                "A instalação com permissão não foi confirmada: os arquivos "
                "instalados não correspondem aos arquivos baixados "
                f"(código {exit_code})."
            )
        return install_directory / next(iter(files)), []


def run_elevated_tool_install(arguments):
    if len(arguments) != 2:
        return 2
    tool, source_directory = arguments
    try:
        install_tool_files_elevated(tool, source_directory)
    except (OSError, ValueError, RuntimeError):
        return 1
    return 0
