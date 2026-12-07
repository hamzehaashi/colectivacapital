"""ColectivaCapital financial engine. No UI, uploads, or persistent state."""
import csv, json, math, re, io
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import Literal, Annotated

BASE=Path(__file__).resolve().parent.parent
N=Annotated[float,Field(ge=0,le=100_000_000,allow_inf_nan=False)]
P=Annotated[float,Field(ge=0,le=100,allow_inf_nan=False)]
W=52/12
RULES=('equal','usage','revenue','attendance','hybrid')
MODELS=('informal','llc','coop')

class Inputs(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
class Member(Inputs):
    instructor_id:str=Field(min_length=1,max_length=35)
    display_name:str=Field(min_length=1,max_length=45)
    discipline:str=Field(default='',max_length=65)
    classes_per_week:N=8
    avg_attendance:N=9
    price_per_class:N=18
    weeks_per_year:float=Field(default=48,ge=0,le=52)
    other_monthly_income:N=300
    space_hours_per_week:float=Field(default=10,ge=0,le=168)
    current_space_cost_per_hour:N=40
    insurance_monthly:N=25
    software_monthly:N=30
    marketing_monthly:N=60
    equipment_value:N=900
    equipment_life_months:float=Field(default=36,ge=1,le=600)
    per_class_variable_cost:N=6
    per_student_variable_cost:N=0
    payment_fee_pct:P=3
    admin_hours_per_week:float=Field(default=3,ge=0,le=168)
    admin_hourly_value:N=25
    target_monthly_net_income:N=1800
    available_capital:N=1500
    in_kind_equipment_value:N=500
    sweat_equity_hours_per_month:float=Field(default=6,ge=0,le=744)
    availability_grid:str=Field(default='',max_length=300)
    risk_tolerance:Literal['low','medium','high']='medium'

    @model_validator(mode='after')
    def validate_availability(self):
        slots(self.availability_grid)
        return self

class Shared(Inputs):
    shared_lease_monthly:N=2600
    square_feet:N=1200
    utilities_monthly:N=350
    buildout_setup_cost:N=4000
    shared_insurance_monthly:N=90
    shared_software_monthly:N=60
    shared_marketing_monthly:N=250
    shared_admin_monthly:N=200
    events_budget_monthly:N=150
    available_space_hours_per_week:float=Field(default=60,ge=0,le=168)
    reserve_target_months:float=Field(default=3,ge=0,le=36)
    reserve_set_aside_pct:P=15
    allocation_rule:Literal['equal','usage','revenue','attendance','hybrid']='hybrid'
    hybrid_base_weight:float=Field(default=.40,ge=0,le=1)
    patronage_basis:Literal['hours','classes','revenue']='hours'
    business_model:Literal['informal','llc','coop']='llc'
    forecast_years:int=Field(default=5,ge=3,le=5)
    rent_escalator_pct:float=Field(default=3,ge=-50,le=100)
    attendance_growth_pct:float=Field(default=5,ge=-50,le=100)
    price_growth_pct:float=Field(default=2,ge=-50,le=100)
    cost_inflation_pct:float=Field(default=3,ge=-50,le=100)
    discount_rate_pct:P=8
    shared_equipment_cost:N=2500
    shared_equipment_life_months:float=Field(default=48,ge=1,le=600)
    sublet_hours_per_week:float=Field(default=0,ge=0,le=168)
    sublet_rate:N=35
    retained_admin_pct:P=25
    retained_insurance_pct:P=0
    retained_equipment_pct:P=0
    retained_marketing_pct:P=0
    retained_software_pct:P=0
    use_gap_threshold_pct:P=15
    affordability_threshold_pct:P=40
    opening_reserve:N=0
    sweat_equity_rate:N=25
    capital_return_pct:P=0
    patronage_payout_pct:P=85
    revenue_mode:Literal['individual','pooled']='individual'
    informal_setup:N=250
    informal_admin_monthly:N=50
    llc_setup:N=1000
    llc_admin_monthly:N=150
    coop_setup:N=2000
    coop_admin_monthly:N=225
    equipment_cycle_years:int=Field(default=4,ge=1,le=15)

class Scenario(Inputs):
    members:list[Member]=Field(min_length=2,max_length=12)
    shared:Shared=Field(default_factory=Shared)
    @model_validator(mode='after')
    def unique(self):
        ids=[m.instructor_id.casefold() for m in self.members]
        if len(set(ids))!=len(ids): raise ValueError('duplicate_id')
        return self

def money(x):
    return float(Decimal(str(x)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))

def weights(values):
    total=sum(values)
    return [v/total for v in values] if total>0 else [1/len(values)]*len(values)

def split(total,shares):
    out=[]; prev=0; cum=0
    for i,p in enumerate(shares):
        cum+=p; end=money(total*(cum if i<len(shares)-1 else 1))
        out.append(money(end-prev)); prev=end
    return out

def ratio(a,b): return a/b if b>0 else None

def independent_pnl(m, attendance_factor=1, class_factor=1, price_factor=1, inflation=1):
    c=m.classes_per_week*m.weeks_per_year/12*class_factor
    a=m.avg_attendance*attendance_factor
    price=m.price_per_class*price_factor
    other=m.other_monthly_income
    rev=money(c*a*price+other)
    rent=money(m.current_space_cost_per_hour*m.space_hours_per_week*m.weeks_per_year/12*inflation)
    admin=money(m.admin_hours_per_week*m.admin_hourly_value*W*inflation)
    dep=money(m.equipment_value/m.equipment_life_months*inflation)
    insurance=money(m.insurance_monthly*inflation)
    software=money(m.software_monthly*inflation)
    marketing=money(m.marketing_monthly*inflation)
    fixed=money(rent+admin+dep+insurance+software+marketing)
    cc=m.per_class_variable_cost*inflation; sc=m.per_student_variable_cost*inflation; fee=m.payment_fee_pct/100
    variable=money(c*(cc+a*sc)+rev*fee)
    cost=money(fixed+variable)
    margin=c*(price*(1-fee)-sc)
    be=math.ceil(max(0,(fixed+c*cc-other*(1-fee))/margin)-1e-10) if margin>0 else None
    return dict(classes=c,attendance=c*a,price=price,revenue=rev,rent=rent,admin=admin,dep=dep,insurance=insurance,software=software,marketing=marketing,fixed=fixed,variable=variable,cost=cost,net=money(rev-cost),break_even=be,cc=cc,sc=sc,fee=fee,other=other)

def slots(grid):
    days={v.lower():i for i,v in enumerate(['Mon','Tue','Wed','Thu','Fri','Sat','Sun'])}
    if not grid.strip(): return []
    out=[]
    for entry in grid.split(';'):
        val=re.fullmatch(r'\s*([A-Za-z]{3})\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\s*-\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\s*',entry,re.I)
        if not val: raise ValueError('availability_format')
        day,h,a,p,k,b,q=val.groups()
        if day.lower() not in days: raise ValueError('availability_format')
        def minute(h,m,p):
            h=int(h); m=int(m or 0)
            if m>59 or (p and not 1<=h<=12) or (not p and (h>24 or h==24 and m)): raise ValueError('availability_format')
            return ((h%12+12*(p.lower()=='pm')) if p else h)*60+m
        lo=minute(h,a,p or q); hi=minute(k,b,q or p)
        if lo>=hi and not p and q:
            lo=minute(h,a,'am' if q.lower()=='pm' else 'pm')
        if lo>=hi: raise ValueError('availability_format')
        out.append((days[day.lower()],lo,hi))
    return out

def capacity_check(members,s):
    hours=sum(m.space_hours_per_week for m in members)
    left=s.available_space_hours_per_week-hours
    sublet=min(s.sublet_hours_per_week,max(left,0))
    rows=[]
    for i,ma in enumerate(members):
        for mb in members[i+1:]:
            for d,a,b in slots(ma.availability_grid):
                for e,c,f in slots(mb.availability_grid):
                    if d==e and max(a,c)<min(b,f): rows.append((ma.display_name,mb.display_name,d,max(a,c),min(b,f)))
    return dict(requested=hours,available=s.available_space_hours_per_week,unused=left,sublet=sublet,collisions=rows,missing=sum(not m.availability_grid for m in members))

def pooled_pnl(members,s, rent_factor=1, inflation=1, economic=True):
    cap=capacity_check(members,s)
    rental=s.shared_lease_monthly*rent_factor
    common=sum(getattr(s,k) for k in ['utilities_monthly','shared_insurance_monthly','shared_software_monthly','shared_marketing_monthly','shared_admin_monthly','events_budget_monthly'])*inflation
    depreciation=s.shared_equipment_cost/s.shared_equipment_life_months*inflation if economic else 0
    amort=s.buildout_setup_cost/(12*s.forecast_years) if economic else 0
    fixed=money(rental+common+depreciation+amort)
    sublet=money(cap['sublet']*s.sublet_rate*W)
    return dict(fixed=fixed,sublet=sublet,pool=money(fixed-sublet),capacity=cap,lease=rental,common=common,dep=depreciation,amort=amort)

def allocate(members,ind,s,rule):
    n=len(members)
    equal=[1/n]*n; usage=weights([m.space_hours_per_week for m in members])
    if rule=='equal': return equal
    if rule=='usage': return usage
    if rule=='revenue': return weights([p['revenue'] for p in ind])
    if rule=='attendance': return weights([p['attendance'] for p in ind])
    return [s.hybrid_base_weight/n+(1-s.hybrid_base_weight)*u for u in usage]

def retained(i,s, cash=False):
    return money(i['variable']+i['admin']*s.retained_admin_pct/100+i['insurance']*s.retained_insurance_pct/100+i['software']*s.retained_software_pct/100+i['marketing']*s.retained_marketing_pct/100+(0 if cash else i['dep']*s.retained_equipment_pct/100))

def fairness_checks(rows,s):
    vals=[r['saving_pct'] for r in rows if r['saving_pct'] is not None]
    return dict(all_better=all(r['saving']>0 for r in rows),spread=max(vals)-min(vals) if vals else None,
                use_flags=sum(r['gap']>s.use_gap_threshold_pct/100+1e-10 for r in rows),
                affordability_flags=sum(r['affordability'] is not None and r['affordability']>s.affordability_threshold_pct/100 or r['affordability'] is None and r['cost']>0 for r in rows))

def compare(sc, attendance_factor=1, rent_factor=1, class_factors=None):
    ms,s=sc.members,sc.shared
    cf=class_factors or [1]*len(ms)
    ind=[independent_pnl(m,attendance_factor,c) for m,c in zip(ms,cf)]
    pool=pooled_pnl(ms,s,rent_factor)
    usage=allocate(ms,ind,s,'usage')
    out={}
    for rule in RULES:
        ws=allocate(ms,ind,s,rule); parts=split(pool['pool'],ws); rows=[]
        for m,i,w,u,part in zip(ms,ind,ws,usage,parts):
            own=retained(i,s); cost=money(own+part); saving=money(i['cost']-cost)
            margin=i['classes']*(i['price']*(1-i['fee'])-i['sc'])
            numerator=part+(own-i['variable'])+i['classes']*i['cc']-i['other']*(1-i['fee'])
            be=math.ceil(max(0,numerator/margin)-1e-10) if margin>0 else None
            rows.append(dict(name=m.display_name,share=w,usage=u,gap=w-u,part=part,retained=own,cost=cost,
                revenue=i['revenue'],net=money(i['revenue']-cost),ind_cost=i['cost'],ind_net=i['net'],
                saving=saving,saving_pct=ratio(saving,i['cost']),affordability=ratio(cost,i['revenue']),
                break_even=be,ind_break_even=i['break_even']))
        out[rule]=dict(rows=rows,checks=fairness_checks(rows,s))
    return dict(ind=ind,pool=pool,rules=out)

def equity_waterfall(sc,comparison=None,reserve=None):
    ms,s=sc.members,sc.shared
    co=comparison or compare(sc); ind=co['ind']; rows=co['rules'][s.allocation_rule]['rows']
    contributions=[money(m.available_capital+m.in_kind_equipment_value+m.sweat_equity_hours_per_month*s.sweat_equity_rate) for m in ms]
    cap=weights(contributions) if sum(contributions)>0 else [0]*len(ms)
    # Individual mode models an incremental savings pool only; it does not re-deduct costs.
    # Pooled mode models all net earnings after retained expenses and shared operating costs.
    surplus=money(sum(r['saving' if s.revenue_mode=='individual' else 'net'] for r in rows))
    targets=money(co['pool']['fixed']*s.reserve_target_months)
    start=s.opening_reserve if reserve is None else reserve
    setaside=money(min(max(0,surplus)*s.reserve_set_aside_pct/100,max(0,targets-start)))
    remaining=money(max(0,surplus)-setaside)
    weight=weights([m.space_hours_per_week if s.patronage_basis=='hours' else i['classes'] if s.patronage_basis=='classes' else i['revenue'] for m,i in zip(ms,ind)])
    patronage=money(remaining*s.patronage_payout_pct/100)
    capital=money(min(remaining-patronage,sum(contributions)*s.capital_return_pct/1200)) if s.business_model=='llc' else 0
    new=money(start+setaside+min(0,surplus))
    retained_surplus=money(remaining-patronage-capital)
    return dict(contrib=contributions,capital_weights=cap,patronage_weights=weight,patronage=split(patronage,weight),
                capital_return=split(capital,cap) if capital else [0]*len(ms),surplus=surplus,reserve_start=start,
                reserve_add=setaside,reserve_end=new,reserve_target=targets,retained=retained_surplus,
                runway=ratio(max(0,new),co['pool']['fixed']),patronage_total=patronage,capital_total=capital)

def stress_tests(sc,member_index=0,exit_month=6,repay_months=12,opening_reserve=None,months=36):
    s=sc.shared; base=compare(sc); labels=['base','attendance','rent','cancel','exit']
    result={}
    for mode in labels:
        reserve=s.opening_reserve if opening_reserve is None else opening_reserve
        seen=[None]*len(sc.members); timeline=[]; cached={}
        left=sc.members[member_index]; payout=money(left.available_capital+left.in_kind_equipment_value+left.sweat_equity_hours_per_month*s.sweat_equity_rate)
        lastsc=sc
        for month in range(1,months+1):
            active=[i for i in range(len(sc.members)) if not(mode=='exit' and month>=exit_month and i==member_index)]
            if len(active)==1: case=Scenario.model_construct(members=[sc.members[active[0]]],shared=s)
            else: case=Scenario(members=[sc.members[i] for i in active],shared=s)
            cancel=mode=='cancel' and month<=2
            key=(tuple(active),cancel)
            if key not in cached:
                cached[key]=compare(case,.8 if mode=='attendance' else 1,1.1 if mode=='rent' else 1,[0 if cancel and i==member_index else 1 for i in active])
            comparison=cached[key]; e=equity_waterfall(case,comparison,reserve)
            installment=0
            if mode=='exit' and exit_month<=month<exit_month+repay_months:
                j=month-exit_month
                installment=money(money(payout*(j+1)/repay_months)-money(payout*j/repay_months))
            reserve=money(e['reserve_end']-installment)
            nets=[None]*len(sc.members); costs=[None]*len(sc.members)
            for j,i in enumerate(active):
                r=comparison['rules'][s.allocation_rule]['rows'][j]
                nets[i]=r['net'] if s.revenue_mode=='individual' else money(e['patronage'][j]+e['capital_return'][j])
                costs[i]=r['cost']
                if seen[i] is None and nets[i]<sc.members[i].target_monthly_net_income: seen[i]=month
            timeline.append(dict(month=month,reserve=reserve,net=nets,cost=costs,payment=installment,
                                runway=ratio(max(0,reserve),comparison['pool']['fixed'])))
        result[mode]=dict(timeline=timeline,first_miss=seen,payout=payout if mode=='exit' else 0,low_reserve=min(r['reserve'] for r in timeline))
    return result

def npv_payback(savings,setup,discount):
    npv=money(-setup+sum(v/(1+discount/100)**(i+1) for i,v in enumerate(savings)))
    balance=-setup; payback=0 if setup==0 else None
    for year,v in enumerate(savings):
        for month in range(1,13):
            balance+=v/12
            if payback is None and balance>=-1e-8: payback=year*12+month
    return npv,payback

def forecast(sc,model):
    s=sc.shared; members=sc.members; upfront=money(s.buildout_setup_cost+s.shared_equipment_cost+getattr(s,model+'_setup'))
    base_shares=allocate(members,[independent_pnl(m) for m in members],s,s.allocation_rule)
    setup_parts=split(upfront,base_shares)
    rows=[]
    for y in range(s.forecast_years):
        infl=(1+s.cost_inflation_pct/100)**y
        rf=(1+s.rent_escalator_pct/100)**y
        ind=[independent_pnl(m,(1+s.attendance_growth_pct/100)**y,1,(1+s.price_growth_pct/100)**y,infl) for m in members]
        p=pooled_pnl(members,s,rf,infl,False)
        ops=money(12*(p['pool']+getattr(s,model+'_admin_monthly')*infl))
        replacement=money(s.shared_equipment_cost*infl) if y>0 and y%s.equipment_cycle_years==0 else 0
        shares=allocate(members,ind,s,s.allocation_rule); portions=split(money(ops+replacement),shares)
        per=[]
        for i,op,setup in zip(ind,portions,setup_parts):
            rev=money(12*i['revenue']); independent_cost=money(12*(i['cost']-i['dep']))
            shared_cost=money(12*retained(i,s,True)+op); saving=money(independent_cost-shared_cost)
            per.append(dict(revenue=rev,independent_cost=independent_cost,shared_cost=shared_cost,independent_net=money(rev-independent_cost),shared_net=money(rev-shared_cost),saving=saving,setup=setup,share=shares[len(per)]))
        rows.append(dict(year=y+1,members=per,revenue=money(sum(r['revenue'] for r in per)),independent_net=money(sum(r['independent_net'] for r in per)),shared_net=money(sum(r['shared_net'] for r in per)),replacement=replacement,saving=money(sum(r['saving'] for r in per)),pool=ops,setup=upfront if y==0 else 0))
    npv,payback=npv_payback([r['saving'] for r in rows],upfront,s.discount_rate_pct)
    return dict(rows=rows,npv=npv,payback=payback,upfront=upfront,cumulative=money(sum(r['saving'] for r in rows)-upfront),
                member_npv=[npv_payback([r['members'][i]['saving'] for r in rows],setup_parts[i],s.discount_rate_pct)[0] for i in range(len(members))])

def clean_record(rec):
    return {str(k):v if not isinstance(v,str) else re.sub(r'(?<=\d),(?=\d{3}(?:,|\.|$))','',v.strip()) if re.fullmatch(r'[-+]?\d[\d,.]*',v.strip()) else v.strip()
            for k,v in rec.items() if k is not None and v is not None and v!=''}

def csv_records(blob):
    return [clean_record(r) for r in csv.DictReader(io.StringIO(blob.decode('utf-8-sig')))]

def sample(n=3):
    return Scenario(members=csv_records((BASE/'data'/f'sample_{n}_instructors.csv').read_bytes()),shared=csv_records((BASE/'data'/'shared_scenario.csv').read_bytes())[0])

def snapshot(sc):
    return json.dumps(dict(version=1,scenario=sc.model_dump()),ensure_ascii=False,indent=2)

def from_snapshot(data):
    root=json.loads(data)
    if not isinstance(root,dict) or root.get('version')!=1: raise ValueError('version')
    return Scenario.model_validate(root.get('scenario'))

