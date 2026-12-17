# Bathtub Flood Modelling

## Overview

The `bathtub` scripts compute flood extents over a Digital Elevation Model (DEM) using sea surface height data produced by SYMPHONIE.

The workflow consists of two main steps:

1. Rasterize the land-sea mask polygon onto the DEM grid.
2. Compute flood extents for a reference sea level and, optionally, for a range of sea-level rise (SLR) scenarios.

The scripts are designed to run in the `scoast-nokoue` Docker environment.

## Input data

### DEM

The Digital Elevation Model must:
- Be provided in GeoTIFF format (`.tif` or `.tiff`).
- Use the WGS 84 geographic coordinate system (EPSG:4326).
- Provide the elevation values used for flood extent computation.

An example DEM is available on TREX:

```text
/work/SCO/SCOAST/NOKOUE/PROCESSING/BATHTUB/MNS_PHR_20241202_4326.tif
```

### Land-sea mask

The land-sea mask is provided as a polygon dataset (for example, a Shapefile). It is rasterized onto the DEM grid by the first script.

Example input:

```text
/work/SCO/SCOAST/NOKOUE/PROCESSING/BATHTUB/merged.shp
```

### SYMPHONIE sea surface height

The flood computation uses sea surface height above mean sea level (SSH MSL) output from SYMPHONIE.

The input file is selected from the `--msl_folder` directory using the requested date. The expected filename is:

```text
YYYYMMDD_HHMMSS_ssh_msl.tiff
```

For example:

```text
20181221_142400_ssh_msl.tiff
```

## Workflow

### 1. Rasterize the land-sea mask

Script: `rasterize_land_sea_mask.py`

This script rasterizes the land-sea mask polygon using the DEM's dimensions, projection and geotransform.

The resulting raster is aligned with the DEM and can be used by the flood extent computation.

**Arguments**

| Argument | Required | Default | Description |
|---|---|---|---|
| `-d`, `--dem_file_path` | Yes | — | Path to the input DEM GeoTIFF. |
| `-m`, `--mask_shapefile_path` | Yes | — | Path to the land-sea mask polygon dataset. |
| `-o`, `--output_file_path` | No | `./outputs/flood_nokoue_mask.tif` | Path to the output raster mask. |
| `--log-level` | No | `INFO` | Logging level: `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL`. |

**Example**

```bash
python /app/bathtub/rasterize_land_sea_mask.py \
    --dem_file_path /dem/mns_pleiades_test_4326.tif \
    --mask_shapefile_path /dem/merged.shp \
    --output_file_path /dem/flood_nokoue_mask.tif
```

### 2. Compute flood extents

Script: `compute_flood_extent_on_dem.py`

This script computes flood extents using:
- The DEM.
- The rasterized land-sea mask.
- The SYMPHONIE sea surface height raster corresponding to the requested date.

The script extracts a reference sea level at a specified geographic location. By default, this location corresponds to Ladji station.

It then extracts sea levels along the coastline and computes flood extents using the bathtub approach.

**Arguments**

| Argument | Required                                                                               | Default                 | Description |
|---|----------------------------------------------------------------------------------------|-------------------------|---|
| `-d`, `--dem_path` | Yes                                                                                    | —                       | Path to the DEM GeoTIFF. |
| `-m`, `--mask_path` | Yes                                                                                    | —                       | Path to the rasterized land-sea mask. |
| `--msl_folder` | Yes                                                                                    | —                       | Directory containing SYMPHONIE SSH MSL rasters. |
| `--date` | Yes because the date has to correspond with the extracted SYMPHONIE outputs | `2018-12-21 14:24:00` | Date and time used to select the SSH MSL raster. |
| `--output_folder` | No                                                                                     | `./outputs`             | Directory where the results are written. |
| `--export_cog` | No                                                                                     | `False`                 | Export flood extent rasters in Cloud Optimized GeoTIFF format. |
| `--no_export_geoparquet` | No                                                                                     | `False`                 | Disable GeoParquet export. |
| `--simplification` | No                                                                                     | `False`                 | Simplify flood extent geometries before GeoParquet export. |
| `--step` | No                                                                                     | `None`                  | Sea-level rise increment, in metres. If omitted, only the reference level is computed. |
| `--slr_max` | No                                                                                     | `2.0`                   | Upper sea-level value used to generate the SLR scenarios. |
| `--location_longitude` | No                                                                                     | `2.4294468547338455`    | Longitude of the location used to extract the reference sea level. |
| `--location_latitude` | No                                                                                     | `6.39704315879325`      | Latitude of the location used to extract the reference sea level. |

**Date format**

The date is parsed using Python's `datetime.fromisoformat()`. Use an ISO-compatible date and time, for example:

```text
2018-11-02 17:16:52
```

The corresponding input raster must be named:

```text
20181102_171652_ssh_msl.tiff
```

**Sea-level rise scenarios**

When `--step` is not provided, the script computes only the reference sea level.

When `--step` is provided, the script generates additional scenarios from the reference level up to the configured upper bound:

```bash
--step 0.2 --slr_max 2.0
```

The output levels are generated using increments of 0.2 metres. The reference level is extracted from the SSH MSL raster at the configured location.

**Example**

```bash
python /app/bathtub/compute_flood_extent_on_dem.py \
    --dem_path /dem/mns_pleiades_test_4326.tif \
    --mask_path /dem/flood_nokoue_mask.tif \
    --output_folder /config/TODTF \
    --msl_folder /config/TODTF \
    --date "2018-11-02 17:16:52" \
    --step 0.2 \
    --slr_max 2.0 \
    --export_cog
```

## Output files

The flood computation can produce two types of output.

### GeoParquet

By default, flood extents are exported as GeoParquet files:

```text
flood_extent_<level>m.parquet
```

When `--simplification` is enabled, the output filename is prefixed with `simplified_`:

```text
simplified_flood_extent_<level>m.parquet
```

GeoParquet export can be disabled with `--no_export_geoparquet`.

### Cloud Optimized GeoTIFF

When `--export_cog` is enabled, the script also exports raster flood extents:

```text
flood_extent_<level>m.tiff
```

### Metadata

The output files are written with flood-atlas metadata describing the reference date, reference sea level and generated scenario levels.
The output geoparquet and GeoTIFF contains metadata like:

```json
{
  "flood_atlas": {
    "datetime_reference_level": "20181102_171652",
    "reference_level": "0.41",
    "level_count": 2,
    "level_0": "0.41",
    "level_1": "0.61"
  },
  "level": "0.41"
}
```
- `datetime_reference_level`: Date and time of the reference sea level (YYYYMMDD_HHMMSS).
- `reference_level`: Reference sea level, in metres.
- `level_count`: Number of flood levels generated.
- `level_0`: First flood level, in metres.
- `level_1`: Second flood level, in metres.
- `level`: Sea-level value associated with the output feature or raster, in metres.


This metadata is required by the `spatialetl/symphonie_extract_flood_level_timeseries_at_location.py` script in order to link each datetime of the SYMPHONIE sea surface height results with the corresponding flood level.

## Running with Docker

The scripts can be executed using the `scoast-nokoue` Docker image.

Mount the directories containing the input data and the output directory into the container:

```bash
docker run \
    -v /path/to/dem:/dem \
    -v /path/to/config:/config \
    -it scoast-nokoue:1.7 \
    python /app/bathtub/compute_flood_extent_on_dem.py \
        --dem_path /dem/mns_pleiades_test_4326.tif \
        --mask_path /dem/flood_nokoue_mask.tif \
        --output_folder /config/TODTF \
        --msl_folder /config/TODTF \
        --date "2018-11-02 17:16:52" \
        --step 0.2 \
        --export_cog
        --simplification
```

## Example data

Example datasets are available on TREX:

```text
/work/SCO/SCOAST/NOKOUE/PROCESSING/BATHTUB
```

The directory contains DEM, land-sea mask for the bathtub workflow.