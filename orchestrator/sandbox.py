"""Named entry point for make sandbox; implementation remains shared."""
from scripts.sandbox import main as sandbox_main

def main():
    return sandbox_main(['export'])

if __name__ == '__main__':main()
