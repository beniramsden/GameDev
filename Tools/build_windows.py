"""Run via BuildWindows.bat with UE 5.5's bundled Python on Windows."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def require_file(path):
    if not path.is_file() or not path.stat().st_size:
        raise RuntimeError(f"Missing or empty file: {path}")
    return path


def run(label, program, *args):
    print(f"\n--- {label} ---", flush=True)
    # Explicit quoting matters for -script= and -project= when the checkout
    # includes spaces. CMD /s strips only the outer pair around batch commands.
    require_file(program)
    command = " ".join([f'"{program}"', *args])
    if program.suffix.lower() == ".bat":
        command = f'"{os.environ["COMSPEC"]}" /d /v:off /s /c "{command}"'
    subprocess.run(command, cwd=ROOT, check=True)


def build(root, editor_only, development):
    engine = root / "Engine"
    project = require_file(ROOT / "Frostwake.uproject")
    tools = ROOT / "Tools"
    batch = engine / "Build" / "BatchFiles"
    editor = require_file(engine / "Binaries" / "Win64" / "UnrealEditor-Cmd.exe")
    version = json.loads(require_file(engine / "Build" / "Build.version").read_text("utf-8-sig"))
    if (version["MajorVersion"], version["MinorVersion"]) != (5, 5):
        raise RuntimeError("This project targets UE 5.5. Set UE_55_ROOT to a UE 5.5 installation.")
    if "%" in str(ROOT) + str(root):
        raise RuntimeError("CMD expands % variables in build paths. Move the project or engine to a path without %.")
    script = require_file(tools / "materials.py")
    configuration = "Development" if development else "Shipping"
    archive = ROOT / "BuildOutput" / configuration

    run("Bake game world", Path(sys.executable), "-X", "utf8", f'"{tools / "generate.py"}"')
    require_file(ROOT / "Content" / "Data" / "World.json")
    require_file(ROOT / "Source" / "Frostwake" / "FrostLayout.h")
    targets = json.loads(require_file(ROOT / "Content" / "Data" / "Targets.json").read_text("utf-8"))
    ids = {row[0] for row in targets}
    if len(ids) != len(targets) or not all(ids & set(group) for group in
                                          (range(61, 63), range(71, 100), range(100, 130), range(130, 160))):
        raise RuntimeError("Interaction targets are duplicate or incomplete. Check the scene generators.")

    run("Compile editor module", batch / "Build.bat", "FrostwakeEditor", "Win64", "Development",
        f'-Project="{project}"', "-WaitMutex", "-NoHotReloadFromIDE")
    run("Create Vespera materials", editor, f'"{project}"', "-run=pythonscript",
        f'-script="{script}"', "-unattended", "-nop4", "-nosplash", "-stdout", "-FullStdOutLogOutput")
    material = ROOT / "Content" / "Frostwake"
    require_file(material / "M_Frostwake.uasset")
    for tile in ("brick", "paving", "roof", "stucco", "timber", "grass"):
        require_file(material / "Art" / f"{tile}.uasset")
    if editor_only:
        print(f"Editor content ready. Open {project}")
        return

    run(f"Cook and archive {configuration}", batch / "RunUAT.bat", "BuildCookRun",
        f'-project="{project}"', "-platform=Win64", f"-clientconfig={configuration}",
        "-map=/Engine/Maps/Entry", "-nop4", "-unattended", "-utf8output", "-build",
        "-cook", "-stage", "-pak", "-package", "-prereqs", "-archive", f'-archivedirectory="{archive}"')
    for folder in (archive / "Windows", archive / "WindowsNoEditor"):
        if (folder / "Frostwake.exe").is_file():
            require_file(folder / "Frostwake.exe")
            if not any((folder / "Frostwake" / "Content" / "Paks").glob("*.pak")):
                raise RuntimeError(f"Missing game content under {folder}. Check the cook log.")
            print(f"\nPackaged successfully. Share this entire folder with your partner:\n{folder}")
            return
    raise RuntimeError(f"Frostwake.exe was not found under {archive}. Check the UAT log.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--editor-only", action="store_true", help="Prepare the editor without packaging.")
    parser.add_argument("--development", action="store_true", help="Package a development build with logs.")
    args = parser.parse_args()
    if os.name != "nt" or "UE_55_ROOT" not in os.environ:
        parser.error("Run BuildWindows.bat on a Windows PC with Unreal Engine 5.5 installed.")
    try:
        build(Path(os.environ["UE_55_ROOT"]).resolve(), args.editor_only, args.development)
    except (OSError, RuntimeError, subprocess.CalledProcessError, ValueError, KeyError) as exc:
        print(f"\nBuild stopped. {exc}\nSee BUILD.md for logs and prerequisites.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
