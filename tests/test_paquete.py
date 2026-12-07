from importlib.metadata import version

import duda_razonable


def test_importacion_y_version():
    assert duda_razonable.__version__ == version("duda-razonable") == "0.1.0"
