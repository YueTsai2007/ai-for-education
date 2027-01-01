"""Rebuild individual installed skills. --offline enforces Linux seccomp in each child."""
import argparse
import ctypes
import ctypes.util
import errno
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
# install directory | builder [input] | public example basename | H1 fragment
ROWS = [
    ('create-interactive-courseware','examples/column-space-3d/build.py','column-space-3d-view','影子重合'),
    ('curriculum-designer','examples/review-routes/build.py','linalg-review-routes','两种走法'),
    ('explorable-articles','examples/quadratic-frame/build.py','quadratic-frame-essay','钉子去哪了'),
    ('exam-prep-coach','scripts/build_evidence_exam.py examples/four-chapter-evidence-exam.json','evidence-exam-30','三十分钟'),
    ('socratic-tutor-practice','scripts/build_witness_dialogue.py examples/rank-witness-bank.json','vector-witness-dialogue','向量证人'),
    ('virtual-lab-workbench','scripts/build_angle_notebook.py','pendulum-boundary-notebook','摆角多大'),
    ('research-paper-repro','scripts/build_reading_brief.py examples/nyquist_evidence/study.json','nyquist-evidence','同一组采样点'),
    ('project-based-learning','examples/sensor_filter_project/build_receipt.py','sensor-failure-receipt','滤掉尖峰'),
]


def offline_guard():
    """Deny network socket creation (including inherited subprocesses)."""
    libname = ctypes.util.find_library('seccomp') if sys.platform == 'linux' else None
    if not libname:
        raise SystemExit('--offline requires Linux and libseccomp; omit it for an ordinary isolation check.')
    lib = ctypes.CDLL(libname)
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    lib.seccomp_load.argtypes = lib.seccomp_release.argtypes = [ctypes.c_void_p]

    def restrict():
        ctx = lib.seccomp_init(0x7fff0000)  # SCMP_ACT_ALLOW
        if not ctx:
            raise RuntimeError('seccomp initialization failed')
        for name in (b'socket', b'socketcall', b'io_uring_setup'):
            nr = lib.seccomp_syscall_resolve_name(name)
            if nr >= 0 and lib.seccomp_rule_add(ctx, 0x50000 | errno.EPERM, nr, 0):
                raise RuntimeError('seccomp rule failed')
        if lib.seccomp_load(ctx):
            raise RuntimeError('seccomp installation failed')
        lib.seccomp_release(ctx)

    return restrict


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--offline', action='store_true')
    opts = p.parse_args()
    node = shutil.which('node')
    if not node:
        p.exit(1, 'Column-space 3D needs Node.js on PATH at build time (no npm install).\n')
    extra = {'preexec_fn': offline_guard()} if opts.offline else {}
    if opts.offline:
        probe = 'import errno,socket\ntry: socket.socket()\nexcept OSError as e: raise SystemExit(0 if e.errno == errno.EPERM else 2)\nraise SystemExit(1)'
        subprocess.run([sys.executable, '-I', '-S', '-c', probe], check=True, **extra)
    for skill, recipe, basename, heading in ROWS:
        with tempfile.TemporaryDirectory(prefix='skill-release-') as temp:
            tree = Path(temp)
            owner = tree / 'install' / skill
            src = ROOT / 'skills' / skill
            if any(q.is_symlink() for q in src.rglob('*')):
                p.exit(1, f'{skill}: unexpected symlink in standalone install tree\n')
            shutil.copytree(src, owner, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            work = tree / 'work'
            work.mkdir()
            out = work / 'lesson.html'
            args = [owner / f for f in recipe.split()]
            if not all(q.is_file() for q in args):
                p.exit(1, f'{skill}: missing builder/input; copy the COMPLETE skill directory.\n')
            env = os.environ.copy()
            for k in ('PYTHONPATH','PYTHONHOME','NODE_PATH','NODE_OPTIONS'):
                env.pop(k, None)
            env.update(HOME=str(tree), USERPROFILE=str(tree))
            subprocess.run([sys.executable, '-X', 'utf8', '-E', '-s', '-S', *args, out], cwd=work, env=env,
                           check=True, **extra)
            if not out.is_file():
                p.exit(1, f'{skill}: no HTML at explicitly requested output {out}\n')
            data = out.read_bytes()
            html = data.decode('utf-8')
            if not any(heading in x for x in re.findall(r'<h1\b[^>]*>(.*?)</h1>', html, re.S|re.I)):
                p.exit(1, f'{skill}: missing expected lesson heading\n')
            if data != (ROOT/'examples'/f'{basename}.html').read_bytes():
                p.exit(1, f'{skill}: rebuilt output differs from examples/{basename}.html\n')
            print(f'{skill}: {len(data)} bytes; {hashlib.sha256(data).hexdigest()}', flush=True)


if __name__ == '__main__':
    main()
