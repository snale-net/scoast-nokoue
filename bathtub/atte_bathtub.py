# Python code for an improved geometric inundation model considering hydrological connectivity and attenuation.
# Forked from https://github.com/geoye/attenuated_bathtub
# Adapted and Optimized with Numba
import logging
from queue import Queue

import numpy as np
from numba import njit

from bathtub.utils import inf2nan


def initialize_queue(border):
    """
        Initialize a queue with the coordinates of valid border pixels.

        Extracts the coordinates of all non-infinite values in the input array
        and inserts them into a FIFO queue.

        Parameters
        ----------
        border : numpy.ndarray
            Input array representing border values. Infinite values are ignored.

        Returns
        -------
        Queue
            FIFO queue containing the coordinates (row, column) of all
            non-infinite pixels.
    """
    ini_list = np.column_stack(np.where(~np.isinf(border))).tolist()
    q = Queue()
    for idx in ini_list:
        q.put(idx)
    return q


def fast_atte_bathtub(dem, border_data, all_mask, atte_factor=0.02):
    """
        Compute flood depths using an optimized bathtub model with sea-level
        propagation from initial coastal boundary pixels.

        Initializes a queue with valid boundary pixels and propagates the
        sea-level rise across connected land cells using an optimized
        queue-based algorithm.

        The resulting water surface elevation is converted into flood depth
        by subtracting the Digital Elevation Model (DEM).

        Parameters
        ----------
        dem : numpy.ndarray
            Digital Elevation Model (DEM) containing terrain elevation values.
            Non-finite values are considered invalid or non-land cells.
        border_data : numpy.ndarray
            Initial water surface elevation or boundary data. Non-infinite
            values define the initial propagation pixels.
        all_mask : numpy.ndarray
            Binary mask defining the areas where flood depth should be
            calculated. Pixels equal to 1 are retained in the output.
        atte_factor : float, optional
            Sea-level rise propagation factor used by the propagation
            algorithm. Defaults to 0.02.

        Returns
        -------
        numpy.ndarray
            Flood depth array in the same shape as the input DEM. Pixels
            outside the specified mask or without valid elevation data
            are represented by NaN.

        Notes
        -----
        - Only finite DEM values are considered land cells.
        - Flood propagation is initialized from non-infinite boundary pixels.
        - A preallocated queue and an occupancy mask are used to optimize
          propagation performance and avoid duplicate queue entries.
        - Flood depth is calculated as the propagated water surface elevation
          minus the terrain elevation.
    """
    land_mask = np.isfinite(dem)

    initial_queue = np.column_stack(
        np.where(~np.isinf(border_data))
    )

    n_initial = len(initial_queue)

    nrows, ncols = dem.shape

    queue = np.empty(
        dem.size,
        dtype=np.int64
    )

    in_queue = np.zeros(
        dem.shape,
        dtype=np.bool_
    )

    queue[:n_initial] = (
            initial_queue[:, 0] * ncols
            + initial_queue[:, 1]
    )

    in_queue[
        initial_queue[:, 0],
        initial_queue[:, 1]
    ] = True

    border_data, processed, updates, status = propagate_slr(
        dem,
        land_mask,
        border_data,
        queue,
        in_queue,
        atte_factor,
        n_initial
    )

    logging.debug("Processed:", processed)
    logging.debug("Updates:", updates)
    logging.debug("Status:", status)

    flood_depth = np.where(
        all_mask == 1,
        border_data,
        np.nan
    )

    flood_depth = inf2nan(flood_depth) - dem
    return flood_depth


@njit
def propagate_slr(
        dem,
        land_mask,
        border_data,
        queue,
        in_queue,
        atte_factor,
        n_initial
):
    nrows, ncols = dem.shape
    max_queue = queue.size

    dx = np.array(
        [-1, 1, 0, 0, -1, -1, 1, 1],
        dtype=np.int32
    )

    dy = np.array(
        [0, 0, -1, 1, -1, 1, -1, 1],
        dtype=np.int32
    )

    # Circular queue
    head = 0
    tail = n_initial
    queue_size = n_initial

    processed = 0
    updates = 0

    while queue_size > 0:

        # Get queue element
        idx = queue[head]

        head += 1
        if head >= max_queue:
            head = 0

        queue_size -= 1
        processed += 1

        x = idx // ncols
        y = idx % ncols

        in_queue[x, y] = False

        current_slr = border_data[x, y]
        new_slr = current_slr - atte_factor

        for k in range(8):

            nx = x + dx[k]
            ny = y + dy[k]

            # Boundary
            if nx < 0 or nx >= nrows:
                continue

            if ny < 0 or ny >= ncols:
                continue

            # Land only
            if not land_mask[nx, ny]:
                continue

            # Valid DEM
            if np.isnan(dem[nx, ny]):
                continue

            # Flood condition
            if dem[nx, ny] >= new_slr:
                continue

            # No improvement
            if new_slr <= border_data[nx, ny]:
                continue

            # Update
            border_data[nx, ny] = new_slr
            updates += 1

            # Add to queue
            if not in_queue[nx, ny]:

                # Check queue capacity
                if queue_size >= max_queue:
                    return border_data, processed, updates, -1

                queue[tail] = nx * ncols + ny

                tail += 1
                if tail >= max_queue:
                    tail = 0

                queue_size += 1

                in_queue[nx, ny] = True

    return border_data, processed, updates, 0
