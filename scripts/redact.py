#!/usr/bin/env python3
"""Redact private details from AI chat exports before anything reads them.

Standard library only. Python 3.9 or newer. Nothing is uploaded anywhere.

  python3 scripts/redact.py EXPORT [EXPORT ...] --out work/redacted
  python3 scripts/redact.py EXPORT --out work/redacted --names names.txt
  python3 scripts/redact.py --scan work/redacted

EXPORT can be a file or a folder. Folders are searched for chat files:
ChatGPT and Claude data exports (conversations.json), JSON or JSONL chat
logs, and plain text or Markdown notes. Zip files are read in memory and
never unpacked to disk.

Each redacted file keeps its name inside --out. A report,
redaction-report.json, lists how many of each kind of detail was replaced.
It never stores the details themselves.

--scan checks files that were already redacted and exits with code 1 if it
still finds an email address, a key, a card number or similar.

Run this before scripts/extract.py. Do not paste a raw export into an AI chat.
"""
import argparse
import json
import os
import pathlib
import re
import sys
import zipfile

CHAT_SUFFIXES = {".json", ".jsonl", ".txt", ".md", ".markdown"}
MAX_ZIP_MEMBER = 500 * 1024 * 1024

# Order matters: keys and structured numbers first, looser digit runs last.
PATTERNS = [
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----")),
    ("secret key", re.compile(
        r"\b(?:sk|pk|rk)[-_](?:live|test|proj|ant|svcacct)?[-_]?[A-Za-z0-9]{16,}\b"
        r"|\bgh[pousr]_[A-Za-z0-9]{20,}\b|\bgithub_pat_[A-Za-z0-9_]{20,}\b"
        r"|\bxox[abprs]-[A-Za-z0-9-]{10,}\b|\bAIza[0-9A-Za-z_-]{30,}\b"
        r"|\b(?:AKIA|ASIA)[0-9A-Z]{16}\b|\bhf_[A-Za-z0-9]{20,}\b"
        r"|\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")),
    ("password", re.compile(r"(?i)\b(password|passwd|passcode|pin)\b(\s*[:=]\s*|\s+is\s+)\S+")),
    ("seed phrase", re.compile(r"(?i)\b(seed phrase|recovery phrase|mnemonic)\b(\s*[:=]\s*|\s+is\s+)(?:[a-z]+[ ,]+){11,23}[a-z]+")),
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("wallet address", re.compile(r"\b0x[a-fA-F0-9]{40}\b|\bbc1[ac-hj-np-z02-9]{25,62}\b")),
    ("IBAN", re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}(?:\s?[A-Z0-9]{1,4})?\b")),
    ("sort code", re.compile(r"\b\d{2}-\d{2}-\d{2}\b")),
    ("NI number", re.compile(r"\b[A-CEGHJ-PR-TW-Z]{2}\s?\d{2}\s?\d{2}\s?\d{2}\s?[A-D]\b")),
    ("card or account number", re.compile(r"(?<![\w.])\d(?:[ -]?\d){11,18}(?![\w.])")),
    ("phone number", re.compile(r"(?<![\w.-])(?:\+\d{1,3}[ .-]?|0)(?:\(?\d{2,5}\)?[ .-]?)\d{3,4}[ .-]?\d{3,4}(?![\w-])")),
    ("account number", re.compile(r"(?<![\w.-])\d{8,10}(?![\w.-])")),
    ("postcode", re.compile(r"\b[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2}\b")),
    ("street address", re.compile(r"\b\d{1,4}[A-Za-z]?\s+(?:[A-Z][a-z]+\s+){1,3}(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Drive|Dr|Close|Way|Court|Ct|Place|Gardens|Terrace|Crescent)\b\.?")),
]

LABELS = {
    "private key": "[REDACTED PRIVATE KEY]",
    "secret key": "[REDACTED KEY]",
    "password": None,
    "seed phrase": None,
    "email": "[REDACTED EMAIL]",
    "wallet address": "[REDACTED WALLET]",
    "IBAN": "[REDACTED IBAN]",
    "sort code": "[REDACTED SORT CODE]",
    "NI number": "[REDACTED NI NUMBER]",
    "card or account number": "[REDACTED NUMBER]",
    "phone number": "[REDACTED PHONE]",
    "account number": "[REDACTED NUMBER]",
    "postcode": "[REDACTED POSTCODE]",
    "street address": "[REDACTED ADDRESS]",
    "name": "[REDACTED NAME]",
}


def luhn_ok(digits):
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def redact_text(text, names=(), counts=None):
    counts = counts if counts is not None else {}

    def bump(kind, n=1):
        counts[kind] = counts.get(kind, 0) + n

    for kind, rx in PATTERNS:
        def repl(m, kind=kind):
            s = m.group(0)
            if kind == "card or account number":
                digits = re.sub(r"\D", "", s)
                # 13 to 19 digits is card length. Keep plain long numbers only if
                # they pass the card check or are grouped like a card.
                if not (13 <= len(digits) <= 19):
                    return s
                if len(digits) > 16 and not luhn_ok(digits) and " " not in s and "-" not in s:
                    return s
            if kind in ("password", "seed phrase"):
                bump(kind)
                return m.group(1) + m.group(2) + "[REDACTED]"
            bump(kind)
            return LABELS[kind]
        text = rx.sub(repl, text)

    for name in names:
        name = name.strip()
        if len(name) < 2:
            continue
        rx = re.compile(r"\b" + re.escape(name) + r"\b", re.IGNORECASE)
        text, n = rx.subn(LABELS["name"], text)
        if n:
            bump("name", n)
    return text, counts


def scan_text(text):
    """Return kinds of private detail still present. Names cannot be scanned for."""
    found = {}
    for kind, rx in PATTERNS:
        if kind in ("password", "seed phrase", "account number", "postcode", "street address"):
            # These patterns are loose on purpose during redaction. Scanning uses
            # the stricter kinds so ordinary numbers do not raise false alarms.
            if kind != "password":
                continue
        for m in rx.finditer(text):
            if kind == "card or account number":
                digits = re.sub(r"\D", "", m.group(0))
                if not (13 <= len(digits) <= 19 and luhn_ok(digits)):
                    continue
            found[kind] = found.get(kind, 0) + 1
    return found


def iter_inputs(paths):
    for p in paths:
        path = pathlib.Path(p).expanduser()
        if path.is_dir():
            for f in sorted(path.rglob("*")):
                if f.is_file() and (f.suffix.lower() in CHAT_SUFFIXES or f.suffix.lower() == ".zip"):
                    yield from iter_inputs([f])
        elif path.suffix.lower() == ".zip":
            with zipfile.ZipFile(path) as zf:
                for info in sorted(zf.infolist(), key=lambda i: i.filename):
                    name = pathlib.PurePosixPath(info.filename)
                    if info.is_dir() or name.suffix.lower() not in CHAT_SUFFIXES:
                        continue
                    if info.file_size > MAX_ZIP_MEMBER:
                        print("skipped large file in zip:", info.filename, file=sys.stderr)
                        continue
                    yield str(path.name) + "/" + info.filename, zf.read(info).decode("utf-8", "replace")
        elif path.is_file():
            yield path.name, path.read_text(encoding="utf-8", errors="replace")
        else:
            print("not found:", p, file=sys.stderr)


def safe_name(rel):
    parts = [re.sub(r"[^A-Za-z0-9._-]", "_", x) for x in pathlib.PurePosixPath(rel).parts if x not in ("..", "/", "")]
    return "/".join(parts)


def _walk_strings(v, names, counts):
    if isinstance(v, str):
        return redact_text(v, names, counts)[0]
    if isinstance(v, list):
        return [_walk_strings(x, names, counts) for x in v]
    if isinstance(v, dict):
        return {k: _walk_strings(x, names, counts) for k, x in v.items()}
    return v


def redact_document(rel, text, names=()):
    """Redact text. For JSON and JSONL, only string values are changed, so
    timestamps and ids stored as numbers stay intact and the file stays valid."""
    suffix = pathlib.PurePosixPath(rel).suffix.lower()
    counts = {}
    if suffix == ".json":
        try:
            data = json.loads(text)
        except ValueError:
            return redact_text(text, names)
        return json.dumps(_walk_strings(data, names, counts), indent=1, ensure_ascii=False), counts
    if suffix == ".jsonl":
        out = []
        for line in text.splitlines():
            try:
                obj = json.loads(line)
            except ValueError:
                out.append(redact_text(line, names, counts)[0])
                continue
            out.append(json.dumps(_walk_strings(obj, names, counts), ensure_ascii=False))
        return "\n".join(out) + "\n", counts
    return redact_text(text, names)


def main():
    ap = argparse.ArgumentParser(description="Redact private details from AI chat exports.")
    ap.add_argument("inputs", nargs="+", help="export files or folders, or redacted files when using --scan")
    ap.add_argument("--out", help="folder for redacted copies")
    ap.add_argument("--names", help="text file with one name or private word per line to replace")
    ap.add_argument("--scan", action="store_true", help="check already redacted files instead of redacting")
    args = ap.parse_args()

    if args.scan:
        bad = 0
        for rel, text in iter_inputs(args.inputs):
            found = scan_text(text)
            if found:
                bad += 1
                print("FOUND in", rel + ":", ", ".join("%s x%d" % kv for kv in sorted(found.items())))
        if bad:
            print("scan failed: redact again before reading these files")
            return 1
        print("scan clean")
        return 0

    if not args.out:
        ap.error("--out is required when redacting")
    names = []
    if args.names:
        names = pathlib.Path(args.names).expanduser().read_text(encoding="utf-8").splitlines()
    out = pathlib.Path(args.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(out, 0o700)
    except OSError:
        pass

    report = {"files": [], "totals": {}}
    for rel, text in iter_inputs(args.inputs):
        red, counts = redact_document(rel, text, names)
        dest = out / safe_name(rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(red, encoding="utf-8")
        try:
            os.chmod(dest, 0o600)
        except OSError:
            pass
        report["files"].append({"file": safe_name(rel), "replaced": counts})
        for k, v in counts.items():
            report["totals"][k] = report["totals"].get(k, 0) + v
    (out / "redaction-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("redacted %d file(s) into %s" % (len(report["files"]), out))
    if report["totals"]:
        print("replaced:", ", ".join("%s x%d" % kv for kv in sorted(report["totals"].items())))
    else:
        print("replaced: nothing matched. Still skim the files for names and addresses.")
    print("Names are only removed if you list them with --names. Skim before sharing anything.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
