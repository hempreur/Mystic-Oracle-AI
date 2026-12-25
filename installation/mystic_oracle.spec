# Compilation : pyinstaller installation/mystic_oracle.spec --noconfirm
import re
import sys
from pathlib import Path

racine = Path(SPECPATH).parent
paquet = racine / "mystic_oracle"
version = re.search(r'__version__ = "([\d.]+)"', (paquet / "__init__.py").read_text("utf-8"))[1]
numeros = tuple(int(n) for n in version.split(".")) + (0,)
infos = None
if sys.platform == "win32":
    from PyInstaller.utils.win32.versioninfo import (
        FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo)
    champs = {"FileDescription": "Mystic Oracle AI", "ProductName": "Mystic Oracle AI", "FileVersion": version,
              "ProductVersion": version, "OriginalFilename": "MysticOracleAI.exe"}
    infos = VSVersionInfo(
        ffi=FixedFileInfo(filevers=numeros, prodvers=numeros),
        kids=[StringFileInfo([StringTable("040c04b0", [StringStruct(k, v) for k, v in champs.items()])]),
              VarFileInfo([VarStruct("Translation", [0x040C, 1200])])])

a = Analysis(
    [str(racine / "lancer.py")], pathex=[str(racine)],
    datas=[(str(paquet / "data"), "mystic_oracle/data"), (str(paquet / "ressources"), "mystic_oracle/ressources"),
           (str(paquet / "interface/qml"), "mystic_oracle/interface/qml")],
    hiddenimports=["mystic_oracle.autotest", "PySide6.QtSvg", "PySide6.QtMultimedia"],
    excludes=["tkinter", "PIL", "pytest", "numpy", "PySide6.QtDesigner", "PySide6.QtTest"])
# Modules Qt inutilisés, écartés pour alléger l'installation. Les sons sont des fichiers WAV : ni FFmpeg, ni
# lecture vidéo, ni module QML multimédia.
inutiles = re.compile(r"(avcodec|avformat|avutil|swresample|swscale|ffmpegmedia|plugins[/\\]multimedia|qml[/\\]QtMultimedia|Qt6?MultimediaQuick|Qt6?SpatialAudio|Qt6?Quick3D|Qt6?Designer|Qt6?QuickTest|QtTest|qmlls|Qt6?Sql|Qt6?Help|Qt6?UiTools|QtQuick[/\\]Controls[/\\](Material|Universal|Imagine|Fusion|FluentWinUI3)|Controls2(Material|Universal|Imagine|Fusion|FluentWinUI3))", re.I)
a.binaries = [b for b in a.binaries if not inutiles.search(b[0])]
a.datas = [d for d in a.datas if not inutiles.search(d[0]) and not re.search(r"translations[/\\](?!qt(base)?_(fr|en))", d[0])]

exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="MysticOracleAI", console=False, upx=False,
          icon=str(paquet / "ressources/images/icone.ico"), version=infos)
COLLECT(exe, a.binaries, a.datas, name="MysticOracleAI", upx=False)
