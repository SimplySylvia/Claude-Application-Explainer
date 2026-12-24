"""Geometry warnings from engine/diagram.py."""
import unittest

import helpers  # noqa: F401  (puts the engine on the path)
from diagram import Diagram, mid  # noqa: E402


def warnings(build):
    """Check a diagram's geometry.

    Parameters
    ----------
    build : callable
        Draws on the diagram it's given.

    Returns
    -------
    list of str
        The warnings.
    """
    d = Diagram('t', 1200, 400)
    build(d)
    d.check()
    return d.warn


class DiagramTest(unittest.TestCase):
    """One small drawing for each thing that can go wrong."""

    def test_clean_layout_has_no_warnings(self):
        def build(d):  # numpydoc ignore=GL08
            a = d.node('a', 40, 40, 200, 'client', 'monitor', 'Web', ['React'])
            b = d.node('b', 400, 40, 200, 'run', 'server', 'API', ['Express'])
            d.edge([mid(a, 'r'), mid(b, 'l')], 'sync', label='HTTPS')
        self.assertEqual(warnings(build), [])

    def test_a_diagram_scrolls_only_once_its_text_is_too_small(self):
        self.assertIn('--readable: 858px', Diagram('t', 1100, 400).svg('A diagram'))    # a window 1280 px wide leaves 859
        self.assertIn('--readable: 936px', Diagram('t', 1200, 400).svg('A diagram'))

    def test_a_diagram_never_grows_past_the_size_it_was_drawn(self):
        self.assertIn('--drawn: 868px', Diagram('t', 868, 400).svg('A diagram'))    # else its text outgrows the page's

    def test_overlapping_nodes(self):
        def build(d):  # numpydoc ignore=GL08
            d.node('a', 40, 40, 200, 'client', 'monitor', 'A')
            d.node('b', 100, 60, 200, 'run', 'server', 'B')
        self.assertTrue(any('overlap' in w for w in warnings(build)))

    def test_diagonal_edge(self):
        def build(d):  # numpydoc ignore=GL08
            d.edge([(10, 10), (200, 300)], 'sync')
        self.assertTrue(any('diagonal' in w for w in warnings(build)))

    def test_edge_through_node(self):
        def build(d):  # numpydoc ignore=GL08
            d.node('mid', 300, 40, 200, 'data', 'db', 'DB')
            d.edge([(100, 65), (800, 65)], 'async')
        self.assertTrue(any('passes through mid' in w for w in warnings(build)))

    def test_text_overflow(self):
        def build(d):  # numpydoc ignore=GL08
            d.node('n', 40, 40, 120, 'ext', 'globe', 'A title that is far too long for this node',
                   ['and a line that is also much too long'])
        w = warnings(build)
        self.assertTrue(any('title overflow' in x for x in w))
        self.assertTrue(any('line overflow' in x for x in w))

    def test_node_outside_canvas(self):
        def build(d):  # numpydoc ignore=GL08
            d.node('n', 1100, 40, 200, 'ci', 'build', 'CI')
        self.assertTrue(any('outside canvas' in w for w in warnings(build)))


if __name__ == '__main__':
    unittest.main()
