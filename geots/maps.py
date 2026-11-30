import h3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from geots.data import load_stations
from geots.features import poi_points

MADRID = {"lat": 40.43, "lon": -3.68}
POI_COLORS = {"center": "royalblue", "airport": "black", "park": "green", "road_hub": "magenta"}


def hexagons(cells) -> dict:
    """GeoJSON polygons for H3 cells (GeoJSON wants lon, lat)."""
    features = []
    for c in cells:
        ring = [(lon, lat) for lat, lon in h3.cell_to_boundary(c)]
        geometry = {"type": "Polygon", "coordinates": [ring + ring[:1]]}
        features.append({"type": "Feature", "id": c, "geometry": geometry})
    return {"type": "FeatureCollection", "features": features}


def hex_map(df: pd.DataFrame, value: str, title: str, scale: str = "YlOrRd"):
    """Choropleth of `value` per H3 cell plus the distance-feature stations; `df` needs columns h3, name, value."""
    fig = px.choropleth_map(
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
    for poi, points in poi_points(load_stations()).groupby("poi", sort=False):
        fig.add_trace(go.Scattermap(
            lat=points.lat, lon=points.lon, name=poi.replace("_", " "), text=points.name, hoverinfo="text",
            mode="markers+text", textposition="top right", marker={"size": 12, "color": POI_COLORS[poi]},
        ))
    fig.update_layout(legend={"title": "Distance points (stations)", "x": 0, "y": 1, "bgcolor": "rgba(255,255,255,0.8)"})
    return fig
