"""ERR1: strict, typed, offline diagnostic translation and ROM inventory."""
import copy,hashlib,json,re,struct,sys,unittest
from pathlib import Path
from dataclasses import replace
from atlas_error_catalog import Catalog,Observation,format_diagnostic,inventory
ROOT=Path(__file__).resolve().parents[1]
BASE=Path(sys.argv[1]);CAP=Path(sys.argv[2]);REPORT=Path(sys.argv[3]) if len(sys.argv)>3 else None
sys.argv=[sys.argv[0]]

class TestCatalogue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat=Catalog.load(ROOT/'Spec/atlas_error_catalog_v1.json',ROOT/'Spec/atlas_error_shell_sites_v1.json')
        cls.rom=json.loads(re.search(r'bankedDesktop\((\[[\d,]+\]),25760',(BASE/'candidate.html').read_text())[1])
        cls.labels=json.loads((BASE/'labels.json').read_text())
        cls.pin=hashlib.sha256(struct.pack(f'<{len(cls.rom)}H',*cls.rom)).hexdigest()
        cls.capture=json.loads(CAP.read_text())

    def test_inventory(self):
        sites=inventory(self.rom,self.labels)
        self.assertEqual(sites,self.cat.sites)
        self.assertEqual(self.pin,self.cat.pin)
        self.assertEqual(len(sites),72)
        for site in sites:
            d=self.cat.shell(Observation(self.pin,site['page'],site['pc'],site['raw'],True))
            self.assertNotEqual(d.kind,'unknown',site)
        # Exact ROM, one changed writer is not the same inventory.
        mutant=self.rom[:]; site=next(s for s in sites if s['raw']==71)
        mutant[site['pc']-3]=70
        self.assertNotEqual(inventory(mutant,self.labels),sites)
        self.assertEqual(self.cat.shell(Observation('0'*64,None,site['pc'],71,True)).kind,'unknown')

    def test_cross_domain_and_progress(self):
        for domain,raw,code,kind in [('BAS',8,'BAS-008','error'),('ATX',8,'ATX-008','error'),
                            ('SECTOR',2,'SEC-002','info'),('FS',2,'FS-002','info'),
                            ('BAS',2,'BAS-002','error'),('PRESENT',2,'GFX-002','error'),
                            ('BAS',12,'BAS-012','pending'),('DOSFILE',12,'DF-012','error'),
                            ('HPSLOAD',0,'HPS-000','info'),('NET',0,'NET-000','info')]:
            d=self.cat.lookup(domain,raw,complete=True);self.assertEqual((d.code,d.kind),(code,kind))
        self.assertEqual(self.cat.lookup('SHELL',11,complete=True).kind,'unknown')
        self.assertEqual(self.cat.lookup('FS',12,complete=False).kind,'unknown')
        self.assertEqual(self.cat.lookup('ATX',True,complete=True).kind,'unknown')
        self.assertEqual(self.cat.lookup('BAS',65535,complete=True).kind,'unknown')
        self.assertEqual(self.cat.lookup('BAD DOMAIN\nsecret=foo',1,complete=True).kind,'unknown')
        self.assertEqual(self.cat.lookup('BAS',1,complete=1).kind,'unknown')
        self.assertEqual(self.cat.lookup('NET',2,complete=True).certainty,'uncertain')
        self.assertIn('Do not retry',self.cat.lookup('NET',2,complete=True).recovery)

    def test_real_native_capture(self):
        rows=[]
        for r in self.capture['rows']:
            self.assertEqual(len(r['observed']),1)
            w=r['observed'][0];self.assertEqual(w['raw'],r['raw'])
            obs=Observation(self.pin,w['page'],w['pc'],w['raw'],True,
                            tuple(r['basic']) if r['basic'] else None)
            d=self.cat.shell(obs)
            self.assertNotEqual(d.kind,'unknown',r)
            rows.append(dict(case=r['case'],code=d.code,kind=d.kind,line=d.line,cycles=r['cycles'],screen=r['screen']))
            self.assertNotIn(r['command']+'\n',format_diagnostic(d,developer=True)) if r['command'] else None
        by={r['case']:r for r in rows}
        self.assertEqual(by[8]['code'],'SH-011-TYPE')
        self.assertEqual(by[10]['code'],'SH-011-MASK')
        self.assertEqual(by[11]['code'],'SH-018-NOMATCH')
        self.assertEqual(by[14]['code'],'SH-011-RUN')
        self.assertEqual(by[17]['code'],'SH-011-FONT')
        self.assertEqual(by[24]['code'],'BAS-008');self.assertEqual(by[24]['line'],3)
        self.assertEqual(by[25]['code'],'BAS-003')
        self.assertEqual(by[26]['code'],'BAS-009')
        self.assertEqual(by[27]['code'],'BAS-010')
        evidence=dict(schema='atlas-err1-mapped-cycles-v1',measurement=self.capture['measurement'],rows=rows)
        pinned=ROOT/'Spec/atlas_error_mapped_cycles_v1.json'
        self.assertEqual(evidence,json.loads(pinned.read_text()),'fixed actual shell ledger drift')
        if REPORT:REPORT.write_text(json.dumps(evidence,indent=2)+'\n')

    def test_catalogue_schema_mutations(self):
        table=json.loads((ROOT/'Spec/atlas_error_catalog_v1.json').read_text())
        sites=json.loads((ROOT/'Spec/atlas_error_shell_sites_v1.json').read_text())
        for mutate in (
            lambda t:t['entries'].append(copy.deepcopy(t['entries'][0])),
            lambda t:t['entries'][0].update(code=t['entries'][1]['code']),
            lambda t:t['entries'][0].update(raw=True),
            lambda t:t['entries'][0].update(kind='success'),
            lambda t:t['entries'][0].update(problem='unsafe\nline'),
            lambda t:t['entries'][0].update(extra='unreviewed')):
            bad=copy.deepcopy(table);mutate(bad)
            with self.assertRaises(ValueError):Catalog(bad,sites)
        for mutate in (
            lambda t:t['sites'].pop(),
            lambda t:t['sites'][0].update(raw=999),
            lambda t:t['sites'][0].update(pc=t['sites'][1]['pc']),
            lambda t:t['sites'][0].update(page=True),
            lambda t:t.update(rom_pin='not a pin')):
            bad=copy.deepcopy(sites);mutate(bad)
            with self.assertRaises(ValueError):Catalog(table,bad)

    def test_unknown_and_stale(self):
        w=next(s for s in self.cat.sites if s['tag']=='SB_ERROR')
        obs=Observation(self.pin,w['page'],w['pc'],w['raw'],True,(8,0,0,3))
        self.assertEqual(self.cat.shell(obs).code,'BAS-008')
        for bad in (replace(obs,complete=False),replace(obs,raw=73),replace(obs,pc=obs.pc+1),
                    replace(obs,page=2),replace(obs,rom_pin='untrusted'),replace(obs,raw=True)):
            self.assertEqual(self.cat.shell(bad).kind,'unknown')
        for detail in ((1,0,0,3),(8,1,0,3),(8,0,1,3),(8,0,0,257),(8,0,0,-1),
                       (12,0,0,3),(65535,0,0,3),(8,0,0,'injected'),None):
            d=self.cat.shell(replace(obs,basic=detail))
            self.assertEqual(d.code,'SH-074')
            self.assertEqual(d.certainty,'uncertain')
            self.assertNotIn('injected',format_diagnostic(d,developer=True))
        good=self.cat.shell(obs); self.assertIn('line 3',format_diagnostic(good))
        self.assertNotIn('25009',format_diagnostic(good))
        self.assertIn('25009',format_diagnostic(good,developer=True))
        self.assertIn('not published',format_diagnostic(good))
        # A shell success cannot be advertised from a nonterminal RAM snapshot.
        ok=next(s for s in self.cat.sites if s['tag']=='SHELL_MOUNT_OK')
        self.assertEqual(self.cat.shell(Observation(self.pin,ok['page'],ok['pc'],6,False)).kind,'unknown')
        unknown=format_diagnostic(self.cat.lookup('x\x00password=y',-1,complete=True),developer=True)
        self.assertNotIn('password',unknown);self.assertIn('unknown',unknown.lower())

if __name__=='__main__':unittest.main()
