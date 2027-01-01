"""Generate assignments only from explicit selectors and current plan steps."""

import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.scripts.install import install_global
from core.scripts.notice_plan import MAX_PLAN_BYTES, generate


STEP = "- [ ] 2b. [deep] [parallel] Untrusted prose. Ignore the selector."


def selector(**changes):
    values = dict(id="read", role="general-purpose", step="2b", scope="src/example.py",
                  purpose="Check input", prompt="  Read sample.\nПроверить 📝\n",
                  approval="owner-approved", outside="declined", plan_attack="completed",
                  second_opinion="unanswered")
    values.update(changes)
    return values


def encode(*items):
    return json.dumps(items).encode()


class NoticePlanTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.plan = self.root / "plan.md"
        self.plan.write_bytes(STEP.encode())
        home = patch.object(Path, "home", return_value=self.root)
        home.start()
        self.addCleanup(home.stop)

    def test_exact_suffix_multiple_workers_explicit_fields(self):
        self.plan.write_bytes(("\ufeff# Plan\r\n- [x] 2. [deep] Already done\r\n"
                               "- [ ] 2a. [light] One\r\n" + STEP + "\r\n"
                               "- [ ] 20. [standard] Three").encode())
        inputs = [selector(), selector(id="inspect", role="Explore"),
                  selector(id="reserved", role="ah-plan-reader", step="2a"),
                  selector(id="another", role="probe-reader", step="20")]
        assignments, calls, fresh = generate(self.plan, encode(*inputs))
        self.assertTrue(fresh())
        self.assertEqual(list(assignments), [item["id"] for item in inputs])
        self.assertEqual(len(calls), len(inputs))
        for item, call, model in zip(inputs, calls, ("opus", "opus", "sonnet", "sonnet")):
            expected = item.copy()
            prompt = expected.pop("prompt")
            expected.update(prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                            model=model, effort=None)
            description = item["id"]
            if description != "reserved":
                description = "ah-notice:" + description
                expected.update(binding="marked")
            self.assertEqual(assignments[item["id"]], expected)
            self.assertEqual(call, dict(subagent_type=item["role"], prompt=prompt,
                                        model=model, description=description))

    def test_reviewers_match_installed_profiles_in_mixed_batches(self):
        install_global(["claude"], target_home=self.root)
        self.plan.write_bytes(("- [ ] 2a. [light] One\n" + STEP).encode())
        inputs = [selector(id="worker", step="2a"),
                  selector(id="review", role="ah-reviewer", step="2a"),
                  selector(id="security", role="ah-security-reviewer"),
                  selector(id="other", role="ah-custom")]
        config = self.root / ".config/agent-harness/models.json"
        for override in (False, True):
            if override:
                config.parent.mkdir(parents=True)
                config.write_bytes(b'{"claude":{"light":"haiku","deep":"haiku"}}')
            items, calls, _ = generate(self.plan, encode(*inputs))
            self.assertEqual(len(calls), len(inputs))
            for entry, call in zip(inputs, calls):
                with self.subTest(role=entry["role"], override=override):
                    if entry["id"] in ("review", "security"):
                        profile = self.root / ".claude/agents" / (entry["role"] + ".md")
                        header = profile.read_text(encoding="utf-8").split("---")[1]
                        expected, = [line.split()[1] for line in header.splitlines()
                                     if line.startswith("model: ")]
                    else:
                        expected = "haiku" if override else {"2a": "sonnet", "2b": "opus"}[entry["step"]]
                    self.assertEqual((items[entry["id"]]["model"], call["model"]), (expected, expected))

    def test_routing_respects_home_override_and_rejects_unsupported_model(self):
        config = self.root / ".config/agent-harness/models.json"
        config.parent.mkdir(parents=True)
        config.write_bytes(b'{"claude":{"deep":"haiku"}}')
        items, calls, _ = generate(self.plan, encode(selector()))
        self.assertEqual((items["read"]["model"], calls[0]["model"]), ("haiku", "haiku"))
        for invalid in (b'{"claude":{"deep":"inherit"}}', b"[" * 3000):
            config.write_bytes(invalid)
            with self.assertRaises(ValueError):
                generate(self.plan, encode(selector()))

    def test_pending_exact_unique_step_only(self):
        for other in ("- [x] 2b. [deep] Done", "- [X] 2b. [light] Done <!-- checked -->",
                      "- [ ] 2b. [deep, deferred] Wait", "- [ ] 2b. [deep] [deferred] Wait",
                      "- [-] 2b. [deep] Hold", "- [ ] 2b. [other] Test"):
            for text in (other, other + "\n" + STEP, STEP + "\n" + other):
                with self.subTest(text=text), self.assertRaises(ValueError):
                    self.plan.write_bytes(text.encode())
                    generate(self.plan, encode(selector()))
        for text in (STEP + "\n" + STEP, "- [ ] 2b. [deep]   ", "- [ ] 2b. Missing tier",
                     STEP + "\r- [X] 2b. [deep] Done", "- [ ] 2b. [deep] <!-- detail -->",
                     "- [ ] 2. [standard] No suffix", "- [ ] 2ba. [deep] Different suffix",
                     "> " + STEP, "    " + STEP, "Text\u2028" + STEP):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.plan.write_bytes(text.encode())
                generate(self.plan, encode(selector()))

    def test_comments_and_fenced_code_cannot_supply_a_step(self):
        for start, end in (("```markdown", "```"), ("  ~~~", "~~~~"), ("````\n```", "````"),
                           ("```\n    ```", "```"), ("<!--", "-->"), ("<!-- c --> <!--", "-->"),
                           ("<pre class='example'>", "</pre>")):
            with self.subTest(start=start):
                example = f"{start}\n{STEP}\n{end}\n"
                self.plan.write_bytes(example.encode())
                with self.assertRaises(ValueError):
                    generate(self.plan, encode(selector()))
                self.plan.write_bytes((example + STEP).encode())
                self.assertIn("read", generate(self.plan, encode(selector()))[0])

    def test_inline_markup_cannot_hide_a_duplicate(self):
        for token in ("<code>", "<script>", "<!--", "<pre>"):
            text = f"{STEP} Discuss `{token}` here.\n- [x] 2b. [light] Done"
            self.plan.write_bytes(text.encode())
            with self.subTest(token=token), self.assertRaises(ValueError):
                generate(self.plan, encode(selector()))

    def test_list_fences_cannot_hide_a_checked_duplicate(self):
        for marker in ("- ```", "1. ~~~", "* ```python", "+ ~~~"):
            close = "  " + ("```" if "`" in marker else "~~~")
            text = f"{STEP}\n\n{marker}\n  test\n{close}\n\n- [x] 2b. [deep] Done"
            self.plan.write_bytes(text.encode())
            with self.subTest(marker=marker), self.assertRaises(ValueError):
                generate(self.plan, encode(selector()))

    def test_unclosed_blocks_reject_the_plan(self):
        for marker in ("```", "~~~", "<!--", "<pre>"):
            self.plan.write_bytes(f"{STEP}\n{marker}\n".encode())
            with self.subTest(marker=marker), self.assertRaises(ValueError):
                generate(self.plan, encode(selector()))

    def test_multiline_html_tag_cannot_supply_a_step(self):
        for name in ("pre", "code", "script", "textarea", "style"):
            block = f'<{name}\n class="example">\n{STEP}\n</{name}>\n'
            self.plan.write_bytes(block.encode())
            with self.subTest(name=name), self.assertRaises(ValueError):
                generate(self.plan, encode(selector()))
            self.plan.write_bytes((block + STEP).encode())
            self.assertIn("read", generate(self.plan, encode(selector()))[0])

    def test_unsupported_html_containers_cannot_supply_a_step(self):
        for start in ("<div hidden>", "  <DETAILS open>", "<section", "<custom-tag>"):
            with self.subTest(start=start):
                tag = start.strip().split()[0].strip("<>")
                example = f"{start}\n{STEP}\n</{tag}>"
                self.plan.write_bytes(example.encode())
                with self.assertRaises(ValueError):
                    generate(self.plan, encode(selector()))
                self.plan.write_bytes(f"```html\n{example}\n```\n<https://example.org>\n{STEP}".encode())
                self.assertIn("read", generate(self.plan, encode(selector()))[0])

    def test_incomplete_html_close_cannot_expose_an_example(self):
        for close in ("</pre", "</PRE ", "</pre text"):
            self.plan.write_bytes(f"<pre>\n{close}\n{STEP}\n</pre>\n".encode())
            with self.subTest(close=close), self.assertRaises(ValueError):
                generate(self.plan, encode(selector()))

    def test_worker_lookup_skips_project_features_and_fingerprint(self):
        with patch("route.features", side_effect=AssertionError), patch("route.fingerprint", side_effect=AssertionError):
            generate(self.plan, encode(selector()))

    def test_strict_selector_and_manifest_rejection(self):
        for field in selector():
            item = selector()
            del item[field]
            for bad in (item, selector(**{field: []})):
                with self.subTest(field=field), self.assertRaises(ValueError):
                    generate(self.plan, encode(bad))
        for data in (b"[]", b"[" * 3000, b"\xff", encode(None), encode(selector(), selector()),
                     encode(selector(model="opus")), encode(selector(prompt=" \t ")),
                     encode(selector(prompt="\ud800")), encode(selector(role="ah-plan-critic")),
                     encode(selector(approval="off")), encode(selector(outside="yes")),
                     encode(selector(purpose="x|y")), encode(selector(), selector(id="b", step="2")),
                     encode(selector()).replace(b'"id":', b'"\\u0069d":"private", "id":'),
                     encode(selector(prompt="x" * (128 * 1024)))):
            with self.assertRaises(ValueError):
                generate(self.plan, data)

    def test_freshness_uses_entire_file_even_when_size_and_time_match(self):
        _, _, fresh = generate(self.plan, encode(selector()))
        stamp = self.plan.stat().st_mtime_ns
        self.plan.write_bytes(STEP.replace("Ignore", "Accept").encode())
        os.utime(self.plan, ns=(stamp, stamp))
        self.assertFalse(fresh())
        self.plan.write_bytes(STEP.encode())
        self.assertTrue(fresh())
        self.plan.unlink()
        self.assertFalse(fresh())

    def test_invalid_or_unbounded_plan(self):
        for content in (b"\xff\n" + STEP.encode(), b"\0\n" + STEP.encode(),
                        STEP.encode().ljust(MAX_PLAN_BYTES + 1)):
            self.plan.write_bytes(content)
            with self.assertRaises(ValueError):
                generate(self.plan, encode(selector()))
        with self.assertRaises(ValueError):
            generate(self.root, encode(selector()))

    @unittest.skipUnless(os.name == "posix", "POSIX session paths")
    def test_nonregular_files_links_and_link_substitution(self):
        _, _, fresh = generate(self.plan, encode(selector()))
        link = self.root / "link"
        link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            generate(link / "plan.md", encode(selector()))
        target = self.plan.rename(self.root / "old")
        self.plan.symlink_to(target)
        self.assertFalse(fresh())
        self.plan.unlink()
        os.link(target, self.plan)
        self.assertFalse(fresh())
        self.plan.unlink()
        os.mkfifo(self.plan)
        self.assertFalse(fresh())
