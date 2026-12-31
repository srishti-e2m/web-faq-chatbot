"""Run in the API container without a real provider or API key."""
import json
import unittest
from unittest.mock import patch
import httpx
import gemini



def response(answer, evidence=(0,), missing=""):
    value = dict(answer=answer, supported=True, evidence=evidence, missing=missing)
    return {"candidates":[{"content":{"parts":[{"text":json.dumps(value)}]}}]}


class ModelChecks(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(title="Pricing", url="/pricing/", body="Cleaning costs ₹1,500.")]

    def test_missing_price_does_not_erase_answer(self):
        text = "Cleaning costs ₹1,500. The implant fee is not published."
        with patch("gemini.call", return_value=response(text, missing="implant fee")):
            self.assertEqual(gemini.explain("Fee?", self.rows), (text, ["/pricing/"], True))

    def test_complete_answer_does_not_show_unrelated_form(self):
        with patch("gemini.call", return_value=response("Cleaning costs ₹1,500.")):
            self.assertFalse(gemini.explain("Fee?", self.rows)[2])

    def test_conditional_scope(self):
        rows=[dict(title="Pickup",url="/pickup/",body="If the shop closes, the order can be collected later.")]
        draft=dict(supported=True,mode="lookup",answer="Pickup is allowed only if the shop closes.",evidence=[0])
        with patch("gemini.generate",return_value=draft):
            answer,urls,callback=gemini.explain("Can I collect later?",rows)
            self.assertTrue(callback)
            self.assertNotIn("only if",answer)
            self.assertIn(rows[0]["body"],answer)
            self.assertEqual(urls,["/pickup/"])

    def test_invalid_total_retains_policy_without_numbers(self):
        draft=dict(supported=True,mode="calculation",answer="Invoice",evidence=[0],
                   items=[dict(kind="charge",amount=999,source=0,quantity=1)])
        checked=dict(answer="Invoice",evidence=[0],use_items=True,unresolved=False)
        with patch("gemini.generate",side_effect=[draft,checked,draft,checked,{"text":"Cleaning is listed separately."}]):
            answer,urls,callback=gemini.explain("What is due?",self.rows)
            self.assertTrue(callback)
            self.assertNotIn("999",answer)
            self.assertIn("Cleaning",answer)
            self.assertEqual(urls,["/pricing/"])

    def test_unsupported_money_and_ids(self):
        for value in [response("Pay ₹1,000"), response("Pay INR 2000"), response("Fee", [-1]),
                      response("Fee", [1]), response("Fee", [True]), response("Fee", [])]:
            with patch("gemini.call", return_value=value):
                self.assertIsNone(gemini.explain("How much?", self.rows))

    def test_language_retry(self):
        with patch("gemini.call", side_effect=[response("हिंदी"),response("English")]) as call:
            self.assertEqual(gemini.explain("How much?",self.rows)[0],"English")
            self.assertEqual(call.call_count,2)

    def test_transient_error(self):
        request = httpx.Request("POST","https://example.invalid")
        replies = [httpx.Response(code,request=request,json={"ok":True}) for code in (503,200)]
        with patch("gemini.httpx.post",side_effect=replies) as post, patch("gemini.sleep"):
            self.assertEqual(gemini.call("model","test"),{"ok":True})
            self.assertEqual(post.call_count,2)

    def test_inapplicable_adjustment_removed(self):
        draft=dict(supported=True,mode="calculation",answer="This does not apply.",evidence=[0],
                   items=[dict(kind="credit",amount=1500,source=0,quantity=1)])
        review=dict(answer="That adjustment is not documented.",unresolved=True,evidence=[0],use_items=False)
        with patch("gemini.generate", side_effect=[draft,review]) as model:
            answer,urls,partial=gemini.explain("Does this apply?", self.rows)
            self.assertEqual(answer,review["answer"])
            self.assertTrue(partial)
            self.assertEqual(model.call_args_list[1].args[1]["proposed_items"],draft["items"])

    def test_math(self):
        rows = [dict(body="₹230"), dict(body="₹420"), dict(body="₹110")]
        items = [dict(kind="charge",source=0,amount=230,quantity=1),
                 dict(kind="charge",source=1,amount=420,quantity=2),
                 dict(kind="credit",source=0,amount=230,quantity=1),
                 dict(kind="payment",source=2,amount=110,quantity=1)]
        q = "two units, paid ₹110"
        self.assertIn("₹730",gemini.ledger(items,rows,[0,1,2],q,False))
        with self.assertRaises(ValueError):
            gemini.ledger(items,rows,[0,1],q,False)
        with self.assertRaises(ValueError):
            gemini.ledger(items[1:],rows,[0,1,2],q,False)
        with self.assertRaises(ValueError):
            gemini.ledger(items,rows,[0,1,2],"two units",True)

    def test_passages_actually_sent(self):
        with patch("gemini.call",return_value=response("Cleaning costs ₹1,500.")) as call:
            trace={}
            gemini.explain("Fee?",self.rows,trace=trace)
            data=json.loads(call.call_args.kwargs["contents"][0]["parts"][0]["text"])
            self.assertEqual(data["excerpts"],[dict(id=0,title="Pricing",body=self.rows[0]["body"])])
            self.assertEqual(trace["cited"],[0])

if __name__ == "__main__":
    unittest.main()
