**English** · [Deutsch](README.de.md) · [Individual timings (CSV)](timings.csv)

# App cards and visual control on macOS

On 30 December 2026, Kira used the installed KiraBridge through the Model Context Protocol (MCP) to operate two applications and two websites. Codex received the same assignments and used native Computer Use (CUA) with screenshots, mouse and keyboard. **Both produced the archive copy and the requested main note text. Only the card run ended with the main note in the target folder.** Neither website had two matching complete runs.

![RC114 comparison: Finder and eBay.](times-rc114.en.svg)

## RC114 follow-up: Finder in 7.274 seconds

On 30 December 2026, the same Finder assignment was repeated alone on the Intel Mac (KiraBridge 0.8.0rc114, build `c50a66659414620eff52fb2a37eada74fb6908fb`). All 37 calls covering 33 distinct functions passed through the ChatGPT tunnel in **one** MCP batch.

| Finder run | Elapsed time |
| --- | ---: |
| Original Computer Use run (lower bound) | ≥ 210.410 s |
| Original MCP run | 86.812 s |
| RC111, individual-call rerun | 75.837 s |
| RC114, Finder in parallel with Notes | 26.861 s |
| **RC114, Finder alone** | **7.274 s** |

**37/37 successful, 37/37 feedback records stored, no interruption.** The original and final Markdown archive copy are byte-identical (38 bytes, SHA-256 `2579007d80a06ca2b0a70459511b0a04a183282f2f68d7747a3cbf27db75adb4`). Compared with the documented CUA lower bound, that is at least **28.93× as fast, or 96.54% less elapsed time** (203.136 s). The 7.274 s covers the entire batch call including the tunnel; setup and additional independent file readback are separate. CUA received the same Finder assignment, but two numeric labels, a separate URL and the exact byte comparison remained unverified in that run. The original table and chart below are retained as historical measurements.

## RC114 follow-up: eBay

The documented eBay sequence was repeated on the same Mac through installed KiraBridge (RC114): **20.655 s**, 9/9 successful card calls, 9/9 feedback records stored, mock auction stopped. Compared with the earlier CUA run of 281.998 s (including browser switching), that is **13.65× as fast, or 92.68% less elapsed time**. This compares elapsed times, not identical outcomes: the CUA run did not complete the mock auction. No real auction, message or purchase.

The new chart includes Finder and eBay only; Kleinanzeigen is deliberately omitted because the CUA comparison was not completed. The original chart and timings below are retained as history.

![Elapsed times on macOS with different outcomes. The table below lists the values.](times.en.svg)

## Elapsed times

| Area | KiraBridge MCP | Codex CUA | Difference | CUA/MCP ratio | Time reduction relative to CUA |
| --- | ---: | ---: | ---: | ---: | ---: |
| Finder | 86.812 s | ≥ 210.410 s | ≥ 123.598 s | ≥ 2.42× | ≥ 58.74% |
| Apple Notes | 91.614 s | 395.354 s | 303.740 s | 4.32× | 76.83% |
| eBay | 57.946 s incl. mock auction | 281.998 s incl. browser switch | — | — | — |
| Kleinanzeigen | 42.510 s | 40.920 s precheck only | — | — | — |

**The ratios describe the duration of these runs.** Outcomes, verification coverage and the assistants differed. The data cannot establish the savings for identical results or isolate the effect of using cards. The four accepted MCP runs took 86.812 + 91.614 + 57.946 + 42.510 = **278.882 s** (4 min 38.882 s). The Kleinanzeigen precheck cannot stand in for a CUA run. There is no comparable four-area total or overall speedup factor.

## Which outcomes matched?

- **Finder.** Each run started from its own copy of the same 38-byte text file. Both created a folder, duplicated, renamed, moved and commented on items, changed the file extension and checked locks. Both retained the original and the Markdown copy. MCP reported **33/33** functions successful and the destination file was independently read back. CUA checked the path, visible text and size. Two numeric labels, a separate URL check and a byte comparison including the trailing newline remained open. A drag failed, then a keyboard move worked.
- **Apple Notes.** Both created three test notes, edited the main text and read back its final version. The MCP summary reports **38 function-level success messages**. The 42 calls including repeats comprise 17 marked `ok`, 24 `reply_only` and one `unconfirmed`. The older `set.note.body` change lacked readback confirmation. Only replies were recorded for `script.move.note` and `script.delete.folder`, with indirect evidence of the move. CUA corrected an input error in its own third note. The moves failed, leaving the main note in the source folder, which was retained. Both secondary notes were deleted. IDs, separate text formats, attachments and protection flags were only partly accessible visually.
- **eBay.** Both attempted a used men's bicycle search with a €150 ceiling, sorted by lowest price including shipping. The search card reported success. CUA submitted a fresh search and saw **zero exact matches**. The sort option was visible, but there was no ranking to verify. CUA took 115.100 s from the confirmed home page or 151.882 s from the first eBay action, both within the 281.998 s total. MCP covered **8/9** functions, including a title draft and a local mock auction. Scheduling an auction was skipped. CUA recorded the title only in its report. No real bid was placed.
- **Kleinanzeigen.** **17/17** selected cards in the accepted run, including a local draft, price change, preview, deletion, test search and hypothetical price comparison. The first exploratory run (225.042 s) was excluded due to uncertain form values and a missing search overlay. CUA stopped when an Atlas overlay remained visible on the home page. It neither used the overlay nor changed settings. No live draft, purchase, message or publication resulted.

## Matching functions and timing boundaries

Each row identifies a shared task. The left timing is what the connector reported for one call or the indicated group. The right timing covers a visual segment including navigation, model waits, any corrections and verification. **No row supports a measured end-to-end saving for that function.** Individual MCP wall-clock intervals were unavailable.

| Task | Connector (s) | CUA segment (s) |
| --- | ---: | ---: |
| Finder · Create folder | 22.760 | 37.891 |
| Finder · Duplicate file | 1.785 | 11.997 |
| Finder · Rename file | 1.001 | 17.341 |
| Finder · Move file | 1.285 | 23.215 |
| Finder · Lock, check and unlock file | 1.028 + 1.221 + 1.090 | 10.879 |
| Finder · Lock, check and unlock folder | 1.239 + 1.070 + 1.149 | 10.149 |
| Notes · Create main note | 2.110 | 15.251 |
| Notes · Create second and third notes | 1.396 / 2.035 | 22.054 / 14.623 |
| Notes · Search | 2.579 | 18.025 |
| Notes · Rename and append text | 1.620 + 1.237 | 22.790 |
| Notes · Edit time and replace text | 1.295 + 1.426 | 13.868 |
| Notes · Rename archive twice | 1.039 / 1.158 | 19.922 / 21.360 |
| eBay · Filtered search | 1.647 | 115.100 from home page |

## Method

One selected run per method and area on the same Mac. Each timer ran from the first tool call to the final result or stop, including communication and waiting within that area. The visual run used no cards, scripts, DOM control or custom OCR. Earlier mouse comparisons, test windows and new measurements are excluded.

- **Arithmetic.** For CUA time V and MCP time M, the difference is V − M, the ratio is V / M and the percentage reduction is 100 × (V − M) / V. For Notes, 395.354 − 91.614 = 303.740 s. Results are rounded after calculation. Finder lacks timestamps between initial binding (about 4.660 s) and the continuously timed segment (205.753 s). We use 210.410 s as a conservative lower bound and leave the gap unestimated.
- **Failed attempts.** In Notes, 75.249 s covered timestamp checks and move attempts, followed later by 18.705 s for another move attempt. The first segment includes a successful check. Both stay in the total. For eBay, 117.356 s covered browser access, window switching and waiting up to the tab switch. Two coordinate clicks failed, and keyboard navigation worked.
- **Data.** The [de-identified timings](timings.csv) list sequence, action and milliseconds per area and scope. `connector` records calls, `visual` records UI segments. Repeated actions are retained. The first Notes `create_folder` entry lacks a package prefix and duration in the log. It counts with later `create_folder` calls when grouped by function name. The blank field means unknown. The 37 Finder calls sum to 97.908 s, exceeding the measured elapsed time. The data cannot reconstruct how those intervals relate to one another. The comparison uses independently timed totals.
- **Evidence.** `ok` means reported success, `reply_only` means a response only, and `unconfirmed` marks the unverified edit. `observed` indicates a visible segment. Other flags identify the timing gap, failed moves, the wrong folder or a precheck. The 96 reported functions (33 + 38 + 8 + 17) do not represent 96 independent outcome checks. One run cannot establish typical speed or success probability.
