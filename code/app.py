import sys

import arabic  # noqa: F401  adds the Arabic words
from calcsheet.gui import launch
from manufacturing import CALCULATORS

if __name__ == "__main__":
    sys.exit(launch("SparkJet", CALCULATORS, tagline="Pick a machine and see how fast and how hot it gets.", accent="#b4480f", side="#3d1a0e"))
