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

class ProfitGateTests(unittest.TestCase):
    def test_ttm_positive_only(self):
        p=payload([(t,[100,140,140,140,140],'common') for t in ('POS','ZERO','NEG','MISSING','FUTURE','STALE','ADJUSTED','BASIC')])
        p['as_of']='2027-01-03T09:00:00+08:00'
        eps=lambda value,**kw: {'value':value,'period_end':'2026-09-30','published_at':'2026-11-05T16:05:00-05:00','basis':'reported_diluted_ttm','currency':'USD','source_url':'https://example.org/filing',**kw}
        p['instruments'][0]['eps_ttm']=eps('0.01')
        p['instruments'][0]['pe_ttm']={'value':'14000','date':SESSIONS[-1],'basis':'trailing_reported_diluted','source_url':URL}
        p['instruments'][1]['eps_ttm']=eps('0')
        p['instruments'][2]['eps_ttm']=eps('-0.01')
        p['instruments'][4]['eps_ttm']=eps('9',published_at='2027-01-03T09:01:00+08:00')
        p['instruments'][5]['eps_ttm']=eps('9',period_end='2025-09-30')
        p['instruments'][6]['eps_ttm']=eps('9',basis='adjusted_diluted_ttm')
        p['instruments'][7]['eps_ttm']=eps('9',basis='reported_basic_ttm')
        r=M.publishable(p)
        self.assertEqual([x['ticker'] for x in r['rows']],['POS'])
        self.assertEqual(r['rows'][0]['eps_ttm']['value'],'0.01')
        self.assertEqual(r['profitability']['nonpositive'],2)
        self.assertEqual(r['profitability']['unverified'],5)
    def test_missing_period_or_invalid_profit(self):
        p=payload([('UNVER',[100,140,140,140,140],'unverified'),('NAN',[100,140,140,140,140],'common')])
        p['as_of']='2027-01-03T09:00:00+08:00'
        eps={'value':'5','period_end':'2026-09-30','published_at':'2026-11-05T16:05:00-05:00','basis':'reported_diluted_ttm','currency':'USD','source_url':'https://example.org/filing'}
        p['instruments'][0]['eps_ttm']=eps
        p['instruments'][1]['eps_ttm']={**eps,'value':'NaN'}
        r=M.publishable(p)
        self.assertEqual(r['rows'],[])
        self.assertEqual(r['profitability']['unverified'],2)

    def test_valid_positive_trailing_pe(self):
        p=payload([(t,[100,140,140,140,140],'common') for t in ('VALID','MISSING','ZERO','NEG','INF','FORWARD','STALE')])
        p['as_of']='2027-01-03T09:00:00+08:00'
        eps={'value':'4','period_end':'2026-09-30','published_at':'2026-11-05T16:05:00-05:00','basis':'reported_diluted_ttm','currency':'USD','source_url':'https://example.org/filing'}
        pe={'value':'35','date':SESSIONS[-1],'basis':'trailing_reported_diluted','source_url':URL}
        for i in p['instruments']: i['eps_ttm']=eps
        for ix,override in [(0,{}),(2,{'value':'0'}),(3,{'value':'-35'}),(4,{'value':'Infinity'}),(5,{'basis':'forward'}),(6,{'date':BASE})]:
            p['instruments'][ix]['pe_ttm']={**pe,**override}
        r=M.publishable(p)
        self.assertEqual([x['ticker'] for x in r['rows']],['VALID'])
        self.assertEqual(r['rows'][0]['pe_ttm']['value'],'35')
        self.assertEqual(r['profitability']['invalid_or_unverified_pe'],6)

if __name__=='__main__': unittest.main()
