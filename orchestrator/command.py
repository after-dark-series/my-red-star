"""Shared CLI parsing for the named image command entry points."""
import argparse
import subprocess
from . import pipeline


def image_main(run, argv=None):
    parser=argparse.ArgumentParser(description=run.__doc__)
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--overwrite',action='store_true')
    args=parser.parse_args(argv)
    try:
        args.dry_run=args.dry_run or pipeline.gen.env_bool('OPENAI_DRY_RUN')
        return run(args)
    except (pipeline.gen.AppError,ValueError,OSError,subprocess.CalledProcessError) as exc:
        parser.exit(1,f'ERROR: {exc}\n')
