"""Run the DocRef regression suite in temporary directories."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

repo = Path(__file__).resolve().parents[1]
env = os.environ.copy()
env["TEXINPUTS"] = f".:{repo}:" + env.get("TEXINPUTS", "")


def run(args, cwd):
    result = subprocess.run(args, cwd=cwd, env=env, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f"{' '.join(map(str, args))}\n{result.stdout}")
    return result.stdout


def latex(directory, job, source):
    for _ in range(2):
        run(["lualatex", "-interaction=nonstopmode", "-halt-on-error",
             "-jobname=" + job, source], directory)


with TemporaryDirectory(prefix="docref-suite-") as temporary:
    work = Path(temporary)
    run([sys.executable, str(repo / "test/check-pdf-bookmarks.py")], work)
    print("PDF bookmarks: passed", flush=True)
    for name in ("labels", "namerefs"):
        output = run([sys.executable, str(repo / f"test/check-{name}.py"),
                      str(work / name)], work)
        print(output.strip(), flush=True)

    root = work / "hyper"
    root.mkdir()
    for kind in ("aux", "standard", "plain"):
        directory = root / kind
        directory.mkdir()
        for source in ("hyperref-manual.tex", "hyperref-chapter.tex"):
            shutil.copyfile(repo / "test" / source, directory / source)
        prefix = {"aux": r"\def\TestCustom{1}",
                  "standard": "", "plain": r"\def\TestNoHyper{1}"}[kind]
        latex(directory, "hyperref-manual", prefix + r"\input{hyperref-manual.tex}")
        if kind == "aux":
            shutil.copyfile(directory / "hyperref-manual.pdf", directory / "manual with spaces.pdf")
        else:
            for aux in directory.glob("*.aux"):
                aux.unlink()
    for order, language in (("before", "english"), ("after", "english"),
                            ("before", "persian"), ("after", "persian"),
                            ("none", "persian"), ("draft", "persian")):
        job = f"hyper-{order}-{language}"
        source = (r"\def\TestRoot{" + str(root) + r"}\def\TestOrder{" + order
                  + r"}\def\TestMain{" + language + r"}\input{"
                  + str(repo / "test/hyperref-regression.tex") + "}")
        latex(root, job, source)
    print(run([sys.executable, str(repo / "test/check-hyperlinks.py"), str(root)], work).strip(), flush=True)

    for backend, language in (("none", "english"), ("babel", "english"),
                              ("babel", "persian"), ("babelbidi", "english"),
                              ("babelbidi", "persian")):
        job = f"direction-{backend}-{language}"
        source = (r"\def\TestBackend{" + backend + r"}\def\TestMain{" + language
                  + r"}\input{" + str(repo / "test/direction-regression.tex") + "}")
        latex(work, job, source)
        assert "DOCREF DIRECTION REGRESSION PASSED" in (work / (job + ".log")).read_text()
        print(job, "passed", flush=True)

    latex(work, "example", str(repo / "test/docref.tex"))
    print("Example document: compiled", flush=True)
