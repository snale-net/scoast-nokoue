# SCOAST Nokoue

**SCOAST Nokoue** is a Python package providing data processing and transformation tools for the use case Nokoue of the SCOast-DT project, with a focus on the Nokoué lagoon modelling system based on SYMPHONIE.

The project brings together several components for model configuration, spatial data processing and flood-related computing.

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Requirements](#requirements)
- [Installation](#installation)
- [Docker](#docker)
- [Components](#components)
  - [Bathtub](#bathtub)
  - [ConfigBuilder](#configbuilder)
  - [SpatialETL](#spatialetl)
- [Dependencies](#dependencies)
- [License](#license)

## Overview

The `scoast-nokoue` package provides a set of tools dedicated to the processing of geographical and hydrodynamic data associated with the Nokoué lagoon.

It is organized around three main components:

- **Bathtub**: tools dedicated to flood-related processing.
- **ConfigBuilder**: configuration generation and preparation for SYMPHONIE simulations.
- **SpatialETL**: spatial data extraction and transformation for Nokoué model datasets.

The package extends the SpatialETL framework with Nokoué-specific data providers and processing capabilities.

## Architecture

The repository is organized as follows:

```text
scoast-nokoue/
│
├── bathtub/
│
├── configbuilder/
│   └── providers/
│       └── symphonie/
│           └── nokoue/
│               └── v1/
│                   └── notebook/
│
├── scripts/
│   ├── bathtub/
│   ├── configbuilder/
│   └── spatialetl/
│
├── spatialetl/
│   └── providers/
│       └── nokoue/
│           ├── coverage/
│           │   ├── matlab/
│           │   ├── shape/
│           │   └── symphonie/
│           │
│           ├── operator/
│           │
│           └── point/
│               ├── matlab/
│               └── symphonie/
│
├── Dockerfile
├── pyproject.toml
├── setup.py
└── README.md
```

## Requirements

The project requires:

- Python >= 3.12
- GDAL and its Python bindings (through the relevant spatial dependencies)
- Access to the private SNALE GitHub repositories `config-builder-providers-symphonie` required by the installation process.

The project uses `uv` for Python package installation in its Docker build process.

## Installation

### Install from source

Clone the repository:

```bash
git clone https://github.com/snale-net/scoast-nokoue.git
cd scoast-nokoue
```

Install the package:

```bash
pip install .
```

Alternatively, using `uv`:

```bash
uv pip install .
```

**Note:** Some dependencies are hosted in private or SSH-accessible GitHub repositories. Make sure your SSH credentials and repository access are configured before installation.

## Docker

A Docker image is provided to run the SCOAST Nokoué processing environment.

### Available image

The prebuilt Docker image is available on TREX:

```text
/work/DTF/common/UC/SCOAST/NK/SYMPHONIE-v1.0/containers/
```

Image naming convention:

```text
scoast-nokoue-v1.X.tar
```

### Load the Docker image

```bash
docker load -i scoast-nokoue-v1.X.tar
```

### Build the Docker image

The repository includes a multi-stage Dockerfile based on the `spatialetl:0.2.3` image.

```bash
docker build --ssh default=$SSH_AUTH_SOCK --target prod -t scoast-nokoue:latest .
```

The build requires SSH access to the GitHub dependencies.

## Components

### Bathtub

The Bathtub component contains tools dedicated to flood-related processing.

Its associated scripts are located in:

```text
scripts/bathtub/
```

### ConfigBuilder

ConfigBuilder provides configuration-related tools for the Nokoué modelling system.

The repository includes a SYMPHONIE-specific configuration provider:

```text
configbuilder/providers/symphonie/nokoue/v1/
```

Associated scripts are available in:

```text
scripts/configbuilder/
```

### SpatialETL

SpatialETL extends the SpatialETL framework with Nokoué-specific data providers.

It supports several data source formats and model interfaces.

The implementation is organized into three main areas:

| Module | Description |
|---|---|
| `coverage/matlab` | MATLAB coverage data providers |
| `coverage/shape` | Shapefile coverage data providers |
| `coverage/symphonie` | SYMPHONIE coverage data providers |
| `operator` | Spatial data processing operators |
| `point/matlab` | MATLAB point data providers |
| `point/symphonie` | SYMPHONIE point data providers |

Associated execution scripts are located in:

```text
scripts/spatialetl/
```

## Dependencies

The main Python dependencies are defined in `pyproject.toml`.

| Dependency | Purpose |
|---|---|
| `spatialetl >= 0.2.3` | Spatial data extraction and transformation framework |
| `spatialetl-providers-common-interpcgal >= 0.1` | Common interpolation providers |
| `spatialetl-providers-symphonie >= 0.0.2` | SYMPHONIE data providers |
| `spatialetl-providers-common-gdal >= 0.0.2` | GDAL-based data providers |
| `model-configbuilder == 0.1.0` | Model configuration generation |
| `model-configbuilder-providers-symphonie == 0.1` | SYMPHONIE configuration provider |
| `numba == 0.68.0` | Numerical acceleration |
| `matplotlib == 3.11.2` | Data visualization |

## License

This project is distributed under the MIT License.

Copyright (c) 2024 SNALE - French SAS Company.

See the project license terms for further details.
