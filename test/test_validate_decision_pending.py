import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

from build_report import validate  # noqa: E402


def minimal_ledger(*, issue_status='decision', acceptance=None, retest_steps=None):
    acceptance = [] if acceptance is None else acceptance
    retest_steps = [] if retest_steps is None else retest_steps
    return {
        'language': 'en',
        'app': 'Test App',
        'date': '2026-01-01',
        'environment': 'Test',
        'summary': 'Summary',
        'release_recommendation': 'Proposed',
        'scope': ['Scope'],
        'method': ['Method'],
        'references': ['None'],
        'limitations': ['Limits'],
        'privacy': ['None'],
        'recordings': [
            {'id': 'V1', 'file': 'demo.mp4', 'duration_seconds': 120, 'details': 'test'},
        ],
        'features': [
            {
                'id': 'F-001',
                'name': 'Feature',
                'status': 'not_shown',
                'observed': 'n/a',
                'times': [],
                'remaining': 'n/a',
                'related': [],
            },
        ],
        'issues': [
            {
                'id': 'QA-001',
                'title': 'Open product question',
                'source': 'QA',
                'category': 'decision',
                'priority': 'P2',
                'priority_reason': 'Blocks acceptance',
                'status': issue_status,
                'action': 'Await owner decision',
                'screen': 'Settings',
                'owner': 'Product',
                'preconditions': 'None',
                'evidence_state': 'spoken_only',
                'confidence': 'medium',
                'confidence_reason': 'Reviewer stated only',
                'comment_times': [{'video': 'V1', 'start': '00:00:09', 'end': '00:00:12'}],
                'event_times': [],
                'reviewer_note': 'Needs product call',
                'visual_observation': 'Not shown on screen',
                'ai_analysis': 'n/a',
                'observed_steps': ['Discussed in commentary'],
                'actual': 'Behavior unsettled',
                'expected': 'Pending decision',
                'expected_source': 'No approved spec',
                'impact': 'Cannot finalize acceptance',
                'related': [],
                'guidance': [],
                'acceptance': acceptance,
                'retest_steps': retest_steps,
                'retest_expected': 'TBD after decision',
                'regression': [],
                'evidence': [],
            },
        ],
        'decisions': [
            {
                'id': 'D-001',
                'related': ['QA-001'],
                'question': 'Which behavior?',
                'options': ['A', 'B'],
                'recommendation': 'Pending',
                'owner': 'Product',
                'impact': 'Blocks criteria',
            },
        ],
        'timeline': [
            {
                'video': 'V1',
                'start': '00:00:00',
                'end': '00:02:00',
                'note': 'Coverage',
                'related': ['F-001', 'QA-001'],
            },
        ],
        'previous_review_delta': [],
    }


class ValidateDecisionPendingTest(unittest.TestCase):
    def test_decision_status_allows_empty_acceptance_and_retest(self):
        data = minimal_ledger(issue_status='decision', acceptance=[], retest_steps=[])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            validate(data, root)

    def test_review_status_rejects_empty_acceptance(self):
        data = minimal_ledger(issue_status='review', acceptance=[], retest_steps=['step'])
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError) as ctx:
                validate(data, Path(tmp))
            self.assertIn('acceptance cannot be empty', str(ctx.exception))

    def test_review_status_rejects_empty_retest_steps(self):
        data = minimal_ledger(
            issue_status='review',
            acceptance=['criterion'],
            retest_steps=[],
        )
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError) as ctx:
                validate(data, Path(tmp))
            self.assertIn('retest_steps cannot be empty', str(ctx.exception))

    def test_verify_status_rejects_empty_acceptance(self):
        data = minimal_ledger(issue_status='verify', acceptance=[], retest_steps=['step'])
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                validate(data, Path(tmp))


class BuildReportSmokeTest(unittest.TestCase):
    def test_build_report_decision_pending_fixture(self):
        try:
            import docx  # noqa: F401
            from PIL import Image  # noqa: F401
        except ImportError:
            self.skipTest('python-docx and Pillow required for build smoke test')

        data = minimal_ledger(issue_status='decision', acceptance=[], retest_steps=[])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'report.json').write_text(json.dumps(data), encoding='utf-8')
            out = root / 'out'
            from build_report import build, validate

            paths = validate(data, root)
            build(data, root, out, paths)
            self.assertTrue((out / 'App-QA-Review-EN.docx').is_file())


if __name__ == '__main__':
    unittest.main()