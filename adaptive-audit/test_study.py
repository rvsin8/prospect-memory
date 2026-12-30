import unittest
from fractions import Fraction as F
from itertools import product
from study import Map, Planner, UNKNOWN, CLOSED, OPEN, FAILED, task, G


class Tests(unittest.TestCase):
    def test_zero_budget(self):
        m=Map(((0,),),(F(3,4),),(F(0),),(F(0),),0)
        p=Planner(m)
        self.assertEqual(p.adaptive(p.empty),(F(1,2),-1))
        self.assertEqual(p.optimal_fixed(),(F(1,2),()))
    def test_definitely_closed_and_abstain(self):
        m=Map(((0,),),(F(0),),(F(0),),(F(0),),1)
        p=Planner(m)
        self.assertEqual(p.adaptive(p.empty),(0,-1))
        self.assertEqual(p.simulate("adaptive",(CLOSED,),(False,))["result"],"abstain")
    def test_expensive_or_failed_checks(self):
        for f,c in [(F(1),F(1,10)),(F(0),F(2))]:
            p=Planner(Map(((0,),),(F(1,2),),(f,),(c,),1))
            self.assertEqual(p.adaptive(p.empty),(0,-1))
    def test_branching_and_actual_reply(self):
        p=Planner(Map(((0,),(1,)),(F(1,2),F(1,2)),(F(0),F(0)),(F(1,10),F(1,10)),2))
        self.assertEqual(p.adaptive(p.empty),(F(3,5),0))
        self.assertEqual(p.optimal_fixed()[0],F(11,20))
        good=p.simulate("adaptive",(OPEN,CLOSED),(False,False))
        bad=p.simulate("adaptive",(CLOSED,OPEN),(False,False))
        self.assertEqual(good["checks"],1)
        self.assertEqual(bad["checks"],2)
        self.assertEqual(good["net"],"9/10")
        self.assertEqual(bad["net"],"4/5")
    def test_failed_check_has_cost_and_no_retry(self):
        p=Planner(Map(((0,),(1,)),(F(1,2),F(1,2)),(F(1,2),F(1,2)),(F(1,100),F(1,100)),2))
        a=p.simulate("adaptive",(OPEN,OPEN),(True,True))
        self.assertEqual(a["checks"],2)
        self.assertEqual(a["cost"],"1/50")
        self.assertEqual(a["net"],"-1/50")
        self.assertEqual(a["trace"],'[[0,"failed"],[1,"failed"]]')
    def test_unqueried_bits_not_seen(self):
        p=Planner(Map(((0,),(1,)),(F(1,2),F(1,2)),(F(0),F(0)),(F(1,10),F(1,10)),1))
        a=p.simulate("adaptive",(OPEN,OPEN),(False,False))
        b=p.simulate("adaptive",(OPEN,CLOSED),(False,False))
        self.assertEqual(a,b)
    def test_disjoint_and_repeatable(self):
        self.assertFalse(set(G["design_map_seeds"])&set(G["held_out_map_seeds"]))
        self.assertEqual(task(11),task(11))
    def test_invalid_inputs(self):
        with self.assertRaises(ValueError): Map(((0,0),),(F(1),),(F(0),),(F(0),),1)
        with self.assertRaises(ValueError): Map(((1,),),(F(1),),(F(0),),(F(0),),1)
        with self.assertRaises(ValueError): Map(((0,),),(F(2),),(F(0),),(F(0),),1)


if __name__=="__main__": unittest.main()
