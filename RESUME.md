# Build and verification notes

Start with [the playable browser edition](https://beniramsden.github.io/GameDev/) or [the Unreal Engine 5.5 project](BUILD.md). The public site serves a standalone build from the gh-pages branch. The v0.2.0 source branch is `frostwake/vespera-chapters`.

## Rebuild the browser game

The scene data and WebAssembly module are checked in. For a frontend-only change, start at step 3.

1. For geometry changes, run `python Tools/generate.py`. It writes the common town, mesh library, interaction points and Unreal layout header. Check them with `python -c "from Tools.build_windows import check_scene; check_scene()"`.
2. For rules changes, run `sh Tools/wasm.sh` with clang++ and wasm-ld on PATH. This builds Web/rules.wasm directly from the same FrostCampaign.h that the Unreal host uses.
3. Run `npm ci` with Node 22 or later, then `npm run build`. The generated Frostwake.html includes the game assets, WebAssembly, fonts and license notices. Run `npm start` for local play.
4. For a Pages update, publish the tested HTML as index.html on gh-pages next to .nojekyll. Preserve the history of both branches. Wait for GitHub Pages to finish building, then compare the served file to the release bundle.

## Tests

Use a local C++17 compiler, Node and Chromium. Set CHROME to the browser executable if necessary. Browser automation uses Playwright.

| Command | Coverage |
|---|---|
| `npm test` | Native puzzle suites, 124 full WebAssembly solution replays, 123 distinct chapter routes, 1,680 native checkpoint restores, German clues, seven gate states, goal reachability, capsule sweeps, relay and local transports |
| `node Tests/duo.mjs` | Two players physically navigate to the bells and the Foundry, solve from separate clues, check Southgate collision, rejoin and resume. Exercises browser sessions without rendering. |
| `node Tests/play.mjs` | Loads the bundled HTML in Chromium with WebGL 2, checks rendering, English and German UI, navigation, movement, map, switching wardens and menu controls |
| `node Tests/invite.mjs` | Opens a room link, verifies code prefilling and the host copy control |
| `python -m unittest discover -s Tests` | Windows packaging orchestration using simulated engine commands, scene validation and failure handling |
| `c++ -std=c++17 -O2 Tests/checkpoint.cpp -o checkpoint` | Run the resulting binary to test native save validation. See the test file for full replay options. |

The automated campaign solves use recorded inputs and abbreviate travel between stations. Movement, thin walls and corner collisions are exercised separately. The public PeerJS broker was tested with two native WebRTC peers on one machine. Hardware performance, connectivity across different residential networks and the native Unreal executable remain unverified. Use the Windows build guide for the native smoke tests.
