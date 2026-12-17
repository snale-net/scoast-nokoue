# MIT License
# Copyright (c) 2024 [SNALE - French SAS Company - RCS 951 724 616]
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
import argparse
import logging
import os
from datetime import datetime

import numpy as np
import time
from rasterio.transform import Affine, rowcol

from bathtub.atte_bathtub import fast_atte_bathtub
from bathtub.io_processing import read_img, write_flood_extent_to_parquet, write_cog
from bathtub.preprocessing import extract_sea_level_at_coastline
from bathtub.utils import nan2neginf


def get_parser():
    """
    Argument parser for rasterization of Symphonie outputs.

    Returns:
    the parser.
    """

    parser = argparse.ArgumentParser(description=("Compute flooding from Symphonie modeling"))

    parser.add_argument(
        "-d", "--dem_path",
        type=str,
        help="Path to the dem file (tif)",
        required=True,
    )

    parser.add_argument(
        "-m", "--mask_path",
        type=str,
        help="Path to the mask file (tif)",
        required=True,
    )

    parser.add_argument(
        "--output_folder",
        type=str,
        help="Path to the folder where the results are stored (default: ./outputs)",
        default="./outputs"
    )

    parser.add_argument(
        "--date",
        type=datetime.fromisoformat,
        default=datetime.fromisoformat("2018-12-21 14:24:00"),
        help="Date time for the computation of the flooding in YYYYMMDD_hhmmss format (default: 20181221_142400)",
        required=True,
    )

    parser.add_argument(
        "--msl_folder",
        type=str,
        help="Path to the folder where the sea surface height above mean sea level results are stored",
        required=True,
    )

    parser.add_argument(
        "--export_cog",
        action="store_true",
        help="Enable exporting COG raster of flooded areas (default: False)",
    )

    parser.add_argument(
        "--no_export_geoparquet",
        action="store_true",
        help="Disable exporting Geoparquet features of flooded areas",
        default=False
    )

    parser.add_argument(
        "--simplification",
        action="store_true",
        help="Apply a simplication of flooded areas features (default: False)",
        default=False
    )

    parser.add_argument(
        "--step",
        type=float,
        help="Compute range of SLR elevation from the original SSH value to ssh upper bound arguments",
        default=None
    )

    parser.add_argument(
        "--slr_max",
        type=float,
        help="SLR elevation maximal value",
        default=2.0
    )

    parser.add_argument(
        "--location_longitude",
        type=float,
        default=2.4294468547338455,
        help="Lontitude of the location where the reference level is extracted (default : Ladji station longitude).",
    )
    parser.add_argument(
        "--location_latitude",
        type=float,
        default=6.39704315879325,
        help="Latitude of the location where the reference level is extracted (default : Ladji station latitude).",
    )

    return parser


if __name__ == '__main__':
    timer_start_time = time.time()
    logging.basicConfig(format='[%(levelname)s] %(message)s', level=logging.INFO)

    # PARAMETERS
    parser = get_parser()
    args = parser.parse_args()

    dem_file = args.dem_path
    mask_file = args.mask_path

    msl_datetime = args.date
    msl_file = os.path.join(args.msl_folder, f"{msl_datetime.strftime('%Y%m%d_%H%M%S')}_ssh_msl.tiff")

    out_dir = args.output_folder
    export_cog = args.export_cog
    no_export_geoparquet = args.no_export_geoparquet
    simplify_enabled = args.simplification

    if export_cog is False and no_export_geoparquet is True:
        logging.error(
            f"Results will not be saved because COG export is set to False and you don't want to export geoparquet")
        raise ValueError(
            f"Results will not be saved. Please change export parameters : --export_cog or --no_export_geoparquet")

    # BEGIN
    if not os.path.exists(out_dir):
        os.makedirs(out_dir)

    if not os.path.exists(dem_file):
        logging.error(f"Unable to find the DEM file {dem_file}")
        raise ValueError(f"Unable to find the DEM file {dem_file}")
    dem, proj, geotrans = read_img(dem_file, is_verbose=True)

    if not os.path.exists(mask_file):
        logging.error(f"Unable to find the land sea mask file {mask_file}")
        raise ValueError(f"Unable to find the land sea mask file {mask_file}")
    land_mask = read_img(mask_file)

    if not os.path.exists(msl_file):
        logging.error(f"Unable to find the SSH file {msl_file}")
        raise ValueError(f"Unable to find the SSH file {msl_file}")
    slr_data, slr_proj, slr_geotrans = read_img(msl_file, is_verbose=True)

    # Find reference level at the given location
    longitude = args.location_longitude
    latitude = args.location_latitude
    transform = Affine.from_gdal(*slr_geotrans)

    row, col = rowcol(transform, longitude, latitude)
    if not (0 <= row < slr_data.shape[-2] and 0 <= col < slr_data.shape[-1]):
        logging.error("Location point is outside the raster")
        raise ValueError("Location point is outside the raster")

    ref_level = slr_data[row, col]

    # Extract SLR at coastline
    slr_data = np.flip(slr_data, axis=0)
    slr_data = extract_sea_level_at_coastline(slr_data, slr_geotrans, land_mask, geotrans)
    slr_data = nan2neginf(slr_data)
    mask = np.isfinite(slr_data)

    atte_factor = 0

    if args.step == None:
        levels = [0]
    else:
        levels = np.arange(0, args.slr_max - ref_level, args.step)

    # Build meta-data information with flood atlas definition
    metadata = {
        "flood_atlas": {
            "datetime_reference_level": msl_datetime.strftime('%Y%m%d_%H%M%S'),
            "reference_level": f"{ref_level:.2f}",
            "level_count": len(levels),
            **{
                f"level_{i}": f"{ref_level + level:.2f}"
                for i, level in enumerate(levels)
            }
        }
    }

    for level in levels:
        slr_data[mask] += level

        logging.info(f"Computing flood extend for {ref_level + level:.2f}m of SLR")

        metadata["level"] = f"{ref_level + level:.2f}"
        fd = fast_atte_bathtub(dem, slr_data, land_mask, atte_factor=atte_factor)

        out_path = f"{out_dir}/{'simplified_' if simplify_enabled else ''}flood_extent_{ref_level + level:.2f}m.parquet"

        if not no_export_geoparquet:
            write_flood_extent_to_parquet(
                out_path,
                proj,
                geotrans,
                fd,
                enable_simplification=simplify_enabled,
                metadata=metadata
            )

        if export_cog:
            out_path = f"{out_dir}/flood_extent_{ref_level + level:.2f}m.tiff"
            write_cog(out_path, proj, geotrans, fd, metadata=metadata)

    logging.info(f"----- Time {time.time() - timer_start_time} seconds -----")
    logging.info(f"Finish")
    del fd, dem, proj, geotrans
