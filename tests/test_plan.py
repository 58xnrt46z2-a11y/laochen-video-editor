import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from plan import keep_ranges, layout, map_frame, propose, read_srt, srt, validate


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.cues=read_srt(ROOT/'examples/demo.srt')

    def test_overlap(self):
        self.assertEqual(keep_ranges(100,[[5,10],[8,20],[40,60]]),[[0,5],[20,40],[60,100]])
        self.assertEqual(map_frame(90,[[0,5],[20,40],[60,100]]),55)

    def test_bad(self):
        with self.assertRaises(ValueError):
            keep_ranges(100,[[0,100]])
        with self.assertRaises(ValueError):
            validate(self.cues,50)

    def test_silence_does_not_remove_captions(self):
        cuts,_=propose(self.cues,[(0,360)],360,False)
        self.assertEqual(cuts,[[99,135]])

    def test_review(self):
        left=dict(start=0,end=35,text='请仔细看')
        right=dict(start=42,end=75,text='请仔细看')
        for enabled in (False,True):
            cuts,review=propose([left,right],[],80,enabled)
            self.assertEqual(bool(cuts),enabled)
            self.assertEqual(len(review),1)

    def test_layout(self):
        events,chapters=layout(self.cues,[[0,360]],{'keywords':['？']},['报价单.png'])
        self.assertEqual(len(chapters),2)
        self.assertEqual(events[2]['source'],'报价单.png')
        self.assertEqual(events[-1]['type'],'note')
        self.assertIn('00:00:03,100',srt(events))

    def test_asset_isolation(self):
        self.cues[2]['asset']='../secret.jpg'
        with self.assertRaises(ValueError):
            layout(self.cues,[[0,360]],{'keywords':[]},['secret.jpg'])


if __name__=='__main__':
    unittest.main()
