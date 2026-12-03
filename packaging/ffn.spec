# PyInstaller spec: two programs that share one folder (dist/ffmpeg-normalize-windows):
#   ffmpeg-normalize.exe          the command-line program (console)
#   ffmpeg-normalize-window.exe   the small window (no console); it starts ffmpeg-normalize.exe itself
#
#   pyinstaller packaging/ffn.spec --noconfirm --distpath dist --workpath build
import os

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

here = os.path.dirname(os.path.abspath(SPEC))
cli_script = os.path.join(here, "ffn_cli.py")
gui_script = os.path.join(here, "..", "gui", "ffn_gui.py")

# Python's UTF-8 mode, so non-English file names work the same everywhere
UTF8 = [("X utf8", None, "OPTION")]

not_needed = ["numpy", "scipy", "PIL", "pytest", "unittest", "mutagen"]

a_cli = Analysis(
    [cli_script],
    pathex=[here],
    datas=collect_data_files("ffmpeg_normalize"),          # the preset files
    hiddenimports=collect_submodules("ffmpeg_normalize") + collect_submodules("rich._unicode_data"),
    excludes=not_needed + ["tkinter", "_tkinter"],
    noarchive=False,
)
a_gui = Analysis(
    [gui_script],
    excludes=not_needed + ["ffmpeg_normalize", "rich", "rich_argparse", "ffmpeg_progress_yield", "pygments"],
    noarchive=False,
)

MERGE((a_cli, "ffn_cli", "ffmpeg-normalize"), (a_gui, "ffn_gui", "ffmpeg-normalize-window"))

pyz_cli = PYZ(a_cli.pure)
pyz_gui = PYZ(a_gui.pure)

exe_cli = EXE(pyz_cli, a_cli.scripts, [], exclude_binaries=True, name="ffmpeg-normalize",
              console=True, upx=False, options=UTF8)
exe_gui = EXE(pyz_gui, a_gui.scripts, [], exclude_binaries=True, name="ffmpeg-normalize-window",
              console=False, upx=False, options=UTF8)

COLLECT(exe_cli, a_cli.binaries, a_cli.datas,
        exe_gui, a_gui.binaries, a_gui.datas,
        strip=False, upx=False, name="ffmpeg-normalize-windows")
