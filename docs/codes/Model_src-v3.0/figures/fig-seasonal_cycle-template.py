import os
import numpy as np
import xarray as xr
#import matplotlib
#matplotlib.use("Agg")
import matplotlib.pyplot as plt


# ============================================================
# Figure settings
# ============================================================
FDIR = "../out/"

TSTR = 60
TEND = 240

PERIOD = 12.0
N_YEAR = 3       # first test with 3 years; later increase this number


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


# ============================================================
# Rearrange into Year x Month
# ============================================================
DT = float(time[1] - time[0])

N_MONTH = int(PERIOD / DT)

n_available = int((TEND - TSTR) / PERIOD)
N_YEAR = min(N_YEAR, n_available)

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


# ============================================================
# Figure
# ============================================================
fig, ax = plt.subplots(3, 1, figsize=(8, 7), sharex=True)

for iyear in range(N_YEAR):

    ax[0].plot(
        month,
        Xyear[iyear, :],
        linewidth=1.0,
        label=f"Year {iyear+1}"
    )

    ax[1].plot(
        month,
        Yyear[iyear, :],
        linewidth=1.0,
        label=f"Year {iyear+1}"
    )

    ax[2].plot(
        month,
        Zyear[iyear, :],
        linewidth=1.0,
        label=f"Year {iyear+1}"
    )

ax[0].set_ylabel("X")
ax[1].set_ylabel("Y")
ax[2].set_ylabel("Z")
ax[2].set_xlabel("Month")

ax[0].set_title("Raw Seasonal Cycles")

for a in ax:
    a.grid(True)
    a.legend(loc="best", fontsize=8)

plt.tight_layout()

script_name = os.path.splitext(os.path.basename(__file__))[0]
outfile_png = script_name + ".png"

plt.savefig(outfile_png, dpi=150)
print("Figure saved as:", outfile_png)

plt.show()

fin.close()

