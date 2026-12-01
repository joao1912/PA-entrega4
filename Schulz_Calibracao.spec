# -*- mode: python ; coding: utf-8 -*-
# pyright: reportUndefinedVariable=false
from PyInstaller.utils.hooks import collect_all

datas = [
    ('assets', 'assets'),
    ('exemplos/dados_certificado_exemplo.json', 'exemplos'),
    ('banco/schulz_calibracao.db', 'banco')
]

binaries = []

hiddenimports = [
    'src',
    'src.models',
    'src.csv_etl',
    'src.certificate',
    'src.excel_reader',
    'src.gui',
    'openpyxl',
    'openpyxl.cell',
    'openpyxl.cell._writer'
]

tmp_ret = collect_all('reportlab')
datas += tmp_ret[0]
binaries += tmp_ret[1]
hiddenimports += tmp_ret[2]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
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
    name='Schulz_Calibracao',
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
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Schulz_Calibracao',
)