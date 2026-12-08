"""
ISEN 320 TSP heuristic for usa13509.tsp

Extreme version focused on pushing route quality:
- Resumes from best_route.txt automatically, so every run keeps improving prior work.
- Never overwrites the saved best unless the new route is shorter.
- Uses randomized nearest neighbor starts, candidate-list 2-opt, mixed perturbations,
  simulated-annealing-style acceptance, optional lightweight 3-opt, and optional
  route polishing from the previous best.
- Uses only Python standard-library imports. No outside TSP/optimization libraries.

AI citation for report: This Python implementation was developed/revised with
assistance from OpenAI ChatGPT (GPT-5.5 Thinking). AI assistance was used for
program structure, TSPLIB parsing, randomized construction, 2-opt/3-opt-style
improvement, resume-from-best logic, perturbations, progress logging, and output
handling. The submitted code directly implements the heuristic and does not call
any prebuilt TSP solver or optimization library.
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import random
import time
from collections import defaultdict
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

Point = Tuple[float, float]


# ----------------------------- Input and distance -----------------------------

def read_tsplib_coords(path: str) -> Tuple[List[int], List[Point]]:
    node_ids: List[int] = []
    coords: List[Point] = []
    in_section = False
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            if line.upper() == "NODE_COORD_SECTION":
                in_section = True
                continue
            if line.upper() == "EOF":
                break
            if in_section:
                parts = line.split()
                if len(parts) >= 3:
                    node_ids.append(int(parts[0]))
                    coords.append((float(parts[1]), float(parts[2])))
    if not coords:
        raise ValueError("No coordinates found in the .tsp file.")
    return node_ids, coords


def dist(coords: Sequence[Point], i: int, j: int) -> float:
    xi, yi = coords[i]
    xj, yj = coords[j]
    return math.hypot(xi - xj, yi - yj)


def tour_length(tour: Sequence[int], coords: Sequence[Point]) -> float:
    n = len(tour)
    return sum(dist(coords, tour[i], tour[(i + 1) % n]) for i in range(n))


# ----------------------------- Spatial grid candidates -----------------------------

def choose_cell_size(coords: Sequence[Point]) -> float:
    xs = [x for x, _ in coords]
    ys = [y for _, y in coords]
    area = max((max(xs) - min(xs)) * (max(ys) - min(ys)), 1.0)
    return max(math.sqrt(area / len(coords)) * 2.25, 1.0)


def cell_of(p: Point, min_x: float, min_y: float, cell_size: float) -> Tuple[int, int]:
    return int((p[0] - min_x) // cell_size), int((p[1] - min_y) // cell_size)


def build_grid(coords: Sequence[Point], cell_size: float):
    min_x = min(x for x, _ in coords)
    min_y = min(y for _, y in coords)
    grid: Dict[Tuple[int, int], List[int]] = defaultdict(list)
    for i, p in enumerate(coords):
        grid[cell_of(p, min_x, min_y, cell_size)].append(i)
    return grid, min_x, min_y


def nearby_from_grid(
    i: int,
    coords: Sequence[Point],
    grid: Dict[Tuple[int, int], Iterable[int]],
    min_x: float,
    min_y: float,
    cell_size: float,
    wanted: int,
    allowed: Optional[set[int]] = None,
    max_radius: int = 100,
) -> List[int]:
    cx, cy = cell_of(coords[i], min_x, min_y, cell_size)
    found: List[int] = []
    seen = set()
    for r in range(max_radius + 1):
        for gx in range(cx - r, cx + r + 1):
            for gy in range(cy - r, cy + r + 1):
                if r > 0 and abs(gx - cx) != r and abs(gy - cy) != r:
                    continue
                for j in grid.get((gx, gy), []):
                    if j == i or j in seen:
                        continue
                    if allowed is not None and j not in allowed:
                        continue
                    seen.add(j)
                    found.append(j)
        if len(found) >= wanted * 4:
            break
    found.sort(key=lambda j: dist(coords, i, j))
    return found[:wanted]


def build_candidate_lists(coords: Sequence[Point], k: int) -> List[List[int]]:
    cell_size = choose_cell_size(coords)
    grid, min_x, min_y = build_grid(coords, cell_size)
    return [nearby_from_grid(i, coords, grid, min_x, min_y, cell_size, k) for i in range(len(coords))]


# ----------------------------- Route file handling -----------------------------

def read_route_file(path: str, node_id_to_index: Dict[int, int], n: int) -> Optional[List[int]]:
    if not os.path.exists(path):
        return None
    route: List[int] = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line:
                    continue
                node_id = int(float(line.split()[0]))
                if node_id not in node_id_to_index:
                    return None
                route.append(node_id_to_index[node_id])
    except Exception:
        return None
    if len(route) != n or len(set(route)) != n:
        return None
    return route


def write_best_outputs(out_dir: str, route: Sequence[int], node_ids: Sequence[int], best_distance: float,
                       seed: int, elapsed: float, note: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "best_route.txt"), "w", encoding="utf-8") as f:
        for city in route:
            f.write(f"{node_ids[city]}\n")
    with open(os.path.join(out_dir, "best_summary.txt"), "w", encoding="utf-8") as f:
        f.write(f"Best distance: {best_distance:.3f}\n")
        f.write(f"Best seed: {seed}\n")
        f.write(f"Elapsed seconds: {elapsed:.1f}\n")
        f.write(f"Note: {note}\n")
        f.write("Route file: best_route.txt\n")
        f.write("Heuristic: randomized starts + resume + candidate 2-opt + mixed kicks + optional 3-opt polish\n")


# ----------------------------- Construction -----------------------------

def randomized_nearest_neighbor(coords: Sequence[Point], seed: int, choices_count: int = 14,
                                random_jump_probability: float = 0.010) -> List[int]:
    rng = random.Random(seed)
    n = len(coords)
    cell_size = choose_cell_size(coords)
    grid, min_x, min_y = build_grid(coords, cell_size)
    unvisited = set(range(n))
    current = rng.randrange(n)
    tour = [current]
    unvisited.remove(current)
    while unvisited:
        if rng.random() < random_jump_probability:
            nxt = rng.choice(tuple(unvisited))
        else:
            choices = nearby_from_grid(current, coords, grid, min_x, min_y, cell_size,
                                       min(choices_count, len(unvisited)), unvisited)
            if not choices:
                nxt = rng.choice(tuple(unvisited))
            else:
                # Rank-weighted randomness: usually close, sometimes not.
                weights = [1.0 / ((rank + 1) ** 1.30) for rank in range(len(choices))]
                nxt = rng.choices(choices, weights=weights, k=1)[0]
        tour.append(nxt)
        unvisited.remove(nxt)
        current = nxt
    return tour


def random_tour(n: int, rng: random.Random) -> List[int]:
    tour = list(range(n))
    rng.shuffle(tour)
    return tour


# ----------------------------- Local search -----------------------------

def reverse_segment(tour: List[int], pos: List[int], left: int, right: int) -> None:
    tour[left:right + 1] = reversed(tour[left:right + 1])
    for k in range(left, right + 1):
        pos[tour[k]] = k


def two_opt_candidate_search(tour: List[int], coords: Sequence[Point], candidates: Sequence[Sequence[int]],
                             max_passes: int, time_limit: Optional[float]) -> Tuple[List[int], float, int]:
    n = len(tour)
    pos = [0] * n
    for idx, city in enumerate(tour):
        pos[city] = idx
    length = tour_length(tour, coords)
    moves = 0

    for _ in range(max_passes):
        if time_limit is not None and time.time() >= time_limit:
            break
        improved = False
        scan = list(range(n))
        random.shuffle(scan)
        for idx_a in scan:
            if time_limit is not None and time.time() >= time_limit:
                break
            a = tour[idx_a]
            idx_a_next = (idx_a + 1) % n
            a_next = tour[idx_a_next]
            old_a = dist(coords, a, a_next)

            # Try connecting a to nearby cities b.
            for b in candidates[a]:
                idx_b = pos[b]
                idx_b_next = (idx_b + 1) % n
                if idx_b == idx_a or idx_b_next == idx_a or idx_a_next == idx_b:
                    continue
                b_next = tour[idx_b_next]
                delta = dist(coords, a, b) + dist(coords, a_next, b_next) - old_a - dist(coords, b, b_next)
                if delta < -1e-9:
                    i, j = idx_a_next, idx_b
                    if i > j:
                        i, j = j + 1, idx_a
                    if i < j:
                        reverse_segment(tour, pos, i, j)
                        length += delta
                        moves += 1
                        improved = True
                    break
        if not improved:
            break
    return tour, length, moves


def three_opt_limited(tour: List[int], coords: Sequence[Point], candidates: Sequence[Sequence[int]],
                      max_trials: int, time_limit: Optional[float]) -> Tuple[List[int], float, int]:
    """Limited randomized 3-opt polish.

    This is intentionally lightweight so it can run on 13,509 cities. It samples
    nearby edge triples and tries several 3-opt reconnections. It is not a library
    call and it is not guaranteed exhaustive.
    """
    rng = random.Random()
    n = len(tour)
    current_len = tour_length(tour, coords)
    moves = 0

    for _ in range(max_trials):
        if time_limit is not None and time.time() >= time_limit:
            break
        pos = [0] * n
        for idx, city in enumerate(tour):
            pos[city] = idx

        i = rng.randrange(0, n - 6)
        a = tour[i]
        if not candidates[a]:
            continue
        b = rng.choice(candidates[a][:min(20, len(candidates[a]))])
        j = pos[b]
        if j < 2 or j > n - 4:
            continue
        c = tour[j]
        if not candidates[c]:
            continue
        d = rng.choice(candidates[c][:min(20, len(candidates[c]))])
        k = pos[d]

        cuts = sorted([i, j, k])
        i, j, k = cuts
        if i + 1 >= j or j + 1 >= k or k >= n - 1:
            continue

        A = tour[:i + 1]
        B = tour[i + 1:j + 1]
        C = tour[j + 1:k + 1]
        D = tour[k + 1:]
        old_tour = tour
        old_len = current_len

        options = [
            A + B[::-1] + C + D,
            A + B + C[::-1] + D,
            A + B[::-1] + C[::-1] + D,
            A + C + B + D,
            A + C[::-1] + B + D,
            A + C + B[::-1] + D,
            A + C[::-1] + B[::-1] + D,
        ]
        best_option = old_tour
        best_len = old_len
        for opt in options:
            candidate_len = tour_length(opt, coords)
            if candidate_len < best_len - 1e-9:
                best_option = opt
                best_len = candidate_len
        if best_len < old_len - 1e-9:
            tour = best_option
            current_len = best_len
            moves += 1
    return tour, current_len, moves


# ----------------------------- Perturbations -----------------------------

def double_bridge_kick(tour: List[int], rng: random.Random) -> List[int]:
    n = len(tour)
    if n < 12:
        return tour[:]
    a, b, c, d = sorted(rng.sample(range(1, n), 4))
    return tour[:a] + tour[c:d] + tour[b:c] + tour[a:b] + tour[d:]


def segment_reverse_kick(tour: List[int], rng: random.Random, repeats: int) -> List[int]:
    out = tour[:]
    n = len(out)
    for _ in range(repeats):
        i, j = sorted(rng.sample(range(n), 2))
        if j - i > 3:
            out[i:j] = reversed(out[i:j])
    return out


def segment_relocate_kick(tour: List[int], rng: random.Random, max_len: int = 80) -> List[int]:
    n = len(tour)
    out = tour[:]
    size = rng.randint(5, min(max_len, max(6, n // 80)))
    i = rng.randint(0, n - size - 1)
    block = out[i:i + size]
    del out[i:i + size]
    j = rng.randint(0, len(out))
    out[j:j] = block
    return out


def mixed_kick(tour: List[int], rng: random.Random, strength: int) -> List[int]:
    out = tour[:]
    for _ in range(max(1, strength)):
        r = rng.random()
        if r < 0.55:
            out = double_bridge_kick(out, rng)
        elif r < 0.80:
            out = segment_relocate_kick(out, rng)
        else:
            out = segment_reverse_kick(out, rng, repeats=rng.randint(1, 3))
    return out


# ----------------------------- Main search loop -----------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="High-randomness TSP heuristic for ISEN 320 usa13509.tsp")
    parser.add_argument("--file", default="usa13509.tsp", help="Path to usa13509.tsp")
    parser.add_argument("--time-minutes", type=float, default=60.0, help="Total run time limit")
    parser.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3, 4, 5], help="Random seeds to cycle through")
    parser.add_argument("--target", type=float, default=19000000.0, help="Stop early if this distance is reached")
    parser.add_argument("--candidate-k", type=int, default=40, help="Nearest candidates per city for local search")
    parser.add_argument("--out-dir", default=".", help="Folder for output files")
    parser.add_argument("--no-resume", action="store_true", help="Ignore best_route.txt and start fresh")
    parser.add_argument("--use-3opt", action="store_true", help="Use slower limited 3-opt polishing")
    parser.add_argument("--three-opt-trials", type=int, default=120, help="3-opt trials per improvement cycle")
    parser.add_argument("--kick-strength", type=int, default=2, help="Number of random kicks per perturbation")
    parser.add_argument("--polish-only", action="store_true", help="Only improve the existing best_route.txt")
    args = parser.parse_args()

    start_time = time.time()
    deadline = start_time + args.time_minutes * 60.0
    os.makedirs(args.out_dir, exist_ok=True)

    print(f"Reading {args.file} ...")
    node_ids, coords = read_tsplib_coords(args.file)
    n = len(coords)
    node_id_to_index = {node_id: idx for idx, node_id in enumerate(node_ids)}
    print(f"Loaded {n:,} cities.")

    print(f"Building {args.candidate_k}-nearest candidate lists...")
    candidates = build_candidate_lists(coords, k=args.candidate_k)
    print("Candidate lists complete.")

    log_path = os.path.join(args.out_dir, "progress_log.csv")
    if not os.path.exists(log_path):
        with open(log_path, "w", newline="", encoding="utf-8") as log_file:
            writer = csv.writer(log_file)
            writer.writerow(["elapsed_seconds", "seed", "iteration", "current_distance", "best_distance", "accepted", "note"])

    route_path = os.path.join(args.out_dir, "best_route.txt")
    best_tour: Optional[List[int]] = None
    best_distance = float("inf")

    if not args.no_resume:
        loaded = read_route_file(route_path, node_id_to_index, n)
        if loaded is not None:
            best_tour = loaded
            best_distance = tour_length(best_tour, coords)
            print(f"Resumed previous best_route.txt: {best_distance:,.3f}")
            print("Polishing resumed route first...")
            best_tour, best_distance, moves = two_opt_candidate_search(best_tour, coords, candidates, max_passes=8, time_limit=deadline)
            if args.use_3opt:
                best_tour, best_distance, _ = three_opt_limited(best_tour, coords, candidates, args.three_opt_trials, deadline)
            write_best_outputs(args.out_dir, best_tour, node_ids, best_distance, -1, time.time() - start_time, "resumed and polished")
            print(f"After polish: {best_distance:,.3f}")

    iteration = 0
    temperature_start = 50000.0

    while time.time() < deadline and best_distance > args.target:
        for seed in args.seeds:
            if time.time() >= deadline or best_distance <= args.target:
                break
            iteration += 1
            rng = random.Random(seed * 1_000_003 + iteration * 97)

            # Choose either resumed best or a fresh randomized start.
            if best_tour is not None and (args.polish_only or rng.random() < 0.72):
                note = "resume-kick"
                tour = mixed_kick(best_tour, rng, strength=args.kick_strength)
            else:
                note = "randomized-NN"
                print(f"\nIteration {iteration}, seed {seed}: constructing randomized tour...")
                if rng.random() < 0.90:
                    tour = randomized_nearest_neighbor(
                        coords,
                        seed=seed * 1_000_003 + iteration,
                        choices_count=16,
                        random_jump_probability=0.010,
                    )
                else:
                    tour = random_tour(n, rng)

            tour, current_distance, _ = two_opt_candidate_search(tour, coords, candidates, max_passes=12, time_limit=deadline)
            if args.use_3opt:
                tour, current_distance, _ = three_opt_limited(tour, coords, candidates, args.three_opt_trials, deadline)

            # SA-style acceptance for the working route; global best is still only updated on improvement.
            accepted = False
            if best_tour is None or current_distance < best_distance:
                accepted = True
                best_tour = tour[:]
                best_distance = current_distance
                elapsed = time.time() - start_time
                write_best_outputs(args.out_dir, best_tour, node_ids, best_distance, seed, elapsed, note)
                print(f"NEW BEST: {best_distance:,.3f} | elapsed={elapsed/60:.2f} min | {note}")
            else:
                # Occasionally accept a near-worse solution as a temporary parent by replacing local parent only.
                elapsed_frac = min(1.0, (time.time() - start_time) / max(1.0, args.time_minutes * 60.0))
                temp = temperature_start * (1.0 - elapsed_frac) + 1000.0
                prob = math.exp(min(0.0, (best_distance - current_distance) / temp))
                accepted = rng.random() < prob
                # If accepted, do not overwrite best_route; just use this tour as a possible future source this iteration.
                if accepted and not args.polish_only:
                    # Make a few extra local kicks from this accepted route.
                    for extra in range(2):
                        if time.time() >= deadline:
                            break
                        candidate = mixed_kick(tour, rng, strength=max(1, args.kick_strength - 1))
                        candidate, cand_len, _ = two_opt_candidate_search(candidate, coords, candidates, max_passes=8, time_limit=deadline)
                        if args.use_3opt:
                            candidate, cand_len, _ = three_opt_limited(candidate, coords, candidates, max(20, args.three_opt_trials // 3), deadline)
                        if cand_len < best_distance:
                            best_tour = candidate[:]
                            best_distance = cand_len
                            elapsed = time.time() - start_time
                            write_best_outputs(args.out_dir, best_tour, node_ids, best_distance, seed, elapsed, "accepted-chain")
                            print(f"NEW BEST: {best_distance:,.3f} | elapsed={elapsed/60:.2f} min | accepted-chain")
                            break

            with open(log_path, "a", newline="", encoding="utf-8") as log_file:
                writer = csv.writer(log_file)
                writer.writerow([
                    f"{time.time() - start_time:.1f}", seed, iteration,
                    f"{current_distance:.3f}", f"{best_distance:.3f}", int(accepted), note
                ])

            if iteration % 5 == 0:
                print(f"Progress: iteration {iteration}, current={current_distance:,.3f}, best={best_distance:,.3f}")

    print("\nFinished.")
    if best_tour is None:
        print("No complete tour was saved. Try increasing --time-minutes.")
    else:
        print(f"Best distance found: {best_distance:,.3f}")
        print(f"Files written in: {os.path.abspath(args.out_dir)}")
        print("Submit best_route.txt, screenshots of the output, and this code file with your report.")


if __name__ == "__main__":
    main()
