# ConfigBuilder – Nokoué Configuration Generation

This directory contains scripts for generating SYMPHONIE model configurations for the Nokoué lagoon.

The configuration generation relies on the `Model-Configbuilder` framework and the Nokoué-specific provider `S26Nokoue`.

The generated configuration includes the model grid, MPI domain decomposition, atmospheric and oceanic forcing datasets, tidal forcing, river discharge and optional tracer release settings.

## Table of Contents

- [Overview](#overview)
- [Requirements](#requirements)
- [Script overview](#script-overview)
- [Generate a SYMPHONIE configuration](#generate-a-symphonie-configuration)
  - [Command-line arguments](#command-line-arguments)
  - [Input files and directories](#input-files-and-directories)
  - [Tracer release configuration](#tracer-release-configuration)
  - [Examples](#examples)
- [Docker execution](#docker-execution)
- [Singularity execution](#singularity-execution)
- [Output structure](#output-structure)
- [Notes](#notes)

## Overview

The `generate_config.py` script generates a complete SYMPHONIE configuration for the Nokoué modelling system.

It uses the `S26Nokoue` configuration provider, which defines the model-specific configuration and prepares the input files required to run a SYMPHONIE simulation.

The generated configuration includes:

- Model grid and geographical coordinates.
- Bathymetry.
- MPI domain decomposition and hole definitions.
- Optional Acadjas mask.
- Meteorological forcing.
- Ocean boundary forcing.
- Tidal forcing.
- River discharge forcing.
- Optional Eulerian tracer release configuration.

## Requirements

The execution environment requires:

- Python 3.12 or later.
- `model-configbuilder`.
- `model-configbuilder-providers-symphonie` that is only available through the private SNALE GitHub repositoryies.
- Access to all required input datasets and forcing files.

The recommended execution environment is the SCOAST Nokoué Docker image.

## Script overview

| Script | Description | Main output |
|---|---|---|
| `generate_config.py` | Generate a SYMPHONIE configuration for the Nokoué lagoon | Configuration directory |

## Generate a SYMPHONIE configuration

**Script:** `generate_config.py`

Generates a SYMPHONIE configuration using the Nokoué-specific `S26Nokoue` provider.

The script prepares the configuration from the geographical grid, bathymetry, MPI decomposition, forcing datasets and simulation period.

### Command-line arguments

#### General configuration

| Argument | Required | Default | Description |
|---|---|---|---|
| `-n`, `--config_name` | Yes | – | Name of the configuration |
| `-o`, `--output_folder` | No | `./outputs` | Directory where the configuration will be generated |
| `--start-time` | No | `2017-10-01 00:00:00` | Simulation start datetime |
| `--end-time` | No | `2019-01-01 00:00:00` | Simulation end datetime |

Datetime format:

```text
YYYY-MM-DD HH:MM:SS
```

#### Grid and MPI configuration

| Argument | Required | Default | Description |
|---|---|---|---|
| `--grid_notebook_path` | Yes | – | Absolute path to the grid notebook file |
| `--grid_coordinates_path` | Yes | – | Absolute path to the geographical coordinates file (longitude/latitude) |
| `--grid_bathycote_path` | Yes | – | Absolute path to the grid bathymetry file (`bathycote_in`) |
| `--mpi_domain_path` | Yes | – | Absolute path to the MPI domain decomposition file (`description_domaine.next`) |
| `--mpi_hole_path` | Yes | – | Absolute path to the MPI domain holes file (`description_trous.txt`) |
| `--acadjas_mask_path` | No | `None` | Absolute path to the Acadjas mask file |

#### Forcing datasets

| Argument | Required | Default | Description |
|---|---|---|---|
| `--meteo_forcing_path` | Yes | – | Meteorological forcing directory |
| `--ocean_forcing_path` | Yes | – | Ocean boundary forcing directory |
| `--tide_forcing_path` | Yes | – | Tidal forcing directory (FES2014) |
| `--river_so_discharge_path` | Yes | – | So river discharge file |
| `--river_oueme_discharge_path` | Yes | – | Ouémé river discharge file |
| `--river_djonou_discharge_path` | Yes | – | Djonou river discharge file |

### Input files and directories

The following table summarizes the expected input datasets.

| Input | Description | Typical format                |
|---|---|-------------------------------|
| Grid notebook | SYMPHONIE grid definition | Fortran notebook file         |
| Grid coordinates | Geographical coordinates | NetCDF                        |
| Grid bathymetry | Bathymetric information | IJH                           |
| MPI domain | Parallel domain decomposition | NEXT                          |
| MPI holes | MPI domain hole definitions | TXT                           |
| Acadjas mask | Mangrove/Acadjas geographical mask | DAT                           |
| Meteorological forcing | Atmospheric forcing fields | COPERCINUS files              |
| Ocean forcing | Ocean boundary conditions | ECMWF files                   |
| Tidal forcing | FES2014 tidal fields | FES files |
| River discharge | River discharge time series | DAT                           |

All input paths must be accessible from the execution environment.

The grid, bathymetry and MPI decomposition files must be consistent with the selected SYMPHONIE configuration.

### Tracer release configuration

The script supports the configuration of Eulerian tracer releases.

The following arguments control tracer release scheduling:

| Argument | Required | Default | Description |
|---|---|---|---|
| `--tracers_first_let_out_start_time` | No | `None` | Date of the first tracer release (`YYYY-MM`) |
| `--tracers_let_out_count` | No | `0` | Number of tracer releases |
| `--tracers_let_out_freq` | No | `BMM` | Frequency of tracer releases |

Available tracer release frequencies:

| Value | Description |
|---|---|
| `BOM` | Beginning Of Month |
| `MOM` | Middle Of Month |
| `BMM` | Beginning and Middle of Month |

The first release date is expressed using the following format:

```text
YYYY-MM
```

For example:

```bash
--tracers_first_let_out_start_time 2018-02 \
--tracers_let_out_count 24 \
--tracers_let_out_freq BMM
```

This configures 24 tracer releases, starting in February 2018, with releases at the beginning and middle of each month.

### Examples

#### Generate a standard configuration

Generate a SYMPHONIE configuration named `REF2018-TRACERS`:

```bash
python generate_config.py \
    -n REF2018-TRACERS \
    -o /data/config \
    --start-time "2017-11-01 00:00:00" \
    --end-time "2019-01-01 00:00:00" \
    --grid_notebook_path /data/grid/notebook_grid.f \
    --grid_coordinates_path /data/grid/lonlat_Cotonou_20190211.nc \
    --grid_bathycote_path /data/grid/bathycote_in_CNES_V1.0.ijh \
    --mpi_domain_path /data/grid/description_domaine_507.next \
    --mpi_hole_path /data/grid/description_trous_507.txt \
    --acadjas_mask_path /data/grid/mask_mangrove_cnes.dat \
    --meteo_forcing_path /data/forcings/ecmwf/2016-2019 \
    --ocean_forcing_path /data/forcings/mercator \
    --tide_forcing_path /data/forcings/fes2014 \
    --river_so_discharge_path /data/forcings/rivers/SO_academic_new.dat \
    --river_oueme_discharge_path /data/forcings/rivers/OUEME_academic_new.dat \
    --river_djonou_discharge_path /data/forcings/rivers/DJONOU_academic_new.dat
```

#### Generate a configuration with tracer releases

```bash
python generate_config.py \
    -n REF2018-TRACERS \
    -o /data/config \
    --start-time "2017-11-01 00:00:00" \
    --end-time "2019-01-01 00:00:00" \
    --grid_notebook_path /data/grid/notebook_grid.f \
    --grid_coordinates_path /data/grid/lonlat_Cotonou_20190211.nc \
    --grid_bathycote_path /data/grid/bathycote_in_CNES_V1.0.ijh \
    --mpi_domain_path /data/grid/description_domaine_507.next \
    --mpi_hole_path /data/grid/description_trous_507.txt \
    --acadjas_mask_path /data/grid/mask_mangrove_cnes.dat \
    --meteo_forcing_path /data/forcings/ecmwf/2016-2019 \
    --ocean_forcing_path /data/forcings/mercator \
    --tide_forcing_path /data/forcings/fes2014 \
    --river_so_discharge_path /data/forcings/rivers/SO_academic_new.dat \
    --river_oueme_discharge_path /data/forcings/rivers/OUEME_academic_new.dat \
    --river_djonou_discharge_path /data/forcings/rivers/DJONOU_academic_new.dat \
    --tracers_first_let_out_start_time 2018-02 \
    --tracers_let_out_count 24 \
    --tracers_let_out_freq BMM
```

#### Generate a configuration without an Acadjas mask

The Acadjas mask is optional and can be omitted:

```bash
python generate_config.py \
    -n NOKOUE-BASE \
    -o /data/config \
    --grid_notebook_path /data/grid/notebook_grid.f \
    --grid_coordinates_path /data/grid/lonlat_Cotonou_20190211.nc \
    --grid_bathycote_path /data/grid/bathycote_in_CNES_V1.0.ijh \
    --mpi_domain_path /data/grid/description_domaine_507.next \
    --mpi_hole_path /data/grid/description_trous_507.txt \
    --meteo_forcing_path /data/forcings/ecmwf/2016-2019 \
    --ocean_forcing_path /data/forcings/mercator \
    --tide_forcing_path /data/forcings/fes2014 \
    --river_so_discharge_path /data/forcings/rivers/SO_academic_new.dat \
    --river_oueme_discharge_path /data/forcings/rivers/OUEME_academic_new.dat \
    --river_djonou_discharge_path /data/forcings/rivers/DJONOU_academic_new.dat
```

## Docker execution

The recommended way to generate a configuration is through the SCOAST Nokoué Docker image.

### Mount input and output directories

The following example mounts the grid, forcing and configuration directories inside the container.

```bash
docker run --rm \
    -v /data/grid:/data/grid \
    -v /data/forcings:/data/forcings \
    -v /data/config:/data/config \
    -it scoast-nokoue:1.7 \
    python /app/configbuilder/generate_config.py \
        -n REF2018-TRACERS \
        -o /data/config \
        --start-time "2017-11-01 00:00:00" \
        --end-time "2019-01-01 00:00:00" \
        --grid_notebook_path /data/grid/notebook_grid.f \
        --grid_coordinates_path /data/grid/lonlat_Cotonou_20190211.nc \
        --grid_bathycote_path /data/grid/bathycote_in_CNES_V1.0.ijh \
        --mpi_domain_path /data/grid/description_domaine_507.next \
        --mpi_hole_path /data/grid/description_trous_507.txt \
        --acadjas_mask_path /data/grid/mask_mangrove_cnes.dat \
        --meteo_forcing_path /data/forcings/ecmwf/2016-2019 \
        --ocean_forcing_path /data/forcings/mercator \
        --tide_forcing_path /data/forcings/fes2014 \
        --river_so_discharge_path /data/forcings/rivers/SO_academic_new.dat \
        --river_oueme_discharge_path /data/forcings/rivers/OUEME_academic_new.dat \
        --river_djonou_discharge_path /data/forcings/rivers/DJONOU_academic_new.dat \
        --tracers_first_let_out_start_time 2018-02 \
        --tracers_let_out_count 24 \
        --tracers_let_out_freq BMM
```

The `-v` option maps directories from the host machine into the container.

This ensures that the input datasets are accessible and that the generated configuration is stored directly on the host filesystem.

## Singularity execution

The configuration can also be generated using the Singularity image available on TREX.

Example:

```bash
singularity exec \
    --bind /data/grid \
    --bind /data/forcings \
    --bind /data/config \
    scoast-nokoue-v1.7.sif \
    python /app/configbuilder/generate_config.py \
        -n REF2018-TRACERS \
        -o /data/config \
        --grid_notebook_path /data/grid/notebook_grid.f \
        --grid_coordinates_path /data/grid/lonlat_Cotonou_20190211.nc \
        --grid_bathycote_path /data/grid/bathycote_in_CNES_V1.0.ijh \
        --mpi_domain_path /data/grid/description_domaine_507.next \
        --mpi_hole_path /data/grid/description_trous_507.txt \
        --meteo_forcing_path /data/forcings/ecmwf/2016-2019 \
        --ocean_forcing_path /data/forcings/mercator \
        --tide_forcing_path /data/forcings/fes2014 \
        --river_so_discharge_path /data/forcings/rivers/SO_academic_new.dat \
        --river_oueme_discharge_path /data/forcings/rivers/OUEME_academic_new.dat \
        --river_djonou_discharge_path /data/forcings/rivers/DJONOU_academic_new.dat
```

All input and output directories must be bound to the container.

## Output structure

The generated configuration is stored in the directory specified by `--output_folder`.

The configuration name specified by `--config_name` is used to identify the generated configuration.

The script invokes:

```python
myConfig.generate(only_config=True, overwrite=True)
```

This generates the configuration without launching the SYMPHONIE simulation itself.

The generated configuration can subsequently be used to prepare and execute a SYMPHONIE simulation.

## Notes

- `model-configbuilder-providers-symphonie` package is only available in the private SNALE GitHub repositories.
- All required input paths must be accessible from the execution environment.
- The grid, bathymetry and MPI decomposition files must belong to the same model configuration.
- The Acadjas mask is optional.
- The output directory defaults to `./outputs`.
- The simulation start and end dates can be customized.
- Tracer release configuration is optional.
- The script overwrites an existing configuration when generating it (`overwrite=True`).
- Configuration generation does not launch the SYMPHONIE executable.
- The meteorological, oceanic, tidal and river forcing datasets must cover the requested simulation period.

