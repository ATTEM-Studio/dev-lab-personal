import unittest
from starter import sum_csv, order_summary, briefing
class LabsTest(unittest.TestCase):
    def test_csv_valid_and_invalid(self):
        self.assertEqual(sum_csv("store,amount\nA,10\n,18\nB,-1\nA,20\n"),({"A":30},2))
        self.assertEqual(sum_csv("store,amount\n"),({},0))
        with self.assertRaises(ValueError):
            sum_csv("store,price\nA,10\n")
    def test_database_does_not_mix_stores(self):
        self.assertEqual(order_summary("A"),(2,3500))
        self.assertEqual(order_summary("C"),(0,0))
        self.assertEqual(order_summary("A' OR '1'='1"),(0,0))
    def test_ax_holds_missing_evidence(self):
        self.assertEqual(briefing("A"),[{"action":"리포트 초안 만들기","source":"meeting-a:L2","due":None}])
        self.assertEqual(briefing("B"),[])
        self.assertEqual(briefing("unknown"),[])
if __name__ == "__main__": unittest.main()
