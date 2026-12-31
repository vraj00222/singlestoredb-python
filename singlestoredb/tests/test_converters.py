#!/usr/bin/env python
# type: ignore
"""Vector converters when numpy is not installed."""
import struct
import unittest
from unittest import mock

from singlestoredb import converters
from singlestoredb.exceptions import ProgrammingError
from singlestoredb.mysql.connection import Connection
from singlestoredb.mysql.converters import escape_float

try:
    import numpy as np
    has_numpy = True
except ImportError:
    has_numpy = False


class TestEscapeFloat(unittest.TestCase):

    def test_finite_values(self):
        assert escape_float(1.5) == '1.5e0'
        assert escape_float(-1.5) == '-1.5e0'
        assert escape_float(1e300) == '1e+300'

    def test_nan_and_infinity(self):
        for value in [float('nan'), float('inf'), float('-inf')]:
            with self.subTest(value=value):
                with self.assertRaises(ProgrammingError):
                    escape_float(value)

        assert escape_float(float('nan'), nan_as_null=True) == 'NULL'
        for value in [float('inf'), float('-inf')]:
            with self.subTest(value=value):
                assert escape_float(value, inf_as_null=True) == 'NULL'

    @unittest.skipUnless(has_numpy, 'numpy is not installed')
    def test_numpy_floats(self):
        for dtype in [np.float16, np.float32, np.float64]:
            with self.subTest(dtype=dtype):
                assert escape_float(dtype(1.5)) == '1.5e0'
                assert escape_float(dtype('-inf'), inf_as_null=True) == 'NULL'
                with self.assertRaises(ProgrammingError):
                    escape_float(dtype('-inf'))
                with self.assertRaises(ProgrammingError):
                    escape_float(dtype('nan'))

    @unittest.skipUnless(has_numpy, 'numpy is not installed')
    def test_connection_applies_null_flags_to_numpy_floats(self):
        conn = Connection(
            defer_connect=True, nan_as_null=True, inf_as_null=True,
        )
        for value in [
            float('nan'), float('inf'), float('-inf'),
            np.float16('-inf'), np.float32('nan'), np.float64('inf'),
        ]:
            with self.subTest(value=repr(value)):
                assert conn.escape(value) == 'NULL'
        assert conn.escape(np.float32(1.5)) == '1.5e0'


@mock.patch('singlestoredb.converters.get_numpy', return_value=None)
class TestVectorConvertersWithoutNumpy(unittest.TestCase):

    def test_json_vectors_are_lists(self, _):
        cases = [
            (converters.float32_vector_json_or_none, '[1.5, -2.25]', [1.5, -2.25]),
            (converters.float16_vector_json_or_none, '[1.5, -2.25]', [1.5, -2.25]),
            (converters.float64_vector_json_or_none, '[1.5, -2.25]', [1.5, -2.25]),
            (converters.int8_vector_json_or_none, '[1, -2]', [1, -2]),
            (converters.int16_vector_json_or_none, '[1, -2]', [1, -2]),
            (converters.int32_vector_json_or_none, '[1, -2]', [1, -2]),
            (converters.int64_vector_json_or_none, '[1, -2]', [1, -2]),
        ]
        for func, value, expected in cases:
            with self.subTest(func=func.__name__):
                out = func(value)
                assert type(out) is list
                # A one-shot iterator would come back empty the second time.
                assert list(out) == expected
                assert list(out) == expected
                assert len(out) == 2

    def test_binary_int64_vector(self, _):
        values = (1, -2, 2**40, -2**63)
        out = converters.int64_vector_or_none(struct.pack('<4q', *values))
        assert out == values

    def test_binary_vectors(self, _):
        cases = [
            (converters.float32_vector_or_none, '<2f', (1.5, -2.25)),
            (converters.float16_vector_or_none, '<2e', (1.5, -2.25)),
            (converters.float64_vector_or_none, '<2d', (1.5, -2.25)),
            (converters.int8_vector_or_none, '<2b', (1, -2)),
            (converters.int16_vector_or_none, '<2h', (1, -2)),
            (converters.int32_vector_or_none, '<2i', (1, -2)),
            (converters.int64_vector_or_none, '<2q', (1, -2)),
        ]
        for func, fmt, values in cases:
            with self.subTest(func=func.__name__):
                assert func(struct.pack(fmt, *values)) == values

    def test_none(self, _):
        for func in (
            converters.float32_vector_json_or_none,
            converters.int64_vector_json_or_none,
            converters.int64_vector_or_none,
        ):
            with self.subTest(func=func.__name__):
                assert func(None) is None


if __name__ == '__main__':
    import nose2
    nose2.main()
