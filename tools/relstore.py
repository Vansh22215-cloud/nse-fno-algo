"""Encrypted bulk storage in GitHub Release assets (the repository is PUBLIC: every asset is AES-encrypted with the
same key as data/ - tools/gitcrypt.py, CRYPT_KEY - before upload; without the key an asset is unreadable).
Why: large archives (full EOD option history ~1.3 GB) must not bloat git history; release assets are durable and
outside the history. Release tag: atlas-data (created on first use).

  python3 tools/relstore.py put <local file> <asset name>     encrypt + upload (replaces an asset of that name)
  python3 tools/relstore.py get <asset name> <local file>     download + decrypt (exit 3 if the asset is absent)
  python3 tools/relstore.py ls
Needs GH_TOKEN (workflows: github.token with contents: write) and GITHUB_REPOSITORY."""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))
from gitcrypt import _key, decrypt, encrypt  # noqa: E402

TAG = "atlas-data"


def _repo():
    return os.environ.get("GITHUB_REPOSITORY", "Vansh22215-cloud/nse-fno-algo")


def _api(*args, data=None):
    r = subprocess.run(["gh", "api", *args], input=data, capture_output=True)
    if r.returncode:
        raise RuntimeError(f"gh api {args[:3]} failed: {r.stderr.decode()[:300]}")
    return r.stdout


def release():
    try:
        return json.loads(_api(f"repos/{_repo()}/releases/tags/{TAG}"))
    except RuntimeError:
        return json.loads(_api("-X", "POST", f"repos/{_repo()}/releases", "-f", f"tag_name={TAG}", "-f",
                               "name=ATLAS data archive (encrypted)", "-F", "prerelease=true", "-f",
                               "body=Encrypted research data for ATLAS v2 (tools/relstore.py). Not a software release."))


def assets(rel=None):
    rel = rel or release()
    out, page = [], 1
    while True:
        a = json.loads(_api(f"repos/{_repo()}/releases/{rel['id']}/assets?per_page=100&page={page}"))
        out += a
        if len(a) < 100:
            return out
        page += 1


def put(path, name):
    key = _key()
    if key is None:
        raise SystemExit("CRYPT_KEY not set: refusing to upload unencrypted data")
    rel = release()
    for a in assets(rel):
        if a["name"] == name:
            _api("-X", "DELETE", f"repos/{_repo()}/releases/assets/{a['id']}")
    with open(path, "rb") as f:
        blob = encrypt(f.read(), key)
    with tempfile.NamedTemporaryFile(suffix=".enc") as t:
        t.write(blob)
        t.flush()
        _api("-X", "POST", "-H", "Content-Type: application/octet-stream", "--input", t.name,
             f"https://uploads.github.com/repos/{_repo()}/releases/{rel['id']}/assets?name={name}")
    return len(blob)


def get(name, path):
    a = next((a for a in assets() if a["name"] == name), None)
    if a is None:
        return False
    blob = _api("-H", "Accept: application/octet-stream", f"repos/{_repo()}/releases/assets/{a['id']}")
    with open(path, "wb") as f:
        f.write(decrypt(blob, _key()))
    return True


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "put":
        print(f"uploaded {sys.argv[3]} ({put(sys.argv[2], sys.argv[3]):,} bytes encrypted)")
    elif cmd == "get":
        sys.exit(0 if get(sys.argv[2], sys.argv[3]) else 3)
    elif cmd == "ls":
        for a in assets():
            print(a["name"], a["size"], a["updated_at"])
