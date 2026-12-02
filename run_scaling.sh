#!/bin/bash
# AI Assistance Documentation
# Tool: Claude (Anthropic), December 1, 2026
# Claude helped write this SLURM script; we can explain each line.
#
# Runs ONE configuration of the scaling study. Do not sbatch this directly;
# use submit_all.sh, which sets --cpus-per-task, --mem and --array.
# Usage (done for you by submit_all.sh): sbatch [options] run_scaling.sh <cores>

#SBATCH --account=compfor203f26s001_class
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --time=00:20:00
#SBATCH --output=logs/%x-%A_%a.out
#SBATCH --error=logs/%x-%A_%a.err

set -e

CORES=$1

# Safety check: the cores we ask Python to use must match what SLURM gave us.
if [ "$CORES" != "$SLURM_CPUS_PER_TASK" ]; then
    echo "ERROR: asked for $CORES cores but SLURM gave $SLURM_CPUS_PER_TASK"
    exit 1
fi

# Each multiprocessing worker is its own single-threaded process, so we stop
# NumPy/BLAS from also starting extra threads (that would oversubscribe cores).
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1

# Path to the conda environment. Each person can override this before
# submitting:  export ENV_PREFIX=/path/to/your/env
ENV_PREFIX=${ENV_PREFIX:-$HOME/.conda/envs/michigan-preventive-care}

cd "$SLURM_SUBMIT_DIR"

echo "Job ID: $SLURM_JOB_ID  Array job: $SLURM_ARRAY_JOB_ID  Task: $SLURM_ARRAY_TASK_ID"
echo "Node: $(hostname)"
echo "CPU: $(lscpu | grep 'Model name' | sed 's/.*: *//')"
echo "Cores requested: $CORES"

module load mamba/py3.12

"$ENV_PREFIX/bin/python" src/simulate.py \
    --cores "$CORES" \
    --repeat "$SLURM_ARRAY_TASK_ID"

echo "Done."
