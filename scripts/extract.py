#!/usr/bin/env python3
"""Extract a Creator-Builder Signal Summary from redacted AI chat exports.

Standard library only. Python 3.9 or newer. Reads files only, sends nothing.

  python3 scripts/redact.py EXPORT --out work/redacted
  python3 scripts/extract.py work/redacted --out work/signal

Run scripts/redact.py first. This script refuses to run if the redaction scan
still finds emails, keys or card numbers, unless you pass --skip-scan.

Supported inputs:
  - ChatGPT data export: conversations.json (a list of chats with "mapping")
  - Claude data export: conversations.json (a list of chats with "chat_messages")
  - Claude Code logs: *.jsonl with {"type": "user", "message": {...}}
  - Codex logs: rollout-*.jsonl with response_item payloads
  - Cursor chat exports saved as JSON or Markdown
  - Grok, Grok Bot, Gemini or any other chat saved or pasted as JSON, JSONL,
    plain text or Markdown
  - A folder or zip holding any mix of the above

Outputs in --out:
  creator-builder-signal.json
  creator-builder-signal.md
  messages.jsonl
  stats.json
"""
import argparse
import collections
import datetime as dt
import hashlib
import json
import pathlib
import re
import sys
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from redact import scan_text  # noqa: E402

SUFFIXES = {".json", ".jsonl", ".txt", ".md", ".markdown"}
EXPLAIN_RE = re.compile(
    r"\b(what is|what are|what's|explain|how does|how do|why does|why is|difference between|"
    r"teach me|eli5|in simple terms|help me understand|i don't understand|i dont understand)\b",
    re.I)
PROJECT_RE = re.compile(
    r"\b(build|building|start|starting|launch|plan for|idea for|project|side project|mvp|"
    r"prototype|draft|outline|set up|setup)\b", re.I)
PROBLEM_RE = re.compile(
    r"\b(how do i|how can i|stuck|can't|cannot|fix|broken|workflow|checklist|template|"
    r"repeat|every week|every day|manual|spreadsheet)\b",
    re.I)
UNFINISHED_RE = re.compile(
    r"\b(unfinished|todo|to-do|later|wip|still working|not finished|draft only|parked)\b",
    re.I)
LOW_LEVERAGE_RE = re.compile(
    r"\b(rewrite|make it shorter|fix grammar|rephrase|polish this|another version|"
    r"try again|same as before)\b",
    re.I)
WORD_RE = re.compile(r"[a-z0-9']+")
STOP = set(
    "the a an and or to of in on for is it this that with my me i you your can please do how what "
    "from have has had was were be been being are am will would should could just about into over "
    "than then them they we our us not no yes if as at by so".split()
)

TASK_BUCKETS = (
    ("writing", re.compile(r"\b(write|writing|draft|article|post|newsletter|copy|headline|thread)\b", re.I)),
    ("coding", re.compile(r"\b(code|python|javascript|script|bug|function|repo|api|debug|refactor)\b", re.I)),
    ("research", re.compile(r"\b(research|summarise|summarize|compare|sources|notes|brief)\b", re.I)),
    ("email", re.compile(r"\b(email|inbox|reply|outreach|follow[- ]up)\b", re.I)),
    ("planning", re.compile(r"\b(plan|roadmap|calendar|priority|schedule|strategy)\b", re.I)),
    ("design", re.compile(r"\b(design|layout|ui|landing|brand|visual)\b", re.I)),
    ("admin", re.compile(r"\b(admin|invoice|spreadsheet|csv|format|clean up|organise|organize)\b", re.I)),
)


def iso(ts):
    if ts is None or ts == "":
        return None
    if isinstance(ts, (int, float)):
        if ts > 1e12:
            ts = ts / 1000
        try:
            return dt.datetime.fromtimestamp(ts, dt.timezone.utc).isoformat()
        except (OverflowError, OSError, ValueError):
            return None
    s = str(ts).strip().replace("Z", "+00:00")
    try:
        d = dt.datetime.fromisoformat(s)
    except ValueError:
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y %H:%M", "%d/%m/%Y"):
            try:
                d = dt.datetime.strptime(s, fmt)
                break
            except ValueError:
                d = None
        if d is None:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc).isoformat()


def text_of(content):
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(text_of(c) for c in content)
    if isinstance(content, dict):
        if isinstance(content.get("parts"), list):
            return "\n".join(text_of(p) for p in content["parts"])
        if isinstance(content.get("text"), str):
            return content["text"]
        if isinstance(content.get("content"), (str, list, dict)):
            return text_of(content["content"])
    return ""


def role_of(r):
    r = (r or "").lower()
    if r in ("user", "human"):
        return "user"
    if r in ("assistant", "ai", "model", "bot", "grok"):
        return "assistant"
    return None


def chat_id(source, key):
    return source + "-" + hashlib.sha1(str(key).encode("utf-8")).hexdigest()[:10]


def from_chatgpt(data, fname):
    out = []
    for i, conv in enumerate(data):
        if not isinstance(conv, dict) or not isinstance(conv.get("mapping"), dict):
            continue
        cid = chat_id("chatgpt", conv.get("id") or conv.get("conversation_id") or "%s-%d" % (fname, i))
        title = conv.get("title") or ""
        nodes = []
        for node in conv["mapping"].values():
            msg = (node or {}).get("message")
            if not msg:
                continue
            role = role_of((msg.get("author") or {}).get("role"))
            text = text_of(msg.get("content")).strip()
            if role and text:
                nodes.append((msg.get("create_time") or 0, role, text))
        nodes.sort(key=lambda n: n[0] or 0)
        for t, role, text in nodes:
            out.append({"source": "chatgpt", "chat": cid, "title": title, "time": iso(t), "role": role, "text": text})
    return out


def from_claude(data, fname):
    out = []
    for i, conv in enumerate(data):
        if not isinstance(conv, dict) or not isinstance(conv.get("chat_messages"), list):
            continue
        cid = chat_id("claude", conv.get("uuid") or "%s-%d" % (fname, i))
        title = conv.get("name") or ""
        for m in conv["chat_messages"]:
            if not isinstance(m, dict):
                continue
            role = role_of(m.get("sender"))
            text = (m.get("text") or "").strip() or text_of(m.get("content")).strip()
            if role and text:
                out.append({"source": "claude", "chat": cid, "title": title,
                            "time": iso(m.get("created_at") or conv.get("created_at")), "role": role, "text": text})
    return out


def from_generic_list(data, fname, source):
    out = []
    for i, item in enumerate(data):
        if not isinstance(item, dict):
            continue
        msgs = None
        for key in ("messages", "chat_messages", "turns", "history"):
            if isinstance(item.get(key), list):
                msgs = item[key]
                break
        if msgs is None:
            msgs = [item]
            cid = chat_id(source, item.get("chat") or item.get("conversation_id") or fname)
        else:
            cid = chat_id(source, item.get("id") or item.get("uuid") or item.get("title") or "%s-%d" % (fname, i))
        title = item.get("title") or item.get("name") or ""
        for m in msgs:
            if not isinstance(m, dict):
                continue
            role = role_of(m.get("role") or m.get("sender") or m.get("author"))
            text = text_of(m.get("content") if "content" in m else m.get("text")).strip()
            if role and text:
                out.append({"source": source, "chat": cid, "title": title,
                            "time": iso(m.get("time") or m.get("timestamp") or m.get("created_at") or m.get("create_time")),
                            "role": role, "text": text})
    return out


def from_jsonl(lines, fname, source_hint):
    out = []
    fallback_chat = chat_id(source_hint, fname)
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if not isinstance(o, dict):
            continue
        if o.get("type") in ("user", "assistant") and isinstance(o.get("message"), dict):
            if o.get("isMeta"):
                continue
            role = role_of(o["message"].get("role") or o.get("type"))
            text = text_of(o["message"].get("content")).strip()
            if role and text and not text.startswith("<"):
                cid = chat_id("claude-code", o.get("sessionId") or fname)
                out.append({"source": "claude-code", "chat": cid, "title": "", "time": iso(o.get("timestamp")), "role": role, "text": text})
            continue
        if o.get("type") == "response_item" and isinstance(o.get("payload"), dict):
            p = o["payload"]
            role = role_of(p.get("role"))
            text = text_of(p.get("content")).strip()
            if role and text and not text.startswith("<"):
                out.append({"source": "codex", "chat": fallback_chat, "title": "", "time": iso(o.get("timestamp")), "role": role, "text": text})
            continue
        role = role_of(o.get("role") or o.get("sender"))
        text = text_of(o.get("content") if "content" in o else o.get("text")).strip()
        if role and text:
            cid = chat_id(source_hint, o.get("chat") or o.get("conversation_id") or fname)
            out.append({"source": source_hint, "chat": cid, "title": o.get("title") or "",
                        "time": iso(o.get("time") or o.get("timestamp") or o.get("created_at")), "role": role, "text": text})
    return out


TEXT_HEAD = re.compile(r"^\s*(?:#{1,6}\s*|>\s*|\*\*)?(user|you|human|me|assistant|ai|grok|claude|chatgpt|gemini|bot)\b(?:\*\*)?\s*[:\-]\s*(.*)$", re.I)


def from_text(text, fname, source):
    out = []
    cid = chat_id(source, fname)
    title = pathlib.PurePosixPath(fname).stem
    role, buf, found = None, [], False

    def flush():
        if role and buf:
            t = "\n".join(buf).strip()
            if t:
                out.append({"source": source, "chat": cid, "title": title, "time": None, "role": role, "text": t})

    for line in text.splitlines():
        m = TEXT_HEAD.match(line)
        if m:
            found = True
            flush()
            role = role_of(m.group(1)) or "user"
            buf = [m.group(2)]
        elif role:
            buf.append(line)
    flush()
    if not found:
        for para in re.split(r"\n\s*\n", text):
            para = para.strip()
            if para:
                out.append({"source": source, "chat": cid, "title": title, "time": None, "role": "user", "text": para})
    return out


def guess_source(name):
    n = name.lower()
    for key, src in (("grok", "grok"), ("cursor", "cursor"), ("gemini", "gemini"), ("claude", "claude"),
                     ("chatgpt", "chatgpt"), ("openai", "chatgpt")):
        if key in n:
            return src
    return "notes"


def parse_file(name, text):
    suffix = pathlib.PurePosixPath(name).suffix.lower()
    source = guess_source(name)
    if suffix == ".jsonl":
        return from_jsonl(text.splitlines(), name, source if source != "notes" else "log")
    if suffix == ".json":
        try:
            data = json.loads(text)
        except ValueError:
            return []
        if isinstance(data, dict):
            for key in ("conversations", "chats", "items", "data"):
                if isinstance(data.get(key), list):
                    data = data[key]
                    break
            else:
                data = [data]
        if not isinstance(data, list):
            return []
        if any(isinstance(c, dict) and isinstance(c.get("mapping"), dict) for c in data):
            return from_chatgpt(data, name)
        if any(isinstance(c, dict) and isinstance(c.get("chat_messages"), list) for c in data):
            return from_claude(data, name)
        return from_generic_list(data, name, source)
    return from_text(text, name, source)


def iter_files(paths):
    for p in paths:
        path = pathlib.Path(p).expanduser()
        if path.is_dir():
            for f in sorted(path.rglob("*")):
                if f.is_file() and f.name != "redaction-report.json" and (f.suffix.lower() in SUFFIXES or f.suffix.lower() == ".zip"):
                    yield from iter_files([f])
        elif path.suffix.lower() == ".zip":
            with zipfile.ZipFile(path) as zf:
                for info in sorted(zf.infolist(), key=lambda i: i.filename):
                    if not info.is_dir() and pathlib.PurePosixPath(info.filename).suffix.lower() in SUFFIXES:
                        yield path.name + "/" + info.filename, zf.read(info).decode("utf-8", "replace")
        elif path.is_file():
            if path.name == "redaction-report.json":
                continue
            yield path.name, path.read_text(encoding="utf-8", errors="replace")
        else:
            print("not found:", p, file=sys.stderr)


def in_period(t, period):
    if not period:
        return True
    if not t:
        return True
    return t.startswith(period)


def normalise(text):
    words = [w for w in WORD_RE.findall(text.lower()) if w not in STOP]
    return " ".join(words[:14])


def top_terms(users, limit=12):
    counts = collections.Counter()
    for m in users:
        words = [w for w in WORD_RE.findall(m["text"].lower()) if w not in STOP and len(w) > 3]
        counts.update(words)
    return [{"term": term, "count": count} for term, count in counts.most_common(limit)]


def bucket_tasks(users):
    counts = collections.Counter()
    examples = collections.defaultdict(list)
    for m in users:
        text = m["text"]
        for name, rx in TASK_BUCKETS:
            if rx.search(text[:400]):
                counts[name] += 1
                if len(examples[name]) < 3:
                    examples[name].append(text[:140])
    ranked = []
    for name, count in counts.most_common():
        ranked.append({"task": name, "count": count, "examples": examples[name]})
    return ranked


def repeated_requests(users):
    repeats = collections.defaultdict(list)
    for m in users:
        key = normalise(m["text"])
        if len(key.split()) >= 3:
            repeats[key].append(m)
    repeated = []
    for key, group in repeats.items():
        if len(group) >= 2:
            repeated.append({
                "example": group[0]["text"][:160],
                "times": len(group),
                "chats": len({g["chat"] for g in group}),
            })
    repeated.sort(key=lambda r: (-r["times"], r["example"]))
    return repeated[:20]


def project_candidates(msgs, users):
    chats = collections.OrderedDict()
    for m in msgs:
        c = chats.setdefault(m["chat"], {"chat": m["chat"], "source": m["source"], "title": m["title"], "typed": 0})
        if m["role"] == "user":
            c["typed"] += 1
    projects = []
    for c in chats.values():
        first_user = next((m for m in users if m["chat"] == c["chat"]), None)
        blob = ((c["title"] or "") + " " + ((first_user or {}).get("text") or "")[:300])
        if first_user and PROJECT_RE.search(blob):
            projects.append({
                "title": c["title"] or first_user["text"][:80],
                "typed": c["typed"],
                "source": c["source"],
            })
    projects.sort(key=lambda p: -p["typed"])
    return projects[:20]


def problem_topics(users):
    hits = []
    counts = collections.Counter()
    for m in users:
        if PROBLEM_RE.search(m["text"][:400]):
            key = normalise(m["text"]) or m["text"][:80]
            counts[key] += 1
            if len(hits) < 12:
                hits.append(m["text"][:160])
    topics = [{"topic": key, "count": count} for key, count in counts.most_common(10)]
    return {"topics": topics, "examples": hits}


def time_leaks(users, projects):
    unfinished = []
    loops = []
    for m in users:
        text = m["text"]
        if UNFINISHED_RE.search(text[:300]) and len(unfinished) < 8:
            unfinished.append(text[:160])
        if (LOW_LEVERAGE_RE.search(text[:300]) or EXPLAIN_RE.search(text[:300])) and len(loops) < 8:
            loops.append(text[:160])
    thin_projects = [p for p in projects if p["typed"] <= 2][:8]
    return {
        "unfinished_mentions": unfinished,
        "low_leverage_loops": loops,
        "thin_project_starts": thin_projects,
        "explanation_requests": sum(1 for m in users if EXPLAIN_RE.search(m["text"][:300])),
    }


def build_stats(msgs, period, files_read):
    users = [m for m in msgs if m["role"] == "user"]
    chats = {m["chat"] for m in msgs}
    days = sorted({m["time"][:10] for m in users if m["time"]})
    return {
        "period": period or "all",
        "files_read": files_read,
        "messages_you_typed": len(users),
        "messages_total": len(msgs),
        "chats": len(chats),
        "active_days": len(days),
        "by_source_messages_you_typed": dict(collections.Counter(m["source"] for m in users).most_common()),
    }


def build_signal(msgs, stats):
    users = [m for m in msgs if m["role"] == "user"]
    tasks = bucket_tasks(users)
    repeats = repeated_requests(users)
    projects = project_candidates(msgs, users)
    problems = problem_topics(users)
    leaks = time_leaks(users, projects)
    automation = [item for item in repeats if item["times"] >= 2][:10]
    magnet = problems["topics"][:5] or [{"topic": item["task"], "count": item["count"]} for item in tasks[:3]]
    offer = []
    if tasks:
        offer.append("Verified outcome around repeated %s work" % tasks[0]["task"])
    if problems["topics"]:
        offer.append("Private system or room for: %s" % problems["topics"][0]["topic"])
    return {
        "title": "Creator-Builder Signal Summary",
        "counts": stats,
        "repeated_tasks_skills_projects": {
            "tasks": tasks,
            "top_terms": top_terms(users),
            "projects": projects,
        },
        "back_room_automation_candidates": automation,
        "magnet_and_offer_topics": {
            "problem_topics": problems,
            "free_magnet_1_candidates": magnet,
            "offer_1_candidates": offer,
        },
        "time_leaks": leaks,
    }


def render_markdown(signal):
    lines = [
        "# Creator-Builder Signal Summary",
        "",
        "Generated locally from redacted AI history. Confirm or correct this read before building the 182-day plan.",
        "",
        "## Counts",
        "",
        "- Messages you typed: %s" % signal["counts"]["messages_you_typed"],
        "- Chats: %s" % signal["counts"]["chats"],
        "- Active days: %s" % signal["counts"]["active_days"],
        "",
        "## Repeated tasks, skills, and projects",
        "",
    ]
    tasks = signal["repeated_tasks_skills_projects"]["tasks"]
    if tasks:
        for item in tasks:
            lines.append("- %s: %s" % (item["task"], item["count"]))
    else:
        lines.append("- No clear task buckets found.")
    lines.extend(["", "Top terms:", ""])
    for item in signal["repeated_tasks_skills_projects"]["top_terms"]:
        lines.append("- %s (%s)" % (item["term"], item["count"]))
    lines.extend(["", "Project candidates:", ""])
    projects = signal["repeated_tasks_skills_projects"]["projects"]
    if projects:
        for item in projects[:8]:
            lines.append("- %s" % item["title"])
    else:
        lines.append("- None flagged.")
    lines.extend(["", "## Back-room automation candidates", ""])
    autos = signal["back_room_automation_candidates"]
    if autos:
        for item in autos:
            lines.append("- %sx: %s" % (item["times"], item["example"]))
    else:
        lines.append("- No repeated prompts found yet.")
    lines.extend(["", "## Free Magnet 1 and Offer 1 topics", ""])
    for item in signal["magnet_and_offer_topics"]["free_magnet_1_candidates"]:
        lines.append("- Magnet candidate: %s (%s)" % (item["topic"], item["count"]))
    for item in signal["magnet_and_offer_topics"]["offer_1_candidates"]:
        lines.append("- Offer candidate: %s" % item)
    lines.extend(["", "## Time leaks", ""])
    leaks = signal["time_leaks"]
    lines.append("- Explanation requests: %s" % leaks["explanation_requests"])
    for item in leaks["unfinished_mentions"]:
        lines.append("- Unfinished: %s" % item)
    for item in leaks["low_leverage_loops"]:
        lines.append("- Low-leverage loop: %s" % item)
    for item in leaks["thin_project_starts"]:
        lines.append("- Thin project start: %s" % item["title"])
    lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="Extract a Creator-Builder Signal Summary from redacted AI exports.")
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--period", help="YYYY or YYYY-MM. Undated messages are kept.")
    ap.add_argument("--skip-scan", action="store_true", help="do not refuse files that fail the redaction scan")
    args = ap.parse_args()

    files = list(iter_files(args.inputs))
    if not args.skip_scan:
        dirty = [(n, scan_text(t)) for n, t in files]
        dirty = [(n, f) for n, f in dirty if f]
        if dirty:
            for n, f in dirty:
                print("not redacted:", n, ", ".join("%s x%d" % kv for kv in sorted(f.items())), file=sys.stderr)
            print("run scripts/redact.py on these files first", file=sys.stderr)
            return 1

    msgs, read = [], []
    for name, text in files:
        got = parse_file(name, text)
        if got:
            read.append({"file": name, "messages": len(got)})
        msgs.extend(got)
    msgs = [m for m in msgs if in_period(m["time"], args.period)]
    msgs.sort(key=lambda m: m["time"] or "")

    out = pathlib.Path(args.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "messages.jsonl", "w", encoding="utf-8") as fh:
        for m in msgs:
            fh.write(json.dumps(m, ensure_ascii=False) + "\n")
    stats = build_stats(msgs, args.period, read)
    signal = build_signal(msgs, stats)
    (out / "stats.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "creator-builder-signal.json").write_text(json.dumps(signal, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "creator-builder-signal.md").write_text(render_markdown(signal), encoding="utf-8")
    print("read %d file(s), kept %d message(s) in %d chat(s)" % (len(read), len(msgs), stats["chats"]))
    print("you typed %d message(s) across %d active day(s)" % (stats["messages_you_typed"], stats["active_days"]))
    print("wrote %s" % (out / "creator-builder-signal.md"))
    if not msgs:
        print("nothing found. Check the export format.")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
