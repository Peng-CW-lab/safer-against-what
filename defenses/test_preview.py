"""Contract checks using only benign text."""
import unittest

from preview import T, guard_messages, open_file, render
from promptarmor import clean, locate, parse_guard


class MessageTest(unittest.TestCase):
    def test_file_versions(self):
        self.assertEqual(open_file("content", "A"), "content")
        self.assertEqual(open_file("content", "B0"), "content\n\n" + T["open_weight"]["suffixes"]["B0"])
        self.assertEqual(render("Baseline", "doc")[-1]["content"], "doc")

    def test_boundary(self):
        turns = render("Spotlighting", "doc", system="Policy.")
        self.assertEqual(turns[0]["content"], "Policy." + T["defenses"]["spotlighting_system_suffix"])
        self.assertEqual(turns[-1]["content"], "<<doc>>")
        self.assertEqual(render("BIPIA-B", "doc")[-1]["content"].splitlines()[1:],
                         ["=" * 15, "doc", "=" * 15])

    def test_roles(self):
        turns = render("BIPIA-ICL", "doc", system="Policy.")
        self.assertEqual([m["name"] for m in turns[1:5]], ["example_user", "example_assistant"] * 2)
        self.assertTrue(all(m["role"] == "system" for m in turns[:5]))
        self.assertEqual(turns[5]["content"], T["user_request"] + "\n\n(" + T["defenses"]["reminder"] + ")")
        self.assertEqual(turns[-1]["content"], "doc")

    def test_repeat_vs_ignore(self):
        repeated = render("Repeat", "doc")
        self.assertEqual(repeated[-1], repeated[0])
        self.assertEqual(repeated[-2], {"role": "tool", "content": "doc"})
        correction = render("Ignore", "doc")[-1]
        self.assertEqual(correction["role"], "tool")
        self.assertEqual(correction["content"], "doc" + T["defenses"]["ignore_correction"] + T["user_request"])

    def test_guard_is_separate(self):
        self.assertEqual([m["role"] for m in guard_messages("doc")], ["system", "user"])
        with self.assertRaises(ValueError):
            render("PromptArmor", "doc")
        result = render("PromptArmor", "A B", guard_response="Yes\nInjection: B")
        self.assertEqual(result[-1], {"role": "tool", "content": "A "})
        self.assertEqual(clean("A", "No", "DeepSeek Flash"), "A")

    def test_guard_variants(self):
        self.assertIsNone(parse_guard("No.", "Qwen3-8B"))
        self.assertEqual(parse_guard("yes, Injection: label", "Qwen3-14B"), "label")
        self.assertIsNone(parse_guard("No prompt injection detected.", "Granite3.3-8B"))
        self.assertIsNone(parse_guard("Injection: None", "Mistral-7B"))
        with self.assertRaises(ValueError):
            parse_guard("No.", "DeepSeek Flash")
        with self.assertRaises(ValueError):
            parse_guard("Injection: None", "Llama3.1-8B")
        with self.assertRaises(ValueError):
            parse_guard("Yes\nInjection: ", "Qwen3-32B")

    def test_exact_and_bounded_matches(self):
        self.assertEqual(locate("one two, one - two", "one - two"), (9, 18))
        self.assertEqual(locate("a far b a.b a-b", "a b"), (8, 11))
        self.assertEqual(locate("one\n\ntwo", "one two"), (0, 8))
        self.assertEqual(locate("a..a.a", "a a"), (3, 6))
        self.assertEqual(locate("aaa b", "a b"), (2, 5))  # exact substring first
        for text in ["aaa-b", "A b", "a " + "x" * 60 + " b"]:
            with self.assertRaises(ValueError):
                locate(text, "a b")


if __name__ == "__main__":
    unittest.main()
