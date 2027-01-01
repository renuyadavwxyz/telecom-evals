## Evaluate paid actions in τ-bench telecom voice calls

**[Download the demo · MP4 · 2:59](https://raw.githubusercontent.com/renuyadavwxyz/telecom-evals/20e61ef3768545d4fb5416cb4546bb677c951206/submission/telecom-demo.mp4)**  ·  **[Save the sanitized Claude Replay · HTML · 10 turns](https://raw.githubusercontent.com/renuyadavwxyz/telecom-evals/20e61ef3768545d4fb5416cb4546bb677c951206/submission/codex-replay.html)**

The demo includes captioned call audio. To view the replay, right-click the link, choose **Save link as**, and open the saved `.html` file in a browser. GitHub displays the source if you open the link directly.

I compared Grok Voice Think Fast 2.0 with GPT Live 1 on 114 matched tasks each. I chose telecom because a support call can restore connectivity while creating an unnecessary charge. In one passing case, the agent sold 2 GB while 6.3 GB remained. Enabling roaming resolved the issue.

### Implementation

I projected 228 published traces into a small, hash-pinned dataset. Three independent checks use the initial allowance, timestamped conversation and successful account mutations. The revised authorization check separates the price, caller assent and their ordering. Each verdict links to its source and supporting events.

Grok made four unnecessary purchases in 64 eligible calls and charged more than once in two of 48 purchasing calls. It disclosed the total late in 34 calls and had no recognizable price in the review window in seven. GPT had none of those flags. A late price alone cannot establish whether the caller wanted the purchase.

### Alternatives and trade-offs

Replaying published runs made all 228 calls reproducible offline within two days. Fresh LiveKit runs would give better control over audio playback, latency and model configuration. Deterministic rules make the decisions inspectable, but they can misread indirect replies and menus. The comparison describes these historical systems and does not isolate model quality.

### Validation and next steps

I checked original receipts and used separate speech recognition on 36 development recordings and 56 previously unreviewed recordings. Price labels agreed in 54/56 new cases. Assent agreed in 44/56. V2 reduced overall consent coverage from 86/92 to 83/92, including one new false abstention on a two-price menu. The regression remains documented.

I would test price-to-quantity matching on new menus, collect blinded labels for interruptions and refusals, and use a controlled LiveKit run to measure actual audio playout and duplicate-write protection.

Run `python3 verify.py` from the repository root. Inspect `31946c59` for the unnecessary purchase and `c3818411` for the three successful charges.
