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
# Data-assimilation settings
# ============================================================
OBSFILE = "%OBSFILE"

WX = %WX
WY = %WY
WZ = %WZ


# ============================================================
# Incremental Analysis Update (IAU)
# ============================================================
IAU_WINDOW = 0.10
NIAU = int( round(IAU_WINDOW / DT))
NGUESS = int(round(0.5 * IAU_WINDOW / DT))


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
# Read observations
# ============================================================
if not os.path.exists(OBSFILE):
    raise FileNotFoundError( f"Observation file was not found: {OBSFILE}")

fin_obs = xr.open_dataset(OBSFILE)

time_obs = fin_obs.time
Xobs = fin_obs.Xobs
Yobs = fin_obs.Yobs
Zobs = fin_obs.Zobs


# ============================================================
# Find the first observation after the initial time
# ============================================================
iobs = 1

while ( iobs < time_obs.size and float(time_obs[iobs]) <= float(TSTR)):
    iobs += 1


print(" == Read observations ==")
print(" Observation file :", OBSFILE)
print(" IAU window       :", IAU_WINDOW)
print(" IAU steps        :", NIAU)

if iobs < time_obs.size:
    print( " First assimilated observation time :", float(time_obs[iobs]),)
else:
    print( " No observations are available after TSTR.")


# ============================================================
# Initialize IAU tendencies
# ============================================================
Fx_iau = 0.0
Fy_iau = 0.0
Fz_iau = 0.0

iau_steps_remaining = 0


# Analysis targets used for diagnostic output
Xa_target = np.nan
Ya_target = np.nan
Za_target = np.nan


# ============================================================
# Time integration
# ============================================================
NT = int( round(TSTEP / DT))

os.makedirs( ODIR, exist_ok=True,)
os.makedirs( RDIR, exist_ok=True,)

print(" == Run the Lorenz climate model ==")
print(" DEBUG_OUTPUT =", DEBUG_OUTPUT)


for it in range(TSTR, TEND, TSTEP):

    time = ( np.float64(it) + DT * np.arange(NT))

    print("")
    print(" time =", time[0])

    # --------------------------------------------------------
    # Initial condition / restart
    # --------------------------------------------------------
    if REST:

        rin = RFILE.replace( "dddd", f"{it:04d}",)

        restart_path = RDIR + rin

        if not os.path.exists(restart_path):
            raise FileNotFoundError( f"Restart file was not found: " f"{restart_path}")

        fin = xr.open_dataset( restart_path)

        Xint = fin.Xint.load()
        Yint = fin.Yint.load()
        Zint = fin.Zint.load()

        Xext = fin.Xext.load()
        Yext = fin.Yext.load()
        Zext = fin.Zext.load()

        fin.close()

    else:

        Xint = xr.DataArray( [0.0], dims=["time"], coords={ "time": [time[0]] },)
        Yint = xr.DataArray( [10.0], dims=["time"], coords={ "time": [time[0]] },)
        Zint = xr.DataArray( [0.0], dims=["time"], coords={ "time": [time[0]] },)

        Xext = xr.DataArray( [0.0], dims=["time"], coords={ "time": [time[0]] },)
        Yext = xr.DataArray( [0.0], dims=["time"], coords={ "time": [time[0]] },)
        Zext = xr.DataArray( [0.0], dims=["time"], coords={ "time": [time[0]] },)

    # --------------------------------------------------------
    # Output arrays
    # --------------------------------------------------------
    Xout = xr.DataArray( np.zeros(NT), dims=["time"], coords={ "time": time },)
    Yout = xr.DataArray( np.zeros(NT), dims=["time"], coords={ "time": time },)
    Zout = xr.DataArray( np.zeros(NT), dims=["time"], coords={ "time": time },)

    if DEBUG_OUTPUT:

        Xint_out = xr.DataArray( np.zeros(NT), dims=["time"], coords={ "time": time },)
        Yint_out = xr.DataArray( np.zeros(NT), dims=["time"], coords={ "time": time },)
        Zint_out = xr.DataArray( np.zeros(NT), dims=["time"], coords={ "time": time },)

        Xext_out = xr.DataArray( np.zeros(NT), dims=["time"], coords={ "time": time },)
        Yext_out = xr.DataArray( np.zeros(NT), dims=["time"], coords={ "time": time },)
        Zext_out = xr.DataArray( np.zeros(NT), dims=["time"], coords={ "time": time },)

    # --------------------------------------------------------
    # Model integration
    # --------------------------------------------------------
    for i in range(NT):

        current_time = float( time[i])

        # Optional detailed diagnostic output
        # print( #     f"time={current_time:.2f}, " #     f"Xint={float(Xint.values[0]):10.4f}" # )

        # ----------------------------------------------------
        # Start the IAU window before the observation time
        # ----------------------------------------------------
        if iobs < time_obs.size:

            observation_time = float( time_obs[iobs])
            iau_start_time = ( observation_time - 0.5*IAU_WINDOW)

            if np.isclose( current_time, iau_start_time, atol=DT / 2.0,):

                # --------------------------------------------
                # Temporary background forecast
                #
                # Integrate from the beginning of the IAU
                # window to the observation time.
                # --------------------------------------------
                Xg = float( Xint.values[0])
                Yg = float( Yint.values[0])
                Zg = float( Zint.values[0])

                forecast_time = current_time

                print("")
                print( f"Temporary forecast: " f"{forecast_time:.2f} -> " f"{observation_time:.2f}")

                for ig in range(NGUESS):

                    dXgdt, dYgdt, dZgdt = ( internal_tendency( Xg, Yg, Zg,))
                    Xg = ( Xg + DT * dXgdt)
                    Yg = ( Yg + DT * dYgdt)
                    Zg = ( Zg + DT * dZgdt)

                    forecast_time += DT

                    # Optional detailed first-guess output
                    # print(      f"   t={forecast_time:.2f}, "      f"Xg={Xg:10.4f}"  )

                # --------------------------------------------
                # Confirm temporary-forecast end time
                # --------------------------------------------
                if not np.isclose( forecast_time, observation_time, atol=DT / 2.0,):
                    raise ValueError(
                        f"Temporary forecast ended at "
                        f"{forecast_time:.4f}, but the "
                        f"observation time is "
                        f"{observation_time:.4f}."
                    )

                # --------------------------------------------
                # Convert observations to scalar values
                # --------------------------------------------
                Xobs_value = float( Xobs[iobs].values)
                Yobs_value = float( Yobs[iobs].values)
                Zobs_value = float( Zobs[iobs].values)

                # --------------------------------------------
                # Analysis increments at observation time
                # --------------------------------------------
                dXa = WX * ( Xobs_value - Xg) 
                dYa = WY * ( Yobs_value - Yg) 
                dZa = WZ * ( Zobs_value - Zg) 

                # --------------------------------------------
                # Instantaneous-analysis targets
                #
                # These are used only for diagnostics.
                # --------------------------------------------
                Xa_target = ( Xg + dXa)
                Ya_target = ( Yg + dYa)
                Za_target = ( Zg + dZa)

                # --------------------------------------------
                # Convert increments to IAU tendencies
                # --------------------------------------------
                Fx_iau = ( dXa /float(NIAU))
                Fy_iau = ( dYa / float(NIAU))
                Fz_iau = ( dZa /  float(NIAU))

                iau_steps_remaining = NIAU

                print( f"Start IAU: " f"{current_time:.2f} to " f"{observation_time:.2f}")
                print( f"   Xg     = {Xg:10.4f}, " f"Xobs = {Xobs_value:10.4f}")
                print( f"   dXa    = {dXa:10.4f}, " f"Xa   = {Xa_target:10.4f}")
                print( f"   Yg     = {Yg:10.4f}, " f"Yobs = {Yobs_value:10.4f}")
                print( f"   dYa    = {dYa:10.4f}, " f"Ya   = {Ya_target:10.4f}")
                print( f"   Zg     = {Zg:10.4f}, " f"Zobs = {Zobs_value:10.4f}")
                print( f"   dZa    = {dZa:10.4f}, " f"Za   = {Za_target:10.4f}")

                iobs += 1

        # ----------------------------------------------------
        # Save current total climate state
        # ----------------------------------------------------
        Xout[i] = ( Xint[0] + Xext[0])
        Yout[i] = ( Yint[0] + Yext[0])
        Zout[i] = ( Zint[0] + Zext[0])

        if DEBUG_OUTPUT:

            Xint_out[i] = Xint[0]
            Yint_out[i] = Yint[0]
            Zint_out[i] = Zint[0]

            Xext_out[i] = Xext[0]
            Yext_out[i] = Yext[0]
            Zext_out[i] = Zext[0]

        # ----------------------------------------------------
        # Internal model tendency
        # ----------------------------------------------------
        dXdt, dYdt, dZdt = ( internal_tendency( Xint, Yint, Zint,))

        # ----------------------------------------------------
        # External forcing tendency
        # ----------------------------------------------------
        Fx, Fy, Fz = ( external_forcing_tendency( current_time))

        # ----------------------------------------------------
        # Apply model and IAU tendencies
        # ----------------------------------------------------
        if iau_steps_remaining > 0:

            Xint = Xint + DT *  dXdt + Fx_iau 
            Yint = Yint + DT *  dYdt + Fy_iau 
            Zint = Zint + DT *  dZdt + Fz_iau 

            iau_steps_remaining -= 1

            # --------------------------------------------
            # End the IAU forcing at observation time
            # --------------------------------------------
            if iau_steps_remaining == 0:

                iau_end_time = observation_time + 0.5 * IAU_WINDOW

                print( f"End IAU: " f"time={iau_end_time:.2f}")

                print( f"   Xiau = " f"{float(Xint.values[0]):10.4f}, " f"Xa target = " f"{Xa_target:10.4f}")
                print( f"   Yiau = " f"{float(Yint.values[0]):10.4f}, " f"Ya target = " f"{Ya_target:10.4f}")
                print( f"   Ziau = " f"{float(Zint.values[0]):10.4f}, " f"Za target = " f"{Za_target:10.4f}")

                Fx_iau = 0.0
                Fy_iau = 0.0
                Fz_iau = 0.0

        else:

            Xint = ( Xint + DT * dXdt)
            Yint = ( Yint + DT * dYdt)
            Zint = ( Zint + DT * dZdt)

        # ----------------------------------------------------
        # External forcing update
        # ----------------------------------------------------
        Xext = ( Xext + DT * Fx)
        Yext = ( Yext + DT * Fy)
        Zext = ( Zext + DT * Fz)

    # --------------------------------------------------------
    # End time of the current output interval
    # --------------------------------------------------------
    etime = ( time[-1] + DT)

    Xint = Xint.assign_coords( time=[etime])
    Yint = Yint.assign_coords( time=[etime])
    Zint = Zint.assign_coords( time=[etime])

    Xext = Xext.assign_coords( time=[etime])
    Yext = Yext.assign_coords( time=[etime])
    Zext = Zext.assign_coords( time=[etime])

    # --------------------------------------------------------
    # Model output
    # --------------------------------------------------------
    fout = OUTPUTF.replace( "dddd", f"{it:04d}",)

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

    dsout.to_netcdf( ODIR + fout)

    dsout.close()

    # --------------------------------------------------------
    # Restart output
    # --------------------------------------------------------
    rout = RFILE.replace( "dddd", f"{int(round(etime)):04d}",)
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

    dsrest.to_netcdf( RDIR + rout)

    dsrest.close()

    REST = True


# ============================================================
# Close observation dataset
# ============================================================
fin_obs.close()

print("")
print(" == IAU analysis completed ==")
