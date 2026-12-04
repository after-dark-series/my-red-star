"""Named entry point for make unzip; implementation remains shared."""
from scripts.sandbox import main as sandbox_main

def main():
    return sandbox_main(['import'])

if __name__ == '__main__':main()
