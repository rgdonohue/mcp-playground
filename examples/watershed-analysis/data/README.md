# Input Data Directory

Place your input data files here for watershed analysis.

## Required Files

### Digital Elevation Model (DEM)
- **Filename**: `elevation.tif`
- **Format**: GeoTIFF
- **Coordinate System**: Projected CRS (UTM recommended)
- **Resolution**: 10-30 meters typical
- **Data Type**: 32-bit float or 16-bit integer
- **Units**: Meters above sea level

### Sample Data Sources

For testing, you can download sample DEMs from:
- **USGS National Map**: https://apps.nationalmap.gov/downloader/
- **NASA SRTM**: https://earthexplorer.usgs.gov/
- **ASTER GDEM**: https://search.earthdata.nasa.gov/
- **Copernicus DEM**: https://portal.opentopography.org/

## Optional Files

### Study Area Boundary
- **Filename**: `study_area.shp` (with .shx, .dbf, .prj files)
- **Format**: Shapefile or GeoJSON
- **Purpose**: Clip analysis to specific region
- **Coordinate System**: Should match or be compatible with DEM

### Example File Structure

```
data/
├── elevation.tif          # Required: DEM data
├── study_area.shp         # Optional: boundary mask
├── study_area.shx
├── study_area.dbf
├── study_area.prj
└── README.md             # This file
```

## Data Preparation Tips

### DEM Quality
- Remove any NoData values within study area
- Ensure consistent units (meters)
- Check for elevation artifacts or outliers
- Verify spatial extent covers pour point location

### Coordinate Systems
- Use projected coordinate systems for accurate area calculations
- UTM zones work well for watershed analysis
- Avoid geographic coordinates (lat/lon) for processing
- Ensure all data uses the same coordinate system

### File Size Considerations
- Large DEMs (>1GB) may require significant processing time
- Consider clipping to study area before processing
- Tile large datasets for memory efficiency
- Monitor available disk space for intermediate outputs

## Validation

Before running the workflow, verify your data:

```bash
# Check DEM information
gdalinfo elevation.tif

# View DEM statistics
gdalinfo -stats elevation.tif

# Check coordinate system
gdalinfo -proj4 elevation.tif

# Preview data extent
gdalinfo -checksum elevation.tif
```