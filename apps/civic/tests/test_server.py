"""Exercise the real local HTTP boundary without a browser or personal data."""
import http.client
import json
from settings import Settings
from content_registry import ContentRegistry
from conversation import ConversationService
from contextlib import closing
from http.server import ThreadingHTTPServer
import threading
import unittest
from server import CivicServer


class PreviewBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = CivicServer(('127.0.0.1', 0), ConversationService(ContentRegistry(), Settings(), None))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, path, method='GET', headers=None, body=None):
        with closing(http.client.HTTPConnection('127.0.0.1', self.server.server_port)) as connection:
            connection.request(method, path, body=body, headers=headers or {})
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()

    def test_public_app_and_assets_are_served(self):
        for path in ['/', '/assets/app.js', '/assets/domain.js', '/assets/styles.css', '/assets/interciel-logo.png', '/assets/conversation.js', '/health', '/api/status', '/api/content']:
            with self.subTest(path=path):
                status, headers, body = self.request(path)
                self.assertEqual(status, 200)
                self.assertTrue(body)
                self.assertEqual(headers['Cache-Control'], 'no-store')

    def test_traversal_and_nonpublic_files_are_not_served(self):
        for path in ['/server.py', '/.env', '/assets/../../server.py', '/assets/%2e%2e/%2e%2e/server.py', '/tests/test_server.py', '/content/registry.json', '/settings.py', '/providers.py']:
            with self.subTest(path=path):
                self.assertEqual(self.request(path)[0], 404)

    def test_foreign_host_is_rejected(self):
        self.assertEqual(self.request('/', headers={'Host':'example.com'})[0], 403)

    def test_incident_submissions_are_not_accepted(self):
        self.assertEqual(self.request('/api/concerns', method='POST', body='fictional test')[0], 405)

    def test_response_blocks_embedding_and_external_scripts(self):
        _, headers, _ = self.request('/')
        for rule in ["script-src 'self'", "frame-ancestors 'none'", "form-action 'none'"]:
            self.assertIn(rule, headers['Content-Security-Policy'])
        self.assertEqual(headers['Referrer-Policy'], 'no-referrer')

    def test_head_has_no_body(self):
        status, headers, body = self.request('/', method='HEAD')
        self.assertEqual(status, 200)
        self.assertGreater(int(headers['Content-Length']), 0)
        self.assertEqual(body, b'')


if __name__ == '__main__':
    unittest.main()
