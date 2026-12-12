# Source this file in a shell at the repository root, after installing the dependencies.
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 LP_NUM_THREADS=2
export MUJOCO_GL=egl MUJOCO_EGL_DEVICE_ID=0
export PYTHONPATH="$PWD/.local/robosuite:$PWD/.local/libero:$PWD:${PYTHONPATH:-}"
export LIBERO_CONFIG_PATH="$PWD/.local/libero_config"
export NUMBA_CACHE_DIR="$PWD/.local/numba"
mkdir -p "$LIBERO_CONFIG_PATH" "$NUMBA_CACHE_DIR" .local/datasets
python - <<'PY'
from pathlib import Path
import yaml
r=Path('.local/libero/libero/libero').resolve()
p=Path('.local/libero_config/config.yaml')
if not p.exists():
    values=dict(benchmark_root=str(r),assets=str(r/'assets'),bddl_files=str(r/'bddl_files'),
        init_states=str(r/'init_files'),datasets=str(Path('.local/datasets').resolve()))
    p.write_text(yaml.safe_dump(values))
PY
