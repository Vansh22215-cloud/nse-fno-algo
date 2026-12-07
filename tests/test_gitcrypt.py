import os
import subprocess
import sys
from pathlib import Path

import pytest

from tools.gitcrypt import MAGIC, decrypt, encrypt
import hashlib

TOOL = Path(__file__).resolve().parent.parent / "tools" / "gitcrypt.py"


def test_roundtrip_deterministic_and_wrong_key():
    k = hashlib.sha256(b"a").digest()
    c = encrypt(b"hello" * 100, k)
    assert c.startswith(MAGIC) and c == encrypt(b"hello" * 100, k) and b"hello" not in c
    assert decrypt(c, k) == b"hello" * 100
    assert encrypt(c, k) == c                                   # never double-encrypted
    with pytest.raises(ValueError):
        decrypt(c, hashlib.sha256(b"b").digest())
    assert decrypt(c, None) == c                                # no key: ciphertext stays


def _git(d, *a, env=None):
    return subprocess.run(["git", *a], cwd=d, check=True, capture_output=True, env=env).stdout


def test_git_filter_end_to_end(tmp_path):
    env = {**os.environ, "CRYPT_KEY": "s3cret", "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    d = tmp_path / "r"; d.mkdir()
    _git(d, "init", "-q", env=env)
    _git(d, "config", "filter.crypt.process", f"{sys.executable} {TOOL} process", env=env)
    _git(d, "config", "filter.crypt.required", "true", env=env)
    (d / ".gitattributes").write_text("data/** filter=crypt\n")
    (d / "data").mkdir(); (d / "data" / "x.csv").write_bytes(b"secret,prices\n1,2\n")
    _git(d, "add", ".", env=env); _git(d, "commit", "-qm", "x", env=env)
    blob = _git(d, "cat-file", "-p", "HEAD:data/x.csv", env=env)
    assert blob.startswith(MAGIC) and b"secret" not in blob      # stored encrypted
    (d / "data" / "x.csv").unlink(); _git(d, "checkout", "--", "data", env=env)
    assert (d / "data" / "x.csv").read_bytes() == b"secret,prices\n1,2\n"   # checked out decrypted
    assert _git(d, "status", "--porcelain", env=env) == b""
    bad = {k: v for k, v in env.items() if k != "CRYPT_KEY"}     # no key: refuses to add plaintext
    (d / "data" / "y.csv").write_bytes(b"plain")
    assert subprocess.run(["git", "add", "data/y.csv"], cwd=d, env=bad, capture_output=True).returncode != 0


def test_committed_data_is_encrypted():
    """Guard for every push: no tracked file under data/ may be stored as plaintext."""
    root = TOOL.parent.parent
    if not (root / ".gitattributes").exists() or "filter=crypt" not in (root / ".gitattributes").read_text():
        pytest.skip("encryption not enabled yet")
    files = subprocess.run(["git", "ls-files", "-s", "data"], cwd=root, capture_output=True, text=True).stdout.split("\n")
    shas = [ln.split()[1] for ln in files if ln.strip()]
    if not shas:
        return
    out = subprocess.run(["git", "cat-file", "--batch"], cwd=root, input=("\n".join(shas) + "\n").encode(),
                         capture_output=True).stdout
    i, bad = 0, 0
    for sha in shas:
        nl = out.index(b"\n", i); size = int(out[i:nl].split()[2]); body = out[nl + 1:nl + 1 + size]
        bad += not body.startswith(MAGIC); i = nl + 1 + size + 1
    assert bad == 0, f"{bad} data files stored unencrypted"
