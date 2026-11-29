"""Editorial callouts on verbatim pages (design reviewed independently before it was built).

A blockquote whose first token is a callout marker is an editorial note, not a quote: it is listed (I004),
never silently skipped. Markers are a fixed built-in list plus `callout_markers` in edka.yaml; punctuation
such as "(" can never be a marker, because real clauses start with "(a)".
"""
import shutil, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import edka  # noqa: E402

DEMO = ROOT / "examples" / "demo-wiki"
DEC = "sources/dec-2024/ch4-voltage-drop.md"


class Callouts(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.w = self.tmp / "w"
        shutil.copytree(DEMO, self.w)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def add(self, text, cfg=None):
        p = self.w / DEC
        t = p.read_text(encoding="utf-8")
        p.write_text(t.replace("> 4.3 Motor starting is not covered by 4.2.",
                               "> 4.3 Motor starting is not covered by 4.2.\n\n" + text, 1), encoding="utf-8")
        if cfg:
            y = self.w / "edka.yaml"
            y.write_text(y.read_text(encoding="utf-8") + cfg, encoding="utf-8")
        _, r, stats = edka.validate(self.w)
        return {k for k, v in r.items.items() if v}, r, stats

    def test_builtin_marker_is_a_callout(self):
        codes, r, stats = self.add("> 🔎 2026-11-04: an editor's correction note, not source text.")
        self.assertNotIn("E016", codes)
        self.assertIn("I004", codes)
        self.assertEqual(stats["callouts_skipped"], 1)

    def test_github_admonition(self):
        codes, _, _ = self.add("> [!NOTE] Table 4-2 is not transcribed here.")
        self.assertNotIn("E016", codes)

    def test_bracket_is_never_a_marker(self):
        codes, _, _ = self.add("> (a) Invented clause text that the code never says.", cfg="callout_markers: ['(', '>', '1']\n")
        self.assertIn("E016", codes)

    def test_configured_marker(self):
        codes, _, _ = self.add("> ⚡ marks the electrical clauses on this page.", cfg="callout_markers: ['⚡']\n")
        self.assertNotIn("E016", codes)

    def test_configured_arabic_marker(self):
        codes, _, _ = self.add("> ملاحظة: شرح تحريري بالعربي.", cfg="callout_markers: ['ملاحظة']\n")
        self.assertNotIn("E016", codes)

    def test_marker_only_covers_its_own_paragraph(self):
        codes, _, _ = self.add("> 📝 note line\n>\n> A misquote hidden below the note shall apply.")
        self.assertIn("E016", codes)

    def test_long_callout_is_flagged(self):
        codes, _, _ = self.add("> 📝 " + "long note text " * 40)
        self.assertIn("W133", codes)

    def test_numbers_in_callouts_still_checked(self):
        codes, _, _ = self.add("> 📝 The limit is 7 % here.")
        self.assertIn("E031", codes)

    def test_dated_correction_may_cite_the_old_value(self):
        codes, _, _ = self.add("> 🔎 2026-11-04: was 7 %, corrected to 4 % after checking p.3.")
        self.assertNotIn("E031", codes)

    def test_undated_correction_does_not_exempt_numbers(self):
        codes, _, _ = self.add("> 🔎 was 7 %, corrected.")
        self.assertIn("E031", codes)


if __name__ == "__main__":
    unittest.main()
