#! /usr/bin/env python2.7
# -*- coding: utf-8 -*-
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
import os

import time

from spatialetl.coverage import Coverage
from spatialetl.providers.common.netcdf.coverage.default_writer import DefaultWriter
from spatialetl.providers.symphonie.coverage.netcdf.symphonie_reader import SYMPHONIEReader as CoverageReader
from spatialetl.utils.logger import logging


def positive_int(value):
    value = int(value)
    if value <= 0:
        raise argparse.ArgumentTypeError("Number of threads must be positive")
    return value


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
        "-o", "--output_file_path",
        type=str,
        help="Path to the file where the results are stored",
        required=True
    )

    parser.add_argument(
        "--x_res",
        type=float,
        default=0.0002,
        help="Target longitude resolution (default : 0.0002)",
    )
    parser.add_argument(
        "--y_res",
        type=float,
        default=0.0002,
        help="Target latitude resolution (défault : 0.0002)",
    )

    parser.add_argument(
        "--log-level",
        type=str.upper,
        choices=["DEBUG", "INFO", "RUN", "WARNING", "ERROR", "CRITICAL"],
        default="RUN",
        help="Logging level (default: RUN)"
    )

    parser.add_argument(
        "--nb-thread",
        type=positive_int,
        default=12,
        help="Number of CPU threads to use (default: 12)"
    )

    return parser.parse_args()


if __name__ == "__main__":
    start_time = time.time()
    args = parse_args()

    logging.setLevel(getattr(logging, args.log_level))

    Coverage.HORIZONTAL_INTERPOLATOR = "cgal"

    reader = CoverageReader(args.grid_path,
                            os.path.join(args.graphique_folder, "*symphonie*"))

    coverage = Coverage(
        reader,
        bbox=[2.3477, 2.5509, 6.3644, 6.5100],
        resolution_x=args.x_res,
        resolution_y=args.y_res,
        nb_thread=args.nb_thread);

    os.makedirs(args.output_folder, exist_ok=True)
    writer = DefaultWriter(coverage,
                           args.output_file_path)
    writer.write_variable_2D_sea_binary_mask()
    writer.close()

    logging.info(f"----- Time {time.time() - start_time} seconds -----")
    logging.info('End of program')
