# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""The library-load budget is measured, not assumed, and fails when exceeded.

Purpose
    Task 7 sets a session budget that cannot be measured here: no compositor, no
    shell process, no frames. What can be measured is the cost every session pays
    before it draws anything -- the time to build the component library and the
    memory the QML engine holds afterwards. ``iarch-shell perf --library`` reports
    that measurement and this module holds it to a budget, so a component that
    makes the library load ten times slower is caught in CI rather than felt as a
    slow login.

Inputs
    A Python that can import PySide6 with the ``offscreen`` platform plugin. When
    there is none the tests skip with the reason the probe returned, exactly as
    ``tests/test_shell_qml_engine.py`` does.

Outputs
    Assertions on the reported numbers, and on the report's honesty: a status of
    ``unavailable`` must say why, and the session budget must never be presented as
    satisfied by a library measurement.
"""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from iarch.cli import iarch_shell_library_perf as perf  # noqa: E402
from tests import test_shell_qml_engine as qml_engine  # noqa: E402

TOOL = ROOT / 'iarch' / 'cli' / 'iarch_shell_library_perf.py'


def run_tool(*arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOL), *arguments], capture_output=True, text=True,
                          env=perf.environment(), cwd=str(ROOT), timeout=300)


class TheReportShapeIsStable(unittest.TestCase):
    """The JSON contract other tools read, checked without needing Qt."""

    def test_budgets_are_named_constants_a_reader_can_find(self):
        self.assertEqual(120 * 1024 * 1024, perf.LIBRARY_BUDGET_BYTES)
        self.assertEqual(400, perf.LIBRARY_BUDGET_MS)

    def test_a_session_budget_is_never_claimed_by_a_library_measurement(self):
        """The number that matters is the shell's; this tool says so in its output."""
        source = TOOL.read_text(encoding='utf-8')
        self.assertIn('neither can be measured here', source.lower())
        self.assertIn("'session_budget_note'", source)
        self.assertIn('this tool measures the library it loads', source)

    def test_an_unavailable_report_says_why(self):
        """A missing engine must produce a reason, never a zero that looks like a pass."""
        probe = qml_engine.ENGINE_UNAVAILABLE
        if not probe:
            self.skipTest('a working QML engine is present, so this path cannot be exercised')
        result = run_tool('--json')
        payload = json.loads(result.stdout)
        self.assertEqual('unavailable', payload['status'])
        self.assertTrue(payload['reason'])
        self.assertEqual(0, result.returncode, 'unavailable is not over budget')

    def test_require_turns_a_missing_measurement_into_a_failure(self):
        """A CI gate must not pass because the budget check never ran.

        Without ``--require`` an unavailable report exits 0, which is right for a
        laptop with no Qt. As a gate that is a hole: the step prints
        ``--json >/dev/null`` and CI sees success for a measurement that was never
        taken. This asserts the two paths differ.
        """
        probe = qml_engine.ENGINE_UNAVAILABLE
        if not probe:
            self.skipTest('a working QML engine is present, so this path cannot be exercised')
        self.assertEqual(0, run_tool('--json').returncode)
        result = run_tool('--require')
        self.assertEqual(2, result.returncode, result.stdout + result.stderr)
        self.assertIn('no measurement was taken', result.stderr)


class TheLibraryLoadsInsideItsBudget(unittest.TestCase):

    def setUp(self):
        if qml_engine.ENGINE_UNAVAILABLE:
            self.skipTest(qml_engine.ENGINE_UNAVAILABLE)

    def test_the_gallery_builds_and_is_within_budget(self):
        result = run_tool('--json')
        payload = json.loads(result.stdout)
        self.assertEqual('ok', payload['status'], payload.get('problems'))
        self.assertEqual(56, payload['instances'])
        self.assertLessEqual(payload['load_ms'], perf.LIBRARY_BUDGET_MS)
        self.assertLessEqual(payload['peak_rss_bytes'], perf.LIBRARY_BUDGET_BYTES)
        self.assertEqual([], payload['problems'])

    def test_a_budget_of_zero_would_be_reported_as_over_budget(self):
        """The comparison is real: lower the budget and the same measurement fails."""
        original = perf.LIBRARY_BUDGET_MS
        try:
            perf.LIBRARY_BUDGET_MS = 0
            report = perf.measure(runs=1)
        finally:
            perf.LIBRARY_BUDGET_MS = original
        self.assertEqual('over-budget', report['status'])
        self.assertTrue(any('ms to build' in problem for problem in report['problems']))
        self.assertEqual(400, perf.LIBRARY_BUDGET_MS)

    def test_require_succeeds_when_a_measurement_can_be_taken(self):
        result = run_tool('--require', '--json')
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual('ok', json.loads(result.stdout)['status'])

    def test_the_human_line_reports_the_measurement(self):
        result = run_tool()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertRegex(result.stdout, r'shell perf: 56 component instances in [0-9.]+ ms, '
                                       r'[0-9]+ MB resident \(best of 3\)')


class TheTwoToolsAgree(unittest.TestCase):
    """``iarch-shell perf --library`` is a doorway to this tool, not a second copy.

    The doorway once rebuilt its argument list from scratch and forwarded only
    ``--json``, so ``perf --library --require`` -- the exact form the CI gate runs
    -- died with "unrecognized arguments". A doorway that drops flags is invisible
    until the flag is the one that matters.
    """

    def test_every_library_flag_reaches_the_library_tool(self):
        from iarch.cli import iarch_shell_perf
        calls = []

        def capture(arguments):
            calls.append(list(arguments))
            return 0

        original = perf.main
        perf.main = capture
        try:
            iarch_shell_perf.main(['--library', '--json', '--require'])
            iarch_shell_perf.main(['--library'])
        finally:
            perf.main = original
        self.assertEqual([['--json', '--require'], []], calls)

    def test_the_shell_launcher_accepts_require(self):
        source = (ROOT / 'iarch' / 'cli' / 'iarch_shell_perf.py').read_text(encoding='utf-8')
        self.assertIn("'--require'", source)


class TheSessionSamplerStillRefusesToGuess(unittest.TestCase):
    """``iarch-shell perf`` must not turn "no shell" into "within budget"."""

    def test_with_no_shell_running_the_status_is_unavailable(self):
        from iarch.cli import iarch_shell_perf
        report = iarch_shell_perf.report(run=lambda *a, **k: None)
        self.assertEqual('unavailable', report['status'])
        self.assertEqual([], report['processes'])
        self.assertIsNone(report['frame_time_ms'])
        self.assertEqual(250 * 1024 * 1024, report['budget']['balanced_resident_bytes'])
        self.assertEqual(3, report['budget']['idle_cpu_percent'])


if __name__ == '__main__':
    unittest.main()
