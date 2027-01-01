import importlib.util
import json
import os
import pathlib
import tempfile
import unittest
from decimal import Decimal
from datetime import datetime
ROOT=pathlib.Path(__file__).resolve().parents[1]
ROOT_SKILL=pathlib.Path(os.environ.get('BRIEF_SKILL_DIR', ROOT/'skills'/'us-stock-brief'))
def load(name):
    p=ROOT_SKILL/'scripts'/(name+'.py')
    if not p.exists(): return None
    spec=importlib.util.spec_from_file_location(name,p)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
M=load('weekly_movers')
G=load('fetch_grouped')
SESSIONS=['2026-12-28','2026-12-29','2026-12-30','2026-12-31']
BASE='2026-12-24'
URL='https://example.org/prices'
def payload(items, completeness='partial'):
    instruments=[]; bars=[]
    for i,(ticker,values,kind) in enumerate(items):
        iid='S'+str(i)
        instruments.append({'id':iid,'ticker':ticker,'type':kind,'exchange':'XNAS','identity_source_url':'https://example.org/identities'})
        for d,value in zip([BASE]+SESSIONS,values):
            if value is not None: bars.append({'id':iid,'date':d,'close':str(value),'basis':'split_adjusted_regular_close','currency':'USD','source_url':URL})
    return {'baseline':BASE,'sessions':SESSIONS,'coverage':{'scope':'test fixture','level':completeness,'source_url':'https://example.org/coverage'},'instruments':instruments,'bars':bars}

class MoversTests(unittest.TestCase):
    def setUp(self): self.assertIsNotNone(M,'movers script missing')
    def test_period_new_year(self):
        w=M.week_bounds('2027-01-03T09:00:00+08:00')
        self.assertEqual(w['this_week_start_et'],'2026-12-28')
        self.assertEqual(w['this_week_end_et'],'2027-01-01')
        self.assertEqual(w['next_week_start_et'],'2027-01-04')
        self.assertEqual(w['next_week_end_et'],'2027-01-08')
    def test_strict_thresholds_exact(self):
        p=payload([('EXACT',[100,120,120,130,130],'common'),('OVER',[100,120.01,130,131,131],'common'),('DOWN',[100,79.99,78,69.99,69.99],'adr'),('FUND',[100,200,200,200,200],'etf')])
        r=M.scan(p)
        self.assertEqual({x['ticker'] for x in r['rows']},{'OVER','DOWN'})
        self.assertEqual(r['rows'][0]['ticker'],'OVER')
        self.assertEqual(r['coverage']['excluded_instruments'],1)
    def test_round_trip_mover_and_missing(self):
        r=M.scan(payload([('REV',[100,130,90,100,100],'common'),('GAP',[100,None,140,140,140],'common'),('IPO',[None,100,130,130,130],'common')]))
        rows={x['ticker']:x for x in r['rows']}
        self.assertEqual(rows['REV']['daily_up']['date'],SESSIONS[0])
        self.assertEqual(rows['REV']['daily_down']['date'],SESSIONS[1])
        self.assertEqual(Decimal(rows['REV']['weekly_return_pct']),Decimal(0))
        self.assertIsNone(rows['GAP']['daily_up'])
        self.assertEqual(Decimal(rows['GAP']['weekly_return_pct']),Decimal(40))
        self.assertIsNone(rows['IPO']['weekly_return_pct'])
        self.assertEqual(rows['IPO']['daily_up']['date'],SESSIONS[1])
        self.assertEqual(r['coverage']['complete_price_series'],1)
        self.assertEqual(r['coverage']['incomplete_price_series'],2)
        self.assertEqual(r['coverage']['level'],'partial')
    def test_compound_not_sum(self):
        r=M.scan(payload([('COMPOUND',[100,120,144,144,144],'common')]))
        self.assertEqual(Decimal(r['rows'][0]['weekly_return_pct']),Decimal(44))
        self.assertIsNone(r['rows'][0]['daily_up'])
    def test_invalid_data_fail_closed(self):
        p=payload([('BAD',[100,150,100,100,100],'common')])
        with self.assertRaises(ValueError): M.scan({**p,'bars':p['bars']+[{**p['bars'][0],'close':'99'}]})
        with self.assertRaises(ValueError): M.scan({**p,'bars':[{**p['bars'][0],'close':'0'}]+p['bars'][1:]})
        with self.assertRaises(ValueError): M.scan({**p,'bars':[{**p['bars'][0],'basis':'unadjusted'}]+p['bars'][1:]})
        with self.assertRaises(ValueError): M.scan({**p,'bars':[{**p['bars'][0],'date':'2027-01-01'}]+p['bars'][1:]})
    def test_coverage_not_claimed(self):
        p=payload([('MISS',[100,120,None,130,140],'common')],'full_universe')
        self.assertEqual(M.scan(p)['coverage']['level'],'partial')
    def test_negative_threshold_not_round(self):
        r=M.scan(payload([('EXACT',[100,80,80,70,70],'common'),('THRESH',[100,79.999,75,70,70],'common')]))
        self.assertEqual([x['ticker'] for x in r['rows']],['THRESH'])
class GroupedTests(unittest.TestCase):
    def setUp(self): self.assertIsNotNone(G,'grouped adapter missing')
    def test_payload_date_and_count(self):
        stamp=int(datetime.fromisoformat('2026-12-31T20:00:00-05:00').timestamp()*1000)
        p={'status':'OK','adjusted':True,'resultsCount':1,'results':[{'T':'ABCD','c':10,'t':stamp}]}
        self.assertEqual(G.validate_payload(p,'2026-12-31')[0]['ticker'],'ABCD')
        for invalid in ({**p,'adjusted':False},{**p,'resultsCount':2},{**p,'status':'ERROR'},{**p,'results':[{'T':'ABCD','c':10,'t':0}]}):
            with self.assertRaises(ValueError): G.validate_payload(invalid,'2026-12-31')
    def test_missing_key_no_network(self):
        from unittest.mock import patch
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaises(ValueError): G.get_api_key()
if __name__=='__main__': unittest.main()
