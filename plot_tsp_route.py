import plotly.graph_objects as go

TSP_FILE = "usa13509.tsp"
ROUTE_FILE = "best_route.txt"
OUTPUT_HTML = "tsp_us_overlay.html"


def read_tsp_coords(filename):
    coords = {}
    reading = False

    with open(filename, "r") as f:
        for line in f:
            line = line.strip()

            if line == "NODE_COORD_SECTION":
                reading = True
                continue

            if line == "EOF":
                break

            if reading and line:
                parts = line.split()
                city = int(parts[0])
                x = float(parts[1])
                y = float(parts[2])
                coords[city] = (x, y)

    return coords


def read_route(filename):
    route = []

    with open(filename, "r") as f:
        for line in f:
            line = line.strip().replace(",", " ")
            for part in line.split():
                if part.isdigit():
                    route.append(int(part))

    return route


def convert_to_lon_lat(coords):
    """
    Approximate conversion from the TSP Euclidean coordinates
    to longitude/latitude ranges over the continental US.
    This is for visualization only.
    """
    xs = [p[0] for p in coords.values()]
    ys = [p[1] for p in coords.values()]

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)

    lon_min, lon_max = -125, -66
    lat_min, lat_max = 24, 50

    converted = {}

    for city, (x, y) in coords.items():
        # y controls east/west, but needs to be inverted
        lon = lon_min + ((max_y - y) / (max_y - min_y)) * (lon_max - lon_min)

        # x controls north/south
        lat = lat_min + ((x - min_x) / (max_x - min_x)) * (lat_max - lat_min)

        converted[city] = (lon, lat)

    return converted


def main():
    print("Reading files...")
    coords = read_tsp_coords(TSP_FILE)
    route = read_route(ROUTE_FILE)

    if not route:
        raise ValueError("No route found in best_route.txt")

    geo = convert_to_lon_lat(coords)

    start_city = route[0]
    end_city = route[-1]

    route_closed = route + [start_city]

    route_lons = [geo[c][0] for c in route_closed]
    route_lats = [geo[c][1] for c in route_closed]

    city_lons = [geo[c][0] for c in coords]
    city_lats = [geo[c][1] for c in coords]

    fig = go.Figure()

    # Cities
    fig.add_trace(go.Scattergeo(
        lon=city_lons,
        lat=city_lats,
        mode="markers",
        marker=dict(size=2, opacity=0.35),
        name="Cities"
    ))

    # Route
    fig.add_trace(go.Scattergeo(
        lon=route_lons,
        lat=route_lats,
        mode="lines",
        line=dict(width=1),
        name="TSP Route"
    ))

    # Start city
    fig.add_trace(go.Scattergeo(
        lon=[geo[start_city][0]],
        lat=[geo[start_city][1]],
        mode="markers+text",
        marker=dict(size=12),
        text=[f"Start: {start_city}"],
        textposition="top right",
        name=f"Start city {start_city}"
    ))

    # Ending city
    fig.add_trace(go.Scattergeo(
        lon=[geo[end_city][0]],
        lat=[geo[end_city][1]],
        mode="markers+text",
        marker=dict(size=12, symbol="x"),
        text=[f"End: {end_city}"],
        textposition="bottom right",
        name=f"Ending city {end_city}"
    ))

    fig.update_layout(
        title="TSP Route Overlaid on U.S. Map",
        geo=dict(
            scope="usa",
            projection_type="albers usa",
            showland=True,
            landcolor="rgb(240, 240, 240)",
            showlakes=True,
            lakecolor="rgb(220, 235, 255)",
            showcountries=True,
            showsubunits=True
        ),
        width=1400,
        height=850
    )

    fig.write_html(OUTPUT_HTML)
    print(f"Saved map as {OUTPUT_HTML}")


if __name__ == "__main__":
    main()