import json
import logging

import geopandas as gpd
import numpy as np
import pyarrow.parquet as pq
from affine import Affine
from osgeo import gdal

from bathtub.polygonizer import parallel_raster_simplify

"""
Raster input/output utilities for bathtub modelling.

Functions above provide functions to read, write and export geospatial
raster data using GDAL and NumPy. It supports GeoTIFF and Cloud
Optimized GeoTIFF (COG) formats, as well as polygonization of raster
flood extents into GeoParquet files.

List of functions
---------
read_img(filename, is_convert_nan=True, is_verbose=False, tofloat_16=False)
    Read a raster file and retrieve its pixel values and spatial metadata.

write_img(file_path, im_proj, im_geotrans, im_data, dtype=None,
          nodata_fill_value=-32768.)
    Write a NumPy array to a georeferenced GeoTIFF file.

write_cog(file_path, im_proj, im_geotrans, im_data, dtype=None,
          nodata_fill_value=-32768.)
    Write a NumPy array to a Cloud Optimized GeoTIFF (COG) file.

write_flood_extent_to_parquet(file_path, im_proj, im_geotrans,
                              im_data, enable_simplification=False)
    Convert a flood extent raster into polygons and export the result
    to GeoParquet.

Notes
-----
- Raster reading and writing are handled using GDAL.
- Raster data is represented as NumPy arrays.
- Spatial metadata includes the coordinate reference system (CRS)
  and GDAL geotransform.
- NoData values can be converted to NaN when reading raster data.
- GeoTIFF and COG outputs support configurable data types and NoData
  values.
- COG files use tiled storage, compression and overviews to optimize
  remote access.
- Flood extent polygonization supports optional parallel geometry
  simplification.
"""


def read_img(filename, is_convert_nan=True, is_verbose=False, tofloat_16=False):
    dataset = gdal.Open(filename)
    im_width = dataset.RasterXSize
    im_height = dataset.RasterYSize
    im_proj = dataset.GetProjection()
    im_geotrans = dataset.GetGeoTransform()
    no_data = dataset.GetRasterBand(1).GetNoDataValue()
    im_data = dataset.GetRasterBand(1).ReadAsArray(0, 0, im_width, im_height)
    if tofloat_16:
        im_data = im_data.astype(np.float16)
    if is_convert_nan:
        im_data = im_data.astype(np.float32)
        im_data[im_data == no_data] = np.nan
    if is_verbose:
        return im_data, im_proj, im_geotrans
    else:
        return im_data


def write_img(file_path, im_proj, im_geotrans, im_data, dtype=None, nodata_fill_value=-32768.):
    """
       Write a NumPy array to a georeferenced GeoTIFF raster file.

       The output raster is created using the GDAL GeoTIFF driver with LZW
       compression. The spatial reference system and geotransformation are
       defined by the provided projection and geotransform parameters.

       NaN values in the input array are replaced with the specified NoData
       value.

       Parameters
       ----------
       file_path : str
           Path to the output GeoTIFF file.

       im_proj : str
           Projection definition of the raster in WKT format.

       im_geotrans : tuple or list
           Geotransformation coefficients defining the raster's spatial
           extent, resolution and origin, following the GDAL convention.

       im_data : numpy.ndarray
           Raster data to write. Can be either:
           - A 2D array with shape (height, width) for a single-band raster.
           - A 3D array with shape (bands, height, width) for a multi-band raster.

       dtype : int, optional
           GDAL data type used to store the raster (e.g. gdal.GDT_Float32).
           If None, the data type is inferred from the input array:
           - int8  -> gdal.GDT_Byte
           - int16 -> gdal.GDT_UInt16
           - Other types -> gdal.GDT_Float32

       nodata_fill_value : float, optional
           NoData value assigned to the output raster bands. NaN values in the
           input array are replaced with this value when it is not None.
           If None, NaN values are preserved and no NoData value is assigned.
           Defaults to -32768.

       Returns
       -------
       None

       Notes
       -----
       The output GeoTIFF is compressed using LZW compression.

       The input array may be modified in place if it contains NaN values.
    """
    logging.info(f"Writing TIFF file {file_path}")

    if dtype is None:
        if 'int8' in im_data.dtype.name:
            datatype = gdal.GDT_Byte
        elif 'int16' in im_data.dtype.name:
            datatype = gdal.GDT_UInt16
        else:
            datatype = gdal.GDT_Float32
    else:
        datatype = dtype

    if len(im_data.shape) == 2:
        im_bands, (im_height, im_width) = 1, im_data.shape
    else:
        im_bands, im_height, im_width = im_data.shape

    if np.any(np.isnan(im_data)) and nodata_fill_value is not None:
        # Replace nan values with nodata
        logging.debug(f"Replacing NaN values by {nodata_fill_value}")
        im_data[np.isnan(im_data)] = nodata_fill_value

    driver = gdal.GetDriverByName("GTiff")
    dataset = driver.Create(file_path, im_width, im_height, im_bands, datatype, options=['COMPRESS=LZW'])
    dataset.SetGeoTransform(im_geotrans)
    dataset.SetProjection(im_proj)

    if im_bands == 1:
        dataset.GetRasterBand(1).WriteArray(im_data)
        if nodata_fill_value is not None:
            dataset.GetRasterBand(1).SetNoDataValue(nodata_fill_value)
    else:
        for i in range(im_bands):
            dataset.GetRasterBand(i + 1).WriteArray(im_data[i])
            if nodata_fill_value is not None:
                dataset.GetRasterBand(i + 1).SetNoDataValue(nodata_fill_value)
    del dataset


def write_cog(file_path,
              im_proj,
              im_geotrans,
              im_data,
              dtype=None,
              nodata_fill_value=-32768.,
              metadata=None
              ):
    """
        Write a NumPy array to a Cloud Optimized GeoTIFF (COG) file.

        The raster is first created in memory using the GDAL MEM driver, then
        translated into a Cloud Optimized GeoTIFF using the GDAL COG driver.

        The output raster includes DEFLATE compression, automatically generated
        overviews and tiled storage to optimize remote access and visualization.

        NaN values in the input array are replaced with the specified NoData
        value, if provided.

        Parameters
        ----------
        file_path : str
            Path to the output Cloud Optimized GeoTIFF file.

        im_proj : str
            Projection definition of the raster in WKT format.

        im_geotrans : tuple or list
            Geotransformation coefficients defining the raster's spatial
            extent, resolution and origin, following the GDAL convention.

        im_data : numpy.ndarray
            Raster data to write. Can be either:
            - A 2D array with shape (height, width) for a single-band raster.
            - A 3D array with shape (bands, height, width) for a multi-band raster.

        dtype : int, optional
            GDAL data type used to store the raster (e.g. gdal.GDT_Float32).
            If None, the data type is inferred from the input array:
            - int8  -> gdal.GDT_Byte
            - int16 -> gdal.GDT_UInt16
            - Other types -> gdal.GDT_Float32

        nodata_fill_value : float or None, optional
            NoData value assigned to the output raster bands. NaN values in the
            input array are replaced with this value when it is not None.
            If None, NaN values are preserved and no NoData value is assigned.
            Defaults to -32768.

        medadata : dict, optional
           Metadata information of levels

        Returns
        -------
        None

        Notes
        -----
        The output raster is generated with the following COG creation options:
        - COMPRESS=DEFLATE: DEFLATE compression.
        - PREDICTOR=FLOATING_POINT: Floating-point prediction for compression.
        - BLOCKSIZE=512: Tile size of 512 x 512 pixels.
        - OVERVIEWS=AUTO: Automatic overview generation.
        - BIGTIFF=IF_SAFER: Enables BigTIFF when required by the output size.

        The input array may be modified in place if it contains NaN values.
    """
    logging.info(f"Writing COG file {file_path}")

    if dtype is None:
        if 'int8' in im_data.dtype.name:
            datatype = gdal.GDT_Byte
        elif 'int16' in im_data.dtype.name:
            datatype = gdal.GDT_UInt16
        else:
            datatype = gdal.GDT_Float32
    else:
        datatype = dtype

    if len(im_data.shape) == 2:
        im_bands, (im_height, im_width) = 1, im_data.shape
    else:
        im_bands, im_height, im_width = im_data.shape

    if np.any(np.isnan(im_data)) and nodata_fill_value is not None:
        # Replace nan values with nodata
        logging.debug(f"Replacing NaN values by {nodata_fill_value}")
        im_data[np.isnan(im_data)] = nodata_fill_value

    driver = gdal.GetDriverByName("MEM")
    dataset = driver.Create("", im_width, im_height, im_bands, datatype)
    dataset.SetGeoTransform(im_geotrans)
    dataset.SetProjection(im_proj)

    if im_bands == 1:
        dataset.GetRasterBand(1).WriteArray(im_data)
        if nodata_fill_value is not None:
            dataset.GetRasterBand(1).SetNoDataValue(nodata_fill_value)
    else:
        for i in range(im_bands):
            dataset.GetRasterBand(i + 1).WriteArray(im_data[i])
            if nodata_fill_value is not None:
                dataset.GetRasterBand(i + 1).SetNoDataValue(nodata_fill_value)

    # Reformat metadata for gdal
    metadata_gdal = {
        key: json.dumps(value, ensure_ascii=False)
        if isinstance(value, (dict, list))
        else str(value)
        for key, value in metadata.items()
    }

    # Add metadata to the dataset
    dataset.SetMetadata({
        **(dataset.GetMetadata() or {}),
        **metadata_gdal
    })

    gdal.Warp(
        file_path,
        dataset,
        format="COG",
        dstSRS="EPSG:3857",
        resampleAlg="bilinear",
        copyMetadata=True,
        creationOptions=[
            "TILING_SCHEME=GoogleMapsCompatible",
            "COMPRESS=DEFLATE",
            "ALIGNED_LEVELS=4",
            "OVERVIEW_RESAMPLING=AVERAGE",
            "OVERVIEWS=IGNORE_EXISTING",
            "NUM_THREADS=ALL_CPUS",
        ]
    )
    del dataset


def write_flood_extent_to_parquet(
        file_path,
        im_proj,
        im_geotrans,
        im_data,
        enable_simplification=False,
        metadata=None
):
    """
       Convert a flood extent raster into polygons and export the result.

       Valid raster pixels (non-NaN values) are polygonized using parallel
       processing. Geometry simplification can optionally be enabled.

       The resulting geometry is stored in a GeoDataFrame and exported to
       GeoParquet.

       Parameters
       ----------
       file_path : str
           Output path of the GeoParquet file.
       im_proj : str or CRS
           Coordinate Reference System (CRS) of the input raster.
       im_geotrans : tuple
           GDAL geotransform defining the raster's spatial transformation.
       im_data : numpy.ndarray
           Input raster data. Non-NaN pixels are considered part of the
           flood extent.
       enable_simplification : bool, optional
           Enable polygon geometry simplification. Defaults to False.
       medadata : dict, optional
           Metadata information of levels

       Returns
       -------
       None

       Notes
       -----
       - Polygonization uses 4-connectivity.
       - Simplification tolerance is set to 1.0.
       - Topology preservation is enabled during simplification.
       - Processing uses up to 12 worker processes.
       - Raster data is processed in batches of 64.
    """
    mask = ~np.isnan(im_data)

    # Convert GDAL geotransform to Affine Rasterio
    transform = Affine.from_gdal(*im_geotrans)

    logging.info(f"Starting raster polygonization {'with simplification' if enable_simplification else ''}")
    merged = parallel_raster_simplify(
        mask=mask,
        transform=transform,
        tolerance=1.0,
        n_workers=12,
        batch_size=64,
        preserve_topology=True,
        connectivity=4,
        simplify_enabled=enable_simplification
    )

    # Create GeoDataFrame and save
    gdf = gpd.GeoDataFrame(
        {"id": [1]},
        geometry=[merged],
        crs=im_proj
    )

    logging.info(f"Writing geoparquet {file_path}")
    gdf.to_parquet(file_path, index=False)
    to_parquet_with_metadata(gdf, file_path, metadata)


def to_parquet_with_metadata(gdf, file_path, metadata):
    # 2. Lecture de la table Parquet
    table = pq.read_table(file_path)

    # 3. Récupération des métadonnées existantes
    existing_metadata = table.schema.metadata or {}

    # 4. Conversion des métadonnées personnalisées
    custom_metadata = {
        str(k).encode(): (
            json.dumps(v).encode() if isinstance(v, (dict, list))
            else str(v).encode()
        )
        for k, v in metadata.items()
    }

    # 5. Ajout sans écraser les métadonnées GeoParquet
    table = table.replace_schema_metadata({
        **existing_metadata,
        **custom_metadata
    })

    # 6. Réécriture du fichier
    pq.write_table(table, file_path)
