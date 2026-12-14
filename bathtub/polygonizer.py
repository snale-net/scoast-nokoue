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

from concurrent.futures import ProcessPoolExecutor

import logging
import numpy as np
import shapely
from affine import Affine
from itertools import islice
from rasterio.features import shapes
from shapely.geometry import shape, MultiPolygon
from shapely.ops import unary_union


def _simplify_wkb_batch(args):
    """
    Compute simplication for each worker.
    Batch of WKB geometries.
    """
    wkbs, tolerance, preserve_topology = args

    results = []

    for wkb in wkbs:
        geom = shapely.from_wkb(wkb)

        simplified = shapely.simplify(
            geom,
            tolerance=tolerance,
            preserve_topology=preserve_topology
        )

        results.append(shapely.to_wkb(simplified))

    return results


def _batch_generator(iterator, batch_size):
    """Util function to build geometries batch."""
    while True:
        batch = list(islice(iterator, batch_size))

        if not batch:
            break

        yield batch


def parallel_raster_simplify(
        mask,
        transform,
        tolerance=1.0,
        n_workers=8,
        batch_size=64,
        preserve_topology=True,
        connectivity=4,
        simplify_enabled=False
):
    """
    Polygonize a raster binary mask and simplify polygons in parallel.

    Parameters
    ----------
    mask : numpy.ndarray
        Binary mask (0 or 1).
    transform : Affine
        Affine Rasterio transformation.
    tolerance : float
        Tolerance in pixels.
    n_workers : int
        Number of parallel workers.
    batch_size : int
        Number of geometry by batch.
    preserve_topology : bool
        Preserve topology for each polygon.
    connectivity : int
        Connectivity : 4 ou 8.
    simplify_enabled : bool, optional
           Enable polygon geometry simplification. Defaults to False.

    Returns
    -------
    MultiPolygon
        Simplified polygons
    """

    # Convert mask to array if needed
    mask = np.asarray(mask)

    if mask.dtype != np.uint8:
        mask = mask.astype(np.uint8)

    # Transform pixel tolerance to CRS unit
    pixel_width = np.hypot(transform.a, transform.d)
    pixel_height = np.hypot(transform.b, transform.e)

    tolerance_map = tolerance * min(
        pixel_width,
        pixel_height
    )

    # Function to polygonize the raster binary mask
    def polygon_generator():
        for geom, value in shapes(
                mask,
                mask=(mask == 1),
                transform=transform,
                connectivity=connectivity
        ):
            if value == 1:
                yield shapely.to_wkb(shape(geom))

    polygons = []

    if simplify_enabled:
        # Polygonize and simplify in parallel
        with ProcessPoolExecutor(
                max_workers=n_workers
        ) as executor:

            batches = _batch_generator(
                polygon_generator(),
                batch_size
            )

            tasks = (
                (batch, tolerance_map, preserve_topology)
                for batch in batches
            )

            for result_batch in executor.map(
                    _simplify_wkb_batch,
                    tasks,
                    chunksize=1
            ):
                polygons.extend(
                    shapely.from_wkb(wkb)
                    for wkb in result_batch
                )

    else:
        # Polygonize in sequential
        polygons.extend(
            shapely.from_wkb(wkb)
            for wkb in polygon_generator()
        )

    # Remove empty geometries
    polygons = [
        polygon for polygon in polygons
        if not polygon.is_empty
    ]

    # Merge all polygons together
    result = unary_union(polygons)

    return result
