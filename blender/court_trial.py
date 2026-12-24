"""One piece, or a few, into a trial file under work/court, to look at:  python court_trial.py stand mast ..."""
import importlib
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from court_build import PIECES, write
from court_lib import WORK

if __name__ == "__main__":
    t = time.time()
    names = sys.argv[1:]
    print(write(os.path.join(WORK, "trial.glb"), names), "%.1f s" % (time.time() - t))
