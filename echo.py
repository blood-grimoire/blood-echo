#!/usr/bin/env python3
"""Independent cross-check for Blood Echo.

Echo reads one transaction in two forms, so its lab double
cannot be the court's path-only Blood Mock: this script runs a
small stub that reads the request body and serves the recorded
JSON form or the recorded binary form as the request asks. The
stub counts its requests, so the denial case can prove the
spell made no wire contact at all.

The independent proofs:
- the seven codec files in this repo are byte-identical to the
  blood-xrpl package files (diff, run here);
- the transaction ID is recomputed in Python with hashlib
  (SHA-512 half of the 0x54584E00 prefix plus the blob) and must
  equal both the node's hash and the spell's computed value;
- the ECHO line is rendered here from the control JSON form and
  compared whole;
- the DECODE section must equal the blood-xrpl crosscheck
  driver's own rendering of the same blob (the codec the spell
  carries is the package's codec; Batch A's xrpl-py corpus is
  what proves that codec against the outside world);
- a mismatched pair (the JSON form of one transaction, the
  binary form of another) must earn txid_mismatch and exit 1.

Usage: python3 echo.py check
Every line must read AGREE.
"""

import hashlib
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

for _k in list(os.environ):
    if "proxy" in _k.lower():
        del os.environ[_k]
os.environ["NO_PROXY"] = "*"

HERE = os.path.dirname(os.path.abspath(__file__))
SPELL = os.path.join(HERE, "blood_echo")
PKG = os.path.join(HERE, "..", "blood-xrpl")
DRIVER = os.path.join(PKG, "crosscheck", "driver-bin")
PORT = 8920
NODE = "http://s.altnet.rippletest.net:51234/"
FAUCET_TX = "4BABC10C7471DB649B14AB0F06296B85182BE48E6C785ABA13A9B9FCDD9E0F65"
IOU_TX = "182C9F609D2BD825C932EDDD0EF2CF3F671A716538EBA7D420F8ADA4F7FE392F"
CODEC_FILES = ["amounts.blood", "codec.blood", "decode.blood", "fields.blood",
               "keys.blood", "ripemd160.blood", "types.blood"]

STATE = {"count": 0, "json_body": "", "bin_body": ""}


class Stub(BaseHTTPRequestHandler):
    def do_POST(self):
        STATE["count"] += 1
        body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        payload = STATE["bin_body"] if '"binary":true' in body else STATE["json_body"]
        data = payload.encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def start_stub():
    server = HTTPServer(("127.0.0.1", PORT), Stub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def txid_of(blob_hex: str) -> str:
    blob = bytes.fromhex(blob_hex)
    digest = hashlib.sha512(b"TXN\x00" + blob).digest()
    return digest[:32].hex().upper()


def render_xrp(drops: int) -> str:
    return f"{drops // 1_000_000}.{drops % 1_000_000:06d}"


def echo_line(result) -> str:
    amt = result["Amount"]
    if isinstance(amt, str):
        part = f"amount_drops={amt} amount_xrp={render_xrp(int(amt))}"
    else:
        part = f"amount={amt['value']}|{amt['currency']}|{amt['issuer']}"
    dest = result.get("Destination", "-")
    return (f"ECHO hash={result['hash']} type={result['TransactionType']} "
            f"account={result['Account']} destination={dest} fee_drops={result['Fee']} "
            f"sequence={result['Sequence']} {part} "
            f"result={result['meta']['TransactionResult']} "
            f"ledger_index={result['ledger_index']} "
            f"validated={str(result['validated']).lower()}")


def rpc(body_obj, url=NODE):
    import urllib.request
    req = urllib.request.Request(url, data=json.dumps(body_obj).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def driver_decode(blob_hex: str) -> str:
    env = dict(os.environ)
    secp_lib = os.path.expanduser("~/workspace/tools/secp/install/lib")
    env["LD_LIBRARY_PATH"] = secp_lib + ":" + env.get("LD_LIBRARY_PATH", "")
    proc = subprocess.run([DRIVER, "decode", blob_hex],
                          capture_output=True, text=True, timeout=60, env=env)
    lines = [ln for ln in proc.stdout.splitlines()
             if not ln.startswith("REENC ")]
    return "\n".join(lines) + "\n"


def run_spell(args):
    return subprocess.run([SPELL] + args, capture_output=True, text=True, timeout=90)


def report(name, ok, detail=""):
    print(f"{'AGREE' if ok else 'DISAGREE'} {name}")
    if not ok and detail:
        print(f"  {detail}")
    return ok


def check_run(proc, want_echo, blob_hex, node_url):
    """Compares a full spell run against the Python model."""
    lines = proc.stdout.splitlines()
    if proc.returncode != 0 or len(lines) < 4:
        return False, f"exit={proc.returncode} stdout={proc.stdout!r}"
    if lines[0] != want_echo:
        return False, f"echo line: {lines[0]!r}"
    want_txid = txid_of(blob_hex)
    if lines[1] != f"ECHO_TXID computed={want_txid} match=true":
        return False, f"txid line: {lines[1]!r}"
    decode_section = "\n".join(lines[2:-1]) + "\n"
    if decode_section != driver_decode(blob_hex):
        return False, f"decode section differs:\n{decode_section!r}"
    return True, ""


def main():
    if len(sys.argv) != 2 or sys.argv[1] != "check":
        print("usage: python3 echo.py check")
        return 2
    results = []

    same = True
    for name in CODEC_FILES:
        a = open(os.path.join(HERE, name), "rb").read()
        b = open(os.path.join(PKG, name), "rb").read()
        if a != b:
            same = False
    results.append(report("codec files pinned to blood-xrpl", same))

    rec_json = open(os.path.join(HERE, "fixtures", "recorded-tx-json.json")).read()
    rec_bin = open(os.path.join(HERE, "fixtures", "recorded-tx-binary.json")).read()
    rec_other = open(os.path.join(HERE, "fixtures", "recorded-tx-binary-other.json")).read()
    blob = json.loads(rec_bin)["result"]["tx"]
    want_echo = echo_line(json.loads(rec_json)["result"])
    lab_url = f"http://127.0.0.1:{PORT}/"

    server = start_stub()
    try:
        STATE["json_body"], STATE["bin_body"] = rec_json, rec_bin
        proc = run_spell(["fixtures/policy-lab.txt", FAUCET_TX, lab_url])
        ok, detail = check_run(proc, want_echo, blob, lab_url)
        results.append(report("lab two-form echo", ok, detail))

        STATE["bin_body"] = rec_other
        proc = run_spell(["fixtures/policy-lab.txt", FAUCET_TX, lab_url])
        ok = (proc.returncode == 1 and "match=false" in proc.stdout
              and "ECHO_ERROR error=txid_mismatch" in proc.stdout)
        results.append(report("lab mismatched pair refused", ok,
                              f"exit={proc.returncode} stdout={proc.stdout!r}"))

        STATE["json_body"], STATE["bin_body"] = rec_json, rec_bin
        STATE["count"] = 0
        proc = run_spell(["fixtures/policy-deny.txt", FAUCET_TX, lab_url])
        ok = (proc.stdout == f"DENY rule=cleartext_http url={lab_url}\n"
              and proc.returncode == 1 and STATE["count"] == 0)
        results.append(report("deny before wire", ok,
                              f"exit={proc.returncode} count={STATE['count']}"))
    finally:
        server.shutdown()

    for txid, name in ((FAUCET_TX, "live xrp payment echo"),
                       (IOU_TX, "live iou payment echo")):
        control = rpc({"method": "tx", "params": [{"transaction": txid}]})["result"]
        control_bin = rpc({"method": "tx",
                           "params": [{"transaction": txid, "binary": True}]})["result"]
        proc = run_spell(["fixtures/policy-testnet.txt", txid])
        ok, detail = check_run(proc, echo_line(control), control_bin["tx"], NODE)
        results.append(report(name, ok, detail or f"stdout={proc.stdout!r}"))

    proc = run_spell(["fixtures/policy-testnet.txt",
                      "0000000000000000000000000000000000000000000000000000000000000000"])
    control_err = rpc({"method": "tx", "params": [{"transaction": "0000000000000000000000000000000000000000000000000000000000000000"}]})["result"].get("error", "")
    ok = proc.returncode == 1 and proc.stdout.startswith(f"ECHO_ERROR error={control_err}")
    results.append(report("live unknown transaction word", ok, f"stdout={proc.stdout!r}"))

    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
