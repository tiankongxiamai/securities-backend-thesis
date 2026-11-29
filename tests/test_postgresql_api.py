"""HTTP integration tests for the PostgreSQL API on port 8002."""
import json
import unittest
import uuid
from urllib.request import Request, urlopen
from urllib.error import HTTPError
BASE='http://127.0.0.1:8002'
ALICE='0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266'
BOB='0x70997970C51812dc3A010C7d01b50e0d17dc79C8'
OTHER='0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC'
ZERO='0x0000000000000000000000000000000000000000'

def call(method,path,payload=None):
    req=Request(BASE+path,method=method,data=json.dumps(payload).encode() if payload is not None else None,
                headers={'Content-Type':'application/json'})
    try:
        with urlopen(req,timeout=30) as r: return r.status,json.loads(r.read())
    except HTTPError as e: return e.code,json.loads(e.read())

def issue(sid,owner=ALICE):
    return call('POST','/securities',{'security_id':sid,'nominal_value':1000,'owner':owner})

class PostgreSQLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        status,body=call('GET','/health')
        assert status==200,(status,body)
    def sid(self):return 'PG_TEST_'+uuid.uuid4().hex[:16]
    def test_workflow(self):
        sid=self.sid()
        self.assertEqual(issue(sid)[0],201)
        self.assertEqual(call('GET',f'/securities/{sid}')[1]['owner'].lower(),ALICE.lower())
        self.assertEqual(call('POST',f'/securities/{sid}/transfer',{'sender':ALICE,'new_owner':BOB})[0],200)
        self.assertEqual(call('GET',f'/securities/{sid}')[1]['owner'].lower(),BOB.lower())
    def test_duplicate(self):
        sid=self.sid();self.assertEqual(issue(sid)[0],201);self.assertEqual(issue(sid)[0],409)
    def test_zero_owner(self):self.assertEqual(issue(self.sid(),ZERO)[0],422)
    def test_missing(self):self.assertEqual(call('GET','/securities/'+self.sid())[0],404)
    def test_unauthorized(self):
        sid=self.sid();issue(sid)
        self.assertEqual(call('POST',f'/securities/{sid}/transfer',{'sender':OTHER,'new_owner':BOB})[0],403)
        self.assertEqual(call('GET',f'/securities/{sid}')[1]['owner'].lower(),ALICE.lower())
    def test_zero_new_owner(self):
        sid=self.sid();issue(sid)
        self.assertEqual(call('POST',f'/securities/{sid}/transfer',{'sender':ALICE,'new_owner':ZERO})[0],422)
if __name__=='__main__':unittest.main()
