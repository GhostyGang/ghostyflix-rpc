# PyInstaller recipe for the GhostyFlix RPC 4.0 Windows desktop build (PySide6).
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

a = Analysis(
    ['run_app.py'],
    pathex=['src'],
    binaries=[],
    datas=[
        ('assets/logo.png', 'assets'),
        ('assets/icon.png', 'assets'),
        ('assets/icon.ico', 'assets'),
        ('assets/badges', 'assets/badges'),
        ('LICENSE', '.'),
        ('ACKNOWLEDGEMENTS.md', '.'),
        *collect_data_files('certifi'),
    ],
    hiddenimports=[*collect_submodules('pypresence')],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter', 'customtkinter', 'pystray',
        'PySide6.QtWebEngineCore', 'PySide6.QtWebEngineWidgets', 'PySide6.QtQml', 'PySide6.QtQuick',
        'PySide6.Qt3DCore', 'PySide6.QtMultimedia', 'PySide6.QtCharts', 'PySide6.QtDataVisualization',
        'PySide6.QtPdf', 'PySide6.QtSql', 'PySide6.QtTest', 'PySide6.QtBluetooth',
    ],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='GhostyFlix RPC',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    icon=['assets/icon.ico'],
)
