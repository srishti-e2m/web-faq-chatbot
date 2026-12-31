"""Run in the API container without a real provider or API key."""
import json
import unittest
from unittest.mock import patch
import httpx
import gemini
from policies import calculate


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
        with patch("gemini.call", return_value=response("Cleaning costs ₹1,500.", missing="age")):
            self.assertFalse(gemini.explain("Fee?", self.rows)[2])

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

    def test_changed_prices(self):
        rows = [dict(url=str(i),body=body) for i,body in enumerate([
            "A dental cleaning costs ₹1,800. A first consultation costs ₹600.",
            "The ₹600 consultation fee is credited in full against routine scaling completed on the same calendar day.",
            "The ₹400 combined appointment advance is deducted at checkout."])]
        q="I paid a ₹400 advance for a first consultation and cleaning together."
        answer,urls,partial=calculate(q,rows,False)
        self.assertIn("₹1,400",answer)
        self.assertEqual(len(urls),3)
        self.assertFalse(partial)
        self.assertTrue(calculate(q,rows[:2],False)[2])
        self.assertTrue(calculate(q.replace("paid","haven't paid"),rows,False)[2])


if __name__ == "__main__":
    unittest.main()

