"""RQ3 — performance: wall time and peak memory of SPARQL-Generate (Java,
hand-written and translated queries; Python), RML engines and SPARQL
Anything, on the same workloads, with the outputs checked.

    python -m harness.perf [--workloads gtfs gtfs-inverted nested-json nested-xml flat-csv]
                           [--engines all | sg-java morph-kgc ...]
                           [--scales 1 10] [--runs 3] [--timeout 600] [--mem-cap 16G]
                           [--xmx 12g] [--campaign ID]

Every engine runs as a cold process under /usr/bin/time -v (start-up
included, as a user runs it), in a transient systemd scope (harness.sandbox).
Every run has the same two limits, whatever the engine: memory (--mem-cap,
16G) and time (--timeout, 600 s). A run over a limit is stopped and the
solution is *not viable* at that size: recorded OOM or DNF, never replayed,
and not tried at larger scales. Java engines get a heap of 75% of the memory
limit (--xmx), so that they collect before the limit kills them. The best of --runs is kept, with the
peak resident memory of that run. Outputs: the number of distinct triples is
recorded for every run. At every scale, every output is checked against the
reference output (Morph-KGC, else SPARQL-Generate) by its fingerprint, computed in
a stream without loading it (rdfcompare.digest: canonical N-Quads by Jena riot,
sort -u with compressed spills, SHA-256 and count; column digest of perf.csv, so
that a resumed campaign or an engine measured alone is checked without running
the reference again); an output with blank nodes is first canonicalized by
RDFC-1.0 (W3C RDF Dataset Canonicalization, rdf-canonize, in memory, under the memory
limit and a time limit), so that its fingerprint compares too; when RDFC-1.0 does not
finish, the triple counts only are compared ("count", with the reason). Every output is deleted once fingerprinted (--keep-outputs keeps
them): the disk holds one output at a time, plus the sort's spill files.

Writes results/perf.csv (one row per workload, scale, engine, written as
soon as measured; rows of other combinations are kept), results/perf-runs.csv
(every run, with the load average when it started) and results/machine.json.
With --campaign ID, the rows are tagged ID and a (workload, scale, engine)
already measured in campaign ID is not run again, whatever its status: an
interrupted campaign is resumed by running the same command, and a failed
case (DNF, OOM, error, or "interrupted" when the harness itself was stopped
during the run) is never replayed automatically. When the reference engine
is not run, the triple counts are compared with the reference's count kept in
perf.csv (a count does not depend on the machine). An output that is not
the reference's (another number of distinct triples, or another set at the
smallest scale) is recorded wrong-output, whatever the exit code: it is not
a measurement. A run stopped at the time limit (DNF) still gives its peak memory and the
triples it wrote before the limit (partial_triples: lines of its partial output, duplicates
included); its completion time is then estimated two ways (est_rate_s: the limit times the
expected lines over the lines written, at the rate of the run; est_scaling_s: the power law of
the engine's median times at its two largest smaller scales, linear from one), and the engine
is not run again on that workload (no other run, no larger scale). Timings taken while other
jobs load the machine are provisional: machine.json records the load before
and after.
"""

import argparse
import csv
import datetime
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time

from harness import RESULTS, VERSIONS, java, publiclog, rdfcompare, sandbox
from harness import engines as E
from harness import workloads as W

# the engines' outputs: at GTFS scale 1000 one output is about 50 GB, and counting its
# distinct triples needs the sort's spill files next to it: KGC_BENCH_WORK puts them on a
# larger file system
TMP = os.environ.get("KGC_BENCH_WORK") or os.path.join(RESULTS, "tmp", "perf")
DEFAULT_SCALES = {"gtfs": [1, 10, 100], "gtfs-inverted": [1, 10], "gtfs-feeds": [10, 100], "nested-local": [10, 100], "gtfs-lists": [1, 10], "gtfs-lv-join": [1, 10], "gtfs-fn": [1, 10], "gtfs-fn0": [1, 10], "gtfs-denorm-k1": [1, 10, 100], "gtfs-denorm-k3": [1, 10, 100], "gtfs-denorm-k6": [1, 10, 100], "gtfs-fn-subject": [1, 10], "gtfs-fn-subject0": [1, 10], "gtfs-fn-subject-nojoin": [1, 10], "gtfs-fn-subject0-nojoin": [1, 10], "nested-json": [10, 100], "nested-xml": [10, 100],
                  "flat-csv": [100, 1000]}
DEFAULT_SCALES.update({w: [1] for w in W.ALL if w.startswith("kgcw-")})
# a workload may give its own scales (an external workload, harness.workloads.load_external)
DEFAULT_SCALES.update({n: list(w.default_scales) for n, w in W.ALL.items()
                       if getattr(w, "default_scales", None)})
ENGINE_ORDER = ["sg-java", "sg-java-nostream", "sg-java-translated", "sg-java-translated-tau",
                "pysparql-generate", "pysparql-generate-translated", "pysparql-generate-translated-tau",
                "morph-kgc", "morph-kgc-4p", "rmlmapper", "sdm-rdfizer", "rpt", "sparql-anything",
                "rocketrml", "flexrml", "burp", "rmlstreamer", "shexml",
                "carml", "carml-reactive", "carml-dedup", "carml-reactive-dedup", "mappingweaver",
                "typhon"]
# (workload, engine) pairs not run, with the reason
SKIP = {}


# A Python engine built with proposed patches (scripts/patches/build.sh), as in
# harness.conformance: KGC_BENCH_PYTHONPATH_<ENGINE> is the PYTHONPATH of its
# processes only, KGC_BENCH_PATCHES the names of the patches, in the version column.
def engine_env(engine):
    pp = os.environ.get("KGC_BENCH_PYTHONPATH_" + engine.name.upper().replace("-", "_"))
    return dict(os.environ, PYTHONPATH=pp) if pp else None


def engine_version(engine):
    patches = [p.strip() for p in os.environ.get("KGC_BENCH_PATCHES", "").split(",") if p.strip()]
    if patches and (engine_env(engine) or engine.name.startswith("carml")):
        return engine.version() + " [patches: %s]" % ", ".join(patches)
    return engine.version()


def timed(cmd, timeout, cwd=None, env=None):
    """(status, wall_s, peak_rss_mb, stderr tail, sandbox result) of one cold
    process, in a memory-capped scope. Status: ok, error, timeout, oom (killed
    at the cap of the scope), out-of-memory (the engine reports it: Java heap
    exhausted, MemoryError)."""
    r = sandbox.run(cmd, timeout, cwd=cwd, env=env)
    # peak memory: the largest process (GNU time), or the private memory of all the
    # processes of the scope together when larger (a multi-process engine: Morph-KGC
    # forks number_of_processes workers, whose sum GNU time does not see)
    if r.get("anon_peak_mb") and (r["rss_mb"] or 0) < r["anon_peak_mb"]:
        r["rss_mb"] = r["anon_peak_mb"]
    err = r["stderr"]
    status = r["status"]
    if status == "ok" and re.search(r"(^|\s)(ERROR|FATAL)\s|Exception in thread|OutOfMemoryError", err):
        status = "error"
    if status == "error" and re.search(r"OutOfMemoryError|MemoryError|Cannot allocate memory|"
                                       r"Out of Memory Error", err):
        status = "out-of-memory"
    return status, r["wall_s"], r["rss_mb"], err[-600:], r


def machine_info():
    def sh(c):
        try:
            return subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()
        except Exception:
            return ""
    lscpu = sh("LC_ALL=C lscpu")
    model = re.search(r"Model name:\s*(.*)", lscpu)
    return {
        "date": datetime.datetime.now().isoformat(timespec="seconds"),
        "host": platform.node(),
        "cpu": model.group(1) if model else "",
        "cpus": os.cpu_count(),
        "ram_gb": round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30, 1),
        "kernel": platform.release(),
        "os": sh(". /etc/os-release && echo $PRETTY_NAME"),
        "java": sh("%s -version 2>&1 | head -1" % java()),
        "python": sys.version.split()[0],
        "loadavg": open("/proc/loadavg").read().split()[:3],
        "mem_available_gb": _mem_available_gb(),
        "mem_cap": sandbox.resolve() or "none",
        "busy": busy_processes(),
        "cpus_allowed": sandbox.cpus() or "all",
    }


def _mem_available_gb():
    for line in open("/proc/meminfo"):
        if line.startswith("MemAvailable:"):
            return round(int(line.split()[1]) / 2**20, 1)
    return None


def busy_processes(cpu=20.0, rss_gb=1.0):
    """Other processes that load the machine (CPU %% over one second, or
    resident memory): the load the measurements shared the machine with."""
    try:
        import psutil
    except ImportError:
        return []
    me = os.getpid()
    procs = list(psutil.process_iter(["pid", "name", "memory_info", "cmdline"]))
    for p in procs:
        try:
            p.cpu_percent(None)
        except Exception:
            pass
    time.sleep(1)
    out = []
    for p in procs:
        try:
            c = p.cpu_percent(None)
            m = p.info["memory_info"].rss / 2**30 if p.info["memory_info"] else 0
            if p.pid != me and (c >= cpu or m >= rss_gb):
                out.append({"pid": p.pid, "name": p.info["name"], "cpu": round(c),
                            "rss_gb": round(m, 1),
                            "cmd": " ".join(p.info["cmdline"] or [])[:80]})
        except Exception:
            pass
    return sorted(out, key=lambda x: -x["cpu"])[:15]


def _lines(path):
    """Lines of an output file that hold a triple (not @prefix / @base). grep runs in the C
    locale: in a UTF-8 locale its pattern matching is several times slower (about an hour
    on the 82 GB of GTFS-Madrid-Bench scale 1000)."""
    if not os.path.exists(path):
        return 0
    r = subprocess.run("grep -vc '^@\\|^[[:space:]]*$' %s" % rdfcompare._q(path), shell=True,
                       capture_output=True, text=True, env=dict(os.environ, LC_ALL="C"))
    return int(r.stdout.strip() or 0)


def drop_short_outputs(ok, row):
    """The good runs that are timings. An engine that writes a truncated or empty output
    with exit status 0 (SPARQL-Generate 2.2.0, intermittently) gives no timing: among the
    runs whose lines were counted, one with fewer lines than the most is short-output.
    Only the first good output is counted (faa8547): a run not counted (lines None) is no
    short output (it was taken for one until 2026-11-28, which kept the first run only)."""
    counted = [r for r in ok if r.get("lines") is not None]
    if not counted:
        return ok
    most = max(r["lines"] for r in counted)
    short = [r for r in counted if r["lines"] < most]
    if short:
        row["note"] = (row["note"] + " unstable output: %s lines over the runs" % "/".join(
            str(r["lines"]) for r in ok)).strip()
        for r in short:
            r["status"] = "short-output"
    return [r for r in ok if r["status"] == "ok"]


def partial_lines(engine, work):
    """Triples written by a run stopped at a limit: the lines of its partial output (part
    files merged when the engine has some), counted before the output is discarded."""
    out = engine.output(work)
    try:
        engine.collect(work)
    except Exception:
        pass
    return _lines(out) if os.path.exists(out) else 0


def completion_estimate(limit_s, partial, expected, done):
    """(est_rate_s, est_scaling_s) of a run stopped at limit_s after writing `partial`
    lines, when `expected` lines make the whole output, and `done` holds the
    (scale, median_s) of the engine at smaller scales of the workload, with `scale` the
    scale of the stopped run as its last item: done = [(s1, t1), ..., (scale, None)].
    est_rate_s: limit_s * expected / partial (the run's own output rate, constant);
    est_scaling_s: t2 * (scale / s2) ** a, with a = log(t2 / t1) / log(s2 / s1) from the two
    largest smaller scales (a = 1 from one). An estimate below the limit contradicts the
    run and is not given (None)."""
    import math
    rate = None
    if partial and expected and expected > partial:
        rate = round(limit_s * expected / partial, 1)
    scaling = None
    scale = done[-1][0]
    prev = [(float(s), float(t)) for s, t in done[:-1] if t]
    if prev:
        s2, t2 = prev[-1]
        a = 1.0
        if len(prev) > 1:
            s1, t1 = prev[-2]
            if t1 > 0 and t2 > 0 and s2 != s1:
                a = math.log(t2 / t1) / math.log(s2 / s1)
        scaling = round(t2 * (float(scale) / s2) ** a, 1)
    return (rate if rate and rate > limit_s else None,
            scaling if scaling and scaling > limit_s else None)


def expected_lines(rows, wname, scale, engine, reference=None):
    """Lines of the whole output of `engine` at (wname, scale): the reference's distinct
    triples at that scale (a row of this command, else `reference`, the stored one), else the
    engine's own at its largest smaller scale, times the ratio of the scales; times the
    engine's lines per distinct triple at its largest smaller scale (an engine that writes
    duplicates). None when nothing gives it."""
    mine = sorted((float(r["scale"]), r) for r in rows if r["workload"] == wname
                  and r["engine"] == engine and r.get("status") in ("ok", "wrong-output")
                  and r.get("triples") and float(r["scale"]) < float(scale))
    ref = [r for r in rows if r["workload"] == wname and float(r["scale"]) == float(scale)
           and r["engine"] in ("morph-kgc", "sg-java") and r.get("status") == "ok"
           and r.get("triples")]
    if ref:
        triples = float(ref[0]["triples"])
    elif reference and reference.get("triples"):
        triples = float(reference["triples"])
    elif mine:
        triples = float(mine[-1][1]["triples"]) * float(scale) / mine[-1][0]
    else:
        return None
    ratio = 1.0
    if mine and mine[-1][1].get("lines"):
        ratio = float(mine[-1][1]["lines"]) / float(mine[-1][1]["triples"])
    return round(triples * ratio)


def add_estimates(rows, wname, scale):
    """est_rate_s and est_scaling_s of the DNF rows measured at (wname, scale)."""
    for r in rows:
        if r["workload"] != wname or float(r["scale"]) != float(scale) \
                or r.get("status") != "DNF" or r.get("partial_triples") in (None, ""):
            continue
        done = sorted((float(x["scale"]), x.get("wall_median_s") or x.get("wall_s"))
                      for x in rows if x["workload"] == wname and x["engine"] == r["engine"]
                      and x.get("status") == "ok" and float(x["scale"]) < float(scale))
        exp = expected_lines(rows, wname, scale, r["engine"], stored_reference(wname, scale))
        rate, scaling = completion_estimate(float(r["time_limit_s"]), int(r["partial_triples"]),
                                            exp, done + [(float(scale), None)])
        r.update(expected_lines=exp if exp is not None else "",
                 est_rate_s=rate if rate is not None else "",
                 est_scaling_s=scaling if scaling is not None else "")


def run_one(workload, scale, engine, args, log):
    work_root = os.path.join(TMP, workload.name, str(scale))
    job = workload.job(scale, work_root)
    ework = os.path.join(work_root, engine.name)
    shutil.rmtree(ework, ignore_errors=True)
    if not getattr(args, "keep_outputs", False):
        remove_old_outputs(workload.name, engine)
    os.makedirs(ework)
    row = {"workload": workload.name, "scale": scale, "engine": engine.name,
           "version": engine_version(engine), "runs": 0, "status": "", "wall_s": "",
           "wall_median_s": "", "rss_mb": "", "triples": "", "equivalent": "",
           "note": "", "mem_cap": sandbox.resolve() or "none", "campaign": args.campaign or "",
           "digest": "", "digest_value": "", "time_limit_s": time_limit(args, scale)}
    try:
        engine.prepare(job, ework, args.xmx)
    except Exception as e:
        row.update(status="error", note=("prepare: %s" % e)[:300])
        return row, None
    translations = []
    if job.get("translation_s", {}).get(engine.name) is not None:
        translations.append(job["translation_s"][engine.name])
        row["note"] = "translation %.2fs (untimed)" % job["translation_s"][engine.name]
    runs = []
    row_counts = {}
    for k in range(args.runs):
        if k and translations:
            # the translation again before each run: its time, outside the run's, is
            # published apart (translation_s: median, min and max)
            try:
                engine.prepare(job, ework, args.xmx)
                translations.append(job["translation_s"][engine.name])
            except Exception as e:
                row["note"] = (row["note"] + " translation failed: %s" % e)[:300].strip()
                break
        out = engine.output(ework)
        if os.path.exists(out):
            os.remove(out)
        load1 = open("/proc/loadavg").read().split()[0]
        status, wall, rss, err, res = timed(engine.command(job, ework, args.xmx),
                                            time_limit(args, scale),
                                            cwd=ework, env=engine_env(engine))
        if status == "ok":
            try:
                engine.collect(ework)   # untimed: part files merged, Turtle to N-Triples
            except Exception as e:
                status, err = "error", "collect: %s" % e
        # lines of the first good output only: counting a later one rereads it
        # (82 GB at GTFS scale 1000: 40 min a run)
        lines = _lines(out) if status == "ok" and "triples" not in row_counts else None
        partial = None
        if status != "ok":
            # a run stopped at a limit: the triples it wrote before it (counted once,
            # untimed), then the partial output, which may be tens of GB, is discarded
            if status in ("timeout", "oom"):
                partial = partial_lines(engine, ework)
            if os.path.exists(out):
                os.remove(out)
            engine.discard(ework)
        runs.append({"workload": workload.name, "scale": scale, "engine": engine.name,
                     "run": k + 1, "status": status, "wall_s": wall, "rss_mb": rss,
                     "lines": lines, "partial_lines": partial, "cg_peak_mb": res["cg_peak_mb"],
                     "anon_peak_mb": res.get("anon_peak_mb"),
                     "translation_s": translations[-1] if translations else "",
                     "mem_cap": res["mem_cap"], "load1": load1,
                     "campaign": args.campaign or ""})
        if status == "ok" and "triples" not in row_counts:
            # the fingerprint and the distinct triples of the first good output (a
            # later run may be interrupted and leave no output), in a stream
            row_counts["lines"] = lines
            try:
                d = rdfcompare.digest(out, engine.out_format,
                                      normalise=getattr(workload, "normalise", False))
                row_counts.update(triples=d["quads"], digest=d["sha256"], reason=d["reason"],
                                  digest_value=d.get("sha256_value", ""))
            except RuntimeError as e:
                row_counts.update(triples=None, invalid=str(e)[-200:])
        if status == "ok" and not keep_output(args, row_counts):
            os.remove(out)   # fingerprinted: no output is kept (disk bounded)
        log.writerow(runs[-1])
        print("    run %d: %s %.2fs %s MB" % (k + 1, status, wall, rss), flush=True)
        if status == "oom":
            row["note"] = (row["note"] + " killed at the memory cap (%s)" % res["mem_cap"]).strip()
            break
        if status != "ok":
            row["note"] = (row["note"] + " " + err.strip().splitlines()[-1][:200]).strip() if err.strip() else row["note"]
            break
    ok = drop_short_outputs([r for r in runs if r["status"] == "ok"], row)
    row["runs"] = len(runs)
    if not ok:
        row["status"] = {"timeout": "DNF", "out-of-memory": "OOM", "oom": "OOM"}.get(
            runs[-1]["status"], "error")
        if row["status"] in ("DNF", "OOM"):
            # the peak memory and the triples written before the limit (Maxime, 2026-11-29)
            row["rss_mb"] = runs[-1]["rss_mb"] or runs[-1].get("anon_peak_mb") or ""
            row["partial_triples"] = runs[-1].get("partial_lines")
        return row, None
    best = min(ok, key=lambda r: r["wall_s"])
    walls = sorted(r["wall_s"] for r in ok)
    row.update(status="ok", wall_s=best["wall_s"], rss_mb=best["rss_mb"],
               wall_median_s=walls[len(walls) // 2])
    row["triples"] = row_counts.get("triples")
    row["lines"] = row_counts.get("lines") or ""
    row["digest"] = row_counts.get("digest", "")
    row["digest_value"] = row_counts.get("digest_value", "")
    row.update(translation_columns(translations))
    if row_counts.get("reason"):
        row["note"] = (row["note"] + " no fingerprint: " + row_counts["reason"]).strip()
    if row_counts.get("invalid"):
        row.update(status="wrong-output", equivalent="no",
                   note=(row["note"] + " output does not parse: " + row_counts["invalid"]).strip())
    # the output kept for an in-memory check (blank nodes) is the last good one
    out = engine.output(ework)
    return row, (out if runs[-1]["status"] == "ok" and os.path.exists(out) else None)


def remove_old_outputs(wname, engine):
    """The outputs of this engine left by earlier runs at any scale of the workload
    (an interrupted command): the disk holds one output at a time."""
    root = os.path.join(TMP, wname)
    if not os.path.isdir(root):
        return
    for scale in os.listdir(root):
        work = os.path.join(root, scale, engine.name)
        out = engine.output(work)
        if os.path.exists(out):
            os.remove(out)
        if os.path.isdir(work):
            engine.discard(work)


def keep_output(args, counts):
    """Whether a good output stays on disk after its fingerprint: with --keep-outputs
    only (debugging)."""
    return bool(getattr(args, "keep_outputs", False))


def check_scale(rows, wname, scale, outputs, args):
    """Every output of a scale against the reference (Morph-KGC, else SPARQL-Generate,
    measured now or stored in perf.csv): equal fingerprints (canonical N-Quads,
    RDFC-1.0 labels for blank nodes, sorted, SHA-256) are the same dataset; without a
    fingerprint (RDFC-1.0 did not finish, or a stored row of before the fingerprints)
    the triple counts only ("count"). An output that is not the reference's is
    wrong-output: not a measurement. Outputs kept (--keep-outputs) stay."""
    srows = [x for x in rows if x["workload"] == wname and x["scale"] == scale
             and x.get("status") == "ok"]
    refrow = next((x for n in ("morph-kgc", "sg-java") for x in srows
                   if x["engine"] == n), None) or stored_reference(wname, scale)
    if refrow is not None and refrow in srows:
        refrow["equivalent"] = "reference"
    for x in srows:
        if args.no_check or refrow is None or x is refrow or x.get("equivalent") in ("yes", "no", "value"):
            continue
        detail = ""
        if x.get("digest") and refrow.get("digest"):
            ok = x["digest"] == refrow["digest"]
            if not ok and x.get("digest_value") and x["digest_value"] == value_digest(srows, wname, scale, refrow):
                # equal by value (rdfcompare.VALUE_EQUAL): the same literals in other
                # lexical forms valid for their datatypes
                x["equivalent"] = "value"
                x["note"] = ((x.get("note") or "") + " %s with %s" % (
                    rdfcompare.VALUE_EQUAL, refrow["engine"])).strip()
                print("  check %-20s vs %s: value" % (x["engine"], refrow["engine"]), flush=True)
                continue
            if not ok:
                detail = "fingerprint differs: %s triples, %s for %s" % (
                    x.get("triples"), refrow.get("triples"), refrow["engine"])
        elif str(x.get("triples")) != str(refrow.get("triples")):
            ok = False
            detail = "%s triples, %s for %s" % (x.get("triples"), refrow.get("triples"),
                                               refrow["engine"])
        else:
            x["equivalent"] = "count"   # no fingerprint on one side: the counts only
            continue
        x["equivalent"] = "yes" if ok else "no"
        if not ok:
            x["status"] = "wrong-output"
            if detail not in (x.get("note") or ""):
                x["note"] = ((x.get("note") or "") + " " + detail)[:400].strip()
        print("  check %-20s vs %s: %s %s" % (x["engine"], refrow["engine"], x["equivalent"],
                                              detail[:150]), flush=True)
    if not args.keep_outputs:
        for out, _, _ in outputs.values():
            if os.path.exists(out):
                os.remove(out)
    outputs.clear()


LIMIT_TIME_S = 600


def default_xmx():
    """75% of the memory limit, in megabytes, for the Java heap."""
    cap = sandbox.resolve()
    if not cap:
        return "16g"
    return "%dm" % (sandbox.to_bytes(cap) * 3 // 4 // 2**20)


def translation_columns(translations):
    """translation_s (median), translation_min_s, translation_max_s of the
    translations of a row (the RML mapping into a query: rml2sparql-generate, RPT)."""
    if not translations:
        return {"translation_s": "", "translation_min_s": "", "translation_max_s": ""}
    t = sorted(translations)
    return {"translation_s": t[len(t) // 2], "translation_min_s": t[0], "translation_max_s": t[-1]}


def row_translation_s(row):
    """The translation time of a perf.csv row: its column, else the note of the rows
    written before the column ("translation 3.06s (untimed)"); None without one."""
    if row.get("translation_s") not in (None, ""):
        return float(row["translation_s"])
    m = re.search(r"translation ([0-9.]+)s \(untimed\)", row.get("note") or "")
    return float(m.group(1)) if m else None


def time_limit(args, scale):
    """The time limit of a run at a scale: --timeout, or the one --timeout-at gives for
    that scale (e.g. 1000=3600)."""
    for spec in getattr(args, "timeout_at", None) or []:
        s, _, t = spec.partition("=")
        if float(s) == float(scale):
            return int(t)
    return args.timeout


def viability(row, mem_cap=None, time_s=None):
    """'' (viable), 'memory' or 'time': whether a row stays within the limits
    of a run (the row's own memory cap, else mem_cap; time_s). A run that
    finished over a limit is not viable either (rows measured before the
    limits were set)."""
    st = row.get("status", "")
    cap = row.get("mem_cap") or mem_cap or sandbox.DEFAULT_CAP
    if cap in ("", "none"):
        cap = sandbox.DEFAULT_CAP
    if st == "OOM":
        return "memory"
    if st == "DNF":
        return "memory" if "OOM at a smaller" in (row.get("note") or "") else "time"
    if st != "ok":
        return ""
    limit_mb = sandbox.to_bytes(min(cap, mem_cap or cap, key=sandbox.to_bytes)) / 2**20
    if row.get("rss_mb") and float(row["rss_mb"]) > limit_mb:
        return "memory"
    limit = time_s or (float(row["time_limit_s"]) if row.get("time_limit_s") else LIMIT_TIME_S)
    if row.get("wall_s") and float(row["wall_s"]) > limit:
        return "time"
    return ""


def add_cap_option(ap):
    ap.add_argument("--mem-cap", help="memory limit of one run (systemd scope): default "
                    "KGC_BENCH_MEM_CAP, else %s; over it, not viable" % sandbox.DEFAULT_CAP)


def apply_cap_option(args):
    """--mem-cap, for this process and the processes it starts."""
    if args.mem_cap:
        os.environ["KGC_BENCH_MEM_CAP"] = args.mem_cap
    cap = sandbox.resolve()
    if cap:
        sandbox.setup(cap)
    print("memory cap: %s per process, %s for slice %s" % (
        cap or "none", sandbox.slice_cap() if cap else "none", sandbox.SLICE), flush=True)
    return cap


RUN_FIELDS = ["date", "campaign", "workload", "scale", "engine", "run", "status", "wall_s",
              "rss_mb", "cg_peak_mb", "mem_cap", "load1", "anon_peak_mb", "translation_s",
              "partial_lines"]


def open_runs_log(path):
    """perf-runs.csv in append mode; an older header is migrated first."""
    if os.path.exists(path):
        with open(path, newline="") as f:
            header = next(csv.reader(f), [])
        if header != RUN_FIELDS:
            old = list(csv.DictReader(open(path, newline="")))
            with open(path, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=RUN_FIELDS, extrasaction="ignore")
                w.writeheader()
                w.writerows(old)
    new = not os.path.exists(path)
    rf = open(path, "a", newline="")
    log = csv.DictWriter(rf, fieldnames=RUN_FIELDS, extrasaction="ignore")
    if new:
        log.writeheader()
    return rf, log


def stored_reference(workload, scale):
    """The reference engine's row of perf.csv at (workload, scale), from any
    earlier measurement: its triple count checks the engines run now."""
    # KGC_BENCH_REFERENCE_RESULTS: another results directory whose perf.csv holds the
    # reference rows (a patched engine measured in a results directory of its own)
    paths = [os.path.join(d, "perf.csv") for d in
             (RESULTS, os.environ.get("KGC_BENCH_REFERENCE_RESULTS")) if d]
    rows = [r for path in paths if os.path.exists(path)
            for r in csv.DictReader(open(path, newline=""))]
    rs = [r for r in rows if r["workload"] == workload
          and float(r["scale"]) == float(scale) and r["status"] == "ok" and r.get("triples")]
    for n in ("morph-kgc", "sg-java"):
        for r in rs:
            if r["engine"] == n:
                return dict(r, engine="%s (stored, %s)" % (n, r.get("date", "")[:10]))
    return None


def value_digest(srows, wname, scale, refrow):
    """The fingerprint by value of the reference's output: its own, else that of another row
    of the same (workload, scale) with the same fingerprint, measured now or stored (a
    reference row stored before the fingerprints by value has none)."""
    if refrow.get("digest_value"):
        return refrow["digest_value"]
    paths = [os.path.join(d, "perf.csv") for d in
             (RESULTS, os.environ.get("KGC_BENCH_REFERENCE_RESULTS")) if d]
    stored = [r for path in paths if os.path.exists(path)
              for r in csv.DictReader(open(path, newline=""))]
    for r in list(srows) + stored:
        if r["workload"] == wname and float(r["scale"]) == float(scale) \
                and r.get("status") == "ok" and r.get("digest") == refrow.get("digest") \
                and r.get("digest_value"):
            return r["digest_value"]
    return None


def measured(campaign):
    """{(workload, scale, engine): row} of perf.csv already measured in the
    campaign (resumption)."""
    path = os.path.join(RESULTS, "perf.csv")
    if not campaign or not os.path.exists(path):
        return {}
    return {(r["workload"], str(r["scale"]), r["engine"]): r
            for r in csv.DictReader(open(path, newline=""))
            if r.get("campaign") == campaign and r.get("status")}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--workloads", nargs="*",
                    default=[w for w in W.ALL if not w.startswith("kgcw-")],
                    help="default: all but the KGCW tasks; 'all': every workload (%s)" % ", ".join(
                        w for w in W.ALL if w.startswith("kgcw-")))
    ap.add_argument("--engines", nargs="*", default=["all"])
    ap.add_argument("--scales", nargs="*", type=float,
                    help="scales for every workload (default: per workload)")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--timeout-at", nargs="*", metavar="SCALE=S",
                    help="another time limit at a scale, e.g. 1000=3600")
    ap.add_argument("--timeout", type=int, default=LIMIT_TIME_S,
                    help="time limit of one run, s (default %d): over it, not viable" % LIMIT_TIME_S)
    ap.add_argument("--xmx", help="Java heap (default: 75%% of the memory limit)")
    add_cap_option(ap)
    ap.add_argument("--campaign", default=os.environ.get("KGC_BENCH_CAMPAIGN"),
                    help="tag the rows; skip what this campaign already measured")
    ap.add_argument("--keep-outputs", action="store_true",
                    help="keep the outputs of the scales above the smallest")
    ap.add_argument("--no-check", action="store_true")
    args = ap.parse_args(argv)
    apply_cap_option(args)
    args.xmx = args.xmx or default_xmx()
    if not os.path.exists(rdfcompare.riot()):
        # every output is fingerprinted by riot: without it, nothing would be checked
        sys.exit("Apache Jena (riot) not installed: run scripts/fetch_engines.sh")
    if "all" in args.workloads:
        args.workloads = list(W.ALL)
    names = ENGINE_ORDER if args.engines in (["all"], []) else args.engines
    engines = [E.BY_NAME[n] for n in names]
    os.makedirs(RESULTS, exist_ok=True)
    info = machine_info()
    info["limits"] = {"memory": sandbox.resolve() or "none", "time_s": args.timeout,
                      "time_s_at": args.timeout_at or [],
                      "xmx": args.xmx}
    print("machine:", json.dumps(info), flush=True)
    done = measured(args.campaign)
    rows = []
    rf, log = open_runs_log(os.path.join(RESULTS, "perf-runs.csv"))

    class Log:
        def writerow(self, r):
            log.writerow(dict(r, date=info["date"]))
            rf.flush()

    def save():
        write_rows(rows, info["date"])

    for wname in args.workloads:
        wl = W.ALL[wname]
        scales = args.scales or DEFAULT_SCALES[wname]
        scales = [int(s) if float(s).is_integer() else s for s in scales]
        dnf = {}   # engine -> status (DNF, OOM) at a smaller scale: not run again
        for scale in scales:
            if not wl.ensure_data(scale):
                print("%s scale %s: no data (see REPRODUCE.md)" % (wname, scale))
                continue
            print("== %s scale %s" % (wname, scale), flush=True)
            outputs = {}
            job0 = wl.job(scale, os.path.join(TMP, wname, str(scale)))
            for eng in engines:
                if (wname, eng.name) in SKIP:
                    continue
                if eng.lang == "sg" and not job0.get("sg_query") \
                        or eng.lang == "sa" and not job0.get("sa_query") \
                        or eng.lang == "own" and not job0.get(eng.key) \
                        or eng.lang == "rml" and not job0.get("rml_absolute"):
                    continue
                if not eng.available():
                    print("  %-20s not available%s" % (eng.name, (
                        ": " + eng.unavailable_reason) if getattr(eng, "unavailable_reason", "")
                        else ""))
                    continue
                prev = done.get((wname, str(scale), eng.name))
                if prev:
                    # measured earlier in this campaign: kept, not re-run
                    rows.append(dict(prev, scale=scale))
                    if prev["status"] in ("DNF", "OOM"):
                        dnf[eng.name] = prev["status"]
                    out = eng.output(os.path.join(TMP, wname, str(scale), eng.name))
                    if prev["status"] == "ok" and os.path.exists(out):
                        outputs[eng.name] = (out, eng.out_format, "-translated" in eng.name)
                    print("  %-20s already measured in campaign %s: %s" % (
                        eng.name, args.campaign, prev["status"]), flush=True)
                    continue
                if eng.name not in dnf:
                    # failed at a smaller scale in an earlier command of the campaign
                    failed = sorted((float(k[1]), r["status"]) for k, r in done.items()
                                    if k[0] == wname and k[2] == eng.name
                                    and float(k[1]) < float(scale) and r["status"] in ("DNF", "OOM"))
                    if failed:
                        dnf[eng.name] = failed[0][1]
                if eng.name in dnf:
                    rows.append({"workload": wname, "scale": scale, "engine": eng.name,
                                 "version": engine_version(eng), "status": dnf[eng.name],
                                 "mem_cap": sandbox.resolve() or "none",
                                 "campaign": args.campaign or "",
                                 "note": "not run: %s at a smaller scale" % dnf[eng.name]})
                    publiclog.event(event="skip", workload=wname, scale=scale, engine=eng.name,
                                    status=dnf[eng.name], note="smaller_scale")
                    save()
                    continue
                print("  %s" % eng.name, flush=True)
                # a placeholder, replaced by the result: if the harness is
                # stopped during the run, the case stays "interrupted" and a
                # resumed campaign does not replay it
                rows.append({"workload": wname, "scale": scale, "engine": eng.name,
                             "version": engine_version(eng), "status": "interrupted",
                             "mem_cap": sandbox.resolve() or "none",
                             "campaign": args.campaign or "",
                             "note": "the harness stopped during this run"})
                save()
                rows.pop()
                publiclog.event(event="start", workload=wname, scale=scale, engine=eng.name)
                row, out = run_one(wl, scale, eng, args, Log())
                rows.append(row)
                publiclog.event(event="run", workload=wname, scale=scale, engine=eng.name,
                                status=row["status"], median_s=row.get("wall_median_s"),
                                mem_mb=row.get("rss_mb"), runs=row.get("runs"))
                if row["status"] in ("DNF", "OOM"):
                    dnf[eng.name] = row["status"]
                if out:
                    outputs[eng.name] = (out, eng.out_format, "-translated" in eng.name)
                print("  %-20s %-5s best %ss  peak %s MB  %s triples  %s" % (
                    eng.name, row["status"], row["wall_s"], row["rss_mb"],
                    row["triples"], row["note"]), flush=True)
                save()
            add_estimates(rows, wname, scale)
            for x in rows:
                if x["workload"] == wname and float(x["scale"]) == float(scale) \
                        and x.get("status") == "DNF" and x.get("partial_triples") not in (None, ""):
                    publiclog.event(event="estimate", workload=wname, scale=scale,
                                    engine=x["engine"], mem_mb=x.get("rss_mb"),
                                    partial_triples=x.get("partial_triples"),
                                    expected=x.get("expected_lines"),
                                    est_rate_s=x.get("est_rate_s"),
                                    est_scaling_s=x.get("est_scaling_s"))
            check_scale(rows, wname, scale, outputs, args)
            for x in rows:
                if x["workload"] == wname and x["scale"] == scale and x.get("equivalent"):
                    publiclog.event(event="check", workload=wname, scale=scale,
                                    engine=x["engine"], status=x.get("equivalent"))
            save()
    rf.close()
    info["loadavg_after"] = open("/proc/loadavg").read().split()[:3]
    info["mem_available_gb_after"] = _mem_available_gb()
    info["campaign"] = args.campaign or ""
    write_machine(info)
    return 0


FIELDS = ["workload", "scale", "engine", "version", "status", "viable", "runs", "wall_s",
          "wall_median_s", "rss_mb", "mem_cap", "triples", "equivalent", "note", "date",
          "campaign", "digest", "digest_value", "time_limit_s", "translation_s", "translation_min_s",
          "translation_max_s", "lines", "partial_triples", "expected_lines", "est_rate_s",
          "est_scaling_s"]


def write_rows(rows, date):
    """Merge the rows into results/perf.csv (rows of other workload, scale,
    engine combinations are kept); called after every measurement."""
    path = os.path.join(RESULTS, "perf.csv")
    done = {(r["workload"], str(r["scale"]), r["engine"]) for r in rows}
    keep = []
    if os.path.exists(path):
        for r in csv.DictReader(open(path, newline="")):
            if (r["workload"], r["scale"], r["engine"]) not in done:
                keep.append(r)
    for r in rows:
        r.setdefault("date", date)
        if not r.get("date"):
            r["date"] = date
    for r in keep + rows:
        why = viability(r)
        r["viable"] = "no: " + why if why else ("yes" if r.get("status") == "ok" else "")
    order = {n: i for i, n in enumerate(ENGINE_ORDER)}
    allrows = sorted(keep + rows, key=lambda r: (r["workload"], float(r["scale"]),
                                                 order.get(r["engine"], 99)))
    tmp = path + ".part"
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(allrows)
    os.replace(tmp, path)


def write_machine(info):
    mpath = os.path.join(RESULTS, "machine.json")
    runs = json.load(open(mpath)) if os.path.exists(mpath) else []
    if isinstance(runs, dict):
        runs = [runs]
    runs.append(info)
    json.dump(runs, open(mpath, "w"), indent=1)
    print("results/perf.csv, results/machine.json written")


if __name__ == "__main__":
    sys.exit(main())
