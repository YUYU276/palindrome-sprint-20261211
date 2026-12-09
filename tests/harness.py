"""Offline file-protocol runner and integrity checks for four public examples."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parent.parent
SLUG = "u-jolly-walrus-51-7365-palindrome-sprint-fastest-aa2883f1"
PUBLIC = {
    "ex1-brief": ("917df3320d778ddbaa5c5c7742bc4046bf803c36ed2b050f30844ed206783469",
                  "917df3320d778ddbaa5c5c7742bc4046bf803c36ed2b050f30844ed206783469"),
    "ex2-brief": ("085c348f64a3b543e973a33749e90ba20847b99016a87e5228847597d61ce582",
                  "952476e082db783da62fea9f4663f452b09c2cc408a571146f4a318d9a68d06d"),
    "p1-stated": ("0be2f90dc34601995ef9bd19f91318da8f92d0bcb3768a6b0e752fd791e07369",
                  "6f5b6d9c16c7510cb2e5a72b53bbe562a0201ffcb4ef5d62bfa332425800ac3f"),
    "p2-practice": ("6a9dc3827b69eeb2a3e9d8ae665f17d6d47c10996ef316c28ec0942b3eedd7d4",
                    "df1d74c693bdb5b82875cf154cf183ca9bc7fee7fd278ad603f49de9d7ee8807"),
}


def public_cases(kit_path):
    """Read eight known data members, never extract or execute external kit code."""
    archive = tarfile.open(kit_path) if kit_path.is_file() else None
    try:
        for case, hashes in PUBLIC.items():
            result = []
            for filename, digest in zip((f"input/{case}.in", f"reference/{case}.out"), hashes):
                if archive:
                    member = archive.getmember(f"{SLUG}-kit/examples/{filename}")
                    if not member.isfile() or member.size > 2_000_000:
                        raise ValueError(f"Unexpected kit member: {filename}")
                    data = archive.extractfile(member).read()
                else:
                    data = (kit_path / filename).read_bytes()
                assert hashlib.sha256(data).hexdigest() == digest, f"Kit digest: {filename}"
                result.append(data)
            yield case, *result
    finally:
        if archive:
            archive.close()


def select_driver(requested):
    if requested != "auto":
        return requested
    return "bwrap" if shutil.which("bwrap") and Path("/usr/bin/python3.13").is_file() else "portable"


class FileCase:
    def __init__(self, case_id, data, driver):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.inputs, self.outputs = root / "in", root / "out"
        self.inputs.mkdir()
        self.outputs.mkdir()
        (self.inputs / (case_id + ".in")).write_bytes(data)
        self.output = self.outputs / (case_id + ".out")
        self.driver = driver

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.temp.cleanup()

    def command(self, script):
        if self.driver == "bwrap":
            return [
                "bwrap", "--die-with-parent", "--ro-bind", "/usr", "/usr",
                "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
                "--dir", "/entry", "--ro-bind", str(script), "/entry/main.py",
                "--ro-bind", str(self.inputs), "/input", "--bind", str(self.outputs), "/output",
                "--chdir", "/entry", "--", "/usr/bin/sh", "-c", 'exec 0<&-; exec "$@"',
                "sh", "/usr/bin/python3.13", "-IB", "/entry/main.py"
            ]
        # Portable path: same application's main(), test directory names injected.
        return [sys.executable, "-IB", "-c",
                'import runpy,sys;runpy.run_path(sys.argv[1])["main"](*sys.argv[2:])',
                str(script), str(self.inputs), str(self.outputs)]

    def prepare(self):
        self.output.unlink(missing_ok=True)

    def run_process(self, script, timeout):
        result = subprocess.run(self.command(script), stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
        assert result.returncode == 0, (result.returncode, result.stderr.decode(errors="replace"))
        assert result.stdout == result.stderr == b"", (result.stdout, result.stderr)

    def collect(self):
        assert set(self.outputs.iterdir()) == {self.output}, "Wrong output filename or extra files"
        return self.output.read_bytes()


def decimal_lines(values):
    return ("\n".join(map(str, values)) + "\n").encode("ascii")
