# Watershed Analysis Workflow

Complete watershed delineation and analysis using TauDEM, GDAL, and hydrological modeling techniques.

## Overview

This workflow performs automated watershed delineation from a Digital Elevation Model (DEM) and a pour point location. It generates stream networks, watershed boundaries, and comprehensive analysis outputs.

## Features

- **DEM Preprocessing**: Pit filling and flat removal
- **Flow Analysis**: D8 or Dinf flow direction algorithms
- **Stream Network Generation**: Threshold-based stream delineation
- **Pour Point Snapping**: Automatic snapping to nearest stream
- **Watershed Delineation**: Complete catchment boundary generation
- **Quality Validation**: Topology and statistical validation
- **3D Visualization**: Interactive watershed visualization
- **Comprehensive Reporting**: Statistical analysis and HTML reports

## Input Requirements

### Required Files

1. **Digital Elevation Model (DEM)**
   - Format: GeoTIFF (.tif)
   - Coordinate system: Any projected CRS (UTM recommended)
   - Resolution: 10-30 meters typical
   - Place in: `data/elevation.tif`

2. **Pour Point Coordinates**
   - Format: [longitude, latitude] in config.yaml
   - Coordinate system: WGS84 (EPSG:4326)
   - Should be located within or near the DEM extent

### Optional Files

3. **Study Area Boundary** (Optional)
   - Format: Shapefile (.shp) or GeoJSON
   - Use to clip analysis to specific region
   - Place in: `data/study_area.shp`

## Configuration

### Key Parameters

Edit `config.yaml` to customize the analysis:

```yaml
inputs:
  dem_path: "./data/elevation.tif"
  pour_point: [-108.5, 39.2]  # [longitude, latitude]
  mask_path: "./data/study_area.shp"  # optional

parameters:
  # Flow algorithm: "D8" or "Dinf"
  flow_algorithm: "D8"
  
  # Minimum watershed area (square kilometers)
  min_area_sqkm: 1.0
  
  # Stream threshold (number of cells)
  stream_threshold: 1000
  
  # Pour point snapping distance (meters)
  snap_distance: 30
```

### Processing Options

- **fill_pits**: Remove sinks in DEM (recommended: true)
- **remove_flats**: Remove flat areas (recommended: true)
- **validate_topology**: Check output quality (recommended: true)
- **create_3d_visualization**: Generate interactive 3D view
- **calculate_statistics**: Compute watershed metrics

## Outputs

### Primary Results

- `watershed.geojson`: Delineated watershed boundary
- `streams.geojson`: Generated stream network
- `pour_point_snapped.geojson`: Final pour point location
- `watershed_report.html`: Comprehensive analysis report

### Intermediate Products

- `filled_dem.tif`: Preprocessed elevation data
- `flow_direction.tif`: Flow direction grid
- `flow_accumulation.tif`: Flow accumulation grid
- `watershed_stats.json`: Statistical summary

### Visualization

- `watershed_3d.html`: Interactive 3D visualization
- Analysis maps embedded in HTML report

## Usage

### 1. Prepare Data

```bash
# Create data directory and add your DEM
mkdir -p data
# Copy your DEM file to data/elevation.tif
```

### 2. Configure Workflow

```bash
# Edit configuration file
vim config.yaml

# Set your pour point coordinates
# Adjust processing parameters as needed
```

### 3. Test Configuration

```bash
# Validate workflow setup
mcp-playground test
```

### 4. Run Analysis

```bash
# Execute complete workflow
mcp-playground run
```

### 5. View Results

```bash
# Check outputs
ls outputs/

# View analysis report
open outputs/watershed_report.html

# Check processing logs
mcp-playground logs show
```

## Algorithm Details

### Flow Direction Calculation

**D8 Algorithm**: 
- Each cell flows to one of 8 neighboring cells
- Simple and fast
- Good for general watershed analysis

**Dinf Algorithm**:
- Flow can be distributed among multiple neighbors
- More accurate flow representation
- Better for detailed hydrological modeling

### Stream Network Generation

1. Calculate flow accumulation from flow direction
2. Apply threshold to identify streams (cells with accumulation > threshold)
3. Vectorize stream pixels to create network
4. Snap pour point to nearest stream within snap distance

### Watershed Delineation

1. Start from snapped pour point
2. Trace upslope contributing areas using flow direction
3. Generate watershed boundary polygon
4. Validate topology and area calculations

## Quality Control

### Automatic Validation

- **Topology checks**: Ensure watershed is a single polygon
- **Area validation**: Verify minimum area requirements
- **Stream connectivity**: Check pour point connection to network
- **DEM quality**: Identify potential data issues

### Manual Review

- Examine `watershed_report.html` for analysis summary
- Check `watershed_stats.json` for detailed metrics
- Review intermediate outputs for processing quality
- Validate results against known hydrological features

## Troubleshooting

### Common Issues

1. **Pour point not snapping to stream**
   - Increase `snap_distance` parameter
   - Verify pour point coordinates are correct
   - Check if stream threshold is appropriate

2. **Watershed too small/large**
   - Adjust `stream_threshold` parameter
   - Lower threshold = more streams = smaller watersheds
   - Higher threshold = fewer streams = larger watersheds

3. **DEM preprocessing problems**
   - Check DEM projection and units
   - Verify DEM covers pour point location
   - Ensure DEM has valid elevation values

4. **Processing failures**
   - Check logs: `mcp-playground logs show`
   - Verify TauDEM installation
   - Ensure sufficient disk space and memory

### Performance Optimization

- **Large DEMs**: Consider clipping to study area first
- **Memory issues**: Use tiled processing for very large datasets
- **Speed**: Use D8 algorithm instead of Dinf for faster processing
- **Parallel processing**: TauDEM can use multiple CPU cores

## Dependencies

### Required Software

- **TauDEM**: Terrain Analysis Using Digital Elevation Models
- **GDAL**: Geospatial Data Abstraction Library
- **Python**: With geopandas, rasterio, matplotlib packages
- **MPI**: Message Passing Interface (for parallel TauDEM)

### Installation

```bash
# Ubuntu/Debian
sudo apt-get install taudem gdal-bin python3-gdal

# Conda
conda install -c conda-forge taudem gdal geopandas rasterio

# Check installation
mpiexec pitremove --help
gdalinfo --version
```

## Advanced Usage

### Custom Processing Chain

Modify `prompt.yaml` to customize the AI-generated workflow:

- Add custom validation steps
- Include additional analysis tools
- Modify output formats
- Add specialized quality checks

### Batch Processing

Process multiple pour points or study areas:

```bash
# Copy workflow template for each site
for site in site1 site2 site3; do
    cp -r watershed-analysis $site
    # Edit $site/config.yaml for each location
done
```

### Integration with Other Tools

- **QGIS**: Load outputs directly into QGIS for visualization
- **R/Python**: Use outputs for statistical analysis or modeling
- **HEC-RAS**: Export stream network for hydraulic modeling
- **SWAT**: Use watershed boundary for hydrological modeling

## References

- TauDEM Documentation: http://hydrology.usu.edu/taudem/
- GDAL Documentation: https://gdal.org/
- Watershed delineation theory and methods
- Digital elevation model processing best practices