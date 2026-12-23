"""pyTranscript: local, deterministic text extraction from ChatGPT export."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import zipfile

VERSION = "0.1.0-rc3"
# ChatGPT exports postdate the last Samara offset change (2016).
SAMARA = timezone(timedelta(hours=4), "Europe/Samara")
MEMBER = re.compile(r"conversations(?:-\d+)?\.json\Z")
MAX_UNCOMPRESSED = 512 * 1024 * 1024
TEXT_TYPES = {"text", "multimodal_text"}
VISIBLE_ROLES = {"user": "Пользователь", "assistant": "Ассистент"}


class TranscriptError(Exception):
    pass


def dict_or_empty(value):
    return value if isinstance(value, dict) else {}


def get_time(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return datetime.fromtimestamp(value, SAMARA)
    except (ValueError, OverflowError, OSError):
        return None


def stamp(value):
    value = get_time(value)
    return value.isoformat(timespec="seconds") if value else "неизвестно"


def display_stamp(value):
    """Explicit human-readable date and time for the Markdown report."""
    value = get_time(value)
    return value.strftime("%d.%m.%Y, %H:%M:%S") if value else "неизвестно"


def safe_meta(value):
    """Metadata is one line, literal, not a source message."""
    return json.dumps(value, ensure_ascii=False)


def conversations(path):
    """Yield stable archive selectors and conversations. Never extract files."""
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        if not entries or any(not MEMBER.fullmatch(i.filename) or i.is_dir()
                              for i in entries):
            raise TranscriptError("Ожидается уменьшенный ZIP только с корневыми conversations*.json.")
        if len({i.filename for i in entries}) != len(entries):
            raise TranscriptError("Дублирующиеся имена JSON в ZIP.")
        if sum(i.file_size for i in entries) > MAX_UNCOMPRESSED:
            raise TranscriptError("Объём распакованных JSON превышает 512 МиБ.")
        for entry in sorted(entries, key=lambda i: i.filename):
            try:
                # Read to EOF: ZipFile checks CRC prior to JSON parsing.
                data = json.loads(archive.read(entry))
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise TranscriptError("Некорректный JSON: " + entry.filename) from exc
            if not isinstance(data, list):
                raise TranscriptError("Ожидается список бесед: " + entry.filename)
            for index, conversation in enumerate(data):
                if not isinstance(conversation, dict):
                    raise TranscriptError("Некорректная запись беседы: " + entry.filename)
                yield f"{entry.filename}#{index}", conversation


def active_chain(c):
    mapping = c.get("mapping")
    node_id = c.get("current_node")
    if not isinstance(mapping, dict) or not isinstance(node_id, str):
        raise TranscriptError("Нет корректного mapping/current_node.")
    chain, seen = [], set()
    while node_id is not None:
        if not isinstance(node_id, str) or node_id in seen:
            raise TranscriptError("Некорректная или циклическая активная цепочка.")
        node = mapping.get(node_id)
        if not isinstance(node, dict) or "parent" not in node:
            raise TranscriptError("Разрыв активной цепочки; стенограмма не создана.")
        if node.get("id", node_id) != node_id:
            raise TranscriptError("Несогласованный идентификатор активного узла.")
        seen.add(node_id)
        chain.append((node_id, node))
        node_id = node["parent"]
    return list(reversed(chain))


def message_info(node):
    """Return original text parts only; never output non-visible content."""
    message = node.get("message")
    if not isinstance(message, dict):
        return [], None, Counter({"некорректная запись сообщения": 1})
    author = dict_or_empty(message.get("author"))
    content = dict_or_empty(message.get("content"))
    meta = dict_or_empty(message.get("metadata"))
    role, kind = author.get("role"), content.get("content_type")
    issue = Counter()
    if not isinstance(role, str) or not isinstance(kind, str):
        return [], None, Counter({"отсутствующая или некорректная роль/тип сообщения": 1})
    if role not in VISIBLE_ROLES or meta.get("is_visually_hidden_from_conversation") or (
        message.get("channel") in ("analysis", "tool") or
        message.get("recipient") not in (None, "all") or
        kind in {"thoughts", "reasoning_recap", "tool_use", "execution_output", "code", "tether_browsing_display"}
    ):
        return [], None, Counter({"служебное или скрытое сообщение": 1})
    if meta.get("attachments") or message.get("attachments"):
        issue["сообщение с вложениями"] += 1
    if any(meta.get(k) for k in ("content_references", "citations", "search_result_groups")):
        issue["сообщение со структурированными ссылками/цитатами"] += 1
    if kind not in TEXT_TYPES:
        issue["нетекстовое или неподдерживаемое сообщение"] += 1
        return [], None, issue
    parts = content.get("parts")
    if not isinstance(parts, list):
        issue["нет корректного массива частей текста"] += 1
        return [], None, issue
    strings = [p for p in parts if isinstance(p, str)]
    if kind == "multimodal_text" or len(strings) != len(parts):
        issue["сообщение с нетекстовыми частями"] += 1
    if not strings:
        issue["сообщение без извлекаемого текста"] += 1
        return [], None, issue
    if len(strings) > 1:
        issue["сообщение с несколькими текстовыми частями"] += 1
    if get_time(message.get("create_time")) is None:
        issue["неизвестное время реплики"] += 1
    return strings, role, issue


def structure(c, chain):
    """Alternative branches = off-path terminal descendants of active nodes."""
    mapping = c["mapping"]
    active = {k for k, _ in chain}
    children = defaultdict(list)
    issues = Counter()
    for key, node in mapping.items():
        if not isinstance(node, dict):
            issues["некорректный узел дерева"] += 1
            continue
        p = node.get("parent")
        if p is not None:
            if isinstance(p, str) and p in mapping:
                children[p].append(key)
            else:
                issues["узел с отсутствующим родителем"] += 1
        elif key != chain[0][0]:
            issues["дополнительный корневой узел"] += 1
    # Parent links are authoritative; compare recorded child lists.
    for key, node in mapping.items():
        if not isinstance(node, dict):
            continue
        declared = node.get("children")
        if "children" not in node:
            issues["узлы без поля children (использованы связи parent)"] += 1
        elif not isinstance(declared, list) or any(not isinstance(x, str) for x in declared):
            issues["некорректный список children"] += 1
        elif len(declared) != len(set(declared)) or set(declared) != set(children[key]):
            issues["несогласованные связи children/parent"] += 1
    forks, visited = {}, set(active)
    for key, _ in chain:
        roots = [x for x in children[key] if x not in active]
        if not roots:
            continue
        leaves, stack = 0, roots[:]
        while stack:
            n = stack.pop()
            if n in visited:
                issues["повторный или циклический узел вне активной ветви"] += 1
                continue
            visited.add(n)
            if not children[n]:
                leaves += 1
            else:
                stack.extend(children[n])
        forks[key] = leaves
    if len(visited) < len(mapping):
        issues["недостижимые из активной ветви узлы"] += len(mapping) - len(visited)
    return forks, issues


def list_chats(path, start=None, end=None):
    rows = []
    for selector, c in conversations(path):
        created = get_time(c.get("create_time"))
        if (start or end) and (created is None or
            (start and created.date() < start) or (end and created.date() > end)):
            continue
        rows.append({"selector": selector, "title": c.get("title"),
                     "created": stamp(c.get("create_time")),
                     "updated": stamp(c.get("update_time"))})
    return sorted(rows, key=lambda r: (r["created"] == "неизвестно", r["created"], r["selector"]))


def select_chat(path, selector):
    selected = None
    # Consume all members, even when the target is found early, to verify CRC/JSON.
    for key, c in conversations(path):
        if key == selector:
            selected = c
    if selected is None:
        raise TranscriptError("Беседа не найдена: используйте selector из list.")
    return selected


def make_transcript(c):
    chain = active_chain(c)
    forks, issues = structure(c, chain)
    entries = []
    for index, (key, node) in enumerate(chain):
        if index == 0 and node.get("message") is None:
            entries.append((key, [], None, Counter(), None))
            continue
        parts, role, note = message_info(node)
        issues.update(note)
        entries.append((key, parts, role, note, dict_or_empty(node.get("message")).get("create_time")))
    if not isinstance(c.get("title"), str):
        issues["отсутствует название"] += 1
    if get_time(c.get("create_time")) is None:
        issues["неизвестна дата создания беседы"] += 1
    last = next((t for _, parts, role, _, t in reversed(entries) if parts and role), None)
    if get_time(last) is None:
        issues["неизвестна дата последней текстовой реплики"] += 1
    report = {
        "version": VERSION,
        "messages": sum(bool(parts and role) for _, parts, role, _, _ in entries),
        "text_parts": sum(len(parts) for _, parts, _, _, _ in entries),
        "branch_points": len(forks),
        "alternative_branches": sum(forks.values()),
        "issues": dict(sorted(issues.items())),
    }
    out = bytearray()
    spans = []
    def add(text):
        out.extend(text.encode("utf-8"))
    # Number only exported replies; service records never consume a number.
    # An assistant prefix before the first user belongs to cycle 0.
    cycle = response = 0
    numbered = {}
    fork_locations = []
    previous = None
    for position, (key, parts, role, _, _) in enumerate(entries):
        if parts and role:
            if role == "user":
                cycle += 1
                response = 0
                number = str(cycle)
            else:
                response += 1
                number = f"{cycle}.{response}"
            numbered[key] = number
            previous = number
        if key in forks:
            where = (f"после реплики {previous}" if previous else "до первой реплики")
            if key not in numbered:
                where += f", узел активной цепочки {position + 1}"
            fork_locations.append((where, forks[key]))
    add("# Стенограмма беседы ChatGPT\n\n")
    title = c.get("title")
    add(f"## {safe_meta(title)[1:-1] if isinstance(title, str) else 'Без названия'}\n\n")
    add(f"**Создание:**\n\n{display_stamp(c.get('create_time'))}\n\n")
    add(f"**Завершение:**\n\n{display_stamp(last)}\n\n")
    add("**Часовой пояс:**\n\n**Europe/Samara (UTC+4)**\n\n")
    add(f"pyTranscript {VERSION}\n\n")
    add(f"Текстовых реплик: {report['messages']}; частей: {report['text_parts']}.\n\n")
    add(f"Точек ветвления: {report['branch_points']}; альтернативных конечных ветвей: {report['alternative_branches']}.\n\n")
    add("Завершение — время последней текстовой реплики в архиве. Содержимое альтернативных ветвей не включено; ссылки и вложения не реконструируются.\n\n")
    if issues or fork_locations:
        add("**Предупреждения:**\n\n")
        for name, count in sorted(issues.items()):
            add(f"- {name}: {count}\n")
        for where, count in fork_locations:
            add(f"- Ветвление {where}: {count} альтернативных конечных ветвей (не включены).\n")
        add("\n")
    for key, parts, role, _, t in entries:
        if parts and role:
            add("---\n\n")
            add(f"## {numbered[key]}. {VISIBLE_ROLES[role]}\n\n{display_stamp(t)}\n\n")
            for i, part in enumerate(parts):
                if len(parts) > 1:
                    add(f"> Текстовая часть {i + 1} из {len(parts)}\n\n")
                raw = part.encode("utf-8")
                start = len(out)
                out.extend(raw)
                spans.append((start, len(out), raw))
                add("\n\n")
    data = bytes(out)
    if any(data[start:end] != original for start, end, original in spans):
        raise TranscriptError("Ошибка проверки текста.")
    return data, report


def package(data):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        info = zipfile.ZipInfo("transcript.md", (1980, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.create_system = 3
        info.external_attr = 0o100644 << 16
        z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    packed = buf.getvalue()
    with zipfile.ZipFile(io.BytesIO(packed)) as z:
        if z.testzip() is not None or z.read("transcript.md") != data:
            raise TranscriptError("Ошибка проверки результирующего ZIP.")
    return packed


def export_chat(path, selector, output):
    c = select_chat(path, selector)
    data, report = make_transcript(c)
    packed = package(data)
    if package(make_transcript(c)[0]) != packed:
        raise TranscriptError("Результат невоспроизводим.")
    # Never overwrite existing files (including input).
    output = Path(output)
    if output.suffix.lower() != ".zip":
        raise TranscriptError("Выходной файл должен иметь расширение .zip.")
    with output.open("xb") as f:
        f.write(packed)
    return {**report, "bytes": len(packed), "sha256": hashlib.sha256(packed).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description="pyTranscript " + VERSION)
    parser.add_argument("--version", action="version", version=VERSION)
    sub = parser.add_subparsers(dest="command", required=True)
    ls = sub.add_parser("list")
    ls.add_argument("archive")
    ls.add_argument("--from", dest="start", type=date.fromisoformat)
    ls.add_argument("--to", dest="end", type=date.fromisoformat)
    export = sub.add_parser("export")
    export.add_argument("archive")
    export.add_argument("selector")
    export.add_argument("output")
    args = parser.parse_args()
    try:
        if args.command == "list":
            if args.start and args.end and args.start > args.end:
                raise TranscriptError("Начало периода позже конца.")
            result = list_chats(args.archive, args.start, args.end)
        else:
            result = export_chat(args.archive, args.selector, args.output)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (TranscriptError, OSError, zipfile.BadZipFile, RuntimeError,
            ValueError, UnicodeError, NotImplementedError) as exc:
        # Never echo potentially private JSON data via an exception.
        print(str(exc) if isinstance(exc, TranscriptError) else
              f"Ошибка обработки: {type(exc).__name__}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    # UTF-8 output on Windows even when the parent process redirects stdout.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
