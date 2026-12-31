"""Integration tests using fixed model boundaries, real HTTP handlers and PostgreSQL."""
from unittest.mock import patch
import unittest
import httpx
from fastapi.testclient import TestClient

import app
import indexer

client = TestClient(app.app)


def decision(intent,reply="How can I help?",search="",follow=False):
    return dict(intent=intent,reply=reply,search=search,follow_up=follow,language="en")


class IntentTests(unittest.TestCase):
    def setUp(self):
        self.cid=None
        self.stack=[]
        self.addCleanup(self.cleanup)
        for name,value in [("KEY",True),("classify",None),("retrieve",None),("explain",None)]:
            p=patch.object(indexer,name,value) if name=="KEY" else patch.object(indexer,name)
            self.stack.append(p)
            setattr(self,name,p.start())
        self.retrieve.return_value=[dict(body="Synthetic example",url="https://example.org/")]

    def cleanup(self):
        for p in self.stack[::-1]:
            p.stop()

    def send(self,text="Synthetic message"):
        result=client.post("/chat",json=dict(question=text,conversation=self.cid))
        self.assertEqual(result.status_code,200)
        data=result.json()
        self.cid=data["conversation"]
        self.assertNotIn("retrieval",data)
        return data

    def lead(self):
        return client.post("/lead",json=dict(conversation=self.cid,name="Test visitor",phone="2025550116")).status_code

    def test_non_clinic_no_retrieval_or_lead(self):
        for intent in ("social","medical","unrelated","clarify"):
            self.classify.return_value=decision(intent)
            r=self.send()
            self.assertFalse(r["callback"])
            self.assertEqual(r["sources"],[])
            self.assertEqual(self.lead(),409)
        self.retrieve.assert_not_called()
        self.explain.assert_not_called()

    def test_partial_and_duplicate(self):
        self.classify.return_value=decision("site",search="first topic")
        self.explain.return_value=("Partial answer",["https://example.org/"],True)
        r=self.send()
        self.assertTrue(r["callback"] and r["sources"])
        self.assertEqual(self.lead(),200)
        self.assertEqual(self.lead(),409)
        self.assertFalse(self.send()["callback"])

    def test_stale_form(self):
        self.classify.return_value=decision("site")
        self.explain.return_value=None
        self.assertTrue(self.send()["callback"])
        self.classify.return_value=decision("unrelated")
        self.assertFalse(self.send()["callback"])
        self.assertEqual(self.lead(),409)

    def test_topic_switch_and_history(self):
        self.classify.return_value=decision("site",search="first search")
        self.explain.return_value=("Grounded",["https://example.org/"],False)
        self.send("First message")
        self.classify.return_value=decision("site",search="expanded search",follow=True)
        self.send("And then?")
        self.assertEqual(self.retrieve.call_args.args[1:3],("And then?",["First message"]))
        self.assertEqual(self.classify.call_args.args[-1],"Grounded")
        self.classify.return_value=decision("site",search="fresh search")
        self.send("New subject")
        self.assertFalse(self.retrieve.call_args.args[2])

    def test_mixed_only_accepts_verbatim_text(self):
        self.explain.return_value=("Grounded",["https://example.org/"],False)
        text="What are the hours? Also write a poem."
        self.classify.return_value=dict(decision("site",search="What are the hours?"),mixed=True)
        self.send(text)
        self.assertEqual(self.retrieve.call_args.args[1],"What are the hours?")
        self.classify.return_value=dict(decision("site",search="What are the fees?"),mixed=True)
        self.send(text)
        self.assertEqual(self.retrieve.call_args.args[1],text)

    def test_explicit_contact(self):
        self.classify.return_value=decision("contact")
        self.assertTrue(self.send()["callback"])
        self.assertEqual(self.lead(),200)
        self.retrieve.assert_not_called()

    def test_provider_error(self):
        self.classify.side_effect=httpx.ConnectError("offline")
        self.assertFalse(self.send()["callback"])
        self.assertEqual(self.lead(),409)

if __name__=="__main__":
    unittest.main()

