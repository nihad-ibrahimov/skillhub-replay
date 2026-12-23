"""Create Windows version resources and collect notices from the build environment."""

import runpy
import shutil
import sys
from importlib.metadata import distribution
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INFO = runpy.run_path(str(ROOT / "replay/__init__.py"))
PREVIEW = "--preview" in sys.argv[2:]
VERSION = INFO["PREVIEW_VERSION" if PREVIEW else "__version__"]
APP = "SkillHub Replay Preview" if PREVIEW else "SkillHub Replay"
BINARY = "ReplayPreview" if PREVIEW else "SkillHubReplay"


def version_info():
    numbers = tuple(map(int, VERSION.split("."))) + (0,)
    if len(numbers) != 4 or not all(0 <= x <= 65535 for x in numbers):
        raise ValueError("Expected three numeric version components")
    fields = {
        "ProductName": APP,
        "FileDescription": APP,
        "FileVersion": VERSION,
        "ProductVersion": VERSION,
        "OriginalFilename": BINARY + ".exe",
    }
    entries = ",\n".join(f"StringStruct({k!r}, {v!r})" for k, v in fields.items())
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    (build / "version.txt").write_text(
        f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}, mask=63, flags=0,
                    OS=0x40004, fileType=1, subtype=0, date=(0,0)),
  kids=[StringFileInfo([StringTable('040904B0', [{entries}])]),
        VarFileInfo([VarStruct('Translation', [1033, 1200])])])
""",
        encoding="utf8",
    )


def stage():
    home = ROOT / "dist" / BINARY
    if not (home / (BINARY + ".exe")).is_file():
        raise FileNotFoundError("Run tools/build.ps1 first")
    dest = home / "notices"
    shutil.copytree(ROOT / "tools/notices", dest, dirs_exist_ok=True)
    shutil.copyfile(ROOT / "LICENSE", dest / "SkillHub-Replay-MIT.txt")
    python = Path(sys.base_prefix)
    shutil.copyfile(python / "LICENSE.txt", dest / "Python-LICENSE.txt")
    shutil.copyfile(python / "tcl/tk8.6/license.terms", dest / "tk8.6-license.terms")
    for name in ("numpy", "onnxruntime", "Pillow", "PyYAML", "pywin32", "tokenizers"):
        package = distribution(name)
        for f in package.files or ():
            if not any(word in f.name.lower() for word in ("license", "notice", "copying")):
                continue
            if f.is_absolute() or ".." in f.parts:
                continue
            path = dest / f
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(package.locate_file(f), path)
    for folder in ("demo", "docs"):
        shutil.copytree(ROOT / folder, home / folder, dirs_exist_ok=True)


if __name__ == "__main__":
    {"version": version_info, "stage": stage}[sys.argv[1]]()
