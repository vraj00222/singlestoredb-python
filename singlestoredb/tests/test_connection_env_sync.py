#!/usr/bin/env python
# type: ignore
"""Environment-driven reconnection for MySQL and HTTP connections."""
import os
import unittest
from unittest import mock

import singlestoredb as s2
from singlestoredb.config import option_context
from singlestoredb.mysql.connection import Connection as MySQLConnection


class TestMySQLSyncConnection(unittest.TestCase):

    def _connection(self, **kwargs):
        params = dict(
            host='localhost', port=3306, user='user', password='old',
            defer_connect=True, track_env=True,
        )
        params.update(kwargs)
        conn = MySQLConnection(**params)
        conn.connect = mock.Mock()
        return conn

    def test_url_without_credentials_preserves_current_credentials(self):
        conn = self._connection()
        with mock.patch.dict(
            os.environ, {'SINGLESTOREDB_URL': 'localhost:3307'},
        ):
            conn._sync_connection()
        assert conn.host == 'localhost'
        assert conn.port == 3307
        assert conn.user == 'user'
        assert conn.password == b'old'
        conn.connect.assert_called_once_with()

    def test_url_with_user_and_no_password(self):
        conn = self._connection()
        with mock.patch.dict(
            os.environ, {'SINGLESTOREDB_URL': 'other@localhost:3307'},
        ):
            conn._sync_connection()
        assert conn.user == 'other'
        assert conn.password == b''
        conn.connect.assert_called_once_with()

    def test_password_only_change_updates_password_without_reconnecting(self):
        conn = self._connection()
        conn._sock = object()
        with mock.patch.dict(
            os.environ, {'SINGLESTOREDB_URL': 'user:new@localhost:3306'},
        ):
            conn._sync_connection()
        assert conn.password == b'new'
        conn.connect.assert_not_called()


class TestHTTPSyncConnection(unittest.TestCase):

    def _connection(self):
        return s2.connect('http://user:old@localhost:9000', track_env=True)

    def test_url_without_credentials_preserves_current_credentials(self):
        conn = self._connection()
        with mock.patch.dict(
            os.environ, {'SINGLESTOREDB_URL': 'http://localhost:9001/db'},
        ):
            conn._sync_connection({'json': {}})
        assert conn._host == 'localhost'
        assert conn._url == 'http://localhost:9001/api/v2/'
        assert conn._database == 'db'
        assert conn._sess.auth == ('user', 'old')

    def test_url_with_user_and_no_password(self):
        conn = self._connection()
        with mock.patch.dict(
            os.environ, {'SINGLESTOREDB_URL': 'http://other@localhost:9001'},
        ):
            conn._sync_connection({'json': {}})
        assert conn._sess.auth == ('other', '')

    def test_password_only_change_updates_auth_without_reconnecting(self):
        conn = self._connection()
        sess = conn._sess
        with mock.patch.dict(
            os.environ, {'SINGLESTOREDB_URL': 'http://user:new@localhost:9000'},
        ):
            conn._sync_connection({'json': {}})
        assert conn._sess is sess
        assert conn._sess.auth == ('user', 'new')

    def test_default_port_uses_http_port_option(self):
        conn = self._connection()
        with option_context('port', 3306, 'http_port', 8088):
            with mock.patch.dict(
                os.environ, {'SINGLESTOREDB_URL': 'http://otherhost'},
            ):
                conn._sync_connection({'json': {}})
        assert conn._url == 'http://otherhost:8088/api/v2/'


if __name__ == '__main__':
    import nose2
    nose2.main()
