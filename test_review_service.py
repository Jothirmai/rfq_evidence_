"""Regression tests for a slow, failing, or stale advisory provider."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from time import monotonic,sleep
import unittest

from review_service import ReviewService


class BackgroundReviewTest(unittest.TestCase):
    def wait_status(self,service,case,rev,status):
        until=monotonic()+3
        while monotonic()<until:
            payload=service.status(case,rev)
            if payload["status"]==status:return payload
            sleep(.01)
        self.fail(f"Advisory result did not reach {status}")

    def test_decision_stays_live_and_requests_coalesce(self):
        release=Event(); called=Event(); invocations=[]
        def infer(candidates,question):
            invocations.append(question);called.set()
            if not release.wait(3):raise TimeoutError("test deadline")
            return candidates[0].tag
        service=ReviewService(infer=infer,capacity=1)
        self.addCleanup(service.close);self.addCleanup(release.set)
        case="conditional-freight";rev=service.open(case)["revision"]
        with ThreadPoolExecutor(max_workers=8) as callers:
            results=list(callers.map(lambda n:service.status(case,rev,start=True),range(12)))
        self.assertTrue(called.wait(2))
        self.assertEqual(len(invocations),1)
        self.assertTrue(all(r["status"]=="pending" for r in results))
        check=service.open("latest-reply")
        self.assertEqual(check["winner"],"VP-101")
        self.assertEqual(service.status("latest-reply",check["revision"],start=True)["status"],"busy")
        with self.assertRaises(LookupError):service.status("latest-reply",rev)
        release.set()
        result=self.wait_status(service,case,rev,"ready")
        self.assertEqual(result["revision"],rev)
        self.assertEqual(service.status(case,rev,start=True),result)
        self.assertEqual(len(invocations),1)

    def test_abstention_keeps_decision(self):
        service=ReviewService(infer=lambda candidates,question:"NONE")
        try:
            case="conditional-freight";snap=service.open(case)
            service.status(case,snap["revision"],start=True)
            result=self.wait_status(service,case,snap["revision"],"abstained")
            self.assertIsNone(result["source"])
            self.assertEqual(service.open(case)["winner"],snap["winner"])
        finally:
            service.close()

    def test_bad_provider_result_and_provider_outage_are_nonblocking(self):
        def failure(candidates,question):
            raise TimeoutError("provider offline")
        for infer in (failure,lambda candidates,question:"FORGED-ID"):
            with self.subTest(infer=infer):
                service=ReviewService(infer=infer)
                try:
                    case="same-time-conflict";snap=service.open(case)
                    self.assertIsNone(snap["winner"])
                    service.status(case,snap["revision"],start=True)
                    result=self.wait_status(service,case,snap["revision"],"unavailable")
                    self.assertIsNone(result["source"])
                    self.assertEqual(service.open(case)["winner"],snap["winner"])
                finally:
                    service.close()


if __name__=="__main__":
    unittest.main()
