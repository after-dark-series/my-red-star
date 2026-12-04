"""Launch the YAML-defined API with make server."""
import os
from pathlib import Path
import uvicorn
from .app import create_app


def main():
    try:
        port = int(os.environ.get('SERVER_PORT', '8770'))
        if not 1 <= port <= 65535:
            raise ValueError('SERVER_PORT musí být 1 až 65535.')
    except ValueError as exc:
        raise SystemExit(f'ERROR: {exc}') from None
    root = Path(__file__).resolve().parents[1]
    app = create_app(root, os.environ, port=port)
    print(f'API: http://127.0.0.1:{port}', flush=True)
    uvicorn.run(app, host='127.0.0.1', port=port, access_log=False)


if __name__ == '__main__':
    main()
