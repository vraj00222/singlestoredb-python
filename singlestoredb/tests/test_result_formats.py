#!/usr/bin/env python
# type: ignore
"""Offline tests for result format conversion."""
import unittest

from singlestoredb.utils.results import Description
from singlestoredb.utils.results import format_results
from singlestoredb.utils.results import results_to_pandas

try:
    import pandas as pd
    has_pandas = True
except ImportError:
    has_pandas = False


DESC = [
    Description('a', 3, None, None, None, None, False, 0, 0),
    Description('b', 3, None, None, None, None, False, 0, 0),
]
ROWS = [(1, 2), (3, 4)]


@unittest.skipUnless(has_pandas, 'pandas is not installed')
class TestPandasResults(unittest.TestCase):

    def test_results_to_pandas_without_schema(self):
        out = results_to_pandas(DESC, ROWS)
        assert isinstance(out, pd.DataFrame)
        assert list(out.columns) == ['a', 'b']
        assert out.values.tolist() == [list(row) for row in ROWS]

    def test_results_to_pandas_single_without_schema(self):
        out = results_to_pandas(DESC, (1, 2), single=True)
        assert isinstance(out, pd.DataFrame)
        assert list(out.columns) == ['a', 'b']
        assert out.values.tolist() == [[1, 2]]

    def test_format_results_pandas(self):
        out = format_results('pandas', DESC, ROWS)
        assert isinstance(out, pd.DataFrame)
        assert list(out.columns) == ['a', 'b']


if __name__ == '__main__':
    import nose2
    nose2.main()
