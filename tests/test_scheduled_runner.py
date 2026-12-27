"""UC-04 · A shared schedule may attempt one launch per claimed minute."""

from datetime import datetime, timedelta, timezone
import signal
import unittest
from unittest.mock import Mock, call, patch

from pymysql import OperationalError

from bmdynip.activity.ScheduledRunner import ScheduledRunner
from bmdynip.server import __main__ as server


class ScheduledRunnerTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 20, 12, 5, tzinfo=timezone.utc)
        self.claim = Mock(return_value=True)
        self.start = Mock()
        self.stopping = Mock(return_value=False)
        self.runner = ScheduledRunner(self.claim, self.start)

    def test_poll_once_per_minute_and_only_launch_after_claim(self):
        self.claim.side_effect = [False, True]
        later = self.now + timedelta(minutes=1)
        for instant in (self.now, self.now.replace(second=59), later, later):
            self.runner.tick(instant, self.stopping)
        self.assertEqual(self.claim.call_args_list, [call(self.now), call(later)])
        self.start.assert_called_once_with()

    def test_claim_error_waits_until_next_minute(self):
        self.claim.side_effect = [OperationalError(2003, "unavailable"), True]
        with self.assertLogs(level="ERROR"):
            self.runner.tick(self.now, self.stopping)
        self.runner.tick(self.now, self.stopping)
        self.start.assert_not_called()
        self.runner.tick(self.now + timedelta(minutes=1), self.stopping)
        self.start.assert_called_once_with()

    def test_failed_launch_does_not_replay_claim(self):
        self.start.side_effect = [OSError("unavailable"), None]
        with self.assertLogs(level="ERROR"):
            self.runner.tick(self.now, self.stopping)
        self.runner.tick(self.now, self.stopping)
        self.start.assert_called_once_with()
        self.claim.assert_called_once_with(self.now)
        self.runner.tick(self.now + timedelta(minutes=1), self.stopping)
        self.assertEqual(self.start.call_count, 2)

    def test_shutdown_during_claim_skips_launch_and_next_request(self):
        listener = object.__new__(server.DrainingHTTPServer)
        listener.scheduled_runner = self.runner
        listener.handle_request = Mock(side_effect=AssertionError("accepted after shutdown"))
        with patch.object(server.signal, "signal") as install:
            def claim(now):
                stop = install.call_args.args[1]
                stop(signal.SIGTERM, None)
                return True

            self.claim.side_effect = claim
            listener.serve_forever()
            install.assert_called_with(signal.SIGTERM, install.return_value)
        self.claim.assert_called_once()
        self.start.assert_not_called()
        listener.handle_request.assert_not_called()

    def test_only_shared_server_installs_schedule_polling(self):
        for shared in (False, True):
            with self.subTest(shared=shared), \
                    patch("sys.argv", ["bmdynip-web", "--drain-on-term"]), \
                    patch.object(server.Configuration, "container", return_value=shared), \
                    patch.object(server.Configuration, "domain", return_value="example.test"), \
                    patch.object(server.Credentials, "mounted"), \
                    patch.object(server, "Network") as network, \
                    patch.object(server, "ScheduleDb") as store, \
                    patch.object(server, "RunnerProcess") as process, \
                    patch.object(server, "DrainingHTTPServer") as listener, \
                    patch("builtins.print"):
                network.return_value.binding.return_value = ("127.0.0.1", 49700)
                http = listener.return_value.__enter__.return_value
                http.scheduled_runner = None
                server.main()
                if shared:
                    http.scheduled_runner.tick(self.now, self.stopping)
                    store.return_value.claim.assert_called_once_with(self.now)
                    process.return_value.start.assert_called_once_with()
                else:
                    self.assertIsNone(http.scheduled_runner)
                    store.assert_not_called()
