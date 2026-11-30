import atexit
import os
import tempfile


_test_data_dir = tempfile.TemporaryDirectory(prefix="zenith-test-data-")
os.environ["ZENITH_DATA_DIR"] = _test_data_dir.name
atexit.register(_test_data_dir.cleanup)
