import os
import numpy as np
import xarray as xr
#import matplotlib
#matplotlib.use("Agg")
import matplotlib.pyplot as plt


# ============================================================
# Figure settings
# ============================================================
script_name = os.path.splitext(os.path.basename(__file__))[0]
outfile_png = script_name.replace("_template", "") + ".png"

# Model output directories
FDIR_CTL = "../CTL/out/"
FDIR_ENS = {
    "C00": "../EXP05/C00/out/",
    "P01": "../EXP05/P01/out/",
    "M01": "../EXP05/M01/out/",
    "P02": "../EXP05/P02/out/",
    "M02": "../EXP05/M02/out/",
    "P03": "../EXP05/P03/out/",
    "M03": "../EXP05/M03/out/",
}

# Use a longer period for the control simulation
TSTR_CTL = 55
TEND_CTL = 70

# Use the prediction period for the perturbed simulation
TSTR_ENS = 60
TEND_ENS = 65


# ============================================================
# Read control simulation
# ============================================================
fin_ctl = xr.open_mfdataset(
    FDIR_CTL + "out.*.nc",
    combine="by_coords"
)

time_ctl = fin_ctl.time.sel(time=slice(TSTR_CTL, TEND_CTL))
Xctl = fin_ctl.X.sel(time=slice(TSTR_CTL, TEND_CTL))
Yctl = fin_ctl.Y.sel(time=slice(TSTR_CTL, TEND_CTL))
Zctl = fin_ctl.Z.sel(time=slice(TSTR_CTL, TEND_CTL))

# ============================================================
# Read ensemble simulations
# ============================================================
ensemble_members = list(FDIR_ENS.keys())

Xens_list = []
Yens_list = []
Zens_list = []

for member in ensemble_members:

    fdir = FDIR_ENS[member]

    # Read model output for one ensemble member
    fin_ens = xr.open_mfdataset( FDIR_ENS[member] + "out.*.nc", combine="by_coords")

    # Select the ensemble forecast period
    Xtmp = fin_ens.X.sel(time=slice(TSTR_ENS, TEND_ENS))
    Ytmp = fin_ens.Y.sel(time=slice(TSTR_ENS, TEND_ENS))
    Ztmp = fin_ens.Z.sel(time=slice(TSTR_ENS, TEND_ENS))

    Xens_list.append(Xtmp)
    Yens_list.append(Ytmp)
    Zens_list.append(Ztmp)


# Combine all members along a new ensemble dimension
Xens = xr.concat(
    Xens_list,
    dim=xr.IndexVariable("ensemble", ensemble_members),
)

Yens = xr.concat(
    Yens_list,
    dim=xr.IndexVariable("ensemble", ensemble_members),
)

Zens = xr.concat(
    Zens_list,
    dim=xr.IndexVariable("ensemble", ensemble_members),
)

time_ens = Xens.time


# Print dimensions for verification
print("Xens dimensions:", Xens.dims)
print("Xens shape     :", Xens.shape)
print("Members        :", Xens.ensemble.values)

# ============================================================
# Calculate ensemble mean
# ============================================================
Xmean = Xens.mean(dim="ensemble")
Ymean = Yens.mean(dim="ensemble")
Zmean = Zens.mean(dim="ensemble")

# ============================================================
# Calculate ensemble spread
# ============================================================
Xstd = Xens.std(dim="ensemble")
Ystd = Yens.std(dim="ensemble")
Zstd = Zens.std(dim="ensemble")

# ============================================================
# Plot Lorenz control and perturbed simulations
# ============================================================
fig, ax = plt.subplots(3, 1, figsize=(9, 7), sharex=True)

ax[0].plot( time_ctl, Xctl, color="black", linewidth=2.0, label="CTL")
#for member in ensemble_members:
#    ax[0].plot( time_ens, Xens.sel(ensemble=member), linewidth=1.0, label=member,)

ax[0].fill_between( time_ens, Xmean - Xstd, Xmean + Xstd, alpha=0.20, label="Ensemble spread", color="C1")
ax[0].plot( time_ens, Xmean, linewidth=2.0, label="Ensemble mean", color="C1")

ax[0].set_ylabel("X")
ax[0].set_title("Control Simulation and Prediction")
ax[0].legend(loc="best", fontsize=8)

# ----------------------------
# Y
# ----------------------------
ax[1].plot( time_ctl, Yctl, color="black", linewidth=2.0, label="CTL")
#for member in ensemble_members:
#    ax[1].plot( time_ens, Yens.sel(ensemble=member), linewidth=1.0, label=member,)

ax[1].fill_between( time_ens, Ymean - Ystd, Ymean + Ystd, alpha=0.2, label="Ensemble spread", color="C1")
ax[1].plot( time_ens, Ymean, linewidth=2.0, label="Ensemble mean", color="C1")

ax[1].set_ylabel("Y")

# ----------------------------
# Z
# ----------------------------
ax[2].plot( time_ctl, Zctl, color="black", linewidth=2.0, label="CTL")
#for member in ensemble_members:
#    ax[2].plot( time_ens, Zens.sel(ensemble=member), linewidth=1.0, label=member,)

ax[2].fill_between( time_ens, Zmean - Zstd, Zmean + Zstd, alpha=0.2, label="Ensemble spread", color="C1")
ax[2].plot( time_ens, Zmean, linewidth=2.0, label="Ensemble mean", color="C1")

ax[2].set_ylabel("Z")
ax[2].set_xlabel("Time")

# ----------------------------
# Common plot settings
# ----------------------------
for a in ax:
    a.grid(True)

plt.tight_layout()
plt.savefig(outfile_png, dpi=150)
plt.show()
plt.close()

print("Figure saved as:", outfile_png)

fin_ctl.close()
fin_ens.close()

