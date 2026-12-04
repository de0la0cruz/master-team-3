#!/usr/bin/env python3
"""
Master Teams backend app (GbotAR0 rhizome).
One playable, Ollama-default app shared by master-team-1/2/3 (scripts/team_app.py)
and the unified hub master-teams (scripts/master_teams_app.py).
Write-forward only. Zero deletions. Zero secrets / zero private PII.
"""
import argparse, hashlib, json, os, pathlib, re, subprocess, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOME = pathlib.Path.home()
OLLAMA_URL = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
if not OLLAMA_URL.startswith("http"):
    OLLAMA_URL = "http://" + OLLAMA_URL
LEDGER = ROOT / "ledger" / "cosmos_chain.jsonl"
RAW_INDEX = "https://raw.githubusercontent.com/de0la0cruz/context-memory-bridge/main/dumps/INDEX.json"

SECRET_PATTERNS = [
    (r"ghp_[A-Za-z0-9]{20,}", "GITHUB_PAT"),
    (r"github_pat_[A-Za-z0-9_]{20,}", "GITHUB_FINE_PAT"),
    (r"gho_[A-Za-z0-9]{20,}", "GITHUB_OAUTH"),
    (r"sk-[A-Za-z0-9\-_]{20,}", "API_KEY"),
    (r"xox[baprs]-[A-Za-z0-9\-]{10,}", "SLACK_TOKEN"),
    (r"AKIA[0-9A-Z]{16}", "AWS_ACCESS_KEY"),
    (r"AIza[0-9A-Za-z\-_]{35}", "GOOGLE_API_KEY"),
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "PRIVATE_KEY"),
    (r"AG_NG_GITHUB_TOKEN\s*=", "AGNG_TOKEN_ASSIGNMENT"),
    (r"(?i)password\s*[:=]\s*\S+", "PASSWORD_ASSIGNMENT"),
]
PII_PATTERNS = [
    (r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+\.[A-Za-z0-9.\-]*[A-Za-z]{2,}", "EMAIL"),
    (r"(?<![\w\-])(?:\+?1[\s.\-]?)?\(?\d{3}\)?[\s.\-]\d{3}[\s.\-]\d{4}(?![\w\-])", "PHONE"),
]
# Generic private-boundary terms; extra names are loaded at runtime from the sibling
# context-memory-bridge gate (never re-published here).
PRIVATE_TERMS = ["custody", "co-parent", "coparent", "family-law", "family law", "minor child", "court order", "parenting time"]
SCAN_SKIP_PRIVATE = {"team_app.py", "master_teams_app.py"}


def load(p):
    return json.loads(pathlib.Path(p).read_text())


def manifest():
    for name in ("team-manifest.json", "master-teams.json"):
        if (ROOT / name).exists():
            return name, load(ROOT / name)
    sys.exit("FAIL: no team-manifest.json / master-teams.json in " + str(ROOT))


def repo_candidates(name):
    if name == "GbotAR0":
        c = [HOME / "Desktop" / "GbotAR0", pathlib.Path("/workspace/GbotAR0")]
        # when running from inside GbotAR0/apps/master-teams/...
        for parent in ROOT.parents:
            if parent.name == "GbotAR0":
                c.insert(0, parent)
        return c
    return [ROOT.parent / name, HOME / "Desktop" / "bot-repos" / name, pathlib.Path("/workspace/bot-repos") / name]


def find_repo(name):
    for c in repo_candidates(name):
        if (c / ".git").exists():
            return c
    return None


def git(path, *args):
    try:
        return subprocess.check_output(["git", "-C", str(path), *args], stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return ""


def ledger_tip(path):
    for rel in ("ledger/cosmos_chain.jsonl", "realtime/ledger/cosmos_chain.jsonl", "00-Olympus/cosmos/cosmos-ledger.jsonl"):
        lp = path / rel
        if lp.exists():
            lines = [l for l in lp.read_text(errors="ignore").splitlines() if l.strip()]
            if not lines:
                continue
            try:
                last = json.loads(lines[-1])
            except Exception:
                return {"ledger": rel, "blocks": len(lines), "tip": "unparsed"}
            return {"ledger": rel, "chain_id": last.get("chain_id", "?"), "height": last.get("height", len(lines) - 1),
                    "blocks": len(lines), "tip": str(last.get("hash", last.get("block_hash", "")))[:12]}
    return None


def linked_repos(m):
    if "linked_repos" in m:
        return m["linked_repos"]
    seen = []
    for t in m.get("teams", []):
        for r in t["linked_repos"]:
            if r not in seen:
                seen.append(r)
    return seen


def verify_chain(path=LEDGER):
    lines = [l for l in path.read_text().splitlines() if l.strip()]
    prev = "0" * 64
    for i, raw in enumerate(lines):
        obj = json.loads(raw)
        if obj.get("height") != i:
            return False, f"height mismatch at {i}", lines
        if obj.get("prev_hash") != prev:
            return False, f"prev_hash mismatch at {i}", lines
        h = obj.pop("hash")
        if hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest() != h:
            return False, f"hash mismatch at {i}", lines
        prev = h
    # double-ledger rule: every action block is followed by a summary with same actionId
    objs = [json.loads(l) for l in lines]
    for i, o in enumerate(objs):
        if o.get("entry_type") == "action":
            if i + 1 >= len(objs) or objs[i + 1].get("entry_type") != "summary" or objs[i + 1].get("actionId") != o.get("actionId"):
                return False, f"double-ledger pair missing for actionId {o.get('actionId')}", lines
    return True, prev, lines


def cmd_list(fname, m):
    pc = load(ROOT / "playcard.json") if (ROOT / "playcard.json").exists() else {}
    print(f"{m.get('app_id')} — {m.get('title', '')}")
    for c in ["--list", "--status", "--sync-check", "--scan", "--verify", '--ollama "<prompt>"']:
        print(f"  ./run.exe {c}")
    for b in pc.get("bot_commands", []):
        print(f"  [{b['id']}] {b['cmd']} — {b['desc']}")


def cmd_status(fname, m):
    print(f"== {m.get('app_id')} status (host: {os.uname().nodename}) ==")
    print(f"self HEAD: {git(ROOT, 'rev-parse', '--short', 'HEAD') or 'no-git'}")
    ok, tip, lines = verify_chain() if LEDGER.exists() else (False, "missing", [])
    print(f"self ledger: {'VALID' if ok else 'INVALID'} height={len(lines)-1} tip={str(tip)[:12]}")
    if "teams" in m:
        for t in m["teams"]:
            print(f"team {t['app_id']}: {len(t['members'])} members, {len(t['linked_repos'])} repos — {t['repo']}")
    print("-- linked repos --")
    for name in list(dict.fromkeys(linked_repos(m) + ["context-memory-bridge"])):
        p = find_repo(name)
        if not p:
            print(f"  {name:36s} PENDING (not cloned on this host)")
            continue
        lt = ledger_tip(p)
        lt_s = f"{lt.get('chain_id','?')} h={lt.get('height')} tip={lt.get('tip')}" if lt else "no-ledger"
        print(f"  {name:36s} HEAD={git(p, 'rev-parse', '--short', 'HEAD'):8s} {lt_s}")


def cmd_sync_check(fname, m):
    fails = warns = 0
    def rep(level, msg):
        nonlocal fails, warns
        fails += level == "FAIL"; warns += level == "WARN"
        print(f"[{level}] {msg}")
    for name in linked_repos(m):
        p = find_repo(name)
        if not p:
            rep("WARN", f"{name}: not cloned on this host (pending)")
            continue
        url = git(p, "remote", "get-url", "origin")
        rep("PASS" if f"de0la0cruz/{name}" in url else "WARN", f"{name}: origin={url or 'none'} HEAD={git(p, 'rev-parse', '--short', 'HEAD')}")
    cmb = find_repo("context-memory-bridge")
    if cmb and (cmb / "dumps" / "INDEX.json").exists():
        rep("PASS", f"context-memory-bridge INDEX.json present (HEAD {git(cmb, 'rev-parse', '--short', 'HEAD')}); raw={RAW_INDEX}")
    else:
        rep("WARN", "context-memory-bridge not cloned locally; raw index: " + RAW_INDEX)
    g = find_repo("GbotAR0")
    if g:
        rb = g / "00-Olympus" / "bridge" / "RHIZOME-BRIDGE.json"
        hub = g / "apps" / "room-playcard" / "hub-index.json"
        rb_txt = rb.read_text(errors="ignore") if rb.exists() else ""
        hub_txt = hub.read_text(errors="ignore") if hub.exists() else ""
        app_id = m.get("app_id")
        rep("PASS" if app_id in rb_txt else "WARN", f"RHIZOME-BRIDGE.json references {app_id}: {app_id in rb_txt}")
        rep("PASS" if app_id in hub_txt else "WARN", f"hub-index.json registers {app_id}: {app_id in hub_txt}")
        link = g / "apps" / "master-teams"
        rep("PASS" if link.exists() else "WARN", f"GbotAR0/apps/master-teams link present: {link.exists()}")
    else:
        rep("WARN", "GbotAR0 not found on this host")
    if "teams" in m:
        for t in m["teams"]:
            sub = ROOT / t["app_id"]
            rep("PASS" if (sub / "team-manifest.json").exists() else "FAIL", f"subfolder {t['app_id']}/ manifest present")
    ok, tip, _ = verify_chain() if LEDGER.exists() else (False, "missing", [])
    rep("PASS" if ok else "FAIL", f"self ledger {'VALID' if ok else tip}")
    print(f"SYNC-CHECK {'OK' if not fails else 'FAILED'}: fails={fails} warns={warns}")
    sys.exit(1 if fails else 0)


def private_terms():
    terms = list(PRIVATE_TERMS)
    cmb = find_repo("context-memory-bridge")
    if cmb and (cmb / "scripts" / "bridge_dump.py").exists():
        src = (cmb / "scripts" / "bridge_dump.py").read_text(errors="ignore")
        mm = re.search(r"PRIVATE_LINE_FILTERS\s*=\s*\[(.*?)\]", src, re.S)
        if mm:
            terms += re.findall(r'"([^"]+)"', mm.group(1))
    return sorted(set(t.lower() for t in terms))


def cmd_scan(fname, m):
    findings, n = [], 0
    terms = private_terms()
    for fp in sorted(ROOT.rglob("*")):
        if not fp.is_file() or ".git" in fp.parts:
            continue
        n += 1
        txt = fp.read_text(errors="ignore")
        rel = fp.relative_to(ROOT)
        for pat, label in SECRET_PATTERNS:
            if fp.name in SCAN_SKIP_PRIVATE and label in ("AGNG_TOKEN_ASSIGNMENT", "PASSWORD_ASSIGNMENT"):
                continue
            if re.search(pat, txt):
                findings.append(f"SECRET({label}) {rel}")
        if fp.name in SCAN_SKIP_PRIVATE:
            continue
        for pat, label in PII_PATTERNS:
            for hit in re.findall(pat, txt):
                findings.append(f"PII({label}) {rel}: {hit}")
        low = txt.lower()
        for t in terms:
            if t in low:
                findings.append(f"PRIVATE_BOUNDARY {rel}")
    if findings:
        print(f"SCAN FAILED: {len(findings)} findings in {n} files")
        for f in findings:
            print(" -", f)
        sys.exit(1)
    print(f"SCAN CLEAN: 0 secrets, 0 PII, 0 private-boundary findings ({n} files, {len(terms)} boundary terms)")


def cmd_verify(fname, m):
    if not LEDGER.exists():
        sys.exit("LEDGER MISSING")
    ok, tip, lines = verify_chain()
    if not ok:
        print("LEDGER INVALID:", tip); sys.exit(1)
    chain = json.loads(lines[-1]).get("chain_id")
    print(f"LEDGER VALID chain={chain} height={len(lines)-1} blocks={len(lines)} tip={tip[:12]}")


def grounding(m):
    parts = ["TEAM MANIFEST:\n" + json.dumps(m, indent=1)[:6000]]
    for name in linked_repos(m)[:8]:
        p = find_repo(name)
        if p and (p / "README.md").exists():
            parts.append(f"README of {name} (HEAD {git(p,'rev-parse','--short','HEAD')}):\n" + (p / "README.md").read_text(errors="ignore")[:1500])
    cmb = find_repo("context-memory-bridge")
    if cmb:
        for d in ("HOW-WE-OPERATE.md", "WHAT-IS-OPERATED.md"):
            f = cmb / "dumps" / d
            if f.exists():
                parts.append(f"context-memory-bridge {d}:\n" + f.read_text(errors="ignore")[:3000])
    terms = private_terms()
    out = "\n\n".join(parts)
    return "\n".join(l for l in out.splitlines() if not any(t in l.lower() for t in terms))


def cmd_ollama(fname, m, prompt):
    prompt = prompt or f"Summarize what {m.get('app_id')} is, who its members are, and how it operates."
    try:
        tags = json.loads(urllib.request.urlopen(OLLAMA_URL + "/api/tags", timeout=4).read())
        models = [x["name"] for x in tags.get("models", [])]
    except Exception as e:
        print(f"OLLAMA UNAVAILABLE at {OLLAMA_URL} ({e.__class__.__name__}). Start it with `ollama serve` "
              f"(and `ollama pull qwen2.5:0.5b`), then re-run. Local status follows instead:\n")
        cmd_status(fname, m)
        return
    model = os.environ.get("OLLAMA_MODEL") or (models[0] if models else "qwen2.5:0.5b")
    body = json.dumps({"model": model, "stream": False,
                       "prompt": "You are the backend app for " + m.get("app_id", "") +
                                 " in Edgar's GbotAR0 rhizome. Answer only from this context; never invent GREEN/LIVE status.\n\n" +
                                 grounding(m) + "\n\nQUESTION: " + prompt}).encode()
    try:
        req = urllib.request.Request(OLLAMA_URL + "/api/generate", data=body, headers={"Content-Type": "application/json"})
        resp = json.loads(urllib.request.urlopen(req, timeout=int(os.environ.get("OLLAMA_TIMEOUT", "180"))).read())
        print(f"[ollama {model} @ {OLLAMA_URL}]\n" + resp.get("response", "").strip())
    except Exception as e:
        print(f"OLLAMA ERROR ({model}): {e}. Fallback: run ./run.exe --status")


def main():
    ap = argparse.ArgumentParser(description="Master Teams backend app")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--sync-check", action="store_true")
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--ollama", nargs="*")
    a = ap.parse_args()
    fname, m = manifest()
    if a.ollama is not None:
        return cmd_ollama(fname, m, " ".join(a.ollama))
    if a.status: return cmd_status(fname, m)
    if a.sync_check: return cmd_sync_check(fname, m)
    if a.scan: return cmd_scan(fname, m)
    if a.verify: return cmd_verify(fname, m)
    cmd_list(fname, m)


if __name__ == "__main__":
    main()
