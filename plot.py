import matplotlib.pyplot as plt

TSP_FILE = "usa13509.tsp"
ROUTE_FILE = "best_route.txt"
OUTPUT_IMAGE = "route_plot.png"


def read_tsp_coords(filename):
    coords = {}
    reading_nodes = False

    with open(filename, "r") as f:
        for line in f:
            line = line.strip()

            if line == "NODE_COORD_SECTION":
                reading_nodes = True
                continue

            if line == "EOF":
                break

            if reading_nodes and line:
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
            line = line.strip()
            if not line:
                continue

            line = line.replace(",", " ")
            for part in line.split():
                if part.isdigit():
                    route.append(int(part))

    return route


def main():
    print("Reading coordinates...")
    coords = read_tsp_coords(TSP_FILE)

    print("Reading route...")
    route = read_route(ROUTE_FILE)

    if len(route) == 0:
        raise ValueError("No route found in best_route.txt")

    start_city = route[0]
    end_city = route[-1]

    # 🔥 Flip axes (x,y) → (y,x)
    all_x = [coords[c][1] for c in coords]
    all_y = [coords[c][0] for c in coords]

    route_x = [coords[c][1] for c in route]
    route_y = [coords[c][0] for c in route]

    # Close the loop
    route_x.append(coords[start_city][1])
    route_y.append(coords[start_city][0])

    plt.figure(figsize=(14, 10))

    plt.scatter(all_x, all_y, s=1, label="Cities")
    plt.plot(route_x, route_y, linewidth=0.5, label="Route")

    # Start / End markers
    start_x, start_y = coords[start_city][1], coords[start_city][0]
    end_x, end_y = coords[end_city][1], coords[end_city][0]

    plt.scatter(start_x, start_y, s=80, marker="o", label=f"Start city: {start_city}")
    plt.scatter(end_x, end_y, s=80, marker="X", label=f"Ending city: {end_city}")

    plt.text(start_x, start_y, f"  Start: {start_city}", fontsize=10)
    plt.text(end_x, end_y, f"  End: {end_city}", fontsize=10)

    plt.title("TSP Route (Correct Orientation)")
    plt.xlabel("Y coordinate (flipped)")
    plt.ylabel("X coordinate (flipped)")

    # ✅ Fix geometry + orientation
    ax = plt.gca()
    ax.set_aspect("equal", adjustable="box")
    ax.invert_xaxis()   # 🔥 THIS FIXES THE MIRROR ISSUE

    plt.legend()
    plt.tight_layout()

    print(f"Saving plot as {OUTPUT_IMAGE}...")
    plt.savefig(OUTPUT_IMAGE, dpi=300)
    plt.show()

    print("Done.")


if __name__ == "__main__":
    main()