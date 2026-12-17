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

import time

from bathtub.io_processing import read_img, write_img
from bathtub.preprocessing import rasterize_land_sea_mask


def parse_args():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "-d", "--dem_file_path",
        type=str,
        help="Path to the observations MATLAB file",
        required=True
    )

    parser.add_argument(
        "-m", "--mask_shapefile_path",
        type=str,
        help="Path to the mask file (NetCDF format)",
        required=True,
    )

    parser.add_argument(
        "-o", "--output_file_path",
        type=str,
        help="Path to the file where the results are stored (default: ./outputs/flood_nokoue_mask.tif)",
        default="./outputs/flood_nokoue_mask.tif"
    )

    parser.add_argument(
        "--log-level",
        type=str.upper,
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        default="INFO",
        help="Logging level (default: INFO)"
    )

    return parser.parse_args()


if __name__ == '__main__':
    timer_start_time = time.time()
    args = parse_args()
    logging.basicConfig(format='[%(levelname)s] %(message)s', level=getattr(logging, args.log_level))

    dem_file = args.dem_file_path
    mask_shapefile = args.mask_shapefile_path
    out_maskfile = args.output_file_path

    dem, proj, geotrans = read_img(dem_file, is_verbose=True)

    # Generate the land sea mask
    logging.info(f"Rasterizing the land sea mask...")
    land_mask = rasterize_land_sea_mask(
        mask_shapefile,
        dem,
        proj,
        geotrans
    )

    write_img(out_maskfile, proj, geotrans, land_mask)

    logging.info(f"----- Time {time.time() - timer_start_time} seconds -----")
    logging.info(f"Finish")
    del dem, proj, geotrans
