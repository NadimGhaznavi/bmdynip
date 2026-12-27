"""Private interoperability fixture. Run with PYTHONPATH=tests from this checkout."""
import os
from pathlib import Path
import time

from test_allocations import AllocationTests, runner


def main():
    directory = Path(os.environ['BMDYNIP_TEST_REALM'])
    fixture = AllocationTests('test_real_https_negotiate')
    try:
        fixture.setUp()
        fixture.use_https(directory)
        # RunnerFixture replaces public discovery, the resolver and all GoDaddy calls.
        def run():
            if runner.main() != 0:
                raise OSError('Test runner failed')
        fixture.server.start_runner.side_effect = run
        (directory / 'provider.port').write_text(str(fixture.server.server_port))
        for _ in range(1800):
            if (directory / 'provider.stop').exists():
                break
            time.sleep(1)
    finally:
        fixture.doCleanups()


if __name__ == '__main__':
    main()
