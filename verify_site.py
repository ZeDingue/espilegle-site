#!/usr/bin/env python3
from pathlib import Path
import re,sys,json
root=Path(__file__).parent/"public"; errors=[]
for p in root.rglob("*.html"):
 s=p.read_text(encoding="utf-8")
 if len(re.findall(r"<h1(?:\s|>)",s))!=1: errors.append(f"{p}: expected exactly one h1")
 for href in re.findall(r'(?:href|src)="([^"]+)"',s):
  if href.startswith(("http","#","mailto:","tel:","/")) or not href: continue
  target=(p.parent/href.split("#")[0]).resolve()
  if not target.exists(): errors.append(f"{p}: missing {href}")
for name in ["robots.txt","sitemap.xml","llms.txt","404.html"]:
 if not (root/name).exists(): errors.append(f"missing {name}")
if errors: print("FAIL\n"+"\n".join(errors)); sys.exit(1)
print("OK : fichiers, liens internes, H1 unique et pieces de deploiement verifies")
