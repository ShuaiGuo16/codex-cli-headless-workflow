import copy
import json
import tempfile
import unittest
from pathlib import Path

from render_digest import EMPTY_MESSAGE, TIMELINE_DIV_ID, render_digest


FIXTURE = Path(__file__).parent / "fixtures" / "sample_brief.json"


def sample_brief() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


class RendererTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.output_dir = Path(self.temporary_directory.name)

    def test_render_is_byte_identical_and_self_contained(self) -> None:
        first = render_digest(sample_brief(), self.output_dir / "first.html")
        second = render_digest(sample_brief(), self.output_dir / "second.html")

        self.assertEqual(first.read_bytes(), second.read_bytes())
        document = first.read_text(encoding="utf-8")
        self.assertIn(f'id="{TIMELINE_DIV_ID}"', document)
        self.assertIn("Plotly.newPlot", document)
        self.assertNotIn('script src="https://cdn.plot.ly', document)
        self.assertIn("Example Infrastructure", document)
        self.assertIn("Example City", document)
        self.assertIn("occurrence", document)
        self.assertIn("Planning application summary", document)
        self.assertIn("2026-06-08", document)

    def test_event_cards_are_sorted_by_date_then_title(self) -> None:
        brief = sample_brief()
        brief["events"].reverse()
        document = render_digest(brief, self.output_dir / "sorted.html").read_text(
            encoding="utf-8"
        )

        capacity = document.index("Developer files plans")
        power = document.index("Utility announces")
        policy = document.index("Regulator proposes")
        self.assertLess(capacity, power)
        self.assertLess(power, policy)

    def test_empty_brief_has_an_explicit_empty_state(self) -> None:
        brief = sample_brief()
        brief["events"] = []
        document = render_digest(brief, self.output_dir / "empty.html").read_text(
            encoding="utf-8"
        )

        self.assertIn(EMPTY_MESSAGE, document)
        self.assertNotIn('<article class="event-card">', document)

    def test_model_text_is_escaped(self) -> None:
        brief = copy.deepcopy(sample_brief())
        malicious = '</script><script id="owned">alert(1)</script>'
        brief["events"][0]["title"] = malicious
        brief["events"][0]["summary"] = "A & B < C"
        brief["events"][0]["sources"][0]["publisher"] = malicious

        document = render_digest(brief, self.output_dir / "escaped.html").read_text(
            encoding="utf-8"
        )

        self.assertNotIn(malicious, document)
        self.assertNotIn('<script id="owned">', document)
        self.assertIn("A &amp; B &lt; C", document)


if __name__ == "__main__":
    unittest.main()
