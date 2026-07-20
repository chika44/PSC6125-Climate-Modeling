import os

import numpy as np
import xarray as xr


# ============================================================
# Experiment settings from shell script
# ============================================================
REST = %REST
TSTR = %TSTR
TEND = %TEND
TSTEP = %TSTEP

RDIR = "%RDIR"
RFILE = "%RFILE"
ODIR = "%ODIR"
OUTPUTF = "%OUTPUTF"

DEBUG_OUTPUT = %DEBUG_OUTPUT


# ============================================================
# Global model parameters
# ============================================================
DT = 0.01

SIGMA = 10.0
RHO = 28.0
BETA = 8.0 / 3.0

AMP_X = %AMP_X
AMP_Y = %AMP_Y
AMP_Z = %AMP_Z


# ============================================================
# Ensemble Kalman Filter settings
# ============================================================
OBSFILE = "%OBSFILE"

NENS = %NENS

# Observation-error standard deviations
OBSERR_X = %OBSERR_X
OBSERR_Y = %OBSERR_Y
OBSERR_Z = %OBSERR_Z

# Reproducible perturbed observations
RANDOM_SEED = 1010101


# ============================================================
# Internal tendency: Lorenz model
# ============================================================
def internal_tendency(X, Y, Z):

    dXdt = -SIGMA * X + SIGMA * Y
    dYdt = -X * Z + RHO * X - Y
    dZdt = X * Y - BETA * Z

    return dXdt, dYdt, dZdt


# ============================================================
# External forcing tendency
# ============================================================
def external_forcing_tendency(time):

    # Constant external forcing
    Fx = AMP_X
    Fy = AMP_Y
    Fz = AMP_Z

    # Seasonal-cycle external forcing
    # PERIOD = 12.0
    # OMEGA = 2.0 * np.pi / PERIOD
    # Fx = AMP_X * np.cos(OMEGA * time)
    # Fy = AMP_Y * np.cos(OMEGA * time)
    # Fz = AMP_Z * np.cos(OMEGA * time)

    return Fx, Fy, Fz


# ============================================================
# EnKF analysis update
# ============================================================
def enkf_analysis(xin, yin, zin, xobs, yobs, zobs, rng):
    """Apply a stochastic Ensemble Kalman Filter update."""

    # Convert the forecast ensembles to NumPy arrays
    xg = np.asarray(xin, dtype=float)
    yg = np.asarray(yin, dtype=float)
    zg = np.asarray(zin, dtype=float)

    # Determine the ensemble size
    nens = xg.size

    if yg.size != nens or zg.size != nens:
        raise ValueError("xg, yg, and zg must contain the same number of ensemble members.")

    if nens < 2:
        raise ValueError("The EnKF requires at least two ensemble members.")

    # --------------------------------------------------------
    # Forecast ensemble matrix
    #
    # Rows:    state variables (x, y, z)
    # Columns: ensemble members
    # --------------------------------------------------------

    Xf = np.vstack(
        [
            xg,
            yg,
            zg,
        ]
    )

    # Forecast ensemble mean and anomalies
    Xf_mean = np.mean( Xf, axis=1, keepdims=True,)
    Xf_anom = Xf - Xf_mean

    # Forecast-error covariance
    Pf = ( Xf_anom @ Xf_anom.T / float(nens - 1))

    # Observation-error covariance
    R = np.diag(
        [
            OBSERR_X**2,
            OBSERR_Y**2,
            OBSERR_Z**2,
        ]
    )

    # All three state variables are observed directly:
    # H = identity matrix
    # K = Pf (Pf + R)^-1
    # Solve the linear system rather than explicitly
    # calculating a matrix inverse.
    K = np.linalg.solve( (Pf + R).T, Pf.T,).T

    # Perturbed observations for the stochastic EnKF
    Y = np.array(
        [
            float(xobs),
            float(yobs),
            float(zobs),
        ]
    )[:, np.newaxis]

    obs_perturbations = rng.normal(
        loc=0.0,
        scale=np.array(
            [
                OBSERR_X,
                OBSERR_Y,
                OBSERR_Z,
            ]
        )[:, np.newaxis],
        size=(3, nens),
    )

    # adjust that the mean should be zero
    obs_perturbations -= np.mean( obs_perturbations, axis=1, keepdims=True,)

    Y_ens = Y + obs_perturbations

    # Innovation for each ensemble member
    Dv = Y_ens - Xf

    # Analysis update
    Xa = Xf + K @ Dv

    return Xa[0, :], Xa[1, :], Xa[2, :], Pf, K


# ============================================================
# Read observations
# ============================================================
if not os.path.exists(OBSFILE):
    raise FileNotFoundError( f"Observation file was not found: {OBSFILE}")

fin_obs = xr.open_dataset(OBSFILE)

time_obs = fin_obs.time.load()
Xobs = fin_obs.Xobs.load()
Yobs = fin_obs.Yobs.load()
Zobs = fin_obs.Zobs.load()

fin_obs.close()


# ============================================================
# Find the first observation after the initial time
# ============================================================
iobs = 0

while ( iobs < time_obs.size and float(time_obs[iobs]) <= float(TSTR)):
    iobs += 1


# ============================================================
# Time integration
# ============================================================
NT = int(round(TSTEP / DT))
ENS = np.arange(NENS)

rng = np.random.default_rng(RANDOM_SEED)

os.makedirs(ODIR, exist_ok=True)
os.makedirs(RDIR, exist_ok=True)

print(" == Read observations ==")
print(" Observation file :", OBSFILE)
print(" Number of members:", NENS)
print( " Observation-error standard deviations:", OBSERR_X, OBSERR_Y, OBSERR_Z,)

if iobs < time_obs.size:
    print( " First assimilated observation time:", float(time_obs[iobs]),)
else:
    print(" No observations are available after TSTR.")

print(" == Run the Lorenz EnKF model ==")
print(" DEBUG_OUTPUT =", DEBUG_OUTPUT)


for it in range(TSTR, TEND, TSTEP):

    time = np.float64(it) + DT * np.arange(NT)

    print(" time =", time[0])

    # --------------------------------------------------------
    # Initial condition / restart
    # --------------------------------------------------------
    if REST:

        rin = RFILE.replace( "dddd", f"{it:04d}",)

        restart_path = RDIR + rin

        if not os.path.exists(restart_path):
            raise FileNotFoundError( f"Restart file was not found: {restart_path}")

        fin = xr.open_dataset(restart_path)

        Xint = fin.Xint.load()
        Yint = fin.Yint.load()
        Zint = fin.Zint.load()

        Xext = fin.Xext.load()
        Yext = fin.Yext.load()
        Zext = fin.Zext.load()

        fin.close()

        restart_nens = Xint.sizes.get("ens", 1)

        if restart_nens != NENS:
            raise ValueError( "Restart ensemble size does not match NENS: " f"{restart_nens} != {NENS}")

    else:

        # Random initial ensemble used only when no restart
        # file is supplied.
        Xint = xr.DataArray( rng.uniform(-15.0, 15.0, NENS)[:, np.newaxis], dims=["ens", "time"], coords={ "ens": ENS, "time": [time[0]], },)
        Yint = xr.DataArray( rng.uniform(-15.0, 15.0, NENS)[:, np.newaxis], dims=["ens", "time"], coords={ "ens": ENS, "time": [time[0]], },)
        Zint = xr.DataArray( rng.uniform(20.0, 40.0, NENS)[:, np.newaxis], dims=["ens", "time"], coords={ "ens": ENS, "time": [time[0]], },)

        Xext = xr.DataArray( np.zeros((NENS, 1)), dims=["ens", "time"], coords={ "ens": ENS, "time": [time[0]], },)
        Yext = xr.DataArray( np.zeros((NENS, 1)), dims=["ens", "time"], coords={ "ens": ENS, "time": [time[0]], },)
        Zext = xr.DataArray( np.zeros((NENS, 1)), dims=["ens", "time"], coords={ "ens": ENS, "time": [time[0]], },)

    # --------------------------------------------------------
    # Output arrays
    # --------------------------------------------------------
    Xout = xr.DataArray( np.zeros((NENS, NT)), dims=["ens", "time"], coords={ "ens": ENS, "time": time, },)
    Yout = xr.DataArray( np.zeros((NENS, NT)), dims=["ens", "time"], coords={ "ens": ENS, "time": time, },)
    Zout = xr.DataArray( np.zeros((NENS, NT)), dims=["ens", "time"], coords={ "ens": ENS, "time": time, },)

    if DEBUG_OUTPUT:

        Xint_out = xr.zeros_like(Xout)
        Yint_out = xr.zeros_like(Yout)
        Zint_out = xr.zeros_like(Zout)

        Xext_out = xr.zeros_like(Xout)
        Yext_out = xr.zeros_like(Yout)
        Zext_out = xr.zeros_like(Zout)

    # --------------------------------------------------------
    # Model integration
    # --------------------------------------------------------
    for i in range(NT):

        current_time = float(time[i])

        # Save current total climate state
        Xout[:, i] = Xint[:, 0] + Xext[:, 0]
        Yout[:, i] = Yint[:, 0] + Yext[:, 0]
        Zout[:, i] = Zint[:, 0] + Zext[:, 0]

        if DEBUG_OUTPUT:

            Xint_out[:, i] = Xint[:, 0]
            Yint_out[:, i] = Yint[:, 0]
            Zint_out[:, i] = Zint[:, 0]

            Xext_out[:, i] = Xext[:, 0]
            Yext_out[:, i] = Yext[:, 0]
            Zext_out[:, i] = Zext[:, 0]

        # Internal tendency
        dXdt, dYdt, dZdt = internal_tendency( Xint, Yint, Zint,)

        # External forcing tendency
        Fx, Fy, Fz = external_forcing_tendency( current_time)

        # Forward Euler update
        Xint = Xint + DT * dXdt
        Yint = Yint + DT * dYdt
        Zint = Zint + DT * dZdt

        Xext = Xext + DT * Fx
        Yext = Yext + DT * Fy
        Zext = Zext + DT * Fz

        next_time = current_time + DT

        # ----------------------------------------------------
        # EnKF analysis at the observation time
        # ----------------------------------------------------
        if iobs < time_obs.size:

            observation_time = float(time_obs[iobs])

            if np.isclose( next_time, observation_time, atol=DT / 2.0,):

                # Total forecast state
                Xf = (Xint[:, 0] + Xext[:, 0]).values
                Yf = (Yint[:, 0] + Yext[:, 0]).values
                Zf = (Zint[:, 0] + Zext[:, 0]).values

                Xa, Ya, Za, Pf, K = enkf_analysis( Xf, Yf, Zf, Xobs[iobs], Yobs[iobs], Zobs[iobs], rng,)

                # Preserve the external component and update
                # the internal component so that
                # total analysis = internal + external.
                Xint[:, 0] = Xa - Xext[:, 0].values
                Yint[:, 0] = Ya - Yext[:, 0].values
                Zint[:, 0] = Za - Zext[:, 0].values

                print( f" EnKF analysis at t=" f"{observation_time:.2f}")
                print( "   Forecast mean X = " f"{np.mean(Xf):10.4f}, " "Observation X = " f"{float(Xobs[iobs]):10.4f}, " "Analysis mean X = " f"{np.mean(Xa):10.4f}")
                print( "   Kalman gain diagonal = " f"({K[0, 0]:7.4f}, " f"{K[1, 1]:7.4f}, " f"{K[2, 2]:7.4f})")

                if DEBUG_OUTPUT:
                    print("   Forecast covariance Pf:")
                    print(Pf)
                    print("   Kalman gain K:")
                    print(K)

                iobs += 1

    # --------------------------------------------------------
    # End time of the current output interval
    # --------------------------------------------------------
    etime = time[-1] + DT

    Xint = Xint.assign_coords(time=[etime])
    Yint = Yint.assign_coords(time=[etime])
    Zint = Zint.assign_coords(time=[etime])

    Xext = Xext.assign_coords(time=[etime])
    Yext = Yext.assign_coords(time=[etime])
    Zext = Zext.assign_coords(time=[etime])

    # --------------------------------------------------------
    # Model output
    # --------------------------------------------------------
    fout = OUTPUTF.replace(
        "dddd",
        f"{it:04d}",
    )

    if DEBUG_OUTPUT:

        dsout = xr.Dataset(
            {
                "X": Xout,
                "Y": Yout,
                "Z": Zout,
                "Xint": Xint_out,
                "Yint": Yint_out,
                "Zint": Zint_out,
                "Xext": Xext_out,
                "Yext": Yext_out,
                "Zext": Zext_out,
            }
        )

    else:

        dsout = xr.Dataset(
            {
                "X": Xout,
                "Y": Yout,
                "Z": Zout,
            }
        )

    dsout.attrs["description"] = (
        "Lorenz ensemble forecast with stochastic EnKF"
    )
    dsout.attrs["ensemble_size"] = NENS
    dsout.attrs["observation_file"] = OBSFILE
    dsout.attrs["observation_error_X"] = OBSERR_X
    dsout.attrs["observation_error_Y"] = OBSERR_Y
    dsout.attrs["observation_error_Z"] = OBSERR_Z

    dsout.to_netcdf(ODIR + fout)
    dsout.close()

    # --------------------------------------------------------
    # Restart output
    # --------------------------------------------------------
    rout = RFILE.replace(
        "dddd",
        f"{int(round(etime)):04d}",
    )

    dsrest = xr.Dataset(
        {
            "Xint": Xint,
            "Yint": Yint,
            "Zint": Zint,
            "Xext": Xext,
            "Yext": Yext,
            "Zext": Zext,
        }
    )

    dsrest.attrs["description"] = (
        "Lorenz EnKF ensemble restart file"
    )
    dsrest.attrs["ensemble_size"] = NENS

    dsrest.to_netcdf(RDIR + rout)
    dsrest.close()

    REST = True


print(" == EnKF analysis completed ==")
