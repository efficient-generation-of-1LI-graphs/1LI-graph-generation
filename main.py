
import argparse
import time
from datetime import timedelta
from pathlib import Path

from file_utils import (
    get_file_line_count,
    read_graph_batches,
)
from graph_utils import (
    add_graphs_to_cache,
    generate_bubble_addition_graphs,
    generate_new_edge_graphs,
    generate_new_vertex_graphs,
)

DEFAULT_BATCH_SIZE = 1000

def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate all 1LI graphs for a given l."
    )

    parser.add_argument(
        "l",
        type=int,
        help="Number of lines (edges) in the generated graphs",
    )

    parser.add_argument(
        "--batch_size",
        type=int,
        default=DEFAULT_BATCH_SIZE,
        help=f"Graphs per batch (default: {DEFAULT_BATCH_SIZE})",
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite the existing output file",
    )

    parser.add_argument(
        "--check_1LI",
        action="store_true",
        help="Perform explicit 1LI check before writing graphs out (default: False)",
    )

    parser.add_argument(
        "--cache_dir",
        type=str,
        required=True,
        help="Directory where generated graphs are saved."
    )

    #add an argument for sparse6 reading and writing

    return parser.parse_args()


def process_graphs(
    filepath,
    batch_size,
    check_1LI,
    generators,
    seen_certs,
    output_file,
):
    total_graphs = get_file_line_count(filepath)
    total_batches = (total_graphs + batch_size - 1) // batch_size

    print(f"\nSource: {filepath}")
    print(f"Graphs to process: {total_graphs:,}")
    print(f"Checking 1LI: {bool(check_1LI):,}")
    print(f"Batch size: {batch_size:,}")
    print(f"Total batches: {total_batches:,}\n")

    accepted = 0

    for batch_num, graphs in enumerate(
        read_graph_batches(filepath, batch_size)
    ):
        for graph in graphs:
            for generator in generators:
                generated_graphs = generator(graph)

                accepted += add_graphs_to_cache(
                    generated_graphs,
                    check_1LI,
                    seen_certs,
                    output_file,
                )

        processed = min(
            (batch_num + 1) * batch_size,
            total_graphs,
        )

        print(
            f"\rProcessed {processed:,}/{total_graphs:,} "
            f"graphs ({processed / total_graphs:.1%})",
            end="",
            flush=True,
        )

    print()
    return accepted


def main():
    args = parse_args()

    l = args.l
    batch_size = args.batch_size
    check_1LI = args.check_1LI

    if l < 2:
        raise ValueError("l must be at least 2.")

    if batch_size <= 0:
        raise ValueError("Batch size must be positive.")

    cache_dir = Path(args.cache_dir)

    output_path = cache_dir / f"{l}.txt"

    l_2_path = cache_dir / f"{l - 2}.txt"
    l_1_path = cache_dir / f"{l - 1}.txt"

    # Check source files before modifying the output.
    for filepath in (l_2_path, l_1_path):
        if not filepath.is_file():
            raise FileNotFoundError(
                f"Required source file not found: {filepath}"
            )

    # Prevent accidental overwriting.
    if output_path.exists() and not args.overwrite:
        raise FileExistsError(
            f"{output_path} already exists. "
            "Use --overwrite to replace it."
        )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    seen_certs = set()

    print(f"Generating 1LI graphs for l = {l}")
    start_time = time.perf_counter()

    total_accepted = 0

    with output_path.open("w", encoding="utf-8") as output_file:

        # Generate graphs from l-2 using bubble addition.
        total_accepted += process_graphs(
            filepath=l_2_path,
            batch_size=batch_size,
            check_1LI=check_1LI,
            generators=[
                generate_bubble_addition_graphs,
            ],
            seen_certs=seen_certs,
            output_file=output_file,
        )

        # Generate graphs from l-1 using edge/vertex addition.
        total_accepted += process_graphs(
            filepath=l_1_path,
            batch_size=batch_size,
            check_1LI=check_1LI,
            generators=[
                generate_new_edge_graphs,
                generate_new_vertex_graphs,
            ],
            seen_certs=seen_certs,
            output_file=output_file,
        )

    elapsed = time.perf_counter() - start_time

    print("\nGraph generation complete!")
    print(f"Output file: {output_path}")
    print(f"Graphs created: {total_accepted:,}")
    print(f"Runtime: {timedelta(seconds=elapsed)}")


if __name__ == "__main__":
    main()
