import importlib.util
import pathlib
import unittest
spec=importlib.util.spec_from_file_location("bridge",pathlib.Path(__file__).resolve().parents[1]/"tools/blender_shape_bridge.py")
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def profile():
    return {"schemaVersion":3,"identity":{k:s[2] for k,s in b.SPECS.items()},"palette":{}}
def mapping():
    return {"schemaVersion":1,"parameters":{"faceWidth":{"negative":"narrow","positive":"wide"}}}
class BridgeTest(unittest.TestCase):
    def test_neutral_bounds_and_midpoint(self):
        p=profile()
        for v,expected in [(100,(0,0)),(80,(1,0)),(120,(0,1)),(110,(0,.5)),(90,(.5,0))]:
            p["identity"]["faceWidth"]=v
            w,u=b.plan_weights(p,mapping())
            self.assertEqual((w["narrow"],w["wide"]),expected)
            self.assertEqual(len(u),23)
    def test_bad_inputs(self):
        p=profile();p["identity"]["faceWidth"]=121
        with self.assertRaises(ValueError):b.plan_weights(p,mapping())
        m=mapping();m["parameters"]["eyeWidth"]={"negative":"narrow","positive":"other"}
        with self.assertRaises(ValueError):b.plan_weights(profile(),m)
        m=mapping();m["parameters"]["faceWidth"]["positive"]="Basis"
        with self.assertRaises(ValueError):b.plan_weights(profile(),m)
if __name__=="__main__":unittest.main()
