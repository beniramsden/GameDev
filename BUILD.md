# Build Frostwake for Windows

This is a UE 5.5 C++ project. Only the person making the build needs Unreal Engine and Visual Studio. The other player needs the **entire packaged folder**. Both players should run the same build. The browser edition has a different network protocol.

The packaging script is supplied as source. Its control flow has been tested using simulated build tools. A Windows PC with Unreal Engine is still needed to compile, cook, run and validate the packaged game.

## 1. Prepare the build PC

1. Install [Unreal Engine 5.5](https://www.unrealengine.com/download) through Epic Games Launcher. Use the latest 5.5 patch available to you.
2. Install Visual Studio 2022 with **Game development with C++**, MSVC v143 x64/x86 build tools and a Windows 10 or 11 SDK. Epic lists the exact [UE 5.5 toolchain requirements](https://dev.epicgames.com/documentation/en-us/unreal-engine/setting-up-visual-studio-development-environment-for-cplusplus-projects-in-unreal-engine?application_version=5.5). Community edition is available to eligible individuals.
3. Clone the `frostwake/vespera-chapters` branch or extract the v0.2.0 source archive to a short, writable path such as `C:\Games\Frostwake`. Close the project in Unreal Editor before running the build.

No extra Python installation, Node.js, Epic Online Services key, voice SDK or dedicated server is required. The launcher uses the Python runtime in the Unreal Engine installation.

## 2. Make the game

Double-click **BuildWindows.bat** in the project root. It looks for your UE 5.5 installation in the Windows registry and then under `C:\Program Files\Epic Games\UE_5.5`. For an installation in a custom folder, open Command Prompt in the project root and run the following, replacing the example path.

```bat
set "UE_55_ROOT=D:\Epic Games\UE_5.5"
BuildWindows.bat
```

The first build can spend a while compiling shaders. The script bakes Vespera's geometry and collision shapes, builds the editor module, runs Unreal's Python commandlet to generate materials, then runs BuildCookRun. Existing generated files under `Content/Data`, `Content/Frostwake` and `Source/Frostwake/FrostLayout.h` can be updated. Keep manually authored assets outside those paths.

After a successful Shipping build the script prints the archive location, normally **BuildOutput\Shipping\Windows**. Compress that whole folder for your friend. Each player should extract it and run **Frostwake.exe** at the top level. If the Windows runtime is missing, install the bundled prerequisite installer under `Engine\Extras\Redist\en-us`.

For development, run one of these from Command Prompt.

| Command | Purpose |
| --- | --- |
| `BuildWindows.bat --editor-only` | Prepare assets and the editor target, then open `Frostwake.uproject` yourself. |
| `BuildWindows.bat --development` | Package with development diagnostics in `BuildOutput\Development`. |
| `BuildWindows.bat --help` | Show the available switches. |

When automating a Shipping build, set `CI=1` to skip the final key press.

## 3. Meet in Vespera

1. Start a Discord call. One person runs the game and presses **H** to host.
2. Use your local network, or connect both machines to a private network that provides reachable IPv4 addresses. On separate home networks, a free personal mesh VPN such as [Tailscale](https://tailscale.com/pricing) can avoid router configuration. Check the provider's terms and keep the network private. The game uses **UDP 7777** on the host. Permit incoming connections from your friend on that port in the host firewall.
3. The other person presses **J**, enters the host's reachable **IPv4 address** and presses **Enter**. Use the VPN address when connected through a VPN. For a local network, use the host's LAN address. The UE build has no room-code service or matchmaking.
4. Press **F8** to switch between English and German on your PC. Move with **WASD** and the mouse. Use **E** or left click for the main action, **Q** for the other action, and **M** for the map. Use **Q** and **E** to browse the register and **Enter** to track a site. **Esc** returns to the title. On the title it quits the game.

Share the address only with your friend. Whoever reaches the open second seat can join. Leaving as host ends the live session.

The host saves each completed site and each secured car locally. Press **R** on the title screen to host again from that checkpoint. Your friend rejoins with **J**. You start on the Southgate road with completed mechanisms and the same puzzle variants. Unfinished puzzles restart, including active timers and held items. There is one local checkpoint. Starting a fresh expedition with **H** replaces it when the first site is restored.

## 4. Verify a package

- **One PC**. Start two windowed copies from the packaged folder with `Frostwake.exe -windowed -ResX=960 -ResY=600`. Host in the first and join `127.0.0.1` in the second. Each player should have a visible partner and the same state after a control is used.
- **Two PCs**. Use the connection steps above. Check that both wardens can move around Vespera, meet at the same landmarks and see each other's actions. Confirm that walls and the town boundary block both players.
- **Reconnect**. Complete one system, close the guest, and rejoin while the host stays in session. Confirm that the completed system remains lit. A third connection should be refused when both seats are occupied.
- **Finish**. Restore eleven systems, present pairs of evidence at the crossing, operate the northern brakes for all three cars and confirm the ending appears for both players.

For build failures, start with the first error above the final exit code. Check `Saved\Logs` for the editor log and the log paths printed by UnrealBuildTool and AutomationTool. A blank scene in the editor viewport is expected before play. The game spawns Vespera from `Content/Data/World.json` when the game world starts. For runtime diagnostics, use a Development package with the `-log` switch.
