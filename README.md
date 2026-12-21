# Frostwake · The Last Crossing

**[Play with a friend](https://beniramsden.github.io/GameDev/)** · [Windows build guide](BUILD.md) · [Testing and development](RESUME.md)

Three cable cars hang above the gorge. The register lists twenty-six passengers. From the far side, twenty-seven voices answer.

![The market entrance to Vespera, captured in the running browser edition](Design/Images/vespera.png)

You and a friend are the last two wardens on duty. Walk the same streets, follow the evidence and operate machinery together. One can sound the depth of the ice while the other sees fractures in the surface. At Claims Hall you must compare two witnesses' accounts and physically pass the missing heirlooms between you. In the north, one of you reads the crosswind while the other leads a moving hook.

There are eleven sites to explore in any order, then a final rescue at the twin brakes. The layout stays familiar while the clues and several mechanisms change on subsequent expeditions.

## Start a game

1. Both players open **[Frostwake](https://beniramsden.github.io/GameDev/)** on desktop browsers with WebGL 2 and hardware acceleration. Start a Discord call or use your preferred voice service.
2. Leave **Online** selected. One person chooses **Host expedition**. Press **C** to copy an invitation or read out the six-character code.
3. The second player opens the invitation and selects **Join expedition**, or chooses **Join a friend** and enters the code.
4. Meet Steward Mara by the market entrance. Press **M** to track a destination. Face someone or stand near a mechanism to see its clues.

A room holds two players. Keep the host's tab open. If a guest disconnects they can rejoin with the same code. To continue a saved run, the host uses **Resume expedition** in the same browser profile and gives the other player the new code. The browser keeps one local save. A new online run replaces the old save at the first completed site.

## Browser controls

| Key | Action |
|---|---|
| WASD · Shift | Move · hold for slow, precise steps |
| Mouse · arrow keys | Click to capture the mouse, or steer with the arrow keys |
| E · Q | Main and alternate actions, also left and right click after mouse capture |
| M · Tab | Map, destination tracking and recovered evidence |
| F | Signal your partner |
| C | Copy the host invitation |
| P · Esc | Open menu or release the mouse |
| V | Switch wardens in **Practice alone** |

## Network options

- **Online** uses public PeerJS signaling and a WebRTC data channel. The game never requests microphone access. A direct connection can reveal your network address to your partner. Only give the code to a trusted friend. Some networks block peer connections.
- **LAN / VPN** uses the included relay. On the host, run `node Tools/serve.mjs` beside the built HTML as described below. Both players open the printed LAN or private VPN URL in a browser and choose **LAN / VPN**. Keep the terminal open. The relay is for trusted networks.
- **Two tabs** lets two windows in the same browser profile and origin share a game. **Practice alone** lets one person switch between wardens without a network connection.

## Editions

The playable browser edition uses Three.js and compiles the C++ campaign to WebAssembly. It includes the town geometry, textures, playable characters, generated score and sound effects in one HTML file. To rebuild it from this checkout, use Node 22 or newer and run `npm ci`, `npm run build`, then `npm start`. The [gh-pages branch](https://github.com/beniramsden/GameDev/tree/gh-pages) contains the published standalone file.

The native **Unreal Engine 5.5** project shares the scene and puzzle logic. Its listen server uses direct IPv4 connections on UDP 7777. Both players need the same edition. Unreal compilation, cooking and packaged play still need verification on a machine with UE 5.5 installed.

## Credits

Vespera uses [CC0 scans by Poly Haven artists](Web/textures/CREDITS.md). The standalone file includes the Three.js, PeerJS, Cinzel and Barlow Condensed license notices.
