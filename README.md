# Large-Scale Traveling Salesman Problem Optimization

**13,509 cities · Python · Iterated local search · Operations research**

A heuristic optimization project developed for ISEN coding competition at Texas A&M University. The objective is to construct a short closed tour through every city in the `usa13509.tsp` dataset, visiting each city exactly once before returning to the starting city.

The solver combines randomized construction, spatially restricted local search, route perturbations, and simulated-annealing-style acceptance. The optimization engine uses only the Python standard library, without a prebuilt TSP solver.

## Results

| Metric | Result |
|---|---:|
| Cities | 13,509 |
| Original nearest-neighbor + 2-opt baseline | ~24,000,000 |
| Best recorded route distance | **21,567,633.926** |
| Approximate reduction from baseline | **10.13%** |
| Distinct city IDs in saved tour | 13,509 |

The best recorded distance is taken from `best_summary.txt` and uses unrounded Euclidean coordinate distances, not road miles. The report conclusion records an earlier/higher value of 21,594,855.732; the table above follows the saved summary. The saved route contains all IDs from 1 through 13,509 exactly once. The heuristic does not guarantee a globally optimal solution.

## Route visualization

![Saved TSP route plotted in coordinate space](route_plot.png)

An [interactive U.S. map visualization](tsp_us_overlay.html) is also available. Download the HTML file and open it in a browser. The map uses an approximate coordinate transformation for visualization, rather than actual geographic coordinates or road-network distances.

## Algorithm design

- **Randomized nearest neighbor:** selects from nearby unvisited cities to generate diverse initial tours.
- **Spatial grid and candidate lists:** restrict local search to nearby cities without constructing a full pairwise distance matrix.
- **2-opt and optional limited 3-opt:** restructure the route to reduce total distance.
- **Iterated local search:** applies double-bridge moves, segment reversals, and segment relocations to escape local minima.
- **Simulated-annealing-style acceptance:** occasionally explores worse candidate tours using a temperature-dependent probability while retaining the best-known solution.
- **Multi-seed search:** cycles through configurable random seeds to explore alternative solutions.
- **Persistent best-route recovery:** saves improvements to disk and resumes from a previously saved valid route.

The report also discusses a binary integer programming formulation, subtour elimination, and the tradeoffs between exact branch-and-bound methods and heuristic search at this scale.

## Repository contents

| File | Description |
|---|---|
| `320.py` | Optimization engine and command-line interface |
| `best_route.txt` | Ordered city IDs for the best saved tour |
| `best_summary.txt` | Best recorded distance and run metadata |
| `progress_log.csv` | Historical search progress across runs |
| `plot.py` | Static route visualization using Matplotlib |
| `plot_tsp_route.py` | Interactive map generation using Plotly |
| `route_plot.png` | Saved static route visualization |
| `tsp_us_overlay.html` | Saved interactive map |
| `ISEN320 TSP Report.pdf` | Mathematical formulation, methodology, and project analysis |

## Running the project

Python 3 is required. Obtain the original `usa13509.tsp` coordinate dataset separately and place it in the repository root. The dataset is not included in the supplied project archive.

To view available options:

```bash
python 320.py --help
```

To run a 60-minute search starting from the saved best tour, if present:

```bash
python 320.py --file usa13509.tsp --time-minutes 60 --use-3opt
```

To start a new search without modifying the published results:

```bash
python 320.py --file usa13509.tsp --time-minutes 60 --seeds 1 2 3 --no-resume --out-dir new_run
```

To regenerate the visualizations using the route and dataset in the repository root:

```bash
python -m pip install matplotlib plotly
python plot.py
python plot_tsp_route.py
```

The optimizer saves route IDs, summary information, and a CSV progress log. Runtime and solution quality depend on the search settings and random seeds. The historical progress log contains rows from different versions of the logger with different column counts; use a fresh output directory for consistent logs.

## Engineering applications

The methods explored in this project are relevant to logistics, vehicle routing, robotics path planning, and other large-scale combinatorial optimization problems.

## Contributors and attribution

- Rhett Laverty
- Seth Caroll

Developed for ISEN 320, Texas A&M University. 
