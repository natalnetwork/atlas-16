"""Atlas16 visible branding, preserving base OS version and technical provenance."""
from prepare_atlas_boot import branding_files
old={
 '/etc/issue':b'Welcome to MiSTer (www.MiSTerFPGA.org)\n',
 '/etc/hosts':b'127.0.0.1\tlocalhost\n127.0.1.1\tMiSTer\n',
 '/usr/lib/os-release':b'NAME=Buildroot\nVERSION=-gba2b19c\nID=buildroot\nVERSION_ID=2021.02.4\nPRETTY_NAME="Buildroot 2021.02.4"\n',
 '/etc/hostname':b'atlas16\n',
}
expected=branding_files(old)
assert expected['/etc/issue']==b'Welcome to Atlas16\n'
assert expected['/etc/hosts']==b'127.0.0.1\tlocalhost\n127.0.1.1\tatlas16\n'
assert expected['/etc/hostname']==b'atlas16\n'
assert b'NAME="Atlas16 HPS"' in expected['/usr/lib/os-release']
assert b'ID=atlas16' in expected['/usr/lib/os-release']
assert b'ID_LIKE=buildroot' in expected['/usr/lib/os-release']
assert b'VERSION_ID=2021.02.4' in expected['/usr/lib/os-release']
assert b'PRETTY_NAME="Atlas16 HPS (Buildroot 2021.02.4)"' in expected['/usr/lib/os-release']
assert branding_files(expected)==expected
for bad in ({**old,'/etc/hosts':b'unknown hosts file\n'}, {**old,'/usr/lib/os-release':b'ID=unknown\n'}):
    try:branding_files(bad)
    except ValueError:pass
    else:raise AssertionError('unexpected base image accepted')
print('PASS Atlas16 banner, DNS hostname alias, OS display branding, base version and idempotence')
