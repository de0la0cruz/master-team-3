# SOP — master-team-3

Authority: Edgar de la Cruz, 2026-12-03 (t3854u): independent GitHub tree per Master Team linked to GbotAR0, unified Master Teams list with subfolders, rhizome structure, Ollama run.exe backend app for all and each.

## Standing rules (all Master Team apps)
1. **Write-forward only.** Zero deletions, zero overwrites of history, zero force-push, no merged histories, no visibility changes.
2. **Zero secrets / zero private PII on public GitHub.** No emails, phone numbers, tokens, passwords, or private family/legal/child details. `./run.exe --scan` must print `SCAN CLEAN` (exit 0) before every commit and push.
3. **Never touch `AG_NG_GITHUB_TOKEN`** or private `AGNG2` history. AGNG2 is referenced by manifest only, never vendored.
4. **Ollama default.** All local reasoning goes to `http://127.0.0.1:11434` (`./run.exe --ollama "<prompt>"`), with graceful fallback when Ollama is not running on a host.
5. **ElevenLabs Creator Chrome voice standard.** Every future video and podcast voice is made with ElevenLabs (Creator tier) through signed-in Chrome, using female or male voices in French or English as specified. One Chrome ElevenLabs render lock per host at a time.
6. **Double-ledger Cosmos.** Every real action is block A (action) + block B (one-sentence dated summary), same `actionId`, `B.prev_hash = A.hash`, sha256 of `json.dumps(obj, sort_keys=True)`. `./run.exe --verify` must be `LEDGER VALID`.
7. **Rhizome, not monolith.** Separate repos linked by manifest pointers (`team-manifest.json`, `bridge-link.json`, `RHIZOME-BRIDGE.json`, `hub-index.json`). GbotAR0 is the hub; Mac Studio is the canonical push + iCloud host.
8. **4-host + iCloud parity.** Mac Studio, Mac Mini (keep above 5 GB free; no bulky media), MacBook Air, and Box; then `sync_icloud.py --apply` on Studio. Unreachable hosts are reported as pending.
9. **Never claim GREEN or LIVE** without a real verification result. HOLDs stay intact.
10. **Never post or send messages** without Edgar's explicit ask.
