# ttVideo 0.2.0 — candidate for independent trial

Agent-driven production of score-embedded table tennis game video. Start in an independent execution chat with original video, date/game number and this directory link. Command: «Используй ttVideo по SKILL.md. Обработай приложенное исходное видео партии». No project instructions to copy, no previous clip archive. AI obtains tool, executes local stages, human provides confirmed results via ttScore and accepts final video. See SKILL.md, references, scripts/ttvideo.py and tests/test_ttvideo.py.

Runtime: Python 3.9+, Pillow, FFmpeg and ffprobe with libx264/AAC, DejaVu Sans regular/bold at usual Linux paths. Test `python -m unittest discover -s tests -v`. Only tool and synthetic tests are public. Keep originals, results, manifests and personal information outside repo. Source-video access and local execution must actually be available.

Status: candidate, not owner-accepted baseline. Known limitations: AI visual boundary selection is not automatic detection; no automatic winners; no handicap; unusual timestamps, rotation, audio offsets, very small resolutions or long names can require escalation; scaling and VFR/audio fidelity need validation on real footage; no interactive playback app. Tests do not establish independent execution or semantic validity. Target: original g2 in a fresh chat, without handoff or previous results; collect actual blockers and corrections.

## Project development and short sessions

Start development sessions with [HANDOFF.md](HANDOFF.md). The production invocation above remains unchanged. See [PRODUCT_CONCEPT.md](PRODUCT_CONCEPT.md), [PRODUCT_ROADMAP.md](PRODUCT_ROADMAP.md) and [SESSION_PROTOCOL.md](SESSION_PROTOCOL.md). The candidate tool version above is separate from product-direction status.

## Highlights pipeline — integration candidate

The existing production SKILL.md and ttvideo.py are unchanged. The new [HIGHLIGHTS_SKILL.md](HIGHLIGHTS_SKILL.md) describes the repeatable Highlights pipeline from unscored clips and ttScore through a director decision to a newly scored MP4. See [contract](references/HIGHLIGHTS_CONTRACT.md), scripts/highlights.py and tests/test_highlights.py. NumPy is additionally required for this candidate and its tests. Independent execution and owner acceptance remain open. No product version assigned.
