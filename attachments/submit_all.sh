#!/bin/bash
# AI Assistance Documentation
# Tool: Claude (Anthropic), December 1, 2026
# Submits the whole scaling study: 6 core counts x 3 repeats = 18 jobs.
# Usage (from the project root):  bash submit_all.sh

mkdir -p logs results/timings

for p in 1 2 4 8 16 32; do
    # Memory estimate: ~2 GB base (pandas + parent) + ~200 MB per worker.
    # After a test run, check `seff <jobid>` and tune these numbers so the
    # request is close to actual use (the assignment asks for this).
    mem=$((2000 + 200 * p))
    sbatch --cpus-per-task=$p --mem=${mem}M --array=1-3 \
           --job-name=mc-p$p run_scaling.sh $p | tee -a results/submitted_jobs.txt
done
