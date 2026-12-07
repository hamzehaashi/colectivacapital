import io, json
from pathlib import Path
import pytest
from openpyxl import load_workbook
from pydantic import ValidationError
from engine.model import *
from engine.loaders import load_import
from exports.documents import partnership_pdf
from exports.workbook import workbook

@pytest.fixture(params=[3,5])
def case(request):return sample(request.param)

def test_sample_capacity(case):
    c=compare(case)
    assert c['pool']['capacity']['requested']==(23 if len(case.members)==3 else 33)
    assert c['pool']['capacity']['available']==60
    assert c['pool']['capacity']['unused']==(37 if len(case.members)==3 else 27)
    assert c['pool']['capacity']['collisions']

def test_monthly_member_one(case):
    x=independent_pnl(case.members[0])
    assert x['revenue']==5484
    assert (x['rent'],x['admin'],x['dep'])==(1600,325,25)
    assert x['cost']==2421.52
    assert x['net']==3062.48

def test_pool(case):
    x=pooled_pnl(case.members,case.shared)
    assert x['fixed']==3818.75 and x['sublet']==0

@pytest.mark.parametrize('rule',RULES)
def test_allocations_reconcile(case,rule):
    co=compare(case); r=co['rules'][rule]['rows']
    assert sum(v['share'] for v in r)==pytest.approx(1)
    assert money(sum(v['part'] for v in r))==co['pool']['pool']
    assert [money(v['cost']+v['saving']) for v in r]==[v['ind_cost'] for v in r]

def test_blend_known_vector():
    u=weights([10,20,30]); w=[.4/3+.6*v for v in u]
    assert split(3000,w)==[700,1000,1300]
    assert split(3000,u)==[500,1000,1500]

@pytest.mark.parametrize('total',[.01,.02,.03,9.99,-32.09,4730.44])
def test_rounded_pool_totals(total):
    assert money(sum(split(total,[.2,.2,.2,.2,.2])))==total

def test_zero_basis():
    assert weights([0,0,0])==pytest.approx([1/3]*3)

def test_nonpositive_unit_margin():
    m=Member(instructor_id='A',display_name='A',price_per_class=0)
    assert independent_pnl(m)['break_even'] is None

def test_negative_save_flag(case):
    s=case.shared.model_copy(update={'shared_lease_monthly':100000})
    r=compare(Scenario(members=case.members,shared=s))['rules']['equal']['checks']
    assert r['all_better'] is False and r['affordability_flags']==len(case.members)

def test_sublet_limited_to_capacity(case):
    s=case.shared.model_copy(update={'sublet_hours_per_week':80,'sublet_rate':35})
    cp=pooled_pnl(case.members,s)
    assert cp['capacity']['sublet']==cp['capacity']['unused']
    assert cp['sublet']>0

def test_overcapacity_no_sublet(case):
    c=pooled_pnl(case.members,case.shared.model_copy(update={'available_space_hours_per_week':3,'sublet_hours_per_week':2}))
    assert c['capacity']['unused']<0 and c['sublet']==0

def test_contributions_waterfall(case):
    e=equity_waterfall(case)
    assert e['contrib'][0]==2150 and sum(e['capital_weights'])==pytest.approx(1)
    assert money(sum(e['patronage'])+e['reserve_add']+e['retained']+sum(e['capital_return']))==e['surplus']
    assert e['reserve_add']<=e['reserve_target']

def test_reserve_target_is_cap(case):
    e=equity_waterfall(case,reserve=1_000_000)
    assert e['reserve_add']==0

def test_stress_has_expected_directions(case):
    t=stress_tests(case); base=t['base']['timeline'][0]; rent=t['rent']['timeline'][0]; dip=t['attendance']['timeline'][0]
    assert sum(rent['net'])<sum(base['net'])
    assert sum(dip['net'])<sum(base['net'])
    assert t['cancel']['timeline'][0]['net'][0]<base['net'][0]
    assert t['cancel']['timeline'][2]['net'][0]==base['net'][0]

def test_exit_recomputes_and_repays(case):
    st=stress_tests(case,exit_month=6,repay_months=12)['exit']
    assert st['timeline'][4]['net'][0] is not None and st['timeline'][5]['net'][0] is None
    assert money(sum(t['payment'] for t in st['timeline']))==2150
    assert st['timeline'][5]['cost'][1] > st['timeline'][4]['cost'][1]

@pytest.mark.parametrize('structure',MODELS)
def test_forecast_years_and_sum(case,structure):
    p=forecast(case,structure)
    assert len(p['rows'])==case.shared.forecast_years
    assert p['rows'][0]['setup']==p['upfront'] and p['rows'][1]['setup']==0
    assert p['rows'][4]['replacement']>0
    assert money(sum(p['member_npv']))==pytest.approx(p['npv'],abs=.03)
    assert p['cumulative']==money(sum(y['saving'] for y in p['rows'])-p['upfront'])

def test_discount_payback():
    assert npv_payback([1200]*3,600,0)==(3000,6)
    assert npv_payback([-50]*3,600,8)[1] is None

def test_roundtrip(case):
    assert from_snapshot(snapshot(case))==case
    assert load_import(workbook(case),'scenario.xlsx',case.shared)==case

def test_rejects_bad_settings(case):
    with pytest.raises(ValidationError): Shared(forecast_years=8)
    with pytest.raises(ValidationError): Scenario(members=[case.members[0]]*2)
    with pytest.raises(ValidationError): Member(instructor_id='A',display_name='A',availability_grid='Monday after breakfast')

def test_input_sources(case):
    d=Path(__file__).resolve().parents[1]/'data'
    n=len(case.members)
    assert load_import((d/f'sample_{n}_instructors.csv').read_bytes(),'in.csv',case.shared)==case
    assert load_import((d/'ColectivaCapital_Input_Templates.xlsx').read_bytes(),'starter.xlsx',case.shared)==sample(3)
    with pytest.raises(ValueError): load_import(b'instructor_id,display_name','empty.csv',case.shared)
    with pytest.raises(ValueError): load_import(b'not an excel file','dummy.xlsx',case.shared)

def test_exports(case):
    b=workbook(case)
    w=load_workbook(io.BytesIO(b),data_only=True)
    c=compare(case); p=forecast(case,'llc')
    assert w['Dashboard']['D8'].value==pytest.approx(sum(r['saving'] for r in c['rules']['hybrid']['rows']))
    assert w['Model Summary']['D5'].value==p['npv']
    assert w['Model Summary']['E5'].value==p['payback']
    assert all(w['Dashboard'][f'I{i}'].value==0 for i in range(4,9))
    assert partnership_pdf(case).startswith(b'%PDF')

def test_formula_safety():
    case=sample(3)
    names=['=1+1','+2+2','@test']
    members=[m.model_copy(update={'display_name':n}) for m,n in zip(case.members,names)]
    w=load_workbook(io.BytesIO(workbook(Scenario(members=members,shared=case.shared))))
    assert all(w['Instructors'][f'B{i}'].data_type=='s' for i in range(4,7))
    assert w['Monthly']['D4'].data_type=='f'

