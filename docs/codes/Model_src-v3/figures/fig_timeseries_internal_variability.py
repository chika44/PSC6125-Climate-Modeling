import os
import numpy as np
import xarray as xr
import matplotlib.pyplot as plt


# ============================================================
# Figure settings
# ============================================================
script_name = os.path.splitext(os.path.basename(__file__))[0]

outfile_png = script_name + ".png"

FDIR = "../out/"
TSTR = 60
TEND = 240

PERIOD = 12.0
N_YEAR = 15 

n_available = int((TEND - TSTR) / PERIOD)

if N_YEAR > n_available:
    raise ValueError(
        f"N_YEAR ({N_YEAR}) exceeds the available number of years ({n_available}). "
        "Please reduce N_YEAR or increase TEND."
    )

# ============================================================
# Read model output
# ============================================================
fin = xr.open_mfdataset(
    FDIR + "out.*.nc",
    combine="by_coords"
)

time = fin.time.sel(time=slice(TSTR, TEND))

X = fin.X.sel(time=slice(TSTR, TEND))
Y = fin.Y.sel(time=slice(TSTR, TEND))
Z = fin.Z.sel(time=slice(TSTR, TEND))

Xint = fin.Xint.sel(time=slice(TSTR, TEND))
Yint = fin.Yint.sel(time=slice(TSTR, TEND))
Zint = fin.Zint.sel(time=slice(TSTR, TEND))

DT = float(time[1] - time[0])
N_MONTH = int(PERIOD / DT)
month = np.arange(N_MONTH) * DT

Xyear = np.zeros((N_YEAR, N_MONTH))
Yyear = np.zeros((N_YEAR, N_MONTH))
Zyear = np.zeros((N_YEAR, N_MONTH))

for iyear in range(N_YEAR):

    t0 = TSTR + iyear * PERIOD
    t1 = t0 + PERIOD

    Xplot = X.sel(time=slice(t0, t1 - 0.5 * DT))
    Yplot = Y.sel(time=slice(t0, t1 - 0.5 * DT))
    Zplot = Z.sel(time=slice(t0, t1 - 0.5 * DT))

    Xyear[iyear, :] = Xplot.values
    Yyear[iyear, :] = Yplot.values
    Zyear[iyear, :] = Zplot.values


Xclm = np.mean(Xyear, axis=0)
Yclm = np.mean(Yyear, axis=0)
Zclm = np.mean(Zyear, axis=0)

Xanom = Xyear - Xclm[None, :]
Yanom = Yyear - Yclm[None, :]
Zanom = Zyear - Zclm[None, :]

Xanom_ts = Xanom.reshape(N_YEAR * N_MONTH)
Yanom_ts = Yanom.reshape(N_YEAR * N_MONTH)
Zanom_ts = Zanom.reshape(N_YEAR * N_MONTH)

time_anom = time.values[:N_YEAR * N_MONTH]

Xint_ts = Xint.values[:N_YEAR * N_MONTH]
Yint_ts = Yint.values[:N_YEAR * N_MONTH]
Zint_ts = Zint.values[:N_YEAR * N_MONTH]

Xint_ts = Xint_ts - np.mean(Xint_ts)
Yint_ts = Yint_ts - np.mean(Yint_ts)
Zint_ts = Zint_ts - np.mean(Zint_ts)

rmseX = np.sqrt(np.mean((Xanom_ts - Xint_ts)**2))
rmseY = np.sqrt(np.mean((Yanom_ts - Yint_ts)**2))
rmseZ = np.sqrt(np.mean((Zanom_ts - Zint_ts)**2))



# ============================================================
# Plot total climate state
# ============================================================
fig, ax = plt.subplots(3, 1, figsize=(9, 7), sharex=True)

ax[0].plot( time_anom, Xanom_ts, color="C0", linewidth=1.0, label="Estimated")
ax[0].plot( time_anom, Xint_ts, color="k", linestyle="--", linewidth=1.0, label="True State")
ax[0].set_ylabel("X")
ax[0].set_title("Lorenz Climate Model")

ax[1].plot( time_anom, Yanom_ts, color="C0", linewidth=1.0, label="Estimated")
ax[1].plot( time_anom, Yint_ts, color="k", linestyle="--", linewidth=1.0, label="True State")
ax[1].set_ylabel("Y")

ax[2].plot( time_anom, Zanom_ts, color="C0", linewidth=1.0, label="Estimated")
ax[2].plot( time_anom, Zint_ts, color="k", linestyle="--", linewidth=1.0, label="True State")
ax[2].set_ylabel("Z")
ax[2].set_xlabel("Time")

ax[0].text(
    0.02, 0.88,
    f"N_YEAR = {N_YEAR}\nRMSE = {rmseX:.2f}",
    transform=ax[0].transAxes,
    bbox=dict(facecolor="white", edgecolor="none", alpha=0.8)
)

ax[1].text(
    0.02, 0.88,
    f"N_YEAR = {N_YEAR}\nRMSE = {rmseY:.2f}",
    transform=ax[1].transAxes,
    bbox=dict(facecolor="white", edgecolor="none", alpha=0.8)
)

ax[2].text(
    0.02, 0.88,
    f"N_YEAR = {N_YEAR}\nRMSE = {rmseZ:.2f}",
    transform=ax[2].transAxes,
    bbox=dict(facecolor="white", edgecolor="none", alpha=0.8)
)

for a in ax:
    a.grid(True)

plt.tight_layout()
plt.savefig(outfile_png, dpi=150)
plt.close()

print("Figure saved as:", outfile_png)

fin.close()
