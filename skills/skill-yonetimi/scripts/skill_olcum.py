#!/usr/bin/env python3
"""Skill kullanim olcumu: oturum gunluklerinden hangi skill'in kac oturumda acildigini sayar.
Kullanim: python3 skill_olcum.py   (salt okunur; hicbir dosyayi degistirmez)
Kaynaklar: ~/.claude/projects (ek Claude profilleri: CLAUDE_EK_PROFILLER, ':' ile ayrilmis), ~/.codex/sessions, ~/.gemini/antigravity/brain,
ve yonlendirici kaydi ~/.local/state/skill-yonlendirici/kayit.jsonl.
"""
import json, re, sys, os, glob, collections
RE = re.compile(r'skills/([A-Za-z0-9_:.-]+)/SKILL\.md')
def scan(files, label):
    sess_total=0; sess_with=0; uses=collections.Counter(); sess_by=collections.Counter(); first=None; last=None
    for f in files:
        try: txt=open(f,errors='ignore').read()
        except: continue
        sess_total+=1; found=set()
        for line in txt.splitlines():
            try: o=json.loads(line)
            except: continue
            ts=o.get('timestamp') or (o.get('payload') or {}).get('timestamp')
            if isinstance(ts,str): first=min(first or ts,ts); last=max(last or ts,ts)
            s=json.dumps(o, ensure_ascii=False)
            # Claude Skill tool
            if label=='claude' and o.get('type')=='assistant':
                for c in (o.get('message') or {}).get('content') or []:
                    if isinstance(c,dict) and c.get('type')=='tool_use':
                        if c.get('name')=='Skill':
                            n=(c.get('input') or {}).get('skill'); uses[n]+=1; found.add(n)
                        elif c.get('name') in ('Read','Bash'):
                            for m in RE.findall(json.dumps(c.get('input'))): uses[m]+=1; found.add(m)
            elif label!='claude':
                t=o.get('type') or ''
                p=o.get('payload') or {}
                if p.get('type') in ('function_call','custom_tool_call','local_shell_call') or 'tool' in t:
                    for m in RE.findall(s): uses[m]+=1; found.add(m)
        if found: sess_with+=1
        for n in found: sess_by[n]+=1
    print(f"## {label}: oturum={sess_total}, skill acan oturum={sess_with}, aralik={str(first)[:10]}..{str(last)[:10]}")
    for n,c in sess_by.most_common(): print(f"  {n}: {c} oturum, {uses[n]} cagri")
cl=[f for f in glob.glob(os.path.expanduser('~/.claude/projects/*/*.jsonl'))]+[f for d in os.environ.get('CLAUDE_EK_PROFILLER','').split(':') if d for f in glob.glob(os.path.join(os.path.expanduser(d),'projects/*/*.jsonl'))]
scan(cl,'claude')
scan(glob.glob(os.path.expanduser('~/.codex/sessions/**/*.jsonl'),recursive=True),'codex')

def agy():
    files=glob.glob(os.path.expanduser('~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl'))
    sb=collections.Counter(); w=0
    for f in files:
        found=set()
        for line in open(f,errors='ignore'):
            try:o=json.loads(line)
            except ValueError: continue
            for c in o.get('tool_calls') or []:
                if c.get('name') in ('read_file','view_file','run_command'):
                    found|=set(RE.findall(json.dumps(c.get('args'))))
        w+=bool(found); sb.update(found)
    print(f"## agy: oturum={len(files)}, skill acan oturum={w}")
    for n,c in sb.most_common(): print(f"  {n}: {c} oturum")
agy()
k=os.path.expanduser('~/.local/state/skill-yonlendirici/kayit.jsonl')
if os.path.exists(k):
    c=collections.Counter()
    for l in open(k):
        try: o=json.loads(l)
        except ValueError: continue
        c[o.get('ajan')]+=1
    print("## yonlendirici onerileri:", dict(c))
