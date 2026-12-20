import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import promomap as p
DEMO=ROOT/'assets/demo'

class MapTests(unittest.TestCase):
    def setUp(self):
        self.m,self.sha=p.read_json(DEMO/'map.json');self.d,_=p.read_json(DEMO/'metrics.json')
        self.row=self.m['placements'][0];self.html=(DEMO/'en.html').read_text()
    def test_map(self): self.assertEqual(p.check_map(self.m),self.m)
    def test_audit_fixture(self): self.assertEqual(p.audit(self.m,self.sha,DEMO/'observations.json')['passed'],2)
    def test_inventory(self):
        r=p.inventory(self.m,self.sha);self.assertEqual((r['logical_placements'],r['localized_placements']), (1,2));self.assertIsNone(r['impressions'])
    def test_duplicate_slot(self):
        self.m['placements'].append(copy.deepcopy(self.row));self.assertRaises(ValueError,p.check_map,self.m)
    def test_mixed_localized(self):
        self.m['placements'][1]['product_id']='different';self.assertRaises(ValueError,p.check_map,self.m)
    def test_affiliate_not_house(self):
        self.row['relation']='affiliatePromotion';self.assertRaises(ValueError,p.check_map,self.m)
    def test_query(self):
        self.row['target_url']+='?visitor=123';self.assertRaises(ValueError,p.check_map,self.m)
    def test_sponsored_token(self):
        self.row['link_rel']=['unsponsored'];self.assertRaises(ValueError,p.check_map,self.m)
    def test_extra_private_field(self):
        self.row['private_approval']='test';self.assertRaises(ValueError,p.check_map,self.m)
    def test_naive_date(self):
        self.m['verified_at']='2026-12-20T00:00:00';self.assertRaises(ValueError,p.check_map,self.m)
    def test_html(self):self.assertEqual(p.inspect(self.html,self.row,'Advertisement'),[])
    def test_decorative_glyphs_only(self):
        for glyph in ('+', '−', '×', '/', '→'):
            with self.subTest(glyph=glyph):
                tag='b' if glyph=='/' else 'span'
                html=self.html.replace('Hide −',f'Hide <{tag} aria-hidden="true">{glyph}</{tag}>')
                self.assertEqual(p.inspect(html,self.row,'Advertisement'),[])
    def test_ornament_not_disclosure_text(self):
        html=self.html.replace('Hide −','Hide <span aria-hidden="true">→</span>')
        self.assertIn('disclosure or control mismatch',p.inspect(html,self.row,'→'))
    def test_hidden_label_or_control(self):
        for source in ('<summary','<span class="badge"','<a class="cta"','<details','<aside'):
            with self.subTest(source=source):
                html=self.html.replace(source,source+' aria-hidden="TRUE"')
                self.assertIn('hidden attribute',p.inspect(html,self.row,'Advertisement'))
    def test_hidden_ancestor(self):
        for attr in ('hidden','inert','aria-hidden="true"'):
            with self.subTest(attr=attr):
                html=self.html.replace('<article>',f'<article {attr}>')
                self.assertIn('hidden ancestor',p.inspect(html,self.row,'Advertisement'))
    def test_hidden_nested_and_focusable(self):
        for symbol in ('<span aria-hidden="true"><em>+</em></span>',
                       '<span aria-hidden="true" tabindex="0">−</span>',
                       '<b aria-hidden="true">Buy</b>', '<span hidden>×</span>'):
            with self.subTest(symbol=symbol):
                html=self.html.replace('Hide −','Hide '+symbol)
                self.assertTrue(p.inspect(html,self.row,'Advertisement'))
    def test_html_missing_sponsored(self): self.assertIn('missing rel=sponsored',p.inspect(self.html.replace('rel="sponsored"',''),self.row,'Advertisement'))
    def test_image_link_requires_rel(self):
        h=self.html.replace('</details>',f'<a href="{self.row["target_url"]}"><img src="image.jpg" alt="Tool"></a></details>')
        self.assertIn('missing rel=sponsored',p.inspect(h,self.row,'Advertisement'))
    def test_wrong_locale(self): self.assertIn('HTML locale mismatch',p.inspect(self.html.replace('lang="en"','lang="de"'),self.row,'Advertisement'))
    def test_canonical(self): self.assertIn('canonical mismatch',p.inspect(self.html.replace('rel="canonical"','rel="alternate"'),self.row,'Advertisement'))
    def test_disclosure(self): self.assertIn('disclosure or control mismatch',p.inspect(self.html.replace('From our own shop','Learn more'),self.row,'Advertisement'))
    def test_active_content(self): self.assertIn('active content in card',p.inspect(self.html.replace('</details>','<script>0</script></details>'),self.row,'Advertisement'))
    def test_unknown_aggregate(self):
        self.d['rows'][0]['product_id']='wrong';self.assertRaises(ValueError,p.measure,self.m,self.sha,self.d)
    def test_duplicate_aggregate(self):
        self.d['rows'].append(copy.deepcopy(self.d['rows'][0]));self.assertRaises(ValueError,p.measure,self.m,self.sha,self.d)
    def test_map_digest(self):
        self.d['map_sha256']='0'*64;self.assertRaises(ValueError,p.measure,self.m,self.sha,self.d)
    def test_null_not_zero(self):
        r=p.measure(self.m,self.sha,self.d);self.assertEqual(r['rows'][0]['click_events_per_100_impressions'],4);self.assertIsNone(r['rows'][1]['impressions']);self.assertEqual(r['coverage']['impressions']['known'],1)
    def test_missing_row(self):
        self.d['rows'].pop();r=p.measure(self.m,self.sha,self.d);self.assertFalse(r['rows'][1]['import_present']);self.assertIsNone(r['rows'][1]['clicks'])
    def test_no_ratio_without_cohort(self):
        self.d['basis']='aggregate_counts_only';self.assertIsNone(p.measure(self.m,self.sha,self.d)['rows'][0]['click_events_per_100_impressions'])
    def test_zero_denominator(self):
        self.d['rows'][0]['impressions']=0;self.assertIsNone(p.measure(self.m,self.sha,self.d)['rows'][0]['click_events_per_100_impressions'])
    def test_boolean_count(self):
        self.d['rows'][0]['clicks']=True;self.assertRaises(ValueError,p.measure,self.m,self.sha,self.d)
    def test_currency(self):
        self.d['rows'][0]['net_sales_minor']=5;self.assertRaises(ValueError,p.measure,self.m,self.sha,self.d)
    def test_no_attestation(self):
        self.d['window_membership_attested']=False;self.assertRaises(ValueError,p.measure,self.m,self.sha,self.d)
    def test_raw_identifier_rejected(self):
        self.d['rows'][0]['visitor_id']='example';self.assertRaises(ValueError,p.measure,self.m,self.sha,self.d)
    def test_duplicate_json_key(self):
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'bad.json';f.write_text('{"a":1,"a":2}');self.assertRaises(ValueError,p.read_json,f)
    def test_reversed_window(self):
        self.d['window_end']=self.d['window_start'];self.assertRaises(ValueError,p.measure,self.m,self.sha,self.d)

if __name__=='__main__':unittest.main()
