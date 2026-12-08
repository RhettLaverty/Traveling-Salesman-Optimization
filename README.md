# Large-Scale Traveling Salesman Problem Optimization

## Project Overview

This project implements heuristic optimization algorithms to solve a large-scale Traveling Salesman Problem (TSP) involving **13,509 cities**. The objective is to minimize the total travel distance while visiting every city exactly once and returning to the starting location.

Due to the computational complexity of the TSP, traditional exhaustive search methods are impractical for problems of this scale. This project explores heuristic and metaheuristic approaches to obtain high-quality solutions within practical computational limits.

## Optimization Results

| Performance Metric | Result |
|---|---:|
| Number of Cities | 13,509 |
| Initial Route Distance | ~24,000,000 |
| Optimized Route Distance | ~21,600,000 |
| Distance Reduction | ~2,400,000 |
| Percentage Improvement | ~10% |

## Algorithms Implemented

### Nearest Neighbor
Constructs an initial feasible solution by repeatedly selecting the closest unvisited city.

### 2-Opt Local Search
Improves existing routes by exchanging pairs of edges to identify shorter paths and eliminate inefficient route segments.

### Simulated Annealing
Uses probabilistic acceptance of candidate solutions to escape local minima and explore the solution space.

### Random Restarts
Explores alternative starting solutions to reduce dependence on the initial route configuration.

## Mathematical Formulation

The objective function minimizes the total distance traveled across all selected route segments, subject to the following constraints:

- Every city must be visited exactly once.
- The route must return to the starting city.
- The solution must form a single continuous tour.
- The total distance must be minimized.

The Traveling Salesman Problem is NP-hard, making heuristic optimization particularly valuable for large-scale instances.

## Technologies and Concepts

- Python
- Combinatorial optimization
- Operations research
- Heuristic and metaheuristic algorithms
- Computational mathematics
- Local search
- Data visualization
- Algorithm performance analysis

## Engineering Applications

The optimization techniques demonstrated in this project have applications in:

- Supply chain and logistics optimization
- Transportation network design
- Autonomous vehicle routing
- Robotics path planning
- Manufacturing scheduling
- Distribution network optimization

## Execution

The main optimization program is contained in `320.py`. The program requires the corresponding city-coordinate dataset `usa13509.tsp`.

## Future Improvements

- Parallel processing of candidate solutions
- Genetic algorithm implementation
- Ant colony optimization
- Adaptive simulated annealing schedules
- Computational performance benchmarking
- Comparison against established optimization solvers

## Author

**Rhett Laverty**

Industrial Engineering  
Texas A&M University

Developed as part of an undergraduate engineering optimization project.
