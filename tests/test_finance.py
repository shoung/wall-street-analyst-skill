import importlib.util
import json
import pathlib
import os
import subprocess
import sys
import unittest
from datetime import date
ROOT = pathlib.Path(__file__).resolve().parents[1]
S = pathlib.Path(os.environ['SKILL_DIR']) / 'scripts' if 'SKILL_DIR' in os.environ else ROOT / 'skills' / 'wall-street-analyst' / 'scripts'
def load(name):
    p = S / (name + '.py')
    if not p.exists(): return None
    spec = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
M = load('market_data'); F = load('finance_checks')
class MarketTests(unittest.TestCase):
    def setUp(self): self.assertIsNotNone(M, 'official-source adapter missing')
    def test_endpoints(self):
        self.assertEqual(M.endpoint('TWSE','revenue','2330'), 'https://openapi.twse.com.tw/v1/opendata/t187ap05_L')
        self.assertEqual(M.endpoint('TPEX','revenue','6488'), 'https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap05_O')
        self.assertEqual(M.endpoint('TWSE','income','2330'), 'https://openapi.twse.com.tw/v1/opendata/t187ap06_L_ci')
        self.assertEqual(M.endpoint('TPEX','balance','6488'), 'https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap07_O_ci')
        self.assertEqual(M.endpoint('SEC','facts','320193'), 'https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json')
        with self.assertRaises(ValueError): M.endpoint('SEC','facts','../bad')
        with self.assertRaises(ValueError): M.endpoint('TWSE','bogus','2330')
    def test_exact_rows_not_fuzzy_or_zero(self):
        rows = [{'公司代號':'2330','v':'0'},{'公司代號':'23300','v':'8'},{'公司代號':'2317','v':'20'}]
        self.assertEqual(M.select_rows(rows,'TWSE','revenue','2330'),[rows[0]])
        self.assertEqual(M.select_rows(rows,'TWSE','revenue','9999'),[])
        otc=[{'SecuritiesCompanyCode':'6488','CompanyName':'Example'}]
        self.assertEqual(M.select_rows(otc,'TPEX','company','6488'),otc)
        with self.assertRaises(ValueError): M.select_rows([{'wrong':'2330'}],'TWSE','revenue','2330')
    def test_roc_date_and_stale(self):
        self.assertEqual(M.roc_date('1151231'),'2026-12-31')
        self.assertIsNone(M.roc_date('1150230'))
        M.validate_as_of('TWSE','revenue','2027-01-01',date(2027,1,1))
        with self.assertRaises(ValueError): M.validate_as_of('TWSE','revenue','2026-01-01',date(2027,1,1))
        with self.assertRaises(ValueError): M.validate_as_of('SEC','facts','2027-01-02',date(2027,1,1))
    def test_point_in_time_and_conflict(self):
        old={'start':'2025-01-01','end':'2025-12-31','filed':'2026-02-01','val':100,'accn':'0000320193-26-000001','form':'10-K'}
        revised={**old,'filed':'2026-06-01','val':90,'accn':'0000320193-26-000002'}
        quarter={**old,'start':'2025-10-01','val':30}
        facts={'cik':320193,'facts':{'us-gaap':{'Revenue':{'units':{'USD':[old,revised,quarter]}}}}}
        p=M.filter_facts(facts,'2026-03-01')
        self.assertEqual(M.select_fact(p,'us-gaap','Revenue','USD','2025-01-01','2025-12-31','2026-03-01')['value'],100)
        self.assertEqual(M.select_fact(facts,'us-gaap','Revenue','USD','2025-01-01','2025-12-31','2026-07-01')['value'],90)
        self.assertEqual(M.select_fact(facts,'us-gaap','Revenue','EUR','2025-01-01','2025-12-31','2026-07-01')['status'],'missing')
        facts['facts']['us-gaap']['Revenue']['units']['USD'].append({**revised,'val':91})
        self.assertEqual(M.select_fact(facts,'us-gaap','Revenue','USD','2025-01-01','2025-12-31','2026-07-01')['status'],'conflict')
class FinanceTests(unittest.TestCase):
    def setUp(self): self.assertIsNotNone(F, 'financial checks missing')
    def test_dcf(self):
        inp={'fcff':[100],'wacc':.1,'g':.02,'cash':20,'debt':30,'other_adjustments':0,'diluted_shares':10}
        out=F.dcf(inp)
        self.assertAlmostEqual(out['enterprise_value'], (100+102/.08)/1.1)
        self.assertAlmostEqual(out['equity_per_share'], ((100+102/.08)/1.1-10)/10)
        for invalid in ({**inp,'wacc':.02},{**inp,'diluted_shares':0},{**inp,'fcff':[None]},{**inp,'g':float('nan')}):
            with self.assertRaises(ValueError): F.dcf(invalid)
    def test_reconcile(self):
        ok={'assets':100,'liabilities':60,'equity':40,'cash_open':10,'cfo':5,'cfi':-3,'cff':-1,'fx':0,'cash_close':11,'balance_sheet_cash':11,'tolerance':.001}
        self.assertTrue(F.reconcile(ok)['pass'])
        self.assertFalse(F.reconcile({**ok,'cash_close':12})['pass'])
        with self.assertRaises(ValueError): F.reconcile({**ok,'assets':None})
    def test_ledger(self):
        item={'metric':'revenue','issuer':'example','security':'EXAMPLE','currency':'USD','period_start':'2025-01-01','period_end':'2025-12-31','available_date':'2026-02-01','source_url':'https://www.sec.gov/example','unit':'USD','value':100,'status':'verified','as_of':'2026-03-01'}
        self.assertEqual(F.validate_ledger([item],'2026-03-01'),[])
        self.assertTrue(F.validate_ledger([item,{**item,'value':999}],'2026-03-01'))
        self.assertTrue(F.validate_ledger([{**item,'available_date':'2026-04-01'}],'2026-03-01'))
        self.assertTrue(F.validate_ledger([{**item,'value':0,'status':'missing'}],'2026-03-01'))
        self.assertEqual(F.validate_ledger([{**item,'status':'missing','value':None,'available_date':None,'source_url':None}],'2026-03-01'),[])
if __name__=='__main__': unittest.main()
