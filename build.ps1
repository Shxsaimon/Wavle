$ErrorActionPreference = "Stop"

Push-Location $PSScriptRoot
try {
    python -m PyInstaller --clean --noconfirm Wavle.spec
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller failed with exit code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}
