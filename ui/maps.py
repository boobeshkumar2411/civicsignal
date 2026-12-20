"""OpenStreetMap maps. Free, with no key or account."""
import folium
from streamlit_folium import st_folium

from civicsignal.domain import DISTRICTS, STATUS_COLORS
from ui.components import esc


def report_map(reports, district, *, key, picked=None, height=460):
    """Shows the district's reports. Returns (lat, lng) when a spot was clicked."""
    # The base map depends only on the district, so markers can change without it jumping.
    base = folium.Map(DISTRICTS[district], zoom_start=13, tiles="OpenStreetMap", control_scale=True)
    layer = folium.FeatureGroup("Reports")
    for report in reports:
        if report.district != district:
            continue
        folium.CircleMarker(
            (report.latitude, report.longitude), radius=10, color="#ffffff", weight=3, fill=True, fill_opacity=1,
            fill_color=STATUS_COLORS[report.status], bubbling_mouse_events=False, tooltip=report.issue.label,
            popup=folium.Popup(f"<b>{report.issue.label}</b><br>{report.id}, {esc(report.place)}<br>{report.status_label}", max_width=240),
        ).add_to(layer)
    if picked:
        folium.Marker(picked, tooltip="Selected spot", icon=folium.Icon(color="red", icon="map-marker")).add_to(layer)
    result = st_folium(base, key=f"{key}-{district}", height=height, use_container_width=True,
                       feature_group_to_add=layer, returned_objects=["last_clicked"])
    clicked = (result or {}).get("last_clicked")
    return (clicked["lat"], clicked["lng"]) if clicked else None
