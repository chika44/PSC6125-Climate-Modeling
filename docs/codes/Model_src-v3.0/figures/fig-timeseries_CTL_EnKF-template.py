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
FDIR_ENKF = "../ENKF03/out/"

# Plotting period
TSTR_CTL = 40
TEND_CTL = 100

TSTR_ENKF = 45
TEND_ENKF = 100

# RMSE evaluation period
# Exclude the initial EnKF spin-up period from t = 45 to 50
TSTR_RMSE = 50
TEND_RMSE = 100


# ============================================================
# Read control simulation
# ============================================================
fin_ctl = xr.open_mfdataset( FDIR_CTL + "out.*.nc", combine="by_coords",)
time_ctl = fin_ctl.time.sel( time=slice(TSTR_CTL, TEND_CTL))
Xctl = fin_ctl.X.sel( time=slice(TSTR_CTL, TEND_CTL))
Yctl = fin_ctl.Y.sel( time=slice(TSTR_CTL, TEND_CTL))
Zctl = fin_ctl.Z.sel( time=slice(TSTR_CTL, TEND_CTL))


# ============================================================
# Read EnKF simulation
# ============================================================
fin_enkf = xr.open_mfdataset( FDIR_ENKF + "out.*.nc", combine="by_coords",)
time_enkf = fin_enkf.time.sel( time=slice(TSTR_ENKF, TEND_ENKF))
Xens = fin_enkf.X.sel( time=slice(TSTR_ENKF, TEND_ENKF))
Yens = fin_enkf.Y.sel( time=slice(TSTR_ENKF, TEND_ENKF))
Zens = fin_enkf.Z.sel( time=slice(TSTR_ENKF, TEND_ENKF))


# ============================================================
# Identify ensemble dimension
# ============================================================
if "ens" in Xens.dims:
    ensemble_dim = "ens"

elif "ensemble" in Xens.dims:
    ensemble_dim = "ensemble"

elif "member" in Xens.dims:
    ensemble_dim = "member"

else:
    raise ValueError(
        "Ensemble dimension was not found.\n"
        f"Available dimensions: {Xens.dims}"
    )


# Print dimensions for verification
print("Ensemble dimension:", ensemble_dim)
print("Xens dimensions   :", Xens.dims)
print("Xens shape        :", Xens.shape)
print("Members           :", Xens[ensemble_dim].values,)


# ============================================================
# Calculate ensemble mean
# ============================================================
Xmean = Xens.mean(dim=ensemble_dim)
Ymean = Yens.mean(dim=ensemble_dim)
Zmean = Zens.mean(dim=ensemble_dim)


# ============================================================
# Calculate ensemble spread
# ============================================================
Xstd = Xens.std(dim=ensemble_dim)
Ystd = Yens.std(dim=ensemble_dim)
Zstd = Zens.std(dim=ensemble_dim)


# ============================================================
# Calculate RMSE of the ensemble mean
# ============================================================
# Select the evaluation period
Xctl_rmse = fin_ctl.X.sel( time=slice(TSTR_RMSE, TEND_RMSE))
Yctl_rmse = fin_ctl.Y.sel( time=slice(TSTR_RMSE, TEND_RMSE))
Zctl_rmse = fin_ctl.Z.sel( time=slice(TSTR_RMSE, TEND_RMSE))
Xmean_rmse = Xmean.sel( time=slice(TSTR_RMSE, TEND_RMSE))
Ymean_rmse = Ymean.sel( time=slice(TSTR_RMSE, TEND_RMSE))
Zmean_rmse = Zmean.sel( time=slice(TSTR_RMSE, TEND_RMSE))


# Align the CTL and EnKF time coordinates
Xctl_rmse, Xmean_rmse = xr.align( Xctl_rmse, Xmean_rmse, join="inner",)
Yctl_rmse, Ymean_rmse = xr.align( Yctl_rmse, Ymean_rmse, join="inner",)
Zctl_rmse, Zmean_rmse = xr.align( Zctl_rmse, Zmean_rmse, join="inner",)

# Calculate time-mean RMSE
RMSE_X = np.sqrt( ((Xmean_rmse - Xctl_rmse) ** 2).mean(dim="time")).compute().item()
RMSE_Y = np.sqrt( ((Ymean_rmse - Yctl_rmse) ** 2).mean(dim="time")).compute().item()
RMSE_Z = np.sqrt( ((Zmean_rmse - Zctl_rmse) ** 2).mean(dim="time")).compute().item()

# Print RMSE values
print("")
print("--------------------------------")
print("EnKF ensemble-mean RMSE")
print("--------------------------------")
print(f"Evaluation period: {TSTR_RMSE}–{TEND_RMSE}")
print(f"RMSE X = {RMSE_X:.4f}")
print(f"RMSE Y = {RMSE_Y:.4f}")
print(f"RMSE Z = {RMSE_Z:.4f}")
print("--------------------------------")


# ============================================================
# Plot Lorenz CTL and EnKF simulations
# ============================================================
fig, ax = plt.subplots( 3, 1, figsize=(9, 7), sharex=True,)


# ============================================================
# X
# ============================================================
ax[0].plot( time_ctl, Xctl, color="black", linewidth=2.0, label="CTL", zorder=4,)

for imem, member in enumerate(Xens[ensemble_dim].values):

    label = "EnKF members" if imem == 0 else None

    ax[0].plot( time_enkf, Xens.sel({ensemble_dim: member}), color="C0", linewidth=0.5, alpha=0.5, label=label, zorder=1,)

ax[0].plot( time_enkf, Xmean, color="C1", linewidth=2.0, label="EnKF mean", zorder=5,)

ax[0].set_ylabel("X")
ax[0].set_title("Control Simulation and Ensemble Kalman Filter")

ax[0].text( 0.98, 0.92, f"RMSE = {RMSE_X:.3f}", transform=ax[0].transAxes, horizontalalignment="right", verticalalignment="top", fontsize=10,)
ax[0].legend( loc="best", fontsize=8,)


# ============================================================
# Y
# ============================================================
ax[1].plot( time_ctl, Yctl, color="black", linewidth=2.0, label="CTL", zorder=4,)

for member in Yens[ensemble_dim].values:

    ax[1].plot( time_enkf, Yens.sel({ensemble_dim: member}), color="C0", linewidth=0.5, alpha=0.5, zorder=1,)

ax[1].plot( time_enkf, Ymean, color="C1", linewidth=2.0, label="EnKF mean", zorder=5,)

ax[1].set_ylabel("Y")

ax[1].text( 0.98, 0.92, f"RMSE = {RMSE_Y:.3f}", transform=ax[1].transAxes, horizontalalignment="right", verticalalignment="top", fontsize=10,)


# ============================================================
# Z
# ============================================================
ax[2].plot( time_ctl, Zctl, color="black", linewidth=2.0, label="CTL", zorder=4,)

for member in Zens[ensemble_dim].values:

    ax[2].plot( time_enkf, Zens.sel({ensemble_dim: member}), color="C0", linewidth=0.5, alpha=0.5, zorder=1,)

ax[2].plot( time_enkf, Zmean, color="C1", linewidth=2.0, label="EnKF mean", zorder=5,)

ax[2].set_ylabel("Z")
ax[2].set_xlabel("Time")

ax[2].text( 0.98, 0.92, f"RMSE = {RMSE_Z:.3f}", transform=ax[2].transAxes, horizontalalignment="right", verticalalignment="top", fontsize=10,)


# ============================================================
# Common plot settings
# ============================================================
for a in ax:

    a.set_xlim( TSTR_CTL, TEND_CTL,)

    # First EnKF analysis time
    a.axvline( TSTR_ENKF, color="gray", linestyle="--", linewidth=1.0,)

    # Beginning of the RMSE evaluation period
    a.axvline( TSTR_RMSE, color="gray", linestyle=":", linewidth=1.0,)

    a.grid(True)


plt.tight_layout()

plt.savefig( outfile_png, dpi=150,)

plt.show()
plt.close()

print("Figure saved as:", outfile_png)


# ============================================================
# Close files
# ============================================================
fin_ctl.close()
fin_enkf.close()
