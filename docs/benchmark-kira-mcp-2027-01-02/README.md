# KiraBridge MCP card benchmark — 2 January 2027

This report records selected live MCP calls made by Kira through the installed KiraBridge card interface. It is an intermediate measurement on a local RC118 test candidate, not an acceptance of every card and not a public-release benchmark.

## Environment and scope

- Date: 2 January 2027.
- Host class: Intel Mac; macOS 15.7.4.
- KiraBridge: RC118 test candidate, source reference `c2109b96f47d`; this candidate was not a published release or installer.
- Finder: 15.5 (1732.6.4.1); Finder card version 2.
- Calls were made from Kira's ChatGPT/MCP path. No local runner or mock result is counted as a live MCP result.
- Synthetic, isolated fixtures were used for the function calls. Their local paths and raw receipts are intentionally omitted.

The recorded times are individual observations under changing system load. MCP round-trip time includes the full tool call; server span and adapter duration are separate measurements where recorded. Different actions and batches are not comparable workloads. No speedup against Computer Use or another route is claimed.

## Catalog discovery

One live catalog read covered 185 pages with six concurrent read calls. All 164 cards and 1,172 action IDs/package fingerprints in that snapshot matched the expected package set. Page-call round-trip time was 1,937 ms median and 3,128 ms p95. This measures catalog discovery, not execution or natural-language search ranking.

A later catalog delta exposed one additional card, Kira Audio MIDI Studio, with four actions (165 cards / 1,176 actions total). The card was found and selected; its actions were not run. That delta has no execution timing and is not included in the discovery latency above.

## Executed read-only card calls

These calls returned `completed`, `success=true` and `route_proven=true`. They returned results to MCP (`reply_only`); this does not imply a separate UI or external-state readback. For the two eight-action Finder batches, expected fixture values appeared in the results, but the complete independent Stat cross-check remained open.

| Case | Calls | MCP RTT | Server span | Adapter durations |
| --- | ---: | ---: | ---: | --- |
| `KB-BATCH-FINDER-FILE-08` | 8 | 2,499 ms | 500 ms | 36–105 ms |
| `KB-BATCH-FINDER-FOLDER-08` | 8 | 1,816 ms | 429 ms | 34–90 ms |
| Finder extra getters / existence checks | 6 | 2,108 ms | 570 ms | 21–137 ms |
| System Events disk-item getters | 8 | 4,716 ms | 2,683 ms | first three: 1,384 / 1,404 / 1,384 ms; remaining five: 56–228 ms |
| System Events extra getters | 6 | 2,306 ms | not separately recorded | 80–733 ms |

The Finder cases covered file and folder name, class, URL, extension, lock state, dates, size and label metadata; the extra calls covered comments, a label, URL, positive/negative file-existence checks and a folder comment. System Events covered disk-item names, extension, POSIX path, size, visibility, package-folder/busy state, dates, physical size, path, URL and file type identifier.

Across those groups, 36 read-only calls returned successfully and were route-proven: 22 Finder and 14 System Events. “Successfully returned” describes the MCP call/result, not a complete independent verification of every value.

## Partial output-file check

Three CLI card calls used the synthetic three-byte input `abc`: SHA-1, MD5 and `cksum`. Independent `file.read` returned the expected values:

| Action | MCP RTT | Adapter duration | Readback |
| --- | ---: | ---: | --- |
| SHA-1 | 1,716 ms | 242 ms | `a9993e364706816aba3e25717850c26c9cd0d89d` |
| MD5 | 1,307 ms | 98 ms | `900150983cd24fb0d6963f7d28e17f72` |
| `cksum` | 1,468 ms | 104 ms | CRC `1219131554`, length `3` |

These are **partial**, not fully confirmed MCP successes: each call returned `success=true`, but `result_confirmed=false` and `result_state=partial`; automated output-file verification did not close the result. The independent readback matched the expected fixture. The five-step SHA-1 batch stopped after its first call; four later steps were unsubmitted. Nothing was replayed.

## Search observations, not execution results

- “Datei Prüfsumme” returned 11 candidates; no action was run from that search sample.
- “macOS Systemversion anzeigen” found System Information.
- “Bildgröße auslesen” found Image Events, but its top action was for color space rather than dimensions. This is a search-to-function mismatch, not a successful image-dimension route.
- “Git Version anzeigen”, “Python Version anzeigen”, “Festplattenspeicher frei” and “Prozessor Arbeitsspeicher Systeminformationen” returned zero candidates in those probes.
- Finding/selecting a card or search result does not prove that its function can execute.

## Reproduction protocol

The historical local fixture paths are not published. For a new comparable run, create fresh isolated file and folder fixtures in a temporary directory, never substitute a personal file, select the exact card through the installed Kira MCP interface, and confirm the card version/fingerprint before sending one batch per case. Use the stable FILE-08 and FOLDER-08 action orders above; record each call's MCP RTT, server span and per-action adapter duration. Compare returned values with fixture metadata independently where the action contract permits it. Use a fresh unique request identity for every new run and stop after an uncertain or unconfirmed result; do not replay it. Keep output-file confirmation separate from the function's `success` flag.

The three-byte `abc` input makes the digest case repeatable. Its expected values are listed above. The published timings are from the recorded calls, not newly executed runs. This task did not repeat any test.

## Limits

The sample is deliberately narrow: it does not cover all cards, platforms, native provider workflows, personal accounts or vaults. Search probes do not establish exhaustive discoverability. The measurements do not establish production-release behavior, overall reliability, or a general speed advantage. No raw logs, task identifiers, private paths, account data, keys, source changes or installers are included.
