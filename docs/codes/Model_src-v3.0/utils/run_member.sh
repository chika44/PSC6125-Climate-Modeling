#!/bin/bash

MEMBER="M03"

T_INITIAL=60
T_END=65

SEED=3
AMP=-0.5

mkdir -p ${MEMBER}
cd ${MEMBER}

cp ../C00/Lmodel_climate-v3.py .
cp ../C00/run_model_climate-v3.sh .
cp ../create_initial_obs-perturbed.py .

python create_initial_obs-perturbed.py \
    --t_initial=${T_INITIAL} \
    --seed=${SEED} \
    --amp=${AMP}

bash run_model_climate-v3.sh

cd ../
