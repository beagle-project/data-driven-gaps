"""
Runs the gap analysis (steps 0-4) and documents the run.

  python run_gap.py --steps 1 2 3 4              full region, from an existing step 0 output
  python run_gap.py                              full region, all steps (needs the GBIF inputs)
  python run_gap.py --groups birds amphibians    only these groups
  python run_gap.py --region test                quick check of the code (into runs/gap_test)

  --region   full (all files in OCC_DIR; default), pilot (DK, DE, NL, PL, CZ)
             or test (DK, EE, MT, CY; quick check of the code)
  --groups   group keys from GROUP_DEFS in config.py (default: DEFAULT_GROUPS)
  --steps    0 prepare, 1 environment, 2 analyses, 3 simulation, 4 maps
  --out      output folder (default: the repository folder for full,
             runs/gap_{region} for the other regions; see OUT in config.py)

Step 0 is the only step that reads the GBIF inputs (OCC_DIR, TRAITS). Steps
1-4 only need its output (data/occ/, gis/cells_*.gpkg) and must be run with
the same groups as step 0 (step 0 only extracts the chosen groups).

Run in the conda environment 'beagle_gap' (environment.yml).

Besides the results, the output folder gets:
  code/          copy of the code as it was at the time of the run
  run_log.json   times, parameters, package versions and input files
"""

import argparse
import importlib
import json
import os
import platform
import shutil
import sys
import time
from datetime import datetime
from importlib.metadata import version
from pathlib import Path


STEPS = {
    0: "step0_prepare",
    1: "step1_environment",
    2: "step2_analyses",
    3: "step3_simulation",
    4: "step4_maps",
}

PACKAGES = ["numpy", "scipy", "pandas", "pyarrow", "duckdb", "geopandas",
            "pyogrio", "scikit-learn", "matplotlib"]


def file_info(p):

    p = Path(p)

    if not p.exists():
        return {"path": str(p), "exists": False}

    st = p.stat()

    return {
        "path": str(p),
        "bytes": st.st_size,
        "modified": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
    }


def main():

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--region", default="full")
    ap.add_argument("--groups", nargs="*")
    ap.add_argument("--steps", nargs="*", type=int, default=list(STEPS))
    ap.add_argument("--out")
    args = ap.parse_args()

    # config.py reads these when it is imported
    os.environ["GAP_REGION"] = args.region
    if args.groups:
        os.environ["GAP_GROUPS"] = ",".join(args.groups)
    if args.out:
        os.environ["GAP_OUT"] = args.out

    import config

    config.OUT.mkdir(parents=True, exist_ok=True)

    log_file = config.OUT / "run_log.json"
    log = json.loads(log_file.read_text(encoding="utf-8")) if log_file.exists() else {}

    log["python"] = sys.version
    log["platform"] = platform.platform()
    log["packages"] = {p: version(p) for p in PACKAGES}
    log["region"] = config.REGION
    log["groups"] = {g: config.GROUP_DEFS[g] for g in config.GROUPS}
    log["parameters"] = {
        k: getattr(config, k) for k in [
            "CELL_SIZES_KM", "MAIN_KM", "MIN_LAND_SHARE", "MIN_REGION_SHARE",
            "MIN_EEZ_SHARE", "BASIN_KEYWORDS", "SAME_BASIN", "SPECIES_RANKS",
            "EXCLUDE_BASIS", "MAX_UNCERTAINTY_M", "EVENT_GRAIN_M", "PLACEHOLDER_DATES",
            "PERIOD_MAIN", "PERIODS", "ATLAS_DATASETS", "ATLAS_COMMON_FREQ",
            "WORLDCLIM_BIO", "LANDCOVER", "BIO_ORACLE", "ENV_PCA_VARIANCE", "N_STRATA",
            "DEFAULTS", "ROBUSTNESS", "CLASSES", "GAP_CLASSES", "SIM_N_CELLS",
            "SIM_REPS", "SIM_FRACTIONS", "SIM_NARROW_N_SPECIES", "SEED",
        ]
    }
    # The countries and the GBIF input files describe step 0, so they are only
    # updated when step 0 runs (later steps may run without the GBIF inputs)
    if 0 in args.steps:
        log["countries"] = config.COUNTRIES
        log["inputs"] = [file_info(config.OCC_DIR / f"{c}.parquet") for c in config.COUNTRIES] \
            + [file_info(config.TRAITS), file_info(config.NE_COUNTRIES)]
    log.setdefault("steps", {})

    for s in args.steps:

        name = STEPS[s]
        print(f"\n######## Step {s}: {name} ########")

        t0 = time.time()
        start = datetime.now().isoformat(timespec="seconds")

        importlib.import_module(name).main()

        log["steps"][name] = {
            "start": start,
            "seconds": round(time.time() - t0, 1),
            "groups": config.GROUPS,
        }

        log_file.write_text(json.dumps(log, indent=2, ensure_ascii=False, default=str),
                            encoding="utf-8")

    # Copy of the code next to the results (not needed when the output folder
    # is the repository itself, where code/ already is the code)
    code_dir = config.OUT / "code"
    here = Path(__file__).resolve().parent

    if code_dir.resolve() != here:
        code_dir.mkdir(exist_ok=True)
        for f in here.glob("*.*"):
            if f.suffix in (".py", ".yml"):
                shutil.copy2(f, code_dir / f.name)

    print(f"\nDone. Log: {log_file}")


if __name__ == "__main__":
    main()
