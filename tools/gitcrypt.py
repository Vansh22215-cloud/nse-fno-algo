"""Transparent encryption of data/ in git (the repository is public; Kite/NSE market data must not be readable).
git filter 'crypt' (long-running process protocol): clean = encrypt on `git add`, smudge = decrypt on checkout.
Key: derived from env CRYPT_KEY (the workflows pass secrets.KITE_API_SECRET). Without the key, smudge leaves the
ciphertext as it is and clean REFUSES to store an unencrypted file (so plaintext can never be committed by it).
Deterministic (IV = HMAC of the content) so unchanged files stay unchanged in git.
  setup in a workflow (after checkout, CRYPT_KEY set):  python3 tools/gitcrypt.py setup
  manual:  python3 tools/gitcrypt.py enc|dec < in > out"""
import hashlib
import hmac
import os
import subprocess
import sys

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

MAGIC = b"NSECRYPT1\0"


def _key():
    k = os.environ.get("CRYPT_KEY", "")
    return hashlib.sha256(b"nse-fno-data|" + k.encode()).digest() if k else None


def encrypt(data, key):
    if data.startswith(MAGIC):
        return data
    iv = hmac.new(key, data, hashlib.sha256).digest()[:16]
    e = Cipher(algorithms.AES(key), modes.CTR(iv)).encryptor()
    return MAGIC + iv + e.update(data) + e.finalize()


def decrypt(data, key):
    if not data.startswith(MAGIC) or key is None:
        return data
    iv = data[len(MAGIC):len(MAGIC) + 16]
    d = Cipher(algorithms.AES(key), modes.CTR(iv)).decryptor()
    out = d.update(data[len(MAGIC) + 16:]) + d.finalize()
    if hmac.new(key, out, hashlib.sha256).digest()[:16] != iv:
        raise ValueError("wrong CRYPT_KEY (decrypted content does not match)")
    return out


# --------------------------------------------------------------------- git long-running filter protocol (version 2)
def _read_pkt(f):
    n = f.read(4)
    if not n:
        raise EOFError
    n = int(n, 16)
    return None if n == 0 else f.read(n - 4)


def _write_pkt(f, data):
    for i in range(0, len(data), 65516):
        chunk = data[i:i + 65516]
        f.write(b"%04x" % (len(chunk) + 4) + chunk)


def _text(f, s):
    _write_pkt(f, s.encode() + b"\n")


def _flush(f):
    f.write(b"0000")


def _list(f):
    out = []
    while (p := _read_pkt(f)) is not None:
        out.append(p.decode().rstrip("\n"))
    return out


def process():
    i, o = sys.stdin.buffer, sys.stdout.buffer
    key = _key()
    assert _list(i)[:1] == ["git-filter-client"]
    _text(o, "git-filter-server"); _text(o, "version=2"); _flush(o); o.flush()
    _list(i)
    _text(o, "capability=clean"); _text(o, "capability=smudge"); _flush(o); o.flush()
    while True:
        try:
            hdr = dict(x.split("=", 1) for x in _list(i))
        except EOFError:
            return
        data = b""
        while (p := _read_pkt(i)) is not None:
            data += p
        try:
            if hdr["command"] == "clean":
                if key is None and not data.startswith(MAGIC):
                    raise RuntimeError("CRYPT_KEY missing - refusing to store unencrypted data")
                out = encrypt(data, key) if key else data
            else:
                out = decrypt(data, key)
            _text(o, "status=success"); _flush(o)
            _write_pkt(o, out); _flush(o); _flush(o)
        except Exception as ex:
            sys.stderr.write(f"gitcrypt {hdr.get('pathname')}: {ex}\n")
            _text(o, "status=error"); _flush(o)
        o.flush()


def setup():
    """Configure the filter and rewrite data/ in the working tree as plaintext."""
    me = os.path.abspath(__file__)
    for k, v in [("filter.crypt.process", f"python3 {me} process"), ("filter.crypt.required", "true")]:
        subprocess.run(["git", "config", k, v], check=True)
    subprocess.run("git ls-files -z data | xargs -0 rm -f && git checkout -- data", shell=True, check=True)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "process":
        process()
    elif cmd == "setup":
        setup()
    elif cmd in ("enc", "dec"):
        k = _key()
        if k is None:
            sys.exit("CRYPT_KEY missing")
        d = sys.stdin.buffer.read()
        sys.stdout.buffer.write(encrypt(d, k) if cmd == "enc" else decrypt(d, k))
