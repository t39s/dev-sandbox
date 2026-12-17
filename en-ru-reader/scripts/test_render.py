import copy
import tempfile
import unittest
from pathlib import Path
from render import render

class TestRender(unittest.TestCase):
    def setUp(self):
        self.base=Path(tempfile.mkdtemp()); self.addCleanup(lambda: self.base.rmdir())
        self.data={'title':'Example','source_url':'https://example.org','blocks':[{'kind':'reading','source_en':'A model works. It is tested.','fragments':[{'start':0,'end':14,'ru':'Модель работает.'},{'start':14,'end':28,'ru':'Она проходит проверку.'}]}]}
    def test_native(self):
        h=render(self.data,self.base); self.assertEqual(h.count('<details class="fragment"'),2); self.assertEqual(h.count('<summary>'),2); self.assertIn('font:19px/1.48',h); self.assertIn('A model works.</div>',h); self.assertIn('It is tested.</div>',h); self.assertNotIn('<details open',h)
    def test_gap(self):
        self.data['blocks'][0]['fragments'][1]['start']=15
        with self.assertRaises(ValueError):render(self.data,self.base)
    def test_truncation(self):
        self.data['blocks'][0]['fragments'].pop()
        with self.assertRaises(ValueError):render(self.data,self.base)
    def test_overlap(self):
        self.data['blocks'][0]['fragments'][1]['start']=13
        with self.assertRaises(ValueError):render(self.data,self.base)
    def test_injection(self):
        self.data['blocks'][0]['fragments'][0]['ru']='<script>alert(1)</script>{{TITLE}}'
        h=render(self.data,self.base); self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;{{TITLE}}',h); self.assertNotIn('<script>alert(1)',h)
    def test_bad_url(self):
        self.data['source_url']='javascript:alert(1)'
        with self.assertRaises(ValueError):render(self.data,self.base)
    def test_link(self):
        self.data['blocks'][0]['links']=[{'start':2,'end':7,'url':'https://example.org/model'}]
        self.assertIn('>model</a> works.',render(self.data,self.base))
    def test_cross_link(self):
        self.data['blocks'][0]['links']=[{'start':2,'end':16,'url':'https://example.org/model'}]
        with self.assertRaises(ValueError):render(self.data,self.base)
    def test_path_escape(self):
        self.data['blocks'].append({'kind':'media','image':'../outside.png'})
        with self.assertRaises(ValueError):render(self.data,self.base)
    def test_unknown_type(self):
        self.data['blocks'].append({'kind':'table'})
        with self.assertRaises(ValueError):render(self.data,self.base)
if __name__=='__main__': unittest.main()
