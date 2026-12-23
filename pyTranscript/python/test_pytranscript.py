import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import pytranscript as p


def message(role, parts, kind="text", **kw):
    return {"author": {"role": role}, "content": {"content_type": kind, "parts": parts},
            "create_time": 1700000000, **kw}


def fixture():
    nodes = {
        "r": (None, None),
        "u": ("r", message("user", ["привет\r\n\n`x`  "])),
        "s": ("u", message("assistant", ["NOT-EXPORTED"], "thoughts")),
        "a": ("s", message("assistant", ["ответ\n", "ещё"])),
        "b": ("u", message("assistant", ["ALTERNATIVE"])),
        "c": ("b", message("user", ["BRANCH END"])),
        "d": ("b", message("user", ["ANOTHER END"])),
        "v": ("a", message("user", [{"type": "image_asset_pointer"}, "вопрос"], "multimodal_text",
                            metadata={"attachments": [{"name": "PRIVATE.jpg"}]})),
        "h": ("v", message("assistant", ["HIDDEN"], metadata={"is_visually_hidden_from_conversation": True})),
        "f": ("h", message("assistant", ["финал"], create_time=None,
                            metadata={"content_references": [{"url": "PRIVATE"}]})),
    }
    return {"title": "одинаковое имя", "create_time": 1700000000,
            "update_time": 1700000001, "current_node": "f",
            "mapping": {k: {"id": k, "parent": par, "message": msg,
                            "children": [j for j, (pp, _) in nodes.items() if pp == k]}
                        for k, (par, msg) in nodes.items()}}


def write_archive(file, entries):
    with zipfile.ZipFile(file, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name, data in entries:
            z.writestr(name, json.dumps(data, ensure_ascii=False))


class Tests(unittest.TestCase):
    def test_exact_bytes_and_order(self):
        c = fixture()
        data, report = p.make_transcript(c)
        source = [c["mapping"][k]["message"]["content"]["parts"] for k in ("u", "a", "v", "f")]
        expected = [part.encode("utf-8") for parts in source for part in parts if isinstance(part, str)]
        pos = 0
        # Independently locate full, unchanged bodies in chronological order.
        for value in expected:
            idx = data.index(value, pos)
            self.assertEqual(data[idx:idx + len(value)], value)
            pos = idx + len(value)
        self.assertEqual(report["messages"], 4)
        self.assertEqual(report["text_parts"], 5)
        self.assertIn("## Пользователь\n\n**Дата и время:** 15.11.2023, 02:13:20 (UTC+4)".encode(), data)
        self.assertIn("## Ассистент\n\n**Дата и время:** неизвестно".encode(), data)
        for omitted in (b"NOT-EXPORTED", b"ALTERNATIVE", b"BRANCH END", b"ANOTHER END", b"HIDDEN", b"PRIVATE"):
            self.assertNotIn(omitted, data)
        self.assertIn(p.VERSION.encode(), data)

    def test_header_and_each_reply_explicit_time(self):
        data, _ = p.make_transcript(fixture())
        header, body = data.decode("utf-8").split("\n---\n\n", 1)
        self.assertIn("**Дата и время создания:** 15.11.2023, 02:13:20 (UTC+4)\n\n", header)
        self.assertIn("**Дата и время завершения (последняя текстовая реплика):** неизвестно\n\n", header)
        self.assertEqual(body.count("**Дата и время:** "), 4)
        self.assertEqual(body.count("**Дата и время:** неизвестно"), 1)

    def test_branches_and_features(self):
        data, r = p.make_transcript(fixture())
        self.assertEqual((r["branch_points"], r["alternative_branches"]), (1, 2))
        self.assertEqual(r["issues"]["служебное или скрытое сообщение"], 2)
        self.assertEqual(r["issues"]["сообщение с вложениями"], 1)
        self.assertEqual(r["issues"]["сообщение с нетекстовыми частями"], 1)
        self.assertEqual(r["issues"]["сообщение со структурированными ссылками/цитатами"], 1)
        self.assertIn("альтернативных конечных ветвей (не включены)".encode(), data)

    def test_list_select_package(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); z = root / "in.zip"
            write_archive(z, [("conversations-000.json", [fixture()]), ("conversations-001.json", [fixture()])])
            rows = p.list_chats(z)
            self.assertEqual(len(rows), 2)
            self.assertNotEqual(rows[0]["selector"], rows[1]["selector"])
            self.assertEqual(len(p.list_chats(z, p.date(2023, 11, 15), p.date(2023, 11, 15))), 2)
            self.assertEqual(p.list_chats(z, p.date(2023, 11, 16)), [])
            a, b = root / "a.zip", root / "b.zip"
            p.export_chat(z, rows[1]["selector"], a)
            p.export_chat(z, rows[1]["selector"], b)
            self.assertEqual(a.read_bytes(), b.read_bytes())
            with zipfile.ZipFile(a) as output:
                self.assertEqual(output.namelist(), ["transcript.md"])
                self.assertIsNone(output.testzip())
                self.assertEqual(output.read("transcript.md"), p.make_transcript(fixture())[0])
            with self.assertRaises(FileExistsError):
                p.export_chat(z, rows[1]["selector"], a)

    def test_invalid_archive(self):
        with tempfile.TemporaryDirectory() as d:
            z = Path(d) / "in.zip"
            write_archive(z, [("../conversations.json", [fixture()])])
            with self.assertRaises(p.TranscriptError): p.list_chats(z)
            write_archive(z, [("conversations.json", {})])
            with self.assertRaises(p.TranscriptError): p.list_chats(z)
            write_archive(z, [("conversations.json", [fixture()])])
            with self.assertRaises(p.TranscriptError): p.select_chat(z, "missing")
            with zipfile.ZipFile(z, "a") as out:
                out.writestr("conversations-001.json", "{bad")
            with self.assertRaises(p.TranscriptError): p.select_chat(z, "conversations.json#0")

    def test_crc(self):
        with tempfile.TemporaryDirectory() as d:
            z = Path(d) / "in.zip"
            with zipfile.ZipFile(z, "w", compression=zipfile.ZIP_STORED) as out:
                out.writestr("conversations.json", "[{}]")
            raw = bytearray(z.read_bytes()); pos = raw.index(b"[{}]"); raw[pos + 2] ^= 1
            z.write_bytes(raw)
            with self.assertRaises(zipfile.BadZipFile): p.list_chats(z)

    def test_broken_active_chain(self):
        for parent in ("f", "missing", 7):
            c = fixture(); c["mapping"]["f"]["parent"] = parent
            with self.assertRaises(p.TranscriptError): p.make_transcript(c)

    def test_off_path_orphan(self):
        c = fixture(); c["mapping"]["c"]["parent"] = "missing"
        _, r = p.make_transcript(c)
        self.assertEqual(r["issues"]["узел с отсутствующим родителем"], 1)
        self.assertEqual(r["issues"]["недостижимые из активной ветви узлы"], 1)

    def test_no_hidden_or_tool_content(self):
        c = fixture()
        c["mapping"]["h"]["message"] = message("assistant", ["SECRET"], channel="analysis")
        c["mapping"]["s"]["message"] = message("assistant", ["SECRET"], recipient="tool")
        data, r = p.make_transcript(c)
        self.assertNotIn(b"SECRET", data)
        self.assertEqual(r["issues"]["служебное или скрытое сообщение"], 2)


if __name__ == "__main__":
    unittest.main()
