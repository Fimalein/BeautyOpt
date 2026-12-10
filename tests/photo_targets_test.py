import importlib.util
import math
import pathlib
import unittest
spec=importlib.util.spec_from_file_location("photo",pathlib.Path(__file__).resolve().parents[1]/"tools/photo_targets.py")
photo=importlib.util.module_from_spec(spec)
spec.loader.exec_module(photo)

def synthetic(width=640,height=480,roll=0):
    points=[(.5,.5)]*478
    coords={10:(320,100),152:(320,340),33:(220,180),133:(280,180),159:(250,171),145:(250,189),362:(340,180),263:(400,180),386:(370,171),374:(370,189),234:(200,220),454:(440,220),98:(303,240),327:(337,240),61:(285,280),291:(355,280),0:(320,272),17:(320,288),13:(320,279),14:(320,281)}
    theta=math.radians(roll)
    for i,(x,y) in coords.items():
        x,y=x-320,y-220
        points[i]=((320+x*math.cos(theta)-y*math.sin(theta))/width,(220+x*math.sin(theta)+y*math.cos(theta))/height)
    return points

class TargetsTest(unittest.TestCase):
    def test_known_geometry(self):
        t=photo.targets_from_landmarks(synthetic(),640,480)["targets"]
        self.assertAlmostEqual(t["eyeGapRatio"],1)
        self.assertAlmostEqual(t["eyeAperture"],.3)
        self.assertAlmostEqual(t["eyeTilt"],0)
        self.assertAlmostEqual(t["faceAspect"],1)
        self.assertAlmostEqual(t["noseWidth"],100*34/240)
        self.assertAlmostEqual(t["mouthWidth"],100*70/240)
        self.assertAlmostEqual(t["lipFullness"],16/70)
    def test_roll_and_aspect_correction(self):
        t=photo.targets_from_landmarks(synthetic(800,600,15),800,600)["targets"]
        self.assertAlmostEqual(t["eyeGapRatio"],1)
        self.assertAlmostEqual(t["eyeAperture"],.3)
        self.assertAlmostEqual(t["eyeTilt"],0)
    def test_invalid(self):
        for p,w,h in [(synthetic()[:468],640,480),(synthetic(),128,128),(synthetic(640,480,30),640,480)]:
            with self.assertRaises(ValueError):photo.targets_from_landmarks(p,w,h)
        p=synthetic();p[33]=(float("nan"),.4)
        with self.assertRaises(ValueError):photo.targets_from_landmarks(p,640,480)
        p=synthetic();p[145]=p[159]
        with self.assertRaises(ValueError):photo.targets_from_landmarks(p,640,480)
    def test_open_mouth_or_degenerate_width(self):
        p=synthetic();p[14]=(320/640,300/480)
        with self.assertRaises(ValueError):photo.targets_from_landmarks(p,640,480)
        p=synthetic();p[454]=p[234]
        with self.assertRaises(ValueError):photo.targets_from_landmarks(p,640,480)
if __name__=="__main__":unittest.main()
