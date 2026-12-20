"""Cross-platform checks for Windows packaging orchestration, using stand-in tools."""
import importlib.util
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "build_windows", Path(__file__).resolve().parents[1] / "Tools" / "build_windows.py"
)
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class WindowsPackage(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "Test checkout"
        self.ue = Path(temp.name) / "Epic Games" / "UE_5.5"
        self.archive = self.root / "BuildOutput" / "Shipping" / "Windows"

        def write(file, data="mock"):
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(data, encoding="utf-8")

        for name in ("Frostwake.uproject", "Tools/generate.py", "Tools/materials.py",
                     "Content/Data/World.json", "Source/Frostwake/FrostLayout.h",
                     "Content/Frostwake/M_Frostwake.uasset"):
            write(self.root / name)
        write(self.root / "Content/Data/Targets.json", "[[61],[62],[71],[100],[130]]")
        for tile in ("brick", "paving", "roof", "stucco", "timber", "grass"):
            write(self.root / "Content/Frostwake/Art" / f"{tile}.uasset")
        write(self.ue / "Engine/Build/Build.version", '{"MajorVersion":5,"MinorVersion":5}')
        for name in ("Build/BatchFiles/Build.bat", "Build/BatchFiles/RunUAT.bat",
                     "Binaries/Win64/UnrealEditor-Cmd.exe"):
            write(self.ue / "Engine" / name)
        write(self.archive / "Frostwake.exe")
        write(self.archive / "Frostwake/Content/Paks/Frostwake.pak")

        for mock in (patch.object(builder, "ROOT", self.root),
                     patch.dict("os.environ", {"COMSPEC": r"C:\Windows\System32\cmd.exe"})):
            mock.start()
            self.addCleanup(mock.stop)
        runner = patch.object(builder.subprocess, "run")
        self.run_command = runner.start()
        self.addCleanup(runner.stop)

    def test_shipping_commands(self):
        builder.build(self.ue, False, False)
        commands = [call.args[0] for call in self.run_command.call_args_list]
        self.assertEqual(len(commands), 4)
        self.assertIn("generate.py", commands[0])
        self.assertIn('Build.bat" FrostwakeEditor Win64 Development', commands[1])
        self.assertIn(f'-script="{self.root / "Tools/materials.py"}"', commands[2])
        self.assertIn("-clientconfig=Shipping", commands[3])
        self.assertIn(f'-archivedirectory="{self.archive.parent}"', commands[3])
        self.assertTrue(all(call.kwargs["check"] for call in self.run_command.call_args_list))

    def test_editor_only(self):
        builder.build(self.ue, True, False)
        self.assertEqual(self.run_command.call_count, 3)

    def test_failed_editor_compile_stops_before_cook(self):
        self.run_command.side_effect = [None, subprocess.CalledProcessError(6, "Build.bat")]
        with self.assertRaises(subprocess.CalledProcessError):
            builder.build(self.ue, False, False)
        self.assertEqual(self.run_command.call_count, 2)

    def test_wrong_config_does_not_accept_an_old_shipping_archive(self):
        with self.assertRaisesRegex(RuntimeError, "Frostwake.exe"):
            builder.build(self.ue, False, True)


if __name__ == "__main__":
    unittest.main()
