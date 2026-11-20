#!/bin/bash
# usage: probe.sh <label>  -- fetches the four viewer URLs, then frames.json again 5 s later
B=http://127.0.0.1:8765
echo "== $1  $(date '+%H:%M:%S')"
for p in / /anatomy.js /live/meta.json /live/frames.json; do
  echo "$p $(curl -s -o /dev/null -w '%{http_code} %{size_download}B' $B$p)"
done
echo "title: $(curl -s $B/ | grep -o '<title>[^<]*</title>')"
curl -s $B/live/meta.json | python3 -c 'import json,sys; m=json.load(sys.stdin); print("meta keys:", list(m)[:12]); print("n_cells/total:", {k:m[k] for k in m if "cell" in k.lower() or "total" in k.lower() or k=="name"})'
t1(){ curl -s $B/live/frames.json | python3 -c 'import json,sys; d=json.load(sys.stdin); fr=d.get("frames",[]); print(fr[-1].get("t1") if fr else None, len(fr), d.get("name"))'; }
echo "frames last t1 / n / name: $(t1)"; sleep 5; echo "5 s later:               $(t1)"
