#!/bin/bash
# re-runs the thalamus region test for 30 minutes so the viewer can be watched (review 20 Nov 17:00, A2)
cd ~/Documents/GitHub/brain-sim && source ~/neuro-env/bin/activate
end=$(( $(date +%s) + 1800 )); i=0
while [ $(date +%s) -lt $end ]; do
  i=$((i+1)); echo "== run $i $(date '+%H:%M:%S')"
  python brain/run_region.py thalamus --no-figure 2>&1 | grep -v "%  elapsed"
done
echo "== loop ended $(date '+%H:%M:%S')"
