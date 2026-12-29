"""Tests for the histogram drop check in wikifig.py (pipeline redesign, change 7).

    py -3.13 tools/figures/test_wikifig.py

Run with the system Python, which has matplotlib (CI does not install it, and figures are built locally).
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import numpy as np  # noqa: E402
import wikifig  # noqa: E402
from wikifig import plt  # noqa: E402


class HistogramDrops(unittest.TestCase):
    def tearDown(self):
        plt.close('all')

    def test_a_complete_histogram_draws(self):
        fig, ax = plt.subplots()
        ax.hist(np.arange(100), bins=10)
        ax.hist([np.arange(10), np.arange(5)], bins=5)          # several datasets
        ax.hist(np.array([1.0, 2.0, np.nan]), bins=[0, 3])       # NaN is not a value the bins could hold
        self.assertFalse(hasattr(fig, '_wikifig_dropped'))

    def test_an_undeclared_drop_refuses(self):
        fig, ax = plt.subplots()
        with self.assertRaisesRegex(ValueError, r'drops 2 values outside its bins'):
            ax.hist(np.arange(10), bins=np.arange(0, 8))         # 8 and 9 fall past the last edge (the last bin holds 7)
        with self.assertRaisesRegex(ValueError, r'drops 2 values'):
            plt.hist(np.arange(10), bins=[2, 9.5])                # plt.hist goes through the same check

    def test_a_density_histogram_still_counts(self):
        fig, ax = plt.subplots()
        with self.assertRaises(ValueError):                       # its bars renormalize and never show the loss
            ax.hist(np.arange(10), bins=np.arange(0, 8), density=True)

    def test_a_declared_drop_must_be_exact(self):
        fig, ax = plt.subplots()
        ax.hist(np.arange(10), bins=np.arange(0, 8), dropped=2)
        self.assertEqual(fig._wikifig_dropped, [2])
        with self.assertRaisesRegex(ValueError, 'declares dropped=3 but drops 2'):
            ax.hist(np.arange(10), bins=np.arange(0, 8), dropped=3)
        with self.assertRaisesRegex(ValueError, 'declares dropped=1 but drops 0'):
            ax.hist(np.arange(5), bins=10, dropped=1)

    def test_the_caption_must_state_the_count(self):
        self.assertTrue(wikifig.caption_states('Seven of the 10,000 values lie beyond the range.', 7))
        self.assertTrue(wikifig.caption_states('49 of the 2,000 estimates fall outside.', 49))
        self.assertTrue(wikifig.caption_states('1,250 lie beyond it.', 1250))
        self.assertTrue(wikifig.caption_states('One reading lies beyond the range.', 1))
        self.assertFalse(wikifig.caption_states('Heights of 2,630 men.', 3))     # 3 only inside a larger number
        self.assertFalse(wikifig.caption_states('Shown at 3.5 times scale.', 3))
        self.assertFalse(wikifig.caption_states('A sample of 13 values.', 3))
        self.assertFalse(wikifig.caption_states('Someone measured it.', 1))      # "one" only inside a word
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / 'app' / 'content' / 'library' / 'p.md'
            page.parent.mkdir(parents=True)
            page.write_bytes(b'Text.\r\n\r\n{{figure: f.svg | All 200 values, of which two lie beyond the range.}}\r\n'
                             b'\r\n{{figure: g.svg | No count here.}}\r\n')
            self.assertEqual(wikifig.figure_caption('p', 'f.svg', tmp).strip(),
                             'All 200 values, of which two lie beyond the range.')
            fig, ax = plt.subplots()
            ax.hist(np.arange(10), bins=np.arange(0, 8), dropped=2)
            wikifig.check_declared_drops(fig, 'p', 'f.svg', tmp)
            with self.assertRaisesRegex(ValueError, 'does not state that count'):
                wikifig.check_declared_drops(fig, 'p', 'g.svg', tmp)
            with self.assertRaisesRegex(ValueError, 'no caption for it was found'):
                wikifig.check_declared_drops(fig, 'p', 'missing.svg', tmp)


if __name__ == '__main__':
    unittest.main(verbosity=1)
