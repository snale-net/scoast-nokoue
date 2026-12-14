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
from osgeo import gdal, ogr
from scipy.ndimage import distance_transform_edt

from bathtub.utils import pixel_to_xy, xy_to_pixel_nearest


def rasterize_land_sea_mask(
        shapefile,
        dem,
        proj,
        geotrans,
        land_value=1,
        sea_value=2,
):
    """
    Rasterize a polygons shapefile of sea maks over the DEM grid.

    land_value = 1
    sea_value  = 2
    """

    # DEM grid shape
    nrows, ncols = dem.shape[:2]

    # Create the memory raster
    mem_driver = gdal.GetDriverByName("MEM")

    mask_ds = mem_driver.Create(
        "",
        ncols,
        nrows,
        1,
        gdal.GDT_Byte
    )

    mask_ds.SetGeoTransform(geotrans)
    mask_ds.SetProjection(proj)

    band = mask_ds.GetRasterBand(1)

    # Fill with land value
    band.Fill(land_value)

    # Open the shapefile
    vector_ds = ogr.Open(shapefile)
    if vector_ds is None:
        raise RuntimeError(f"Unable to read the shapefile : {shapefile}")

    layer = vector_ds.GetLayer()

    # Rasterize polygons as sea value
    gdal.RasterizeLayer(
        mask_ds,
        [1],
        layer,
        burn_values=[sea_value]
    )

    # Convert raster to numpy array
    mask = band.ReadAsArray()

    # Clean up
    vector_ds = None
    mask_ds = None

    return mask


def extract_sea_level_at_coastline(slr_data, slr_gt, land_mask, land_mask_gt, offset=1):
    # 1 = land, 2 = sea
    land = land_mask == 1
    sea_mask = land_mask == 2

    # Find sea pixels directly adjacent to land pixels
    coast = np.zeros_like(land, dtype=bool)

    coast[:-1, :] |= land[:-1, :] & sea_mask[1:, :]
    coast[1:, :] |= land[1:, :] & sea_mask[:-1, :]
    coast[:, :-1] |= land[:, :-1] & sea_mask[:, 1:]
    coast[:, 1:] |= land[:, 1:] & sea_mask[:, :-1]

    # Exclude an offset from the DEM borders
    if offset > 0:
        coast[:offset, :] = False
        coast[-offset:, :] = False
        coast[:, :offset] = False
        coast[:, -offset:] = False

    sea_values_2d = np.full(land_mask.shape, np.nan)

    rows, cols = np.where(coast)

    # Get coordinates lon/lat of coast pixel center
    x, y = pixel_to_xy(land_mask_gt, cols, rows)

    # Find the nearest SLR pixel
    slr_rows, slr_cols = xy_to_pixel_nearest(
        slr_gt,
        x,
        y
    )

    slr_rows_near, slr_cols_near, distances, valid = nearest_valid_slr(
        slr_data,
        slr_rows,
        slr_cols,
        radius=30
    )

    # Check limits
    valid = (
            (slr_rows >= 0) &
            (slr_rows < slr_data.shape[0]) &
            (slr_cols >= 0) &
            (slr_cols < slr_data.shape[1])
    )

    sea_values_2d[rows[valid], cols[valid]] = (
        slr_data[slr_rows_near[valid], slr_cols_near[valid]]
    )

    return sea_values_2d


def nearest_valid_slr(
        slr_data,
        slr_rows,
        slr_cols,
        radius=30
):
    """
        Find the nearest valid sea-level rise (SLR) pixel for each input
        pixel coordinate using a Euclidean distance transform.

        Identifies the nearest finite SLR value for each input coordinate
        and retrieves its row and column indices. Coordinates outside the
        raster bounds are ignored, and only nearest pixels within the
        specified search radius are considered valid.

        Parameters
        ----------
        slr_data : numpy.ndarray
            2D array containing sea-level rise (SLR) values. Non-finite
            values are considered invalid pixels.
        slr_rows : numpy.ndarray
            Array of row coordinates of the input pixels to process.
        slr_cols : numpy.ndarray
            Array of column coordinates of the input pixels to process.
        radius : float, optional
            Maximum Euclidean distance, in pixels, allowed between an input
            coordinate and its nearest valid SLR pixel. Defaults to 30.

        Returns
        -------
        tuple
            A tuple containing four arrays:

            - nearest_rows (numpy.ndarray): Row indices of the nearest
              valid SLR pixels. Initialized to -1 for out-of-bounds
              coordinates.
            - nearest_cols (numpy.ndarray): Column indices of the nearest
              valid SLR pixels. Initialized to -1 for out-of-bounds
              coordinates.
            - nearest_distance (numpy.ndarray): Euclidean distance to the
              nearest valid SLR pixel, in pixels. Defaults to infinity
              for out-of-bounds coordinates.
            - valid (numpy.ndarray): Boolean array indicating whether an
              input coordinate is within the raster bounds and its nearest
              valid SLR pixel is within the specified radius.

        Notes
        -----
        - Euclidean distances are computed using
          scipy.ndimage.distance_transform_edt.
        - Only finite SLR values are considered valid.
        - Coordinates outside the raster bounds are excluded from indexing.
        - The search radius is expressed in raster pixels, not geographic
          distance units.
    """
    nrows, ncols = slr_data.shape

    # Pixels initiaux qui sont dans le raster SLR
    inside = (
            (slr_rows >= 0) &
            (slr_rows < nrows) &
            (slr_cols >= 0) &
            (slr_cols < ncols)
    )

    # Résultats par défaut
    nearest_rows = np.full(
        slr_rows.shape,
        -1,
        dtype=np.int64
    )

    nearest_cols = np.full(
        slr_cols.shape,
        -1,
        dtype=np.int64
    )

    nearest_distance = np.full(
        slr_rows.shape,
        np.inf,
        dtype=np.float32
    )

    # Pixels SLR ayant une valeur
    valid_slr = np.isfinite(slr_data)

    # Distance au pixel SLR valide le plus proche
    distance, indices = distance_transform_edt(
        ~valid_slr,
        return_distances=True,
        return_indices=True
    )

    # IMPORTANT :
    # on indexe les indices uniquement avec les coordonnées
    # qui sont dans le raster
    if np.any(inside):
        r = slr_rows[inside]
        c = slr_cols[inside]

        nearest_rows[inside] = indices[0, r, c]
        nearest_cols[inside] = indices[1, r, c]

        nearest_distance[inside] = distance[r, c]

    # Seulement les pixels trouvés à <= radius
    valid = (
            inside &
            (nearest_distance <= radius)
    )

    return (
        nearest_rows,
        nearest_cols,
        nearest_distance,
        valid
    )
