import h3
import pandas as pd
import plotly.express as px

MADRID = {"lat": 40.43, "lon": -3.68}


def hexagons(cells) -> dict:
    """GeoJSON polygons for H3 cells (GeoJSON wants lon, lat)."""
    features = []
    for c in cells:
        ring = [(lon, lat) for lat, lon in h3.cell_to_boundary(c)]
        geometry = {"type": "Polygon", "coordinates": [ring + ring[:1]]}
        features.append({"type": "Feature", "id": c, "geometry": geometry})
    return {"type": "FeatureCollection", "features": features}


def hex_map(df: pd.DataFrame, value: str, title: str, scale: str = "YlOrRd"):
    """Choropleth of `value` per H3 cell; `df` needs columns h3, name, value."""
    return px.choropleth_map(
        df,
        geojson=hexagons(df.h3),
        locations="h3",
        color=value,
        hover_name="name",
        color_continuous_scale=scale,
        map_style="carto-positron",
        center=MADRID,
        zoom=10.3,
        opacity=0.75,
        title=title,
        height=600,
    )
