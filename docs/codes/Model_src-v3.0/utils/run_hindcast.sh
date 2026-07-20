#!/bin/bash

# ============================================================
# Automated Hindcast Experiment
#
# Usage:
#   ./run_hindcast.sh T_INITIAL
#
# Example:
#   ./run_hindcast.sh 65
# ============================================================

set -e

if [ $# -ne 1 ]; then
    echo "Usage: $0 T_INITIAL"
    exit 1
fi

T_INITIAL=$1
T_END=$((T_INITIAL + 5))

EXP_NAME=$(printf "%04d" "${T_INITIAL}")
RUN_SCRIPT="run_model_climate-v3_${EXP_NAME}.sh"

echo "========================================"
echo "Create Hindcast Experiment"
echo "========================================"
echo "T_INITIAL : ${T_INITIAL}"
echo "T_END     : ${T_END}"
echo "Directory : ${EXP_NAME}"
echo "========================================"

mkdir -p "${EXP_NAME}"
cd "${EXP_NAME}"

cp  ../../Model_src-v3.0/*.* .
cp  ../../Model_src-v3.0/utils/create_initial_obs.py .

python create_initial_obs.py --t_initial="${T_INITIAL}"

sed \
    -e 's/^REST=.*/REST="True"/' \
    -e "s/^TSTR=.*/TSTR=\"${T_INITIAL}\"/" \
    -e "s/^TEND=.*/TEND=\"${T_END}\"/" \
    run_model_climate-v3.sh > "${RUN_SCRIPT}"

echo "----------------------------------------"
echo "Model Settings"
echo "----------------------------------------"
grep -E '^(REST|TSTR|TEND)=' "${RUN_SCRIPT}"
echo "----------------------------------------"

bash "${RUN_SCRIPT}"

cd ..

echo "========================================"
echo "Hindcast experiment ${EXP_NAME} completed."
echo "========================================"

