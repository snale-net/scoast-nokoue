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

import numpy as np

"""
Geospatial coordinate conversion and raster value utility functions.

Functions above provide helper functions for converting between raster
pixel coordinates (rows and columns) and geographic coordinates (x, y),
as well as handling infinite and NaN values in numerical arrays.

List of functions
---------
pixel_to_xy(gt, cols, rows)
    Convert raster pixel coordinates to geographic coordinates using
    the GDAL geotransform. Coordinates are calculated at pixel centers.

xy_to_pixel_nearest(gt, x, y)
    Convert geographic coordinates to the nearest raster pixel
    indices (row, column).

inf2nan(x)
    Replace infinite values in a numerical array with NaN values.

nan2neginf(x)
    Replace NaN and infinite values with negative infinity.
    
nan2neginf(x)
    Replace NaN and infinite values with negative infinity.
    
get_land_mask(dem, slr, mask)
    Identify land pixels whose elevation is below the maximum sea-level rise.

Notes
-----
- Raster coordinates follow the GDAL geotransform convention.
- Pixel coordinates are expressed as (row, column).
- Geographic coordinates are expressed as (x, y).
- Coordinate conversions assume a north-up raster for the
  xy_to_pixel_nearest function.
- The array conversion functions modify their input arrays in place.
"""


def pixel_to_xy(gt, cols, rows):
    x = gt[0] + (cols + 0.5) * gt[1] + (rows + 0.5) * gt[2]
    y = gt[3] + (cols + 0.5) * gt[4] + (rows + 0.5) * gt[5]
    return x, y


def xy_to_pixel_nearest(gt, x, y):
    cols = np.rint(
        (x - gt[0]) / gt[1]
    ).astype(int)

    rows = np.rint(
        (y - gt[3]) / gt[5]
    ).astype(int)

    return rows, cols


def inf2nan(x):
    x[np.isinf(x)] = np.nan
    return x


def nan2neginf(x):
    x[np.isnan(x)] = np.inf
    x[np.isinf(x)] = -np.inf
    return x


def get_land_mask(dem, slr, mask):
    """
        Identify land pixels whose elevation is below the maximum sea-level rise.

        Parameters
        ----------
        dem : numpy.ndarray
            Digital elevation model.
        slr : numpy.ndarray
            Sea-level rise data used to determine the maximum water level.
        mask : numpy.ndarray
            Land-sea classification mask, where 1 represents land pixels.

        Returns
        -------
        numpy.ndarray
            Boolean array identifying land pixels with elevations less than or
            equal to the maximum sea-level rise value.
    """
    return (mask == 1) & (dem <= np.nanmax(slr))
