# 1-LI Graph Generation

This repository contains the code necessary to generate 1-LI graphs for a given l (edge) value. The generators outlined in the program directly correspond to the steps noted in Theorem 2.1.

## Cache

Since this generation algorithm is recursive, it is necessary that in addition to downloading the program files themselves, one also download the graph files for both (l-1) and (l-2) when generating graphs for a given l. The base cases are l=2 and l=3 and can similarly be found in the [generated-graphs](https://github.com/efficient-generation-of-1LI-graphs/generated-graphs) repository in both edge-list notation and condensed sparse6 format.

For simplicity the code expects all graph files, sparse6 or edge-list formatted following the same naming convention: `1LI_L{l_value}.txt (or .s6)`. Graphs files that are generated also adhere to this naming convention.

## Requirements

Python **Version 3.10 or higher** is needed. For info on downloading a python version, see [Python.org/downloads](https://www.python.org/downloads/).
It is recommended to use a virtual environment before installing the necessary packages and dependencies. Packages and versions are specified in `requirements.txt`.

Mac
```
python3 -m venv .venv
source .venv/bin/activate

pip3 install -r requirements.txt
```

Windows PowerShell
```
python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Git Bash on Windows
```
python -m venv .venv
source .venv/Scripts/activate

pip install -r requirements.txt
```

## Command Line Arguments

| Flag | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `<l>` | `int` | *Required* | Number of lines (edges) in the generated graphs. |
| `<cache_dir>` | `str` | *Required* | Directory where caches graphs are saved. |
| `<out_dir>` | `str` | *Required* | Directory where output file is to be stored. |
| `--batch_size` | `int` | `1000` | Graphs per batch. |
| `--map_size` | `int` | `10` | Size allocated to lmdb map (in GB) used to save graph certificates. |
| `--overwrite` | `flag` | `False` | Overwrite the existing output file and certificate database. |
| `--check_1LI` | `flag` | `False` | Perform explicit 1-LI check before writing graphs out. |
| `--sparse6` | `flag` | `False` | Read and write graphs in sparse6 format. <br> **Defaults to edge-list notation otherwise.** |

## Usage

For Mac users running long processes (l > 14), it is recommended to use the built-in `caffeinate` command to prevent stoppage during sleep.

Here is an example command to generate graphs for l=12 from sparse6 format graphs stored in the `graph_cache` directory, saving to the `generated_graphs` directory with a batch size of 500 graphs.

```
caffeinate -i python3 main.py 12 'graph_cache/sparse6' 'generated_graphs' --batch_size 500 --overwrite --sparse6
```

## License

See [LICENSE.md](https://github.com/efficient-generation-of-1LI-graphs/1LI-graph-generation/blob/main/LICENSE) for details.
