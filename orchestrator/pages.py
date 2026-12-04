"""Named entry point for make pages."""
from .planning import main as planning_main

def main(argv=None):
    import sys
    return planning_main(['pages', *(sys.argv[1:] if argv is None else argv)])

if __name__ == '__main__':main()
