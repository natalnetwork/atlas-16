"""Host Python binding emits actual native-guest API programs, not remote OS calls."""
import unittest,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Software/sdk'))
from atlas_os_api import AtlasProgram
from atlas_program import run,ProgramError
class SDKTest(unittest.TestCase):
    def test_program(self):
        p=AtlasProgram()
        p.console_write("HELLO API\n")
        p.os_version()
        p.halt()
        r=run(p.to_bytes(),api=True)
        self.assertEqual((r.output,r.value),(b"HELLO API\n",1))
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'API.ATX';p.save(f);self.assertEqual(f.read_bytes(),p.to_bytes())
            with self.assertRaises(FileExistsError):p.save(f)
    def test_capacity_and_invalid_character(self):
        p=AtlasProgram()
        p.console_write('A'*256)
        with self.assertRaises(ValueError):p.console_write('Ä')
        with self.assertRaises(ValueError):p.console_write('A')
        p.push(42);p.halt()
        self.assertEqual(run(p.to_bytes(),api=True).output,b'A'*256)
    def test_bounded_and_version(self):
        p=AtlasProgram();p.abi_version();p.halt()
        self.assertEqual(run(p.to_bytes(),api=True).value,0x0100)
        with self.assertRaises(ProgramError):run(p.to_bytes())
        q=AtlasProgram();q.capabilities();q.halt()
        self.assertEqual(run(q.to_bytes(),api=True).value,1)
        with self.assertRaises(ValueError):AtlasProgram().push(65536)
        with self.assertRaises(ValueError):AtlasProgram().to_bytes()
if __name__=='__main__':unittest.main()
