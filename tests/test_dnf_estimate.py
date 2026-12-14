"""harness.perf: a run stopped at the time limit keeps its peak memory and the triples it
wrote, and its completion time is estimated (est_rate_s, est_scaling_s)."""
import os
import tempfile
import unittest
from unittest import mock

from harness import perf


class CompletionEstimate(unittest.TestCase):
    def test_rate(self):
        rate, _ = perf.completion_estimate(600, 1000, 4000, [(10, None)])
        self.assertEqual(rate, 2400.0)

    def test_rate_needs_partial_output(self):
        self.assertEqual(perf.completion_estimate(600, 0, 4000, [(10, None)]), (None, None))

    def test_rate_not_given_when_output_complete(self):
        rate, _ = perf.completion_estimate(600, 4000, 4000, [(10, None)])
        self.assertIsNone(rate)

    def test_scaling_power_law(self):
        # t = 2 s at 1, 20 s at 10 (linear), 100 s at 100 (a = 0.7): 100 * 10 ** 0.7 at 1000
        _, s = perf.completion_estimate(60, None, None, [(1, 2.0), (10, 20.0), (100, 100.0),
                                                         (1000, None)])
        self.assertAlmostEqual(s, 100 * 10 ** 0.69897, delta=1)

    def test_scaling_linear_from_one_scale(self):
        _, s = perf.completion_estimate(600, None, None, [(1, 159.0), (10, None)])
        self.assertEqual(s, 1590.0)

    def test_estimate_below_the_limit_is_dropped(self):
        # the run went over 600 s: a scaling estimate of 300 s contradicts it
        self.assertEqual(perf.completion_estimate(600, None, None, [(1, 30.0), (10, None)]),
                         (None, None))


def row(engine, scale, status, **kw):
    return dict({"workload": "gtfs", "scale": scale, "engine": engine, "status": status},
                **kw)


class ExpectedLines(unittest.TestCase):
    def test_reference_of_this_command(self):
        rows = [row("morph-kgc", 10, "ok", triples="3959530")]
        self.assertEqual(perf.expected_lines(rows, "gtfs", 10, "carml"), 3959530)

    def test_duplicates_ratio_of_a_smaller_scale(self):
        rows = [row("morph-kgc", 10, "ok", triples="1000"),
                row("carml", 1, "ok", triples="100", lines="850")]
        self.assertEqual(perf.expected_lines(rows, "gtfs", 10, "carml"), 8500)

    def test_stored_reference(self):
        self.assertEqual(perf.expected_lines([], "gtfs", 10, "carml", {"triples": "42"}), 42)

    def test_own_smaller_scale(self):
        rows = [row("typhon", 10, "wrong-output", triples="300")]
        self.assertEqual(perf.expected_lines(rows, "gtfs", 100, "typhon"), 3000)

    def test_nothing(self):
        self.assertIsNone(perf.expected_lines([], "gtfs", 10, "carml"))


class AddEstimates(unittest.TestCase):
    def test_dnf_row(self):
        rows = [row("carml", 1, "ok", triples="100", lines="100", wall_median_s="159"),
                row("morph-kgc", 10, "ok", triples="1000"),
                row("carml", 10, "DNF", time_limit_s=600, partial_triples=250)]
        with mock.patch.object(perf, "stored_reference", return_value=None):
            perf.add_estimates(rows, "gtfs", 10)
        r = rows[-1]
        self.assertEqual(r["expected_lines"], 1000)
        self.assertEqual(r["est_rate_s"], 2400.0)
        self.assertEqual(r["est_scaling_s"], 1590.0)

    def test_rows_without_partial_count_untouched(self):
        rows = [row("carml", 10, "DNF", time_limit_s=600, note="not run")]
        perf.add_estimates(rows, "gtfs", 10)
        self.assertNotIn("est_rate_s", rows[0])


class FakeEngine:
    name = "fake"
    out_format = "nt"

    def __init__(self, lines):
        self.lines = lines

    def version(self):
        return "0"

    def prepare(self, job, work, xmx):
        pass

    def output(self, work):
        return os.path.join(work, "out.nt")

    def command(self, job, work, xmx):
        with open(self.output(work), "w") as f:
            f.write("@prefix ex: <http://ex/> .\n")
            for i in range(self.lines):
                f.write("<http://ex/%d> <http://ex/p> \"%d\" .\n" % (i, i))
        return ["true"]

    def collect(self, work):
        pass

    def discard(self, work):
        pass


class FakeWorkload:
    name = "fake-wl"

    def job(self, scale, root):
        return {}


class Args:
    runs = 3
    xmx = "1g"
    campaign = ""
    timeout = 600
    timeout_at = []
    keep_outputs = False


class Log:
    def writerow(self, r):
        self.last = r


class StoppedRun(unittest.TestCase):
    def test_timeout_keeps_memory_and_partial_triples(self):
        res = {"cg_peak_mb": 9000.0, "anon_peak_mb": 8500.0, "mem_cap": "16G"}
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(perf, "TMP", tmp), \
                mock.patch.object(perf, "timed",
                                  return_value=("timeout", 600.2, 8500.0, "", res)) as t:
            eng = FakeEngine(1234)
            row, out = perf.run_one(FakeWorkload(), 10, eng, Args(), Log())
            self.assertFalse(os.path.exists(eng.output(os.path.join(tmp, "fake-wl", "10",
                                                                    "fake"))))
        self.assertEqual(row["status"], "DNF")
        self.assertEqual(row["rss_mb"], 8500.0)
        self.assertEqual(row["partial_triples"], 1234)
        self.assertEqual(row["runs"], 1)          # no other run after the limit
        self.assertEqual(t.call_count, 1)
        self.assertIsNone(out)

    def test_error_is_not_counted(self):
        res = {"cg_peak_mb": None, "anon_peak_mb": None, "mem_cap": "16G"}
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(perf, "TMP", tmp), \
                mock.patch.object(perf, "timed", return_value=("error", 1.0, 100.0, "boom", res)):
            row, _ = perf.run_one(FakeWorkload(), 1, FakeEngine(10), Args(), Log())
        self.assertEqual(row["status"], "error")
        self.assertNotIn("partial_triples", row)


if __name__ == "__main__":
    unittest.main()


class LinesInCLocale(unittest.TestCase):
    def test_grep_runs_in_c_locale(self):
        import tempfile
        from unittest import mock
        from harness import perf
        with tempfile.NamedTemporaryFile("w", suffix=".ttl", delete=False) as f:
            f.write("@prefix ex: <http://ex/> .\n\nex:a ex:b ex:c .\nex:a ex:b ex:d .\n")
        real = perf.subprocess.run
        seen = {}

        def spy(*a, **k):
            seen["env"] = k.get("env") or {}
            return real(*a, **k)
        with mock.patch.object(perf.subprocess, "run", side_effect=spy):
            self.assertEqual(perf._lines(f.name), 2)
        self.assertEqual(seen["env"].get("LC_ALL"), "C")
        os.remove(f.name)
