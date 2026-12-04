# Modus Operandi — master-team-3

1. **Measure first:** `./run.exe --status` and `./run.exe --sync-check` to read live HEADs and ledger tips of every linked repo and `context-memory-bridge`.
2. **Plan through GbotQ1:** SOP-Parallelism for disjoint repos/hosts (4–6 concurrent workstreams), SOP-Sequentialism for shared GbotAR0 pushes (single writer on Mac Studio).
3. **Act write-forward:** new files or appended blocks only; never delete.
4. **Gate:** `./run.exe --scan` (CLEAN), `./run.exe --verify` (VALID), `sha256sum -c SHA256SUMS` (all OK).
5. **Ledger:** append action + summary blocks for every real change.
6. **Publish:** bundle on Box → Mac Studio → `git push origin main` → fast-forward Mini, Air, Box → iCloud delta sync.
7. **Relay:** report status to GbotS1 · Status Monitor; one concise rundown to Edgar with links, SHAs, ledger tips.
