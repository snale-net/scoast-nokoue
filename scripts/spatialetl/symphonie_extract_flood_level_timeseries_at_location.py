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
import json
import os
from datetime import timedelta, datetime

import numpy as np
import pyarrow.parquet as pq
import time
import sys
sys.path.append(".")

from spatialetl.point import TimeMultiPoint
from spatialetl.providers.nokoue.point.ascii.nokoue_time_point_writer import NokoueFloodTimePointWriter
from spatialetl.providers.symphonie.point.netcdf.symphonie_reader import SYMPHONIEReader
from spatialetl.utils.logger import logging


def parse_args():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "-g", "--grid_path",
        type=str,
        help="Path to the grid file",
        required=True,
        default="/config/OFFLINE/grid.nc"
    )

    parser.add_argument(
        "-d", "--graphique_folder",
        type=str,
        help="Path to the graphique folder",
        required=True,
        default="/config/GRAPHIQUES"
    )

    parser.add_argument(
        "--flood_atlas_path",
        type=str,
        help="Path to one of the geoparquet flood atlas",
        required=True
    )

    parser.add_argument(
        "--freq",
        type=str,
        choices=["daily average", "1d"],
        default="daily average",
        help="Target temporal frequency (défault : daily average)",
    )

    parser.add_argument(
        "--start-time",
        type=datetime.fromisoformat,
        default=datetime.fromisoformat("2018-01-01 00:00:00"),
        help="Start datetime (format : YYYY-MM-DD HH:MM:SS)",
    )
    parser.add_argument(
        "--end-time",
        type=datetime.fromisoformat,
        default=datetime.fromisoformat("2019-01-01 00:00:00"),
        help="End datetime (format : YYYY-MM-DD HH:MM:SS)",
    )

    parser.add_argument(
        "-o", "--output_folder",
        type=str,
        help="Path to the folder where the results are stored (default: ./outputs)",
        default="./outputs"
    )

    parser.add_argument(
        "--location_longitude",
        type=float,
        default=2.4294468547338455,
        help="Longitude of the location where the reference level is extracted (default : Ladji station longitude).",
    )
    parser.add_argument(
        "--location_latitude",
        type=float,
        default=6.39704315879325,
        help="Latitude of the location where the reference level is extracted (default : Ladji station latitude).",
    )

    parser.add_argument(
        "--log-level",
        type=str.upper,
        choices=["DEBUG", "INFO", "RUN", "WARNING", "ERROR", "CRITICAL"],
        default="RUN",
        help="Logging level (default: RUN)"
    )

    return parser.parse_args()


if __name__ == "__main__":
    start_time = time.time()
    args = parse_args()

    logging.setLevel(getattr(logging, args.log_level))

    file_path = args.flood_atlas_path

    metadata = pq.read_metadata(file_path).metadata
    metadata = {
        k.decode("utf-8"): v.decode("utf-8")
        for k, v in metadata.items()
    }

    if not "flood_atlas" in metadata:
        logging.error("No flood atlas metadata found in the GeoParquet file.")
        raise ValueError("No flood atlas metadata found in the GeoParquet file.")

    flood_atlas = json.loads(metadata["flood_atlas"])
    levels = np.array([
        float(flood_atlas[f"level_{i}"])
        for i in range(int(flood_atlas["level_count"]))
    ])

    # Point coordinates
    longitude = args.location_longitude
    latitude = args.location_latitude

    # We don't interpolate in time so we set the timedelta to the SYMPHONIE output frequency
    if args.freq == "daily average":
        # Setting to compute a daily average
        TimeMultiPoint.TIME_INTERPOLATION_METHOD = "mean"
        TimeMultiPoint.TIME_DELTA = timedelta(days=1)
        freq = "1d"
    else:
        TimeMultiPoint.TIME_DELTA = timedelta(hours=90)
        freq = args.freq

    stationCoords = {'Location of reference level': [longitude, latitude]}

    # Read the SYMPHONIE output
    reader = SYMPHONIEReader(
        args.grid_path,
        os.path.join(args.graphique_folder, "*symphonie*"),
        stationCoords
    )

    myPoints = TimeMultiPoint(
        reader,
        freq=freq,
        start_time=args.start_time,
        end_time=args.end_time,
    )

    os.makedirs(args.output_folder, exist_ok=True)
    writer = NokoueFloodTimePointWriter(
        myPoints,
        0,
        os.path.join(
            args.output_folder,
            f"flood_level_timeseries_{myPoints.read_axis_t()[0].strftime("%m-%Y")}_to_{myPoints.read_axis_t()[myPoints.get_t_size() - 1].strftime("%m-%Y")}.txt"
        ),
        levels
    )

    writer.write_variable_flood_level()
    writer.close()

    logging.info(f"----- Time {time.time() - start_time} seconds -----")
    logging.info('End of program')
