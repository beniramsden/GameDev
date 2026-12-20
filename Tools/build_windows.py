"""Run via BuildWindows.bat with UE 5.5's bundled Python on Windows."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SCENE_FILES = ("World.json", "Meshes.json", "Targets.json")
TARGET_RANGES = ((1, 7), (10, 11), (21, 24), (31, 33), (41, 42), (50, 56),
                 (61, 62), (71, 72), (81, 86), (100, 112), (120, 121), (130, 142))


def require_file(path):
    if not path.is_file() or not path.stat().st_size:
        raise RuntimeError(f"Missing or empty file: {path}")
    return path


def check_scene():
    """Validate the same flat vertex arrays and references used by UE at runtime."""
    data = ROOT / "Content" / "Data"
    world, meshes, targets = [
        json.loads(require_file(data / filename).read_text("utf-8")) for filename in SCENE_FILES
    ]
    require_file(ROOT / "Source" / "Frostwake" / "FrostLayout.h")
    ids = {row[0] for row in targets}
    expected = {key for low, high in TARGET_RANGES for key in range(low, high + 1)}
    if len(ids) != len(targets) or ids != expected:
        raise RuntimeError("Interaction targets are duplicate or incomplete. Check the scene generators.")
    used = set()
    for row in world:
        if len(row) != 14:
            raise RuntimeError("Invalid World.json instance record.")
        if row[0] not in ("box", "ball", "cyl", "cone", "light"):
            used.add(row[0])
    if not used or used - meshes.keys():
        raise RuntimeError(f"Missing custom geometry in Meshes.json: {sorted(used - meshes.keys())}")
    triangles = 0
    for name, shape in meshes.items():
        p, n, i, c = (shape[key] for key in ("p", "n", "i", "c"))
        vertices = len(p) // 3
        if (not name.startswith("m:") or vertices < 3 or len(p) % 3 or len(n) != len(p)
                or len(c) not in (0, len(p)) or not i or len(i) % 3
                or any(not math.isfinite(component) for coords in (p, n) for component in coords)
                or any(type(index) is not int or not 0 <= index < vertices for index in i)
                or any(type(value) is not int or not 0 <= value <= 255 for value in c)):
            raise RuntimeError(f"Invalid custom geometry in Meshes.json: {name}")
        triangles += len(i) // 3
    print(f"Validated {len(ids)} interaction targets and {len(used)} custom meshes ({triangles} triangles).")


def check_archive(folder, engine):
    """Runtime-loaded JSON belongs in staged UFS content, alongside cooked assets."""
    require_file(folder / "Frostwake.exe")
    packs = list((folder / "Frostwake" / "Content" / "Paks").glob("*.pak"))
    if not packs:
        raise RuntimeError(f"Missing game content under {folder}. Check the cook log.")
    # Plain JSON files are staged in the pak, including when IoStore containers
    # handle the cooked uassets. Use UE's own index reader after packaging.
    reader = require_file(engine / "Binaries" / "Win64" / "UnrealPak.exe")
    missing = set(SCENE_FILES)
    for pak in packs:
        result = subprocess.run([str(reader), str(pak), "-List", "-stdout", "-UTF8Output"],
                                cwd=ROOT, check=True, stdout=subprocess.PIPE,
                                encoding="utf-8", errors="replace")
        listing = result.stdout.lower().replace("\\", "/")
        missing = {name for name in missing if f"data/{name.lower()}" not in listing}
        if not missing:
            print("Confirmed the archived scene and mesh data.")
            return
    raise RuntimeError(f"Package lacks {sorted(missing)}. Check DirectoriesToAlwaysStageAsUFS in DefaultGame.ini.")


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
    check_scene()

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
            check_archive(folder,engine)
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
