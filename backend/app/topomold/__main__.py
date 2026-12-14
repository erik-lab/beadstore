"""Command line: python -m app.topomold --place "Monterey, California" --miles 25

Running `python -m app.topomold.engine` instead would import the engine twice
— once through the package's __init__ and once as __main__ — which Python
warns about and which would give the module two sets of globals.
"""
from app.topomold.engine import main

if __name__ == "__main__":
    main()
