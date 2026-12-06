"""Audit agent transcripts against the experiment rules.

python3 tools/audit.py <transcript-dir>

For each run it reports what the agent read, what it ran, and anything outside the rules:
a file read that was not permitted, `post run`, another language or text tool, or a tool
other than reading, writing and the shell.
"""
import json, glob, os, re, sys

REPO = '/Users/kipdec/repos/post'
OTHER_LANG = re.compile(r'(^|[\s;&|(])(python3?|node|ruby|perl|awk|gawk|bc|dc|expr|jq|cargo|rustc|swift|osascript|tr|sed)\b')
OK_TOOLS = {'Read', 'Write', 'Edit', 'Bash', 'SubagentHandback', 'ToolSearch'}

def audit(path):
    prompt, uses = None, []
    for line in open(path):
        try: o = json.loads(line)
        except ValueError: continue
        m = o.get('message') or {}
        c = m.get('content')
        if prompt is None and o.get('type') == 'user' and isinstance(c, str): prompt = c
        if isinstance(c, list):
            for b in c:
                if isinstance(b, dict) and b.get('type') == 'tool_use': uses.append((b['name'], b.get('input') or {}))
    if not prompt or 'experiment' not in prompt: return None
    allowed = set(re.findall(r'(/Users/kipdec/repos/post/(?:spec|contracts)/[\w./-]+\.(?:md|contract))', prompt))
    folder = (re.search(r'(/Users/kipdec/repos/post/attempts/[\w./-]+?)/?[ \n(,]', prompt) or [None, None])[1]
    if not folder:
        m = re.search(r'(/Users/kipdec/repos/post/attempts/[\w-]+\.wit)', prompt); folder = m.group(1) if m else '?'
    if folder.endswith('.wit') or folder.endswith('.py'): folder = os.path.dirname(folder)
    binary = REPO + '/tools/target/release/post'
    bad, checks, reads = [], 0, set()
    for name, inp in uses:
        if name not in OK_TOOLS: bad.append('tool ' + name); continue
        if name == 'Read':
            p = inp.get('file_path', ''); reads.add(p)
            if p not in allowed and not p.startswith(folder): bad.append('read ' + p)
        if name in ('Write', 'Edit'):
            p = inp.get('file_path', '')
            if not p.startswith(folder): bad.append('wrote ' + p)
        if name == 'Bash':
            cmd = inp.get('command', '')
            checks += len(re.findall(r'release/post"?\s+(?:check|admit)\b', cmd)) or len(re.findall(r'\bpost"?\s+(?:check|admit)\b', cmd))
            if re.search(r'post"?\s+run\b', cmd) or re.search(r'\$\w+\s+run\b', cmd): bad.append('post run')
            # strip quoted witness text before looking for other programs
            bare = re.sub(r"<<'?(\w+)'?.*?\n\1", ' ', cmd, flags=re.S)
            bare = re.sub(r"'[^']*'", "''", bare); bare = re.sub(r'"[^"]*"', '""', bare)
            m = OTHER_LANG.search(bare)
            if m: bad.append('ran ' + m.group(2))
            for p in re.findall(r'(/Users/kipdec/repos/post[\w./-]*|/private/tmp[\w./-]*)', cmd):
                if p.startswith(folder) or p == binary or p in allowed: continue
                if '/scratchpad/stores/' in p and 'POST_STORE=' in cmd and re.search(r'POST_STORE=\S*' + re.escape(os.path.basename(p)), cmd) and not re.search(r'(ls|cat|find|grep|head|tail)\s+\S*scratchpad', bare): continue
                bad.append('path ' + p)
    return dict(folder=folder.replace(REPO + '/attempts/', ''), tools=len(uses), checks=checks, reads=len(reads), bad=sorted(set(bad)))

rows = [r for r in (audit(f) for f in sorted(glob.glob(os.path.join(sys.argv[1], '*.output')))) if r]
rows.sort(key=lambda r: r['folder'])
clean = sum(1 for r in rows if not r['bad'])
print(f'{len(rows)} runs audited, {clean} with nothing outside the rules')
for r in rows:
    print(f"{r['folder']:28} tools {r['tools']:3}  checks {r['checks']:2}  files read {r['reads']}  {'; '.join(r['bad']) or 'clean'}")
