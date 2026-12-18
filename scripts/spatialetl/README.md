# SpatialETL – Nokoué Processing Scripts

This directory contains command-line scripts for processing SYMPHONIE model outputs and in-situ observations for the Nokoué lagoon.

The scripts rely on the `SpatialETL` framework and provide tools to:

- Generate land–sea binary masks.
- Convert SYMPHONIE model outputs into Cloud Optimized GeoTIFF (COG).
- Extract model data at in-situ observation locations.
- Interpolate in-situ observations onto spatial grids.
- Compute water residence time from Eulerian tracers and Lagrangian drifters.

## Table of Contents

- [Requirements](#requirements)
- [Execution environment](#execution-environment)
- [Scripts overview](#scripts-overview)
- [1. Generate the land–sea binary mask](#1-generate-the-landsea-binary-mask)
- [2. Convert SYMPHONIE outputs to COG](#2-convert-symphonie-outputs-to-cog)
- [3. Extract SYMPHONIE time series](#3-extract-symphonie-time-series-at-observations)
- [4. Interpolate observations onto spatial grids](#4-interpolate-observations-onto-spatial-grids)
- [5. Compute Eulerian residence time](#5-compute-eulerian-residence-time)
- [6. Compute Lagrangian residence time](#6-compute-lagrangian-residence-time)
- [7. Extract flood-level time series at a location](#7-extract-flood-level-time-series-at-a-location)
- [Docker execution](#docker-execution)
- [Logging and parallel processing](#logging-and-parallel-processing)

## Requirements

The scripts require the SCOAST Nokoué Python environment, including:

- Python 3.12 or later.
- SpatialETL.
- SYMPHONIE data providers.
- GDAL.
- NetCDF4.
- CGAL interpolation dependencies.
- NumPy and the associated scientific Python dependencies.

The recommended execution environment is the Docker image provided with the SCOAST Nokoué project.

## Execution environment

Clone the repository:

```bash
git clone https://github.com/snale-net/scoast-nokoue.git
cd scoast-nokoue
```

The scripts are located in:

```text
scripts/spatialetl/
```

They can be executed directly from this directory:

```bash
python scripts/spatialetl/<script_name>.py --help
```

Input and output paths must be accessible from the execution environment.

## Scripts overview

| Script | Description | Main output |
|---|---|---|
| `symphonie_land_sea_mask.py` | Generate a land–sea binary mask | NetCDF |
| `symphonie_to_cog.py` | Convert SYMPHONIE variables to georeferenced raster products | COG |
| `symphonie_to_timeseries.py` | Extract model variables at observation locations | NetCDF |
| `observations_to_coverage.py` | Interpolate in-situ observations onto a spatial grid | COG |
| `symphonie_eulerian_residence_time.py` | Compute residence time from Eulerian tracers | COG |
| `symphonie_lagrangian_residence_time.py` | Compute residence time from Lagrangian drifters | Raster |
| `symphonie_extract_flood_level_timeseries_at_location.py` | Extract flood-level time series from SYMPHONIE outputs at a reference location | TXT |

---
## 1. Generate the land–sea binary mask

**Script:** `symphonie_land_sea_mask.py`

Generates a land–sea binary mask from the reference SYMPHONIE modelling grid.

The resulting mask identifies wet and dry grid cells and can be used to restrict spatial processing to lagoon and ocean areas.

### Command-line arguments

| Argument | Required | Default | Description |
|---|---|---|---|
| `-g`, `--grid_path` | Yes | `/config/OFFLINE/grid.nc` | Path to the SYMPHONIE grid file |
| `-d`, `--graphique_folder` | Yes | `/config/GRAPHIQUES` | Path to the SYMPHONIE graphical output directory |
| `-o`, `--output_file_path` | Yes | – | Path to the output NetCDF file |
| `--x_res` | No | `0.0002` | Target longitude resolution in degrees |
| `--y_res` | No | `0.0002` | Target latitude resolution in degrees |
| `--log-level` | No | `RUN` | Logging level: `DEBUG`, `INFO`, `RUN`, `WARNING`, `ERROR` or `CRITICAL` |
| `--nb-thread` | No | `12` | Number of CPU threads used for processing |

### Examples

Generate a land–sea binary mask using default spatial resolutions and processing settings:

```bash
python symphonie_land_sea_mask.py \
    -g /config/OFFLINE/grid.nc \
    -d /config/GRAPHIQUES \
    -o /grid/NOK_sea_binary_mask.nc
```

Generate a mask with a different spatial resolution:

```bash
python symphonie_land_sea_mask.py \
    -g /config/OFFLINE/grid.nc \
    -d /config/GRAPHIQUES \
    -o /grid/NOK_sea_binary_mask.nc \
    --x_res 0.0005 \
    --y_res 0.0005
```

Run the processing with 8 CPU threads and DEBUG logging:

```bash
python symphonie_land_sea_mask.py \
    -g /config/OFFLINE/grid.nc \
    -d /config/GRAPHIQUES \
    -o /grid/NOK_sea_binary_mask.nc \
    --nb-thread 8 \
    --log-level DEBUG
```

### Notes

- The output file is generated in NetCDF format.
- Spatial resolutions are expressed in geographical degrees.
- The default processing configuration uses 12 CPU threads.
- The default logging level is `RUN`.
- The grid file and graphical output directory must correspond to the same SYMPHONIE simulation.


## 2. Convert SYMPHONIE outputs to COG

**Script:** `symphonie_to_cog.py`

Converts SYMPHONIE model outputs into Cloud Optimized GeoTIFF (COG) files.

The script supports temporal aggregation and spatial interpolation onto a regular geographical grid.

Available variables:

| Argument | Description |
|---|---|
| `--sea_surface_height` / `-ssh` | Sea surface height above mean sea level |
| `--sea_surface_salinity` | Sea surface salinity |
| `--sea_ground_salinity` | Sea water salinity at ground level |

### Command-line arguments

| Argument | Required | Default | Description |
|---|---|---|---|
| `-g`, `--grid_path` | Yes | `/config/OFFLINE/grid.nc` | SYMPHONIE grid file |
| `-d`, `--graphique_folder` | Yes | `/config/GRAPHIQUES` | SYMPHONIE output directory |
| `-o`, `--output_folder` | No | `./outputs` | Output directory |
| `--x_res` | No | `0.0002` | Longitude resolution in degrees |
| `--y_res` | No | `0.0002` | Latitude resolution in degrees |
| `--freq` | No | `daily average` | Temporal frequency |
| `--start-time` | No | `2018-01-01 00:00:00` | Start datetime |
| `--end-time` | No | `2019-01-01 00:00:00` | End datetime |

Supported frequencies:

- `daily average`: daily temporal averaging.
- `1d`: daily temporal sampling.

Datetime format:

```text
YYYY-MM-DD HH:MM:SS
```

### Example

Generate daily sea surface height and salinity products:

```bash
python symphonie_to_cog.py \
    -g /config/OFFLINE/grid.nc \
    -d /config/GRAPHIQUES \
    -o /config/outputs \
    --x_res 0.002 \
    --y_res 0.002 \
    --freq "daily average" \
    --start-time "2018-11-02 00:00:00" \
    --end-time "2018-11-30 00:00:00" \
    --sea_surface_height \
    --sea_surface_salinity
```

Generate sea surface height only:

```bash
python symphonie_to_cog.py \
    -g /config/OFFLINE/grid.nc \
    -d /config/GRAPHIQUES \
    -o /config/outputs \
    --start-time "2018-11-02 00:00:00" \
    --end-time "2018-11-02 00:00:00" \
    --sea_surface_height
```

---

## 3. Extract SYMPHONIE time series at observations

**Script:** `symphonie_extract_timeseries_at_observations.py`

Extracts SYMPHONIE model variables at predefined in-situ observation locations.

The purpose is to compare model outputs with in-situ measurements by extracting modelled values at the geographical coordinates of the observation stations.

The extracted time series are stored in NetCDF format.

### Execution

```bash
python symphonie_extract_timeseries_at_observations.py
```
**Note:** Input paths, temporal parameters, spatial resolution and output directory are currently hardcoded in the script. They are not exposed as command-line arguments.

---

## 4. Interpolate observations onto spatial grids

**Script:** `observations_to_coverage.py`

Interpolates in-situ CTD observations from MATLAB files onto a regular spatial grid.

The interpolation uses an objective interpolation method and a land–sea binary mask to restrict the interpolation to wet areas.

The resulting products are exported in Cloud Optimized GeoTIFF format.

### Available variables

| Argument | Description |
|---|---|
| `--sea_surface_salinity` | Interpolate sea surface salinity |
| `--sea_ground_salinity` | Interpolate sea water salinity at ground level |

### Command-line arguments

| Argument | Required | Default | Description |
|---|---|---|---|
| `-i`, `--input_path` | Yes | – | MATLAB observation file. Can be specified multiple times |
| `-m`, `--mask_path` | Yes | – | Land–sea mask in NetCDF format |
| `-o`, `--output_folder` | No | `./outputs` | Output directory |

### Example

Interpolate observations from multiple CTD campaigns:

```bash
python observations_to_coverage.py \
    -i /data/NOK_CTD_PROF_201811.mat \
    -i /data/NOK_CTD_PROF_201812.mat \
    -m /data/NOK_sea_binary_mask.nc \
    -o /data/outputs \
    --sea_surface_salinity \
    --sea_ground_salinity
```

Only sea surface salinity:

```bash
python observations_to_coverage.py \
    -i /data/NOK_CTD_PROF_201811.mat \
    -m /data/NOK_sea_binary_mask.nc \
    -o /data/outputs \
    --sea_surface_salinity
```

**Important:** At least one output variable should be requested.

---

## 5. Compute Eulerian residence time

**Script:** `symphonie_eulerian_residence_time.py`

Computes water residence time from Eulerian tracers released in the SYMPHONIE modelling system.

For each tracer release, the script calculates the residence time at the surface and/or at ground level.

The processing is performed independently for each tracer release date.

### Available variables

| Argument | Description |
|---|---|
| `--sea_surface_residence_time` | Compute surface residence time |
| `--sea_ground_residence_time` | Compute ground-level residence time |

### Command-line arguments

| Argument | Required | Default | Description |
|---|---|---|---|
| `-g`, `--grid_path` | Yes | `/config/OFFLINE/grid.nc` | SYMPHONIE grid file |
| `-d`, `--graphique_folder` | Yes | `/config/GRAPHIQUES` | SYMPHONIE output directory |
| `-o`, `--output_folder` | No | `/config/TODTF` | Output directory |
| `--x_res` | No | `0.0002` | Longitude resolution in degrees |
| `--y_res` | No | `0.0002` | Latitude resolution in degrees |
| `--max_duration` | No | `160` | Maximum residence time in days |

### Example

Compute surface and ground-level residence time with a maximum duration of 160 days:

```bash
python symphonie_eulerian_residence_time.py \
    -g /config/OFFLINE/grid.nc \
    -d /config/GRAPHIQUES \
    -o /config/TODTF \
    --max_duration 160 \
    --x_res 0.002 \
    --y_res 0.002 \
    --sea_surface_residence_time \
    --sea_ground_residence_time
```

Compute surface residence time only:

```bash
python symphonie_eulerian_residence_time.py \
    -g /config/OFFLINE/grid.nc \
    -d /config/GRAPHIQUES \
    -o /config/TODTF \
    --max_duration 160 \
    --sea_surface_residence_time
```

---

## 6. Compute Lagrangian residence time

**Script:** `symphonie_lagrangian_residence_time.py`

Computes water residence time using Lagrangian drifters released in the SYMPHONIE modelling system.

The script processes drifter trajectories and estimates residence time using their spatial and temporal evolution.

### Current configuration

The current implementation uses predefined paths and parameters:

| Parameter | Value | Description |
|---|---|---|
| Drifter directory | `/config/DRIFTERS/Drifter_1erOct` | Lagrangian drifter data |
| Land–sea mask | `/grid/NOK_sea_binary_mask.nc` | NetCDF land–sea mask |
| Time frequency | `12SMS` | Temporal selection |
| Maximum duration | `160 days` | Residence time computation period |
| X resolution | `0.0002` | Longitude resolution in degrees |
| Y resolution | `0.0002` | Latitude resolution in degrees |
| Output directory | `/config/outputs` | Output directory |

### Execution

```bash
python symphonie_lagrangian_residence_time.py
```

**Note:** Input paths, temporal parameters, spatial resolution and output directory are currently hardcoded in the script. They are not exposed as command-line arguments.

---

## 7. Extract flood-level time series at a location

**Script:** `symphonie_extract_flood_level_timeseries_at_location.py`

Extracts flood-level time series from SYMPHONIE model outputs at a user-defined geographical location.

The script combines SYMPHONIE water-level simulations with flood-level thresholds defined in a flood atlas stored in GeoParquet format.

The extracted time series are processed using the `NokoueFloodTimePointWriter`, which computes flood-level information based on the thresholds provided by the flood atlas.

This processing can be used to identify the associated flood-level categories.

### Input data

The script requires three input datasets:

| Input | Format | Description |
|---|---|---|
| SYMPHONIE grid | NetCDF | Model grid (`grid.nc`) |
| SYMPHONIE outputs | SYMPHONIE graphical outputs | Model simulation files located in the graphical output directory |
| Flood atlas | GeoParquet | Flood atlas containing flood-level thresholds in its metadata |

**Important:** The GeoParquet file must contain a `flood_atlas` metadata entry. This metadata must define:
- `level_count`: Number of flood-level thresholds.
- `level_0`, `level_1`, ..., `level_n`: Flood-level threshold values.

The script reads these values directly from the GeoParquet metadata.

### Command-line arguments

| Argument | Required | Default | Description |
|---|---|---|---|
| `-g`, `--grid_path` | Yes | `/config/OFFLINE/grid.nc` | Path to the SYMPHONIE grid file |
| `-d`, `--graphique_folder` | Yes | `/config/GRAPHIQUES` | Path to the SYMPHONIE graphical output directory |
| `--flood_atlas_path` | Yes | – | Path to the flood atlas GeoParquet file |
| `--freq` | No | `daily average` | Target temporal frequency (`daily average` or `1d`) |
| `--start-time` | No | `2018-01-01 00:00:00` | Start datetime |
| `--end-time` | No | `2019-01-01 00:00:00` | End datetime |
| `-o`, `--output_folder` | No | `./outputs` | Directory where the output file is stored |
| `--location_longitude` | No | `2.4294468547338455` | Longitude of the reference location |
| `--location_latitude` | No | `6.39704315879325` | Latitude of the reference location |
| `--log-level` | No | `RUN` | Logging level: `DEBUG`, `INFO`, `RUN`, `WARNING`, `ERROR` or `CRITICAL` |

### Temporal configuration

The script supports two frequency options:

- `daily average`: Computes daily mean water levels using temporal averaging.
- `1d`: Uses the alternative temporal configuration implemented in the script.

Datetime arguments must follow the ISO format:

```text
YYYY-MM-DD HH:MM:SS
```

The default extraction period is from January 1, 2018 to January 1, 2019.

### Example

Extract daily average flood-level time series at the default reference location (Ladji station):

```bash
python symphonie_extract_flood_level_timeseries_at_location.py \
    -g /config/OFFLINE/grid.nc \
    -d /config/GRAPHIQUES \
    --flood_atlas_path /data/flood_atlas.geoparquet \
    --freq "daily average" \
    --start-time "2018-11-01 00:00:00" \
    --end-time "2018-12-01 00:00:00" \
    -o /config/outputs
```

Extract flood-level time series at a custom geographical location:

```bash
python symphonie_extract_flood_level_timeseries_at_location.py \
    -g /config/OFFLINE/grid.nc \
    -d /config/GRAPHIQUES \
    --flood_atlas_path /data/flood_atlas.geoparquet \
    --freq "daily average" \
    --start-time "2018-11-01 00:00:00" \
    --end-time "2018-12-01 00:00:00" \
    --location_longitude 2.4294 \
    --location_latitude 6.3970 \
    -o /config/outputs \
    --log-level INFO
```

### Output

The script generates a text file containing the extracted flood-level time series.

The output filename follows this convention:

```text
flood_level_timeseries_<start-month-year>_to_<end-month-year>.txt
```

For example:

```text
flood_level_timeseries_11-2018_to_12-2018.txt
```

The output directory is automatically created if it does not already exist.

### Notes

- The reference location defaults to the Ladji station.
- Longitude and latitude are expressed in geographical degrees.
- The flood atlas must contain valid `flood_atlas` metadata.
- The SYMPHONIE grid and graphical outputs must belong to the same simulation.
- The output is stored in text format.
- The default temporal processing uses daily averaging.

--- 

## Docker execution

The recommended way to execute the scripts is through the SCOAST Nokoué Docker environment.

### Load the Docker image

```bash
docker load -i scoast-nokoue-v1.X.tar
```

### Mount input and output directories

The following example mounts a local working directory inside the container:

```bash
docker run --rm \
    -v /path/to/data:/config \
    -v /path/to/grid:/grid \
    -it scoast-nokoue:1.7 \
    python /app/spatialetl/symphonie_to_cog.py \
        -g /config/OFFLINE/grid.nc \
        -d /config/GRAPHIQUES \
        -o /config/outputs \
        --start-time "2018-11-02 00:00:00" \
        --end-time "2018-11-02 00:00:00" \
        --sea_surface_height
```

The `-v` option maps directories from the host machine into the container.

This allows the scripts to access input datasets and write results directly to the host filesystem.

### Example:

Example: observations interpolation
```bash
docker run --rm \
    -v /path/to/data:/data \
    -it scoast-nokoue:1.7 \
    python /app/spatialetl/observations_to_coverage.py \
        -i /data/NOK_CTD_PROF_201811.mat \
        -m /data/NOK_sea_binary_mask.nc \
        -o /data/outputs \
        --sea_surface_salinity
```

---

### Logging and parallel processing

The scripts use the SpatialETL logging system to report processing information.

Some scripts currently configure the logging level directly in their source code:
logging.setLevel(logging.RUN)
The number of processing threads is also currently configured directly in the source code for some scripts:
nb_thread=12
These settings can be modified in the corresponding script if required.

---

### Notes
- Spatial resolutions are expressed in geographical degrees.
- SYMPHONIE input files must be consistent with the selected grid.
- The land–sea mask must use the same geographical reference and grid coverage as the input datasets.
- Output directories are created automatically by scripts that expose an output directory argument.
- Some scripts still use hardcoded paths and processing parameters. Their configuration can be adapted directly in the source code.

