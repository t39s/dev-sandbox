# ttVideo 0.2.0 — candidate for independent trial

Agent-driven production of score-embedded table tennis game video. Start in an independent execution chat with original video, date/game number and this directory link. Command: «Используй ttVideo по SKILL.md. Обработай приложенное исходное видео партии». No project instructions to copy, no previous clip archive. AI obtains tool, executes local stages, human provides confirmed results via ttScore and accepts final video. See SKILL.md, references, scripts/ttvideo.py and tests/test_ttvideo.py.

Runtime: Python 3.9+, Pillow, FFmpeg and ffprobe with libx264/AAC, DejaVu Sans regular/bold at usual Linux paths. Test `python -m unittest discover -s tests -v`. Only tool and synthetic tests are public. Keep originals, results, manifests and personal information outside repo. Source-video access and local execution must actually be available.

Status: candidate, not owner-accepted baseline. Known limitations: AI visual boundary selection is not automatic detection; no automatic winners; no handicap; unusual timestamps, rotation, audio offsets, very small resolutions or long names can require escalation; scaling and VFR/audio fidelity need validation on real footage; no interactive playback app. Tests do not establish independent execution or semantic validity. Target: original g2 in a fresh chat, without handoff or previous results; collect actual blockers and corrections.

## Project development and short sessions

Start development sessions with [HANDOFF.md](HANDOFF.md). The production invocation above remains unchanged. See [PRODUCT_CONCEPT.md](PRODUCT_CONCEPT.md), [PRODUCT_ROADMAP.md](PRODUCT_ROADMAP.md) and [SESSION_PROTOCOL.md](SESSION_PROTOCOL.md). The candidate tool version above is separate from product-direction status.

## Highlights from unscored clips

Use [HIGHLIGHTS_SKILL.md](HIGHLIGHTS_SKILL.md) and its [contract](references/HIGHLIGHTS_CONTRACT.md) for a single completed game, an explicit Let list and a ttScore report. This entry starts with clips and needs NumPy in addition to the dependencies above. Preparation supplies the catalogue, Directing makes the edit decision, and Assembly returns the checked video for editorial review. Preserve revisions and route feedback to the responsible role. Run scripts/highlights.py from the tool root. This remains a candidate pending method acceptance. No product version assigned.
