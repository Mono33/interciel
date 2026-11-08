import http.client
import json
import threading
import unittest
from content_registry import ContentRegistry
from conversation import ConversationService
from server import CivicServer
from settings import Settings


class FixtureProvider:
    def __init__(self): self.calls=[]
    def complete(self,messages,evidence):
        self.calls.append(messages)
        return {'status':'answered','paragraphs':[{'text':'TEST FIXTURE: the first paragraph concerns equal dignity.','citations':['article3-p1']}]}


class ChatHTTPTests(unittest.TestCase):
    def setUp(self):
        self.provider=FixtureProvider()
        service=ConversationService(ContentRegistry(),Settings(api_key='unit-test-placeholder'),self.provider)
        self.server=CivicServer(('127.0.0.1',0),service)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.origin=f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join()

    def request(self,body=None,headers=None,path='/api/chat',method='POST'):
        connection=http.client.HTTPConnection('127.0.0.1',self.server.server_port)
        try:
            connection.request(method,path,body=body,headers=headers or {})
            response=connection.getresponse()
            return response.status,json.loads(response.read())
        finally: connection.close()

    def valid(self):
        return json.dumps({'contentVersion':'2026-11-08.1','messages':[{'role':'user','content':'Explain Article 3.'}]}), {'Content-Type':'application/json','Origin':self.origin}

    def test_real_http_path_preserves_contract_and_hides_key(self):
        body,headers=self.valid();status,result=self.request(body,headers)
        self.assertEqual(status,200)
        self.assertEqual(result['citations'][0]['id'],'article3-p1')
        self.assertNotIn('unit-test-placeholder',json.dumps(result))
        self.assertEqual(len(self.provider.calls),1)

    def test_cross_origin_missing_origin_wrong_host_and_form_rejected(self):
        body,headers=self.valid()
        for altered in [{**headers,'Origin':'https://evil.example'}, {'Content-Type':'application/json'},
                        {**headers,'Host':'evil.example'}, {**headers,'Sec-Fetch-Site':'cross-site'},
                        {**headers,'Content-Type':'application/x-www-form-urlencoded'}]:
            self.assertIn(self.request(body,altered)[0],(403,415))
        self.assertEqual(self.provider.calls,[])

    def test_bad_json_oversize_and_extra_fields_rejected(self):
        body,headers=self.valid()
        for data in ['{bad json', 'x'*80001, json.dumps({'messages':[], 'concern':'fictional'})]:
            self.assertIn(self.request(data,headers)[0],(400,413))
        self.assertEqual(self.provider.calls,[])

    def test_config_status_and_content_never_expose_key(self):
        for path in ['/api/status','/api/content']:
            status,data=self.request(path=path,method='GET')
            self.assertEqual(status,200)
            self.assertNotIn('unit-test-placeholder',json.dumps(data))
        status,_=self.request(path='/.env',method='GET')
        self.assertEqual(status,404)

    def test_local_limit_bounds_provider_calls(self):
        body,headers=self.valid()
        for _ in range(10): self.assertEqual(self.request(body,headers)[0],200)
        self.assertEqual(self.request(body,headers)[0],429)
        self.assertEqual(len(self.provider.calls),10)

    def test_busy_request_does_not_reach_provider(self):
        body,headers=self.valid()
        self.server.chat_slots.acquire();self.server.chat_slots.acquire()
        try:self.assertEqual(self.request(body,headers)[0],429)
        finally:self.server.chat_slots.release();self.server.chat_slots.release()
        self.assertEqual(self.provider.calls,[])
