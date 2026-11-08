"""UI test harness ONLY. Clearly labelled deterministic replies; never calls a provider."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from content_registry import ContentRegistry
from conversation import ConversationService
from server import CivicServer
from settings import Settings


class FixtureProvider:
    def complete(self, messages, evidence):
        return {'status':'answered','paragraphs':[{
            'text':'TEST FIXTURE — this is not a live AI reply. The second paragraph concerns removing economic and social barriers to equality and participation.',
            'citations':['article3-p2']} ]}


if __name__ == '__main__':
    service=ConversationService(ContentRegistry(),Settings(api_key='test-fixture-placeholder',model='test-fixture'),FixtureProvider())
    with CivicServer(('127.0.0.1',8091),service) as server:
        print('TEST FIXTURE ONLY: http://127.0.0.1:8091 — no provider requests',flush=True)
        server.serve_forever()
