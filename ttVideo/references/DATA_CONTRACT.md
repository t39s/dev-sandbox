# Inputs and outputs — 0.2.0 candidate

`inspect SOURCE` emits `source_sha256`, ffprobe streams/format, and `frame_times` (seconds, zero-based array of decoded frame timestamps). Supported input is a locally readable one-game video with monotonic timestamps starting near zero, even dimensions, and at most the selected first video/audio tracks; inspect rotation and audio offset before use. For unsupported sources do not silently normalize or alter content.

Boundary JSON schema 1:

```json
{"schema":1,"prefix":"2000_0101_g2","source_sha256":"<actual SHA-256>","complete":true,"rallies":[{"number":1,"start":10,"end":55,"observation":"observed serve and conclusion"}],"final_end":145}
```

Synthetic illustrative indices, not valid for every source or report. `start` inclusive; `end` exclusive; `final_end` exclusive. Select final_end at the first available frame at or after the last standard boundary +3 seconds, or end of available footage if shorter; avoid next rally. If incomplete, final_end equals last end and montage must stop. Record uncertainties in observation. `cut` ZIP includes only chronologically named clips (last includes tail). Manifest is outside ZIP. `mount` uses original footage and same manifest, avoiding accumulated re-encoding. New output directories only; no overwrite.

Report format `ttscore-match`, schemaVersion 1, match.date, players.A/B.name, initialServer, bestOf, handicap.enabled=false, rallies[].gameNumber/rallyNumber/winner/verification.server/verification.scoreAfter. Previous games required in report; draft/partial match is acceptable only if target game is complete. Confirm lets by chronological clip number, explicitly empty if none. No winner inference. Non-handicap games start 0:0, first server alternates by game; two serves until 10:10 then one. Compare each derived state with report and stop on conflict. No support for handicap yet. Only use if match rules and report agree. Technical final segment is not a rally. Plan and evidence JSON are local private artifacts.
