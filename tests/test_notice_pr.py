"""The coordinator must supply one complete, display-safe pre-publication report."""

import json
import unittest

from core.scripts.notice_pr import parse_pr, render_pr


BASE, HEAD, OLD = "a" * 40, "b" * 40, "c" * 40


def attempt(result="PASS", base=BASE, head=HEAD):
    return dict(base=base, head=head, result=result)


def report(base=BASE, head=HEAD, **changes):
    item = dict(action="open", simulation=True, base=base, head=head,
                remote_base=base, remote_head=head, pr=None, files=["src/цена.py", "docs/a, b"],
                review=attempt("OK", base, head), checks=[attempt("PASS", base, head)], gaps=[])
    item.update(changes)
    return item


def encode(item):
    return json.dumps(item).encode("utf-8")


class PRNotice(unittest.TestCase):
    def reject(self, item):
        with self.assertRaises(ValueError):
            parse_pr(encode(item))
        with self.assertRaises(ValueError):
            render_pr(item, "en")

    def test_one_bounded_utf8_object_without_duplicate_keys(self):
        raw = encode(report())
        limit = 128 * 1024
        self.assertEqual(parse_pr(raw.ljust(limit)), report())
        for data in (raw.decode(), raw.decode().encode("utf-16"), raw + b"\xff", raw + raw,
                     raw.ljust(limit + 1), b"[" * 3000 + b"]" * 3000, b"[" + raw + b"]",
                     raw.replace(b'"pr":', br'"\u0070r": "private-marker", "pr":'),
                     raw.replace(b'"result":', b'"result": "private-marker", "result":')):
            with self.assertRaises(ValueError) as caught:
                parse_pr(data)
            self.assertNotIn("private-marker", str(caught.exception))

    def test_required_fields_and_closed_types(self):
        item = report()
        for section, fields in (("pr", item), ("review", item["review"]), ("checks", item["checks"][0])):
            for key, original in list(fields.items()):
                with self.subTest(section=section, key=key):
                    del fields[key]
                    self.reject(item)
                    for value in (1, 0, [], {}, None, "true"):
                        if value != original or type(original) is not type(value):
                            fields[key] = value
                            self.reject(item)
                    fields[key] = original
            fields["extra"] = "private-marker"
            self.reject(item)
            del fields["extra"]

    def test_sha_and_remote_binding(self):
        for value in ("d" * 39, "d" * 41, "D" * 40, "g" * 40, "d" * 40 + "\n", "d" * 64, BASE):
            self.reject(report(head=value))
        self.reject(report(base="z" * 40))
        self.reject(report(remote_base=OLD))
        self.reject(report(remote_head=OLD))
        self.reject(report(action="merge"))
        for pr in (0, 3, False):
            self.reject(report(pr=pr))
        for pr in (None, 0, -1, True, 1.0, "2"):
            self.reject(report(action="update", remote_head=OLD, pr=pr))
        for remote_head in (HEAD, "a" * 64, "invalid"):
            self.reject(report(action="update", pr=5, remote_head=remote_head))

    def test_only_the_latest_check_can_qualify(self):
        for review in (attempt("FAIL"), attempt("OK", base=OLD), attempt("OK", head=OLD)):
            self.reject(report(review=review))
        for latest in (attempt("INTERRUPTED"), attempt("BLOCKED"), attempt("FAIL"),
                       attempt(base=OLD), attempt(head=OLD)):
            self.reject(report(checks=[attempt(), latest]))
        for old in (None, attempt("ok"), attempt(head="short"), attempt(head=BASE)):
            self.reject(report(checks=[old, attempt()]))
        self.reject(report(gaps=["missing platform"]))
        self.reject(report(checks=[attempt("PASS_WITH_GAPS")]))

    def test_only_unique_repository_relative_paths(self):
        self.reject(report(files=["src/foo", "src/foo"]))
        for path in (".", "..", "/foo", "./file", "a//b", "a/.", "a/../b", "a/",
                     "C:/file", "C:file", r"a\..\b", r"\\host\share"):
            with self.subTest(path=path):
                self.reject(report(files=[path]))

    def test_reject_unsafe_public_text(self):
        for text in (None, [], 0, "", " x", "x ", "x|y", "x\ny", "x\ry", "x\t", "x\x1b[m",
                     "x\x9by", "x\u202ey", "x\u2066y", "x\u2028y", "x\ud800y", "字" * 513):
            with self.subTest(text=text):
                self.reject(report(files=[text]))
                self.reject(report(checks=[attempt("PASS_WITH_GAPS")], gaps=[text]))

    def test_open_simulation_and_interrupted_retry_in_both_languages(self):
        checks = [attempt("FAIL", head=OLD), attempt("BLOCKED"), attempt(), attempt("INTERRUPTED"),
                  attempt("PASS_WITH_GAPS")]
        item = report(checks=checks, gaps=["Windows excluded by owner", 'Mac "UI" skipped'])
        parsed = parse_pr(encode(item))
        for language, fields in (
            ("en", ["SIMULATION", "before opening PR", "coordinator-reported",
                    "review=OK", "latest check #5=PASS_WITH_GAPS"]),
            ("ru", ["СИМУЛЯЦИЯ", "перед открытием PR", "по данным координатора",
                    "ревью=OK", "последняя проверка #5=PASS_WITH_GAPS"]),
        ):
            line = render_pr(parsed, language)
            self.assertTrue(line.isprintable())
            parts = line.split(" | ")
            self.assertEqual(parts[:2], ["id=pr-open", fields[0]])
            for field in [*fields, "base=" + BASE, "head=" + HEAD]:
                self.assertIn(field, parts)
            for key in ("files", "gaps"):
                self.assertIn("(2)=" + json.dumps(item[key], ensure_ascii=False), line)
        self.assertEqual(parsed, item)
        with self.assertRaises(ValueError):
            render_pr(parsed, "de")

    def test_update_before_push_sha256(self):
        item = report("1" * 64, "2" * 64, action="update", simulation=False, pr=17,
                      remote_head="3" * 64)
        parsed = parse_pr(encode(item))
        for language, action in (("en", "before updating PR #17"), ("ru", "перед обновлением PR #17")):
            line = render_pr(parsed, language)
            self.assertEqual(line.split(" | ")[:2], ["id=pr-update", action])
            for value in (item["base"], item["head"], item["remote_head"], "#1=PASS"):
                self.assertIn(value, line)

    def test_large_change_shows_the_count_and_folders(self):
        files = [f"src/module/component-with-a-long-name-{i}/implementation.py" for i in range(150)] + ["README.md"]
        for language, label in (("en", "files"), ("ru", "файлы")):
            self.assertIn(label + ' (151)=[".: 1", "src/: 150"]', render_pr(report(files=files), language))

    def test_panel_bound_counts_multibyte_text(self):
        files = [str(i) + "🌐" * 511 for i in range(4)]
        checks = [attempt("PASS_WITH_GAPS")]
        self.reject(report(checks=checks, gaps=files))
        item = parse_pr(encode(report(files=files[:3])))
        for language in ("ru", "en"):
            line = render_pr(item, language)
            self.assertLessEqual(len(line.encode("utf-8")), 8192)
            self.assertIn(files[2], line)
