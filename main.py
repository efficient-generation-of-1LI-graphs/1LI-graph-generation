
import argparse
import time
from datetime import timedelta
from pathlib import Path

import lmdb

from file_utils import (
    get_file_line_count,
    read_graph_batches,
)
from graph_utils import (
    accept_unique_graphs,
    generate_bubble_addition_graphs,
    generate_new_edge_graphs,
    generate_new_vertex_graphs,
)

DEFAULT_BATCH_SIZE = 1000
DEFAULT_MAP_SIZE = 10 #GB

def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate all 1LI graphs for a given l."
    )

    parser.add_argument(
        "l",
        type=int,
        help="Number of lines (edges) in generated graphs.",
    )

    parser.add_argument(
        "cache_dir",
        type=str,
        help="Directory where caches graphs are saved."
    )

    parser.add_argument(
        "out_dir",
        type=str,
        help="Directory where output file is to be stored."
    )

    parser.add_argument(
        "--batch_size",
        type=int,
        default=DEFAULT_BATCH_SIZE,
        help=f"Graphs per batch (default: {DEFAULT_BATCH_SIZE})",
    )

    parser.add_argument(
        "--map_size",
        type=int,
        default=DEFAULT_MAP_SIZE,
        help=f"Size allocated to lmdb map (in GB) used to save graph certificates (default: {DEFAULT_MAP_SIZE})",
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite the existing output file and corresponding certificate database.",
    )

    parser.add_argument(
        "--check_1LI",
        action="store_true",
        help="Perform explicit 1LI check before writing graphs out (default: False)",
    )

    parser.add_argument(
        "--sparse6",
        action="store_true",
        help="Read in and write graphs out in sparse6 format (default graph format is edge-list notation)."
    )

    return parser.parse_args()

def process_graphs(
    filepath,
    generators,
    env,
    batch_size,
    check_1LI,
    sparse6,
    output_file,
):
    total_graphs = get_file_line_count(filepath)
    total_batches = (total_graphs + batch_size - 1) // batch_size

    print(f"\n\nSource: {filepath}")
    print(f"Graphs to process: {total_graphs:,}")
    print(f"Checking 1LI: {bool(check_1LI)}")
    print(f"Batch size: {batch_size:,}")
    print(f"Total batches: {total_batches:,}", flush=True)

    accepted = 0

    for batch_num, graphs in enumerate(
        read_graph_batches(filepath, batch_size, sparse6), start=1
    ):
        with env.begin(write=True) as txn:

            for _, graph in enumerate(graphs, start=1):

                for generator in generators:
                    generated_graphs = generator(graph)
                    
                    accepted += accept_unique_graphs(
                        generated_graphs,
                        check_1LI,
                        sparse6,
                        txn,
                        output_file,
                    )

                    del generated_graphs

                del graph

        output_file.flush()

        graphs.clear()
        del graphs

        processed = min(
            batch_num * batch_size,
            total_graphs,
        )

        print(
            f"\rProcessed {processed:,}/{total_graphs:,} "
            f"graphs ({processed / total_graphs:.1%})",
            end="",
            flush=True,
        )

    return accepted


def main():
    args = parse_args()
    
    # validate l
    l = args.l

    if l < 4:
        raise RuntimeError("l value must be greater than or equal to 4.")

    # validate batch size
    batch_size = args.batch_size

    if batch_size < 1:
        raise RuntimeError("batch_size must be greater than or equal to 1.")

    check_1LI = args.check_1LI
    sparse6 = args.sparse6

    file_ext = "s6" if sparse6 else "txt"

    cache_dir = Path(args.cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    output_path = out_dir / f"1LI_L{l}.{file_ext}"

    env = lmdb.open(
        str(cache_dir / f"certificates_{l}.lmdb"),
        map_size=args.map_size * 1024**3, # 10 GB
        subdir=True,
        create=True,
        lock=True,
        readahead=False,
        meminit=False,
    )

    # confirm overwrite in place if data already exists
    overwrite = args.overwrite

    if output_path.exists() and not overwrite:
        
        raise FileExistsError(
            f"Output file already exists: {output_path}. "
            "Use --overwrite to replace it."
        )

    # clear db
    with env.begin(write=True) as txn:
        
        db = env.open_db() 
        txn.drop(db, delete=False)

    l_2_path = Path(cache_dir) / f"1LI_L{l - 2}.{file_ext}"
    l_1_path = Path(cache_dir) / f"1LI_L{l - 1}.{file_ext}"

    # validate that source files exist
    for filepath in (l_2_path, l_1_path):
        if not filepath.is_file():
            
            raise FileNotFoundError(
                f"Required source file not found: {filepath}"
            )

    start_time = time.perf_counter()

    try:

        accepted_l1 = 0
        accepted_l2 = 0

        with output_path.open("wb" if sparse6 else "w") as f:

            # l-2 graphs
            accepted_l2 += process_graphs(
                filepath=l_2_path,
                generators=[
                    generate_bubble_addition_graphs,
                ],
                env=env,
                batch_size=batch_size,
                check_1LI=check_1LI,
                sparse6=sparse6,
                output_file=f,
            )

            # l-1 graphs
            accepted_l1 += process_graphs(
                filepath=l_1_path,
                generators=[
                    generate_new_edge_graphs,
                    generate_new_vertex_graphs,
                ],
                env=env,
                batch_size=batch_size,
                check_1LI=check_1LI,
                sparse6=sparse6,
                output_file=f,
            )

    finally:
        env.sync()
        env.close()

    elapsed = time.perf_counter() - start_time
    total_accepted = accepted_l1 + accepted_l2

    print("\n\n============== Graph generation complete! ==============")
    print(f"Output file: {output_path}")
    print(f"l-1 Graphs: {accepted_l1:,}")
    print(f"l-2 Graphs: {accepted_l2:,}")
    print(f"Total Graphs for L{l}: {total_accepted:,}")
    print(f"Runtime: {timedelta(seconds=elapsed)}")

if __name__ == "__main__":
    main()
