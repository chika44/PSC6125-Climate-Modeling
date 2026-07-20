# ============================================================
# ACC of X for individual ensemble members
#
# Control simulation:
#   ../CTL/out/
#
# Ensemble hindcast experiments:
#   ../HINDCAST/0055/C00/out/
#   ../HINDCAST/0055/P01/out/
#   ../HINDCAST/0055/M01/out/
#   ...
#
# Forecast data structure:
#   Xens(ensemble, initial, lead)
#
# Five panels show lead times:
#   0, 1, 2, 3, and 4
#
# ACC is calculated using C00 only.
# ============================================================

import os

import numpy as np
import xarray as xr
import matplotlib.pyplot as plt


# ============================================================
# Figure settings
# ============================================================

script_name = os.path.splitext(
    os.path.basename(__file__)
)[0]

outfile_png = script_name + ".png"

# Control simulation period shown in the figure
TSTR_CTL = 50
TEND_CTL = 95

# Axis limits
YLIM_X = (-25.0, 25.0)

# Forecast lead times
LEAD_TIMES = [0, 1, 2, 3, 4]


# ============================================================
# Model output directories
# ============================================================

FDIR_CTL = "../CTL/out/"

FDIR_HINDCAST = (
    "../HINDCAST/dddd/member/out/"
)


# ============================================================
# Hindcast initialization times
# ============================================================

HINDCAST_INITIALS = [
    "0055",
    "0060",
    "0065",
    "0070",
    "0075",
    "0080",
    "0085",
    "0090",
]


# ============================================================
# Ensemble members
# ============================================================

ENSEMBLE_MEMBERS = [
    "C00",
    "P01",
    "M01",
]

# Fixed colors for individual members
ENSEMBLE_COLORS = {
    "C00": "C1",
    "P01": "C2",
    "M01": "C3",
}


# ============================================================
# Read control simulation
# ============================================================

fin_ctl = xr.open_mfdataset(
    FDIR_CTL + "out.*.nc",
    combine="by_coords",
)

time_ctl = fin_ctl.time.sel(
    time=slice(TSTR_CTL, TEND_CTL)
)

Xctl = fin_ctl.X.sel(
    time=slice(TSTR_CTL, TEND_CTL)
)


# ============================================================
# Dimensions
# ============================================================

NENS = len(ENSEMBLE_MEMBERS)
NINITIAL = len(HINDCAST_INITIALS)
NLEAD = len(LEAD_TIMES)


# ============================================================
# Arrays for forecast verification
# ============================================================

# True state:
#   Xtrue(initial, lead)
Xtrue = np.zeros(
    (NINITIAL, NLEAD)
)

# Ensemble forecasts:
#   Xens(ensemble, initial, lead)
Xens = np.zeros(
    (NENS, NINITIAL, NLEAD)
)


# ============================================================
# Read ensemble hindcast experiments
# ============================================================

for iinitial in range(NINITIAL):

    initial_name = HINDCAST_INITIALS[iinitial]

    initial_time = float(
        int(initial_name)
    )

    for iens in range(NENS):

        member = ENSEMBLE_MEMBERS[iens]

        fdir = FDIR_HINDCAST.replace(
            "dddd",
            initial_name,
        ).replace(
            "member",
            member,
        )

        fin_ens = xr.open_mfdataset(
            fdir + "out.*.nc",
            combine="by_coords",
        )

        Xprd = fin_ens.X

        for ilead in range(NLEAD):

            lead_time = LEAD_TIMES[ilead]

            verification_time = (
                initial_time + lead_time
            )

            # Ensemble forecast state
            forecast_value = float(
                Xprd.sel(
                    time=verification_time
                )
            )

            Xens[
                iens,
                iinitial,
                ilead,
            ] = forecast_value

            # The true state is identical for all members,
            # so read it only once.
            if iens == 0:

                true_value = float(
                    Xctl.sel(
                        time=verification_time
                    )
                )

                Xtrue[
                    iinitial,
                    ilead,
                ] = true_value

        fin_ens.close()


# ============================================================
# Print dimensions for verification
# ============================================================

print("========================================")
print("Ensemble Forecast Data")
print("========================================")
print("Xens shape :", Xens.shape)
print(
    "Dimensions : "
    "(ensemble, initial, lead)"
)
print(
    "Members    :",
    ENSEMBLE_MEMBERS,
)
print(
    "Initials   :",
    HINDCAST_INITIALS,
)
print(
    "Lead times :",
    LEAD_TIMES,
)


# ============================================================
# Create the figure
# ============================================================

fig, ax = plt.subplots(
    NLEAD,
    1,
    figsize=(10, 12),
    sharex=True,
)

fig.suptitle(
    figure_title,
    fontsize=14,
)


# ============================================================
# Plot control simulation in all panels
# ============================================================

for ilead in range(NLEAD):

    ax[ilead].plot(
        time_ctl,
        Xctl,
        color="0.5",
        linewidth=2.0,
        label=( "CTL" if ilead == 0 else None),
    )

    ax[ilead].set_ylabel("X")
    ax[ilead].set_ylim(YLIM_X)
    ax[ilead].set_xlim(
        TSTR_CTL,
        TEND_CTL,
    )
    ax[ilead].grid(True)

    ax[ilead].annotate(
        (
            f"Lead time = "
            f"{LEAD_TIMES[ilead]}"
        ),
        xy=(0.02, 0.82),
        xycoords="axes fraction",
        backgroundcolor="white",
        fontsize=9,
    )

ax[-1].set_xlabel("Model time")


# ============================================================
# Plot true states
# ============================================================

for iinitial in range(NINITIAL):

    initial_time = float(
        int(HINDCAST_INITIALS[iinitial])
    )

    for ilead in range(NLEAD):

        verification_time = (
            initial_time
            + LEAD_TIMES[ilead]
        )

        if (
            iinitial == 0
            and ilead == 0
        ):
            true_label = "True state"
        else:
            true_label = None

        ax[ilead].plot(
            verification_time,
            Xtrue[
                iinitial,
                ilead,
            ],
            marker="o",
            markersize=6,
            color="black",
            markeredgecolor="black",
            linestyle="None",
            label=true_label,
        )


# ============================================================
# Plot individual ensemble members
# ============================================================

for iinitial in range(NINITIAL):

    initial_time = float(
        int(HINDCAST_INITIALS[iinitial])
    )

    for ilead in range(NLEAD):

        verification_time = (
            initial_time
            + LEAD_TIMES[ilead]
        )

        for iens in range(NENS):

            member = ENSEMBLE_MEMBERS[iens]
            color = ENSEMBLE_COLORS[member]

            if (
                iinitial == 0
                and ilead == 0
            ):
                member_label = member
            else:
                member_label = None

            ax[ilead].plot(
                verification_time,
                Xens[
                    iens,
                    iinitial,
                    ilead,
                ],
                marker="x",
                markersize=7,
                markeredgewidth=2.0,
                color=color,
                linestyle="None",
                label=member_label,
            )


# ============================================================
# Calculate ACC for C00
# ============================================================

ACC = np.zeros(NLEAD)

# Find the index of C00
iens_c00 = ENSEMBLE_MEMBERS.index("C00")

print("")
print("========================================")
print("ACC of C00")
print("========================================")

for ilead in range(NLEAD):

    ACC[ilead] = np.corrcoef(
        Xtrue[:, ilead],
        Xens[
            iens_c00,
            :,
            ilead,
        ],
    )[0, 1]

    print(
        f"Lead time = {LEAD_TIMES[ilead]}, "
        f"ACC = {ACC[ilead]:.3f}"
    )

    ax[ilead].annotate(
        f"ACC = {ACC[ilead]:.3f}",
        xy=(0.98, 0.82),
        xycoords="axes fraction",
        horizontalalignment="right",
        backgroundcolor="white",
        fontsize=10,
    )


# ============================================================
# Figure formatting
# ============================================================


figure_title = (
    "Lorenz Model: Individual Ensemble Members"
)

ax[0].legend(
    loc="lower right",
    fontsize=8,
    ncol=2,
)

plt.tight_layout(
    rect=[0.0, 0.0, 1.0, 0.97]
)


# ============================================================
# Save the figure
# ============================================================

plt.savefig(
    outfile_png,
    dpi=150,
    bbox_inches="tight",
)

plt.show()
plt.close()

print("")
print("Figure saved as:", outfile_png)

fin_ctl.close()

