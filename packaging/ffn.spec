# PyInstaller spec: one program folder (dist/ffmpeg-normalize-windows):
#   ffmpeg-normalize.exe   the command-line program (console)
# (the small window, ffmpeg-normalize-window.exe, is added in a later step)
#
#   pyinstaller packaging/ffn.spec --noconfirm --distpath dist --workpath build
import os

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

here = os.path.dirname(os.path.abspath(SPEC))

# Python's UTF-8 mode, so non-English file names work the same everywhere
UTF8 = [("X utf8", None, "OPTION")]

a = Analysis(
    [os.path.join(here, "ffn_cli.py")],
    pathex=[here],
    datas=collect_data_files("ffmpeg_normalize"),          # the preset files
    hiddenimports=collect_submodules("ffmpeg_normalize") + collect_submodules("rich._unicode_data"),
    excludes=["tkinter", "_tkinter", "mutagen", "numpy", "scipy", "PIL", "pytest", "unittest"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="ffmpeg-normalize",
          console=True, upx=False, options=UTF8)
COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="ffmpeg-normalize-windows")
