import os
import argparse
import numpy as np
import xarray as xr


# ============================================================
# Default settings
# ============================================================
OBSFILE = "../CTL/obs_err25_dt50.nc"

DEFAULT_T_INITIAL = 45
DEFAULT_NENS = 5

RDIR = "./rest/"


# ============================================================
# Command-line arguments
# ============================================================
parser = argparse.ArgumentParser(
    description=(
        "Create an ensemble model restart file using synthetic "
        "observations as the initial condition."
    )
)

parser.add_argument(
    "--t_initial",
    type=int,
    default=DEFAULT_T_INITIAL,
    help=(
        "Ensemble initialization time "
        f"(default: {DEFAULT_T_INITIAL})"
    ),
)

parser.add_argument(
    "--ens",
    type=int,
    default=DEFAULT_NENS,
    help=(
        "Number of ensemble members "
        f"(default: {DEFAULT_NENS})"
    ),
)

parser.add_argument(
    "--seed",
    type=int,
    default=1,
    help="Random seed used to generate ensemble perturbations",
)

parser.add_argument(
    "--amp",
    type=float,
    default=0.0,
    help="Standard deviation of the initial ensemble perturbations",
)

parser.add_argument(
    "--obsfile",
    type=str,
    default=OBSFILE,
    help=f"Observation file (default: {OBSFILE})",
)

args = parser.parse_args()

T_INITIAL = args.t_initial
NENS = args.ens
SEED = args.seed
AMP = args.amp
OBSFILE = args.obsfile

RFILE = f"restart.{T_INITIAL:04d}.nc"


# ============================================================
# Check command-line settings
# ============================================================
if NENS < 2:
    raise ValueError( f"Ensemble size must be at least 2 for EnKF: NENS={NENS}")

if AMP < 0.0:
    raise ValueError( f"Perturbation amplitude must be nonnegative: AMP={AMP}")


# ============================================================
# Create output directory
# ============================================================
os.makedirs(RDIR, exist_ok=True)


# ============================================================
# Read observation file
# ============================================================
if not os.path.exists(OBSFILE):
    raise FileNotFoundError( f"Observation file was not found: {OBSFILE}")

with xr.open_dataset(OBSFILE) as fin:

    available_times = np.asarray(fin.time.values)

    if not np.any( np.isclose( available_times.astype(float), float(T_INITIAL),)):
        raise ValueError(
            f"Initialization time {T_INITIAL} is not available "
            f"in {OBSFILE}.\n"
            f"Available observation times are:\n"
            f"{available_times}"
        )

    obs = fin.sel(time=T_INITIAL)

    Xobs_value = float(obs.Xobs.item())
    Yobs_value = float(obs.Yobs.item())
    Zobs_value = float(obs.Zobs.item())


# ============================================================
# Generate ensemble perturbations
# ============================================================
rng = np.random.default_rng(SEED)

dX = rng.normal( loc=0.0, scale=1.0, size=NENS,)
dY = rng.normal( loc=0.0, scale=1.0, size=NENS,)
dZ = rng.normal( loc=0.0, scale=1.0, size=NENS,)


# ============================================================
# Create ensemble initial states
# ============================================================
Xint_values = Xobs_value + AMP * dX
Yint_values = Yobs_value + AMP * dY
Zint_values = Zobs_value + AMP * dZ

time = np.array( [np.float64(T_INITIAL)], dtype=np.float64,)
ens = np.arange( NENS, dtype=np.int32,)
coords = { "ens": ens, "time": time, }

Xint = xr.DataArray( Xint_values[:, np.newaxis], dims=["ens", "time"], coords=coords,)
Yint = xr.DataArray( Yint_values[:, np.newaxis], dims=["ens", "time"], coords=coords,)
Zint = xr.DataArray( Zint_values[:, np.newaxis], dims=["ens", "time"], coords=coords,)

# ============================================================
# External forcing states
# ============================================================
Xext = xr.DataArray( np.zeros((NENS, 1), dtype=np.float64), dims=["ens", "time"], coords=coords,)
Yext = xr.DataArray( np.zeros((NENS, 1), dtype=np.float64), dims=["ens", "time"], coords=coords,)
Zext = xr.DataArray( np.zeros((NENS, 1), dtype=np.float64), dims=["ens", "time"], coords=coords,)

# ============================================================
# Create restart dataset
# ============================================================
dsout = xr.Dataset(
    {
        "Xint": Xint,
        "Yint": Yint,
        "Zint": Zint,
        "Xext": Xext,
        "Yext": Yext,
        "Zext": Zext,
    },
    attrs={
        "description": (
            "Ensemble model restart file initialized from "
            "synthetic observations"
        ),
        "observation_file": OBSFILE,
        "initial_time": T_INITIAL,
        "ensemble_size": NENS,
        "random_seed": SEED,
        "perturbation_amplitude": AMP,
    },
)


# ============================================================
# Add variable attributes
# ============================================================
dsout["ens"].attrs = { "long_name": "ensemble member", }
dsout["time"].attrs = { "long_name": "model time", }
for varname in ["Xint", "Yint", "Zint"]:
    dsout[varname].attrs = { "long_name": f"internal state variable {varname[0]}", }

for varname in ["Xext", "Yext", "Zext"]:
    dsout[varname].attrs = { "long_name": f"external state variable {varname[0]}", }


# ============================================================
# Save restart file
# ============================================================
outfile = os.path.join(RDIR, RFILE)

dsout.to_netcdf(outfile)

dsout.close()


# ============================================================
# Print summary
# ============================================================
print("----------------------------------------")
print("Create ensemble initial condition")
print("----------------------------------------")
print("Observation file       :", OBSFILE)
print("Initial time           :", T_INITIAL)
print("Ensemble size          :", NENS)
print("Random seed            :", SEED)
print("Perturbation amplitude :", AMP)
print("Restart file           :", outfile)
print("")

print("Observed state")
print(f"Xobs = {Xobs_value:10.4f}")
print(f"Yobs = {Yobs_value:10.4f}")
print(f"Zobs = {Zobs_value:10.4f}")
print("")

print("Ensemble initial states")
print(" mem          X          Y          Z")
print("----------------------------------------")

for n in range(NENS):
    print(
        f"{n:4d} "
        f"{Xint_values[n]:10.4f} "
        f"{Yint_values[n]:10.4f} "
        f"{Zint_values[n]:10.4f}"
    )

print("----------------------------------------")
print("Ensemble mean")
print(
    f"X = {np.mean(Xint_values):10.4f}  "
    f"Y = {np.mean(Yint_values):10.4f}  "
    f"Z = {np.mean(Zint_values):10.4f}"
)

print("Ensemble spread")
print(
    f"X = {np.std(Xint_values, ddof=1):10.4f}  "
    f"Y = {np.std(Yint_values, ddof=1):10.4f}  "
    f"Z = {np.std(Zint_values, ddof=1):10.4f}"
)

