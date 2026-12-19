#!/usr/bin/env python
"""Creates the three tool environments of the comparison under ./envs (nothing outside this folder is touched).

    python setup_envs.py                       # all three
    python setup_envs.py qtest                 # one of: qtest, muskit, qmutpy37
    python setup_envs.py --qtest-wheel PATH    # use this qtest wheel instead of the one in ./qtest_wheel

Needs: Windows, Python 3.9+ to run this script, the `uv` installer (pip install uv) and internet access for the packages.
  envs/qtest      Python 3.13   qtest (compiled wheel, see qtest_wheel/README.md) and the versions in environments/qtest_requirements.txt
  envs/muskit     Python 3.10   Muskit 0.0.3 and environments/muskit_requirements.txt
  envs/qmutpy37   Python 3.7.9  QMutPy (the MutPy fork in vendor/qmutpy) and environments/qmutpy37_requirements.txt
Python 3.7.9 is downloaded as the official NuGet package "python 3.7.9" (python.org build) because uv does not provide 3.7 for Windows.
"""
import glob, os, shutil, subprocess, sys, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ENVS = os.path.join(HERE, "envs")
NUGET_PY37 = "https://www.nuget.org/api/v2/package/python/3.7.9"


def run(cmd):
    print("> " + " ".join('"%s"' % c if " " in c else c for c in cmd), flush=True)
    subprocess.check_call(cmd)


def py(env):
    return os.path.join(ENVS, env, "Scripts", "python.exe")


def pip(env, *args):
    run(["uv", "pip", "install", "--python", py(env)] + list(args))


def reset(env):
    p = os.path.join(ENVS, env)
    if os.path.exists(p):
        shutil.rmtree(p)


def qtest(wheel):
    wheel = wheel or next(iter(sorted(glob.glob(os.path.join(HERE, "qtest_wheel", "*.whl")))), None)
    if not wheel:
        raise SystemExit("no qtest wheel found: put the qtest wheel into qtest_wheel/ (see qtest_wheel/README.md) or pass --qtest-wheel")
    reset("qtest")
    run(["uv", "venv", "--python", "3.13", os.path.join(ENVS, "qtest")])
    pip("qtest", "-r", os.path.join(HERE, "environments", "qtest_requirements.txt"))
    pip("qtest", "--no-deps", wheel)


def muskit():
    reset("muskit")
    run(["uv", "venv", "--python", "3.10", os.path.join(ENVS, "muskit")])
    pip("muskit", "-r", os.path.join(HERE, "environments", "muskit_requirements.txt"))


def qmutpy37():
    base = os.path.join(ENVS, "_python37")
    exe = os.path.join(base, "tools", "python.exe")
    if not os.path.exists(exe):
        os.makedirs(base, exist_ok=True)
        pkg = os.path.join(base, "python.nupkg")
        print("downloading", NUGET_PY37, flush=True)
        urllib.request.urlretrieve(NUGET_PY37, pkg)
        zipfile.ZipFile(pkg).extractall(base)
    reset("qmutpy37")
    run(["uv", "venv", "--python", exe, os.path.join(ENVS, "qmutpy37")])
    pip("qmutpy37", "-r", os.path.join(HERE, "environments", "qmutpy37_requirements.txt"))
    pip("qmutpy37", "--no-deps", os.path.join(HERE, "vendor", "astmonkey-0.3.6.tar.gz"))
    pip("qmutpy37", "--no-deps", os.path.join(HERE, "vendor", "qmutpy"))


def main():
    a = sys.argv[1:]
    wheel = None
    if "--qtest-wheel" in a:
        i = a.index("--qtest-wheel")
        wheel = os.path.abspath(a[i + 1])
        del a[i:i + 2]
    if not shutil.which("uv"):
        raise SystemExit("uv not found: run  pip install uv")
    todo = a or ["qtest", "muskit", "qmutpy37"]
    os.makedirs(ENVS, exist_ok=True)
    for t in todo:
        {"qtest": lambda: qtest(wheel), "muskit": muskit, "qmutpy37": qmutpy37}[t]()
    print("done:", ", ".join(todo))


if __name__ == "__main__":
    main()
