"""
main.py – CityMind entry point

Usage:
    python main.py

Install dependencies first:
    pip install pygame numpy scikit-learn
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from citymind.ui import CityMindUI


# trains the nural net
def main():
    app = CityMindUI()
    app.run()


if __name__ == '__main__':
    main()
