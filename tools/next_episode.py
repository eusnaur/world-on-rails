#!/usr/bin/env python3
"""Print the next episode to post: the first folder in episodes/ (name order) not in state/posted.json.

  python3 tools/next_episode.py [episode-id]   -> writes id=... (or empty=true) for GitHub outputs
"""
import json, os, sys

posted = json.load(open("state/posted.json")) if os.path.exists("state/posted.json") else {}
want = sys.argv[1].strip() if len(sys.argv) > 1 else ""
BASE = os.environ.get("EPISODES_DIR", "episodes")   # episodes-long for the weekly long videos
MARK = "long.json" if BASE == "episodes-long" else "episode.json"
eps = sorted(d for d in os.listdir(BASE) if os.path.exists(os.path.join(BASE, d, MARK)))
if want:
    if want not in eps: sys.exit(f"no episode {want}")
    print(f"id={want}")
else:
    left = [e for e in eps if e not in posted]
    print(f"id={left[0]}" if left else "empty=true")
    print(f"left={max(0, len(left) - 1)}")
