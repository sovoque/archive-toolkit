import os
import tempfile
import unittest
from pathlib import Path
from archive import inventory,duplicates,compare

class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def put(self,name,data):
        p=self.root/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
        return p

    def test_duplicates(self):
        self.put('a.JPG',b'one');self.put('sub/b.raf',b'one');self.put('c.jpg',b'two')
        self.assertEqual(duplicates(inventory(self.root))[0]['paths'],['a.JPG','sub/b.raf'])

    def test_changed_and_removed(self):
        self.put('a.jpg',b'one');self.put('b.jpg',b'two')
        old=inventory(self.root)
        self.put('a.jpg',b'new');(self.root/'b.jpg').unlink();self.put('c.jpg',b'new')
        self.assertEqual(compare(old,inventory(self.root)),{'added':['c.jpg'],'missing':['b.jpg'],'changed':['a.jpg'],'complete':True})

    def test_ignores_nonphotos_and_symlinks(self):
        self.put('real.jpg',b'one');self.put('ignore.txt',b'two')
        (self.root/'alias.jpg').symlink_to(self.root/'real.jpg')
        (self.root/'loop').symlink_to(self.root,target_is_directory=True)
        self.assertEqual([x['path'] for x in inventory(self.root)['files']],['real.jpg'])

    def test_deterministic(self):
        self.put('b.jpg',b'b');self.put('a.jpg',b'a')
        self.assertEqual(inventory(self.root),inventory(self.root))

    def test_invalid_root(self):
        with self.assertRaises(ValueError): inventory(self.root/'missing')

    def test_incomplete_diff(self):
        old={'files':[],'errors':[{'path':'x','error':'OSError'}]}
        self.assertFalse(compare(old,inventory(self.root))['complete'])

    @unittest.skipUnless(hasattr(os,'mkfifo'),'FIFO unsupported')
    def test_special_file(self):
        os.mkfifo(self.root/'pipe.jpg')
        self.assertEqual(len(inventory(self.root)['errors']),1)
