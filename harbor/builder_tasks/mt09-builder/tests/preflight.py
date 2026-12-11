from pathlib import Path
import importlib
import os
import sys


def main():
    assert sys.version_info >= (3, 10)
    import pytest
    assert pytest.__version__.split('.')[0] == '8'
    app = Path(os.environ.get('REPOHEALTH_APP_DIR', '/app')).resolve()
    sys.path.insert(0, str(app))
    module = importlib.import_module('stackprofile')
    assert Path(module.__file__).resolve().is_relative_to(app)
    assert not [name for name in vars(module) if not name.startswith('_')]


if __name__ == '__main__':
    main()
