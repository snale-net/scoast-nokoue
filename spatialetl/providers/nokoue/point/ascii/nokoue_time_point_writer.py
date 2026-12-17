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
from __future__ import division, print_function, absolute_import

import os

import numpy as np

from spatialetl.point.io.ascii.default_time_point_writer import DefaultTimePointWriter
from spatialetl.utils.logger import logging


class NokoueFloodTimePointWriter(DefaultTimePointWriter):
    """
      Writer for exporting flood levels at a given geographical point over time.

      This class extends DefaultTimePointWriter to extract sea surface height
      values and associate each value with the nearest reference flood level
      provided during initialization.

      The output is written to a tab-separated text file (TSV), including
      station information, geographical coordinates, metadata and column
      descriptions in the file header.

      Attributes:
          levels (numpy.ndarray): Reference flood levels (in meters) used to
              determine the nearest flood level for each time step.

      Args:
          myPointCoords: Geographical coordinates of the point to process.
          index_point (int): Index of the selected point in the input dataset.
          myFile (str): Path to the output file.
          levels (numpy.ndarray): Reference flood levels (in meters).
          append (bool, optional): If True, append data to an existing file
              without rewriting its header. Defaults to False.

      Methods:
          close(): Writes the collected data to the output file and, when
              creating a new file, adds a descriptive metadata header.
          write_variable_flood_level(): Extracts sea surface height values
              over time and assigns each value to its nearest reference
              flood level.
      """

    def __init__(self, myPointCoords, index_point, myFile, levels, append=False):
        DefaultTimePointWriter.__init__(self, myPointCoords, index_point, myFile, append=append)
        self.levels = levels

    def close(self):
        if self.append and os.path.isfile(self.filename):
            self.data.to_csv(self.filename, mode='a', sep='\t', columns=list(self.data), header=False, encoding='utf-8',
                             na_rep="NaN", date_format="%Y-%m-%dT%H:%M:%S")
        else:
            self.data.to_csv(self.filename, sep='\t', columns=list(self.data), header=False, encoding='utf-8',
                             na_rep="NaN", date_format="%Y-%m-%dT%H:%M:%S")

            file = open(self.filename, "r+")
            old = file.read()  # read everything in the file
            file.seek(0)  # rewind

            file.write("############################################################ \n\
# Station : " + str(self.points.read_variable_point_names()[self.index_x]) + " \n\
# Coordinate Reference System : WGS84 \n\
# Longitude : " + str(self.points.read_axis_x()[self.index_x]) + " \n\
# Latitude : " + str(self.points.read_axis_y()[self.index_x]) + " \n\
# Data source : " + str(self.points.data_source) + " \n\
# Meta Data : " + str(self.points.meta_data) + " \n\
# Time zone : UTC \n\
# Separator: Tabulation \\t \n\
# Column 1: year-month-dayThour:minute:second UTC \n")

            column = 2
            for key in list(self.data):
                file.write("# Column " + str(column) + ": Flood level (m) - FillValue: NaN \n")
                column = column + 1

            file.write("############################################################\n")

            file.write(old)  # write the new line before
            file.close()

    def write_variable_flood_level(self):

        data = np.zeros([self.points.get_t_size()])
        data[:] = np.nan
        time_index = 0
        for time in self.points.read_axis_t():
            logging.info(
                '[DefaultTimePointWriter] Writing variable \'Flood level\' at time \'' + str(
                    time) + '\'')
            data[time_index] = self.points.read_variable_sea_surface_height_above_mean_sea_level_at_time(time)[
                self.index_x]

            time_index += 1

        idx = np.abs(data[..., np.newaxis] - self.levels).argmin(axis=-1)
        nearest_levels = self.levels[idx]

        self.data['flood_level'] = nearest_levels
