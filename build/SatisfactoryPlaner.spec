# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['C:\\Users\\Strefiz\\Documents\\GitHub\\Satisfactory-Planer\\app\\main.py'],
    pathex=['C:\\Users\\Strefiz\\Documents\\GitHub\\Satisfactory-Planer'],
    binaries=[],
    datas=[('C:\\Users\\Strefiz\\Documents\\GitHub\\Satisfactory-Planer\\app\\resources\\icon.png', 'app/resources'), ('C:\\Users\\Strefiz\\Documents\\GitHub\\Satisfactory-Planer\\app\\resources\\arrow-*.png', 'app/resources'), ('C:\\Users\\Strefiz\\Documents\\GitHub\\Satisfactory-Planer\\app\\resources\\energy_data.json', 'app/resources')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='SatisfactoryPlaner',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['C:\\Users\\Strefiz\\Documents\\GitHub\\Satisfactory-Planer\\app\\resources\\icon.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='SatisfactoryPlaner',
)
