"""Independent bounds, input lifecycle and desktop hit region tests."""
import unittest
from atlas_desktop_pointer import Pointer,hit_region,relative_move
class PointerTests(unittest.TestCase):
    def test_geometry(self):
        self.assertEqual(hit_region(599,88),"WINDOW_CLOSE")
        self.assertEqual(hit_region(615,104),"WINDOW_CLOSE")
        self.assertIsNone(hit_region(616,104))
        self.assertEqual(hit_region(250,288),"BASIC")
        self.assertEqual(hit_region(349,321),"BASIC")
        self.assertIsNone(hit_region(350,321))
        self.assertEqual(hit_region(368,288),"PYTHON")
        self.assertEqual(hit_region(486,288),"C")
        self.assertEqual(hit_region(60,100),"DISK")
        self.assertEqual(hit_region(60,190),"TERMINAL")
        self.assertEqual(hit_region(60,280),"BASIC_ICON")
        self.assertEqual(hit_region(118,0),"FILE_MENU")
        self.assertEqual(hit_region(180,25),"TOOLS_MENU")
        self.assertEqual(hit_region(248,25),"SYSTEM_MENU")
        self.assertIsNone(hit_region(-1,0));self.assertIsNone(hit_region(854,479))
    def test_relative_profiles(self):
        self.assertEqual(relative_move(427,240,2**31-1,-2**31), (853,0))
        self.assertEqual(relative_move(0,0,-2**31,2**31-1),(0,479))
        self.assertEqual(relative_move(256,128,10000,10000,native=False),(511,255))
        self.assertEqual(relative_move(853,479,-3,-4),(850,475))
    def test_click_release_and_drag(self):
        p=Pointer()
        self.assertIsNone(p.sample(60,100,0x8000))
        self.assertIsNone(p.sample(60,100,0x8001))
        self.assertIsNone(p.sample(60,101,0x8001))
        self.assertEqual(p.sample(60,101,0x8000),"DISK")
        self.assertIsNone(p.sample(60,101,0x8000))
        p.sample(60,100,0x8001);p.sample(60,190,0x8001);p.sample(60,100,0x8001)
        self.assertIsNone(p.sample(60,100,0x8000)) # drag cancelled
    def test_invalid_disconnect_rearm(self):
        p=Pointer()
        p.sample(60,100,0x8001) # already down on initial connection
        self.assertIsNone(p.sample(60,100,0x8000))
        p.sample(60,100,0x8001);p.sample(60,100,0)
        self.assertIsNone(p.sample(60,100,0x8001))
        self.assertIsNone(p.sample(60,100,0x8000))
        p.sample(60,100,0x8001);p.sample(854,100,0x8001)
        self.assertIsNone(p.sample(60,100,0x8000))
        p.sample(60,100,0x8001);p.sample(60,100,0x8011)
        self.assertIsNone(p.sample(60,100,0x8000))
        p.sample(60,100,0x8002)
        self.assertIsNone(p.sample(60,100,0x8000))
        p.sample(60,100,0x8001)
        self.assertEqual(p.sample(60,100,0x8000),"DISK")
if __name__=='__main__':unittest.main()
