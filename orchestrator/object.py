"""Named entry point for make object."""
from .command import image_main
from .pipeline import generate_object

def main(argv=None):
    return image_main(generate_object,argv)

if __name__ == '__main__':main()
