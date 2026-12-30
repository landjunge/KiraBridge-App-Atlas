<p align="center"><strong>English</strong> &nbsp;|&nbsp; <a href="README.de.md">Deutsch</a></p>

# KiraBridge App Atlas

<p align="center"><a href="https://github.com/landjunge/KiraBridge-App-Atlas/archive/refs/heads/main.zip">Download source code (ZIP)</a></p>

## Start here

**AI should be able to operate applications and websites directly, instead of searching the screen again for every action.**

Atlas is the development and testing tool for [KiraBridge](https://github.com/landjunge/KiraBridge#readme) app cards. It examines applications and websites, discovers alternative technical ways to perform actions, and compares them in practical tests. The goal is to select the fastest and most reliable method for each supported action.

The resulting cards describe available functions and their prerequisites. KiraBridge can import checked cards and call supported functions at the user's request. [App Adapters](https://github.com/landjunge/KiraBridge-App-Adapters-Public#readme) provides reusable technical interfaces. Atlas is an independent development tool, not an additional end-user application.

## App cards and native Codex Computer Use compared

Both methods produced the archive copy and the requested note text. Only the card run moved the main note to its destination.

![KiraBridge versus Codex Computer Use in seconds. Finder 86.812 versus at least 210.410. Notes 91.614 versus 395.354.](docs/benchmark-2026-12-30/times.en.svg)

On 30 December 2026 the MCP runs took **at least 58.74% less time in Finder** and **76.83% less in Notes**. These elapsed-time ratios (at least 2.42× and 4.32×) include partial results. One MCP text change lacked confirmation. Only the card run included an eBay mock auction. On Kleinanzeigen the visual run stopped at the precheck. An overall speedup would be misleading.

[Timings, individual tasks and calculations](docs/benchmark-2026-12-30/README.md)

## What is available today?

- The shared core is platform-neutral; practical testing currently focuses on macOS. Windows and Linux remain development areas.
- The current source includes numerous app card packages in `dist/macos/`, including Finder, Notes and Logic Pro. Each has its own prerequisites and evidence. Not every card has completed end-to-end acceptance through KiraBridge.
- Website coverage is being expanded. Available interfaces and platform rules still apply.

## Installation and first steps

Python 3.11 or later and `ssh-keygen` for catalogue signatures. The source includes the CLI and card packages; it is not a ready-made desktop installer. The optional Apple Events integration requires access to the adapter revision pinned in [pyproject.toml](pyproject.toml). Existing evidence remains bound to the adapter version originally tested.

```sh
uv venv -p 3.11 build/venv
uv pip install -p build/venv/bin/python -e ".[apple]"
build/venv/bin/python -m appatlas --help
```

## Documentation and contributions

- [Card format and import interface](docs/IMPORT-INTERFACE.md)
- [Card standard](docs/CARD-STANDARD.md)
- [Detailed technical reference and previous test evidence (German)](README-TECHNICAL.de.md)
- [KiraBridge Family](https://github.com/landjunge/KiraBridge-Family#readme)

New cards, ideas, practical tests, bug reports and development contributions are welcome. [Tasks and issues](https://github.com/landjunge/KiraBridge-App-Atlas/issues).

## License

**Netzwerkpunkt Personal Use License 1.0 — custom source-available terms.**

Private, non-business use is free, including installation, private modifications and private self-hosting. Internal business or professional use, resale and paid services require prior written permission or a separate license. No general redistribution permission is granted.

See the [full German license and English translation](LICENSE); the German text governs. This is not a standard open-source license. Previously granted historical rights remain intact.
