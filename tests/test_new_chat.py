import io
import os
import sys
import unittest
from unittest import mock
from urllib.parse import unquote

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "bin")
)

from new_chat import BASE_URL, LIMIT_UTF16_UNITS, NOT_INSTALLED_MESSAGE, _truncate, build_url, main


class TestBuildUrlEncoding(unittest.TestCase):
    def test_plain_text_encodes_spaces(self):
        self.assertEqual(
            build_url("explain memory ordering"),
            "claude://claude.ai/new?q=explain%20memory%20ordering",
        )

    def test_url_significant_characters_are_encoded(self):
        # Each of these would corrupt the query if left literal.
        for char, encoded in [
            ("&", "%26"),
            ("#", "%23"),
            ("?", "%3F"),
            ("=", "%3D"),
            ("/", "%2F"),
            ("+", "%2B"),
        ]:
            with self.subTest(char=char):
                self.assertEqual(build_url("a" + char + "b"), BASE_URL + "?q=a" + encoded + "b")

    def test_plus_survives_as_literal_plus(self):
        # If '+' were left unencoded the app would decode it as a space.
        url = build_url("c++")
        self.assertIn("%2B%2B", url)
        self.assertEqual(unquote(url.split("?q=", 1)[1]), "c++")

    def test_non_ascii_and_emoji_round_trip(self):
        for text in ["café", "日本語", "🎉 party", "naïve—dash"]:
            with self.subTest(text=text):
                url = build_url(text)
                self.assertEqual(unquote(url.split("?q=", 1)[1]), text)

    def test_newline_and_tab_are_encoded(self):
        # Robustness only: Alfred's Keyword field cannot produce a newline. This
        # path goes live only if a clipboard or Universal Action trigger is added.
        url = build_url("line1\nline2\tend")
        self.assertIn("%0A", url)
        self.assertIn("%09", url)
        self.assertNotIn("\n", url)

    def test_encodes_exactly_once(self):
        # A double-encode would turn '%' into '%25' and deliver literal %20 to the
        # composer. One unquote must fully recover the original.
        text = "50% of a & b"
        self.assertEqual(unquote(build_url(text).split("?q=", 1)[1]), text)


class TestBuildUrlEmptyAndWhitespace(unittest.TestCase):
    def test_empty_string_omits_query_entirely(self):
        self.assertEqual(build_url(""), BASE_URL)
        self.assertNotIn("?", build_url(""))

    def test_whitespace_only_behaves_as_empty(self):
        for text in ["   ", "\t", "\n", " \t\n "]:
            with self.subTest(text=repr(text)):
                self.assertEqual(build_url(text), BASE_URL)

    def test_surrounding_whitespace_is_stripped(self):
        self.assertEqual(build_url("  hello  "), BASE_URL + "?q=hello")

    def test_interior_whitespace_is_preserved(self):
        self.assertEqual(build_url("  a  b  "), BASE_URL + "?q=a%20%20b")


def utf16_units(text):
    """Length as JavaScript would measure it."""
    return len(text.encode("utf-16-le")) // 2


class TestTruncation(unittest.TestCase):
    def test_bmp_text_at_limit_is_preserved(self):
        text = "a" * LIMIT_UTF16_UNITS
        self.assertEqual(_truncate(text), text)

    def test_bmp_text_over_limit_truncates_to_limit(self):
        result = _truncate("a" * (LIMIT_UTF16_UNITS + 1))
        self.assertEqual(len(result), LIMIT_UTF16_UNITS)

    def test_astral_text_truncates_on_utf16_units_not_code_points(self):
        # The regression the spec review caught. 14336 emoji is 14336 code
        # points but 28672 UTF-16 units, so a code-point limit passes it
        # through untouched and Claude.app then cuts it in half.
        result = _truncate("😀" * LIMIT_UTF16_UNITS)
        self.assertEqual(utf16_units(result), LIMIT_UTF16_UNITS)
        self.assertEqual(len(result), LIMIT_UTF16_UNITS // 2)  # 7168 emoji

    def test_truncation_never_emits_unpaired_surrogate(self):
        # An odd-length prefix puts the boundary mid-surrogate-pair. The partial
        # character must be dropped, not emitted as a lone surrogate, which is
        # not encodable as UTF-8.
        result = _truncate("x" + "😀" * LIMIT_UTF16_UNITS)
        result.encode("utf-8")  # raises UnicodeEncodeError on a lone surrogate
        self.assertLessEqual(utf16_units(result), LIMIT_UTF16_UNITS)

    def test_under_limit_is_untouched(self):
        for text in ["", "hello", "😀" * 10]:
            with self.subTest(text=text[:12]):
                self.assertEqual(_truncate(text), text)

    def test_build_url_applies_truncation(self):
        url = build_url("😀" * LIMIT_UTF16_UNITS)
        self.assertEqual(utf16_units(unquote(url.split("?q=", 1)[1])), LIMIT_UTF16_UNITS)


class TestMain(unittest.TestCase):
    def test_success_invokes_open_with_built_url(self):
        with mock.patch("new_chat.subprocess.call", return_value=0) as called:
            exit_code = main(["new_chat.py", "hello world"])
        self.assertEqual(exit_code, 0)
        called.assert_called_once_with(["/usr/bin/open", build_url("hello world")])

    def test_success_prints_nothing(self):
        # The Post Notification object is gated on non-empty output, so any stray
        # stdout on success would raise a spurious notification.
        with mock.patch("new_chat.subprocess.call", return_value=0):
            with mock.patch("sys.stdout", new_callable=io.StringIO) as out:
                main(["new_chat.py", "hello"])
        self.assertEqual(out.getvalue(), "")

    def test_missing_argument_opens_empty_chat(self):
        with mock.patch("new_chat.subprocess.call", return_value=0) as called:
            exit_code = main(["new_chat.py"])
        self.assertEqual(exit_code, 0)
        called.assert_called_once_with(["/usr/bin/open", BASE_URL])

    def test_open_failure_reports_and_exits_nonzero(self):
        # `open` exits 1 with kLSApplicationNotFoundErr when no app claims the
        # claude:// scheme, i.e. Claude.app is not installed.
        with mock.patch("new_chat.subprocess.call", return_value=1):
            with mock.patch("sys.stdout", new_callable=io.StringIO) as out:
                exit_code = main(["new_chat.py", "hello"])
        self.assertEqual(exit_code, 1)
        self.assertEqual(out.getvalue().strip(), NOT_INSTALLED_MESSAGE)


if __name__ == "__main__":
    unittest.main()
