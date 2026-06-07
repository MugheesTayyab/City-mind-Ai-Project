
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from citymind.ui import CityMindUI


# strts th whole program
def main():
    app = CityMindUI()
    app.run()


if __name__ == '__main__':
    main()
