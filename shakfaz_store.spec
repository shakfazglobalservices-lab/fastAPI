# PyInstaller configuration for the Windows desktop release.
# Build with: pyinstaller --clean --noconfirm shakfaz_store.spec

from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules


project = Path(SPECPATH)
hiddenimports = collect_submodules("app")
datas = [
    (str(project / "app" / "assets"), "app/assets"),
    (str(project / "invoices"), "invoices"),
]

a = Analysis(
    [str(project / "main.py")],
    pathex=[str(project)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="ShakfazStore",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
)
