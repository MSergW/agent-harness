"""Contracts for the local notice manifest and its public terminal line."""

import json
import unittest

from core.scripts.notice_fields import parse_manifest, render


def assignment(**changes):
    item = dict(id="test-a", role="ah-plan-worker", step="2а", scope="src/通知.py",
                purpose="Проверить цену {price}", model="opus", effort=None,
                prompt_sha256="ab01" * 16, approval="owner-approved", outside="declined",
                plan_attack="completed", second_opinion="unanswered")
    item.update(changes)
    return item


def encode(*items):
    return json.dumps(items, ensure_ascii=False).encode("utf-8")


class NoticeFields(unittest.TestCase):
    def test_complete_assignments_round_trip(self):
        items = [assignment(id="a", model="haiku", outside="inapplicable"),
                 assignment(id="a" * 32, role="ah-plan-" + "x" * 32, model="sonnet",
                            scope="字" * 120, step="я" * 32, purpose="a" * 100, plan_attack="off"),
                 assignment()]
        self.assertEqual(parse_manifest(encode(*items)), {item["id"]: item for item in items})

    def test_byte_and_count_limits(self):
        items = [assignment(id=f"a{i}") for i in range(129)]
        raw = encode(*items[:128]).ljust(128 * 1024)
        self.assertEqual(len(parse_manifest(raw)), 128)
        for data in (raw + b" ", encode(*items), b"[]"):
            with self.assertRaises(ValueError):
                parse_manifest(data)

    def test_invalid_input_never_echoes_content(self):
        raw = encode(assignment())
        duplicate = raw.replace(b'"id":', b'"\\u0069d":"private-marker", "id":')
        for data in (duplicate, raw + b"private-marker", raw.decode(), raw.decode().encode("utf-16"),
                     b"\xff", b"[" * 3000 + b"]" * 3000, raw[1:-1], encode(None),
                     encode(assignment(), assignment(model="haiku")), encode(assignment(), {}),
                     encode(assignment(**{"private-marker": 1})), encode(assignment(role="private-marker"))):
            with self.assertRaises(ValueError) as caught:
                parse_manifest(data)
            self.assertNotIn("private-marker", str(caught.exception))

    def test_required_keys_and_strict_types(self):
        for key in assignment():
            with self.subTest(key=key):
                item = assignment()
                del item[key]
                with self.assertRaises(ValueError):
                    parse_manifest(encode(item))
                for value in (False, 1, [], {}, "null" if key == "effort" else None):
                    with self.assertRaises(ValueError):
                        parse_manifest(encode(assignment(**{key: value})))

    def test_closed_values_and_patterns(self):
        slugs = ("", "1a", "A", "a_b", "é", "a" * 33, "a\n")
        for key, values in {
            "id": slugs,
            "role": ["worker", "ah-plan", "ah-plan-critic"] + ["ah-plan-" + slug for slug in slugs],
            "model": ["Opus", "inherit"],
            "effort": ["high", ""],
            "prompt_sha256": ["f" * 63, "a" * 65, "A" * 64, "z" * 64, "0" * 64 + "\n"],
            "approval": ["pending", "owner-approved "],
            "outside": ["sent"],
            "plan_attack": ["unknown"],
            "second_opinion": ["approved"],
        }.items():
            for value in values:
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    parse_manifest(encode(assignment(**{key: value})))

    def test_reject_unsafe_text_even_when_escaped_or_passed_directly(self):
        for key, limit in (("step", 32), ("scope", 120), ("purpose", 100)):
            for text in ("", " x", "x ", " ", "字" * (limit + 1), "x|y", "x\ny", "x\ry", "x\ty",
                         "x\x1b[2J", "x\x9by", "x\u202ey", "x\u2066y", "x\u2028y", "x\ud800y"):
                with self.subTest(key=key, text=text):
                    item = assignment(**{key: text})
                    with self.assertRaises(ValueError):
                        parse_manifest(json.dumps([item]).encode())
                    with self.assertRaises(ValueError):
                        render(item, "en")

    def test_one_public_line_in_each_language(self):
        item = assignment()
        for language, parts in (
            ("en", ("count=1", "requested model=opus", "effort not requested",
                    "coordinator-reported", "owner-approved", "outside=declined",
                    "plan_attack=completed", "second_opinion=unanswered")),
            ("ru", ("количество=1", "запрошенная модель=opus", "effort не запрошен",
                    "по данным координатора", "одобрение владельца", "outside=отклонено",
                    "plan_attack=выполнено", "second_opinion=без ответа")),
        ):
            line = render(item, language)
            self.assertTrue(line.isprintable())
            for key in ("id", "role", "step", "scope", "purpose"):
                self.assertIn(item[key], line)
            for part in parts:
                self.assertIn(part, line)
            self.assertNotIn(item["prompt_sha256"], line)
            self.assertEqual(item, assignment())
        with self.assertRaises(ValueError):
            render(item, "fr")

    def test_widest_utf8_fields_fit_single_write_budget(self):
        item = assignment(id="x" * 32, role="ah-plan-" + "x" * 32, model="sonnet",
                          step="🌐" * 32, scope="🌐" * 120, purpose="🌐" * 100,
                          outside="inapplicable", plan_attack="inapplicable",
                          second_opinion="inapplicable")
        for language in ("ru", "en"):
            self.assertLess(len(render(item, language).encode("utf-8")), 4096)
