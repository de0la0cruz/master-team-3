# Playbook — master-team-3

## Owner phrases
- `master-team-3: status` — Live HEADs + ledger tips for every team repo
- `master-team-3: sync-check` — Verify rhizome links and member repo health
- `master-team-3: ask <question>` — Ask local Ollama grounded in the team context

## Bot commands (hub IDs)
- **125** `mt3.status` — ./run.exe --status
- **126** `mt3.sync-check` — ./run.exe --sync-check (plus --scan and --verify gates)
- **127** `mt3.ollama <prompt>` — ./run.exe --ollama "<prompt>"

## Daily loop
1. `./run.exe --status`
2. `./run.exe --sync-check`
3. Work write-forward; then `./run.exe --scan && ./run.exe --verify && sha256sum -c SHA256SUMS`
4. Push from Mac Studio; fast-forward Mini, Air, Box; iCloud delta sync.
