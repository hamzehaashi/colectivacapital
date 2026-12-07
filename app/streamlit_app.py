"""ColectivaCapital bilingual Streamlit application."""
import sys,json,io
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
import streamlit as st
import pandas as pd
from pydantic import ValidationError
import plotly.graph_objects as go
from engine.model import *
from engine.loaders import load_import
from exports.documents import partnership_pdf
from exports.workbook import workbook

brand=json.loads((ROOT/'brand.json').read_text())
st.set_page_config(page_title=brand['name'],layout='wide')
I18N=json.loads((ROOT/'i18n/translations.json').read_text())
lang=st.sidebar.radio('Language / Idioma',['EN','ES'],horizontal=True,label_visibility='collapsed',key='cc_lang').lower()
def T(key): return I18N.get(key,{}).get(lang,key)
def usd(x): return '—' if x is None else f'{x:,.2f}'
def pct(x): return '—' if x is None else f'{100*x:.1f}%'
def say(key): return st.caption(T(key))
def title(key): return st.subheader(T(key))
def grid(rows):
    if rows: st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch')
def status(key): return st.success(T(key))
def metric(col,key,value): col.metric(T(key),value)

if 'cc' not in st.session_state:
    st.session_state.cc=sample(3)
    st.session_state.ed=0
def set_scene(sc):
    st.session_state.cc=sc
    st.session_state.ed+=1
    st.session_state.pop('built',None)
def err(e):
    if isinstance(e,ValidationError):
        for row in e.errors()[:8]:
            field=T(str(row['loc'][-1])) if row['loc'] else T('scenario')
            msg=row.get('ctx',{}).get('error','')
            if str(msg) in I18N: detail=T(str(msg))
            else:
                lo=row.get('ctx',{}).get('ge')
                hi=row.get('ctx',{}).get('le')
                detail=(T('min_value')+str(lo) if lo is not None else T('max_value')+str(hi) if hi is not None else T('bad_value'))
            st.error(f'{field}: {detail}')
    else:
        st.error(T(str(e)) if str(e) in I18N else T('bad_file'))

pages=['overview','inputs','compare','allocation','equity','forecast','export','method','about']
if brand.get('logo'):
    logo=(ROOT/'app'/brand['logo']).resolve()
    if logo.is_relative_to(ROOT/'app') and logo.is_file(): st.sidebar.image(str(logo))
st.sidebar.subheader(brand['name'])
st.sidebar.caption(T('strap'))
if brand.get('benchmark_'+lang): st.sidebar.caption(brand['benchmark_'+lang])
page=st.sidebar.radio(T('navigate'),pages,format_func=T,key='cc_page')
sc=st.session_state.cc; s=sc.shared; ms=sc.members
st.title(T(page))
if page=='overview':
    st.markdown(T('intro'))
    st.caption(T('privacy'))
    for col,n in zip(st.columns(2),[3,5]):
        if col.button(T(f'sample{n}'),width='stretch'):
            set_scene(sample(n)); st.rerun()
    co=compare(sc); rows=co['rules'][s.allocation_rule]['rows']
    st.markdown(f'**{T("member_count")}:** {len(ms)} · **{T("allocation_rule")}:** {T(s.allocation_rule)}')
    for label, field in [('ind_cost','ind_cost'),('shared_cost','cost'),('saving','saving')]:
        st.markdown(f'{T(label)}: **${sum(r[field] for r in rows):,.2f}**')
    if co['pool']['capacity']['collisions']:
        st.caption(T('check_overlap'))
    st.markdown(T('start'))
    st.caption(T('sample_note'))

elif page=='inputs':
    st.markdown(T('input_intro'))
    tab1,tab2,tab3=st.tabs([T('members'),T('shared'),T('file')])
    def fields(model, names,prefix):
        d={}
        for i in range(0,len(names),2):
            for col,k in zip(st.columns(2),names[i:i+2]):
                v=getattr(model,k); label=T(k); field=type(model).model_fields[k]
                if k in ['allocation_rule','business_model','patronage_basis','revenue_mode','risk_tolerance']:
                    options=list(field.annotation.__args__)
                    d[k]=col.selectbox(label,options,index=options.index(v),format_func=T,key=prefix+k)
                elif isinstance(v,str):
                    d[k]=col.text_input(label,v,key=prefix+k,help=T('availability_help') if k=='availability_grid' else None)
                elif isinstance(v,int):
                    d[k]=col.number_input(label,value=v,step=1,key=prefix+k)
                else:
                    d[k]=col.number_input(label,value=float(v),step=.05 if k=='hybrid_base_weight' else .5,format='%.2f',key=prefix+k)
        return d
    def grouped(model, first, more, prefix):
        data=fields(model,first,prefix)
        remaining=[key for key in type(model).model_fields if key not in first]
        with st.expander(T(more)):
            data.update(fields(model,remaining,prefix))
        return data
    ed=str(st.session_state.ed)
    with tab1:
        i=st.selectbox(T('choose_member'),range(len(ms)),format_func=lambda i:f'{ms[i].display_name} · {ms[i].instructor_id}',key='memberpick'+ed)
        with st.form('member'+ed+str(i)):
            d=grouped(ms[i],['display_name','discipline','classes_per_week','avg_attendance',
                'price_per_class','weeks_per_year','space_hours_per_week','current_space_cost_per_hour',
                'availability_grid','other_monthly_income'],'member_more',f'{ed}member{i}')
            if st.form_submit_button(T('save_member')):
                try:
                    new=list(ms); new[i]=Member.model_validate(d); set_scene(Scenario(members=new,shared=s)); st.rerun()
                except ValueError as e: err(e)
        b,c=st.columns(2)
        if b.button(T('add'),disabled=len(ms)>=12):
            candidate=next(j for j in range(1,100) if f'i{j}' not in [m.instructor_id.casefold() for m in ms])
            set_scene(Scenario(members=ms+[Member(instructor_id=f'I{candidate}',display_name=f'{T("member")} {candidate}')],shared=s)); st.rerun()
        if c.button(T('remove'),disabled=len(ms)<=2):
            set_scene(Scenario(members=[m for j,m in enumerate(ms) if j!=i],shared=s)); st.rerun()
    with tab2:
        with st.form('shared'+ed):
            d=grouped(s,['shared_lease_monthly','utilities_monthly','available_space_hours_per_week',
                'buildout_setup_cost','allocation_rule','forecast_years','business_model',
                'shared_equipment_cost'],'shared_more',ed+'shared')
            if st.form_submit_button(T('save_shared')):
                try: set_scene(Scenario(members=ms,shared=Shared.model_validate(d))); st.rerun()
                except ValueError as e: err(e)
    with tab3:
        st.markdown(T('import_intro'))
        u=st.file_uploader(T('upload'),type=['csv','xlsx','json'],key='upload'+ed)
        if u and st.button(T('load')):
            try: set_scene(load_import(u.getvalue(),u.name,s)); st.rerun()
            except (ValueError,TypeError,OSError) as e: err(e)
        st.download_button(T('xlsx_template'),(ROOT/'data/ColectivaCapital_Input_Templates.xlsx').read_bytes(),'ColectivaCapital_Input_Templates.xlsx')
        st.download_button(T('csv_template'),(ROOT/'data/instructor_template.csv').read_bytes(),'instructor_template.csv')

elif page in ('compare','allocation'):
    co=compare(sc); pooled=co['pool']
    rule=st.selectbox(T('allocation_rule'),RULES,index=RULES.index(s.allocation_rule),
                      format_func=T,key=f'{page}_split_{st.session_state.ed}')
    if rule != s.allocation_rule and st.button(T('save_rule')):
        set_scene(Scenario(members=ms,shared=s.model_copy(update={'allocation_rule':rule})))
        st.rerun()
    if rule != s.allocation_rule: st.caption(T('preview_rule'))
    rows=co['rules'][rule]['rows']
    if page=='compare':
        k=st.columns(3)
        for h,v,c in zip(['ind_cost','shared_cost','saving'],[sum(r['ind_cost'] for r in rows),sum(r['cost'] for r in rows),sum(r['saving'] for r in rows)],k):metric(c,h,f'${v:,.2f}')
        grid([{T('member'):r['name'],T('revenue'):usd(r['revenue']),T('ind_net'):usd(r['ind_net']),T('shared_net'):usd(r['net']),T('saving'):usd(r['saving']),T('saving_pct'):pct(r['saving_pct']),T('break_even_alone'):r['ind_break_even'],T('break_even_shared'):r['break_even']} for r in rows])
        with st.expander(T('show_chart')):
            st.bar_chart(pd.DataFrame([{T('member'):r['name'],T('ind_cost'):r['ind_cost'],T('shared_cost'):r['cost']} for r in rows]).set_index(T('member')),color=['#546879','#A2ADB4'])
        title('capacity'); cap=pooled['capacity']
        st.write(f'{T("requested")}: **{cap["requested"]:g} / {cap["available"]:g} h** · {T("sublet")}: **{cap["sublet"]:g} h**')
        if cap['unused']<0: st.error(T('over_capacity'))
        if cap['missing']: st.warning(T('missing_hours'))
        if cap['collisions']:
            st.warning(T('collisions_note'))
            grid([{T('member'):a+' / '+b,T('day'):T(['Mon','Tue','Wed','Thu','Fri','Sat','Sun'][d]),T('window'):f'{x//60:02}:{x%60:02}–{y//60:02}:{y%60:02}'} for a,b,d,x,y in cap['collisions']])
        say('compare_note')
    else:
        checks=co['rules'][rule]['checks']; k=st.columns(4)
        metric(k[0],'all_better',T('yes') if checks['all_better'] else T('no'))
        metric(k[1],'gap_flags',checks['use_flags'])
        metric(k[2],'spread',pct(checks['spread']))
        metric(k[3],'afford_flags',checks['affordability_flags'])
        grid([{T('member'):r['name'],T('share'):pct(r['share']),T('usage'):pct(r['usage']),T('gap'):pct(r['gap']),T('allocated'):usd(r['part']),T('retained_cost'):usd(r['retained']),T('saving'):usd(r['saving']),T('saving_pct'):pct(r['saving_pct']),T('affordability'):pct(r['affordability'])} for r in rows])
        grid([{T('allocation_rule'):T(r),T('all_better'):T('yes') if co['rules'][r]['checks']['all_better'] else T('no'),T('spread'):pct(co['rules'][r]['checks']['spread']),T('gap_flags'):co['rules'][r]['checks']['use_flags'],T('afford_flags'):co['rules'][r]['checks']['affordability_flags']} for r in RULES])
        say('alloc_note')

elif page=='equity':
    say('equity_note'); e=equity_waterfall(sc)
    q=st.columns(4)
    metric(q[0],'surplus',f'${e["surplus"]:,.2f}'); metric(q[1],'reserve_add',f'${e["reserve_add"]:,.2f}')
    metric(q[2],'runway',f'{(e["runway"] or 0):.2f}'); metric(q[3],'retained_surplus',f'${e["retained"]:,.2f}')
    st.caption(f'{T("reserve_end")}: ${e["reserve_end"]:,.2f} · {T("reserve_target")}: ${e["reserve_target"]:,.2f}')
    grid([{T('member'):m.display_name,T('available_capital'):usd(m.available_capital),T('in_kind_equipment_value'):usd(m.in_kind_equipment_value),T('sweat_value'):usd(m.sweat_equity_hours_per_month*s.sweat_equity_rate),T('contribution'):usd(e['contrib'][i]),T('ownership'):pct(e['capital_weights'][i]),T('patronage'):usd(e['patronage'][i]),T('capital_return'):usd(e['capital_return'][i])} for i,m in enumerate(ms)])
    title('stress'); b,c,d=st.columns(3)
    i=b.selectbox(T('affected_member'),range(len(ms)),format_func=lambda i:ms[i].display_name)
    x=c.slider(T('exit_month'),1,36,6)
    p=d.slider(T('repay_months'),1,36,12)
    shock=stress_tests(sc,i,x,p)
    code=st.selectbox(T('shock'),list(shock),index=4,format_func=lambda q:T('shock_'+q))
    results=shock[code]; day=st.slider(T('inspect_month'),1,36,x if code=='exit' else 1)
    point=results['timeline'][day-1]; st.caption(f'{T("reserve_end")}: ${point["reserve"]:,.2f} · {T("repayment")}: ${point["payment"]:,.2f} · {T("runway")}: {(point["runway"] or 0):.2f}')
    if point['reserve']<0: st.warning(T('reserve_gap'))
    grid([{T('member'):m.display_name,T('shared_cost'):usd(point['cost'][j]),T('modeled_income'):usd(point['net'][j]),T('first_miss'):str(results['first_miss'][j]) if results['first_miss'][j] is not None else '—',T('risk_tolerance'):T(m.risk_tolerance)} for j,m in enumerate(ms)])
    st.line_chart(pd.DataFrame([{T('month'):a['month'],T('reserve_end'):a['reserve']} for a in results['timeline']]).set_index(T('month')),color='#2a9d77')
    st.caption(T('shock_note'))
    base=sum(x or 0 for x in shock['base']['timeline'][0]['net']); codes=['attendance','rent','cancel','exit']
    fig=go.Figure(go.Bar(x=[sum(x or 0 for x in shock[q]['timeline'][(x-1 if q=='exit' else 0)]['net'])-base for q in codes],y=[T('shock_'+q) for q in codes],orientation='h',marker_color='#298a6b'))
    fig.update_layout(title=T('tornado'),height=295,margin=dict(l=0,r=0,t=45,b=0),xaxis_title='USD')
    st.plotly_chart(fig,width='stretch'); say('tornado_note')

elif page=='forecast':
    projections={m:forecast(sc,m) for m in MODELS}
    grid([{T('business_model'):T(m),T('upfront'):usd(v['upfront']),T('cumulative'):usd(v['cumulative']),T('npv'):usd(v['npv']),T('payback'):str(v['payback']) if v['payback'] is not None else T('not_reached')} for m,v in projections.items()])
    code=st.selectbox(T('business_model'),MODELS,index=MODELS.index(s.business_model),format_func=T)
    p=projections[code]; st.info(T('fit_'+code))
    st.line_chart(pd.DataFrame([{T('year'):r['year'],T('annual_ind_net'):r['independent_net'],T('shared_result'):r['shared_net']-r['setup']} for r in p['rows']]).set_index(T('year')),color=['#31576b','#2a9d77'])
    grid([{T('year'):r['year'],T('revenue'):usd(r['revenue']),T('annual_ind_net'):usd(r['independent_net']),T('shared_result'):usd(r['shared_net']-r['setup']),T('replacement'):usd(r['replacement']),T('saving'):usd(r['saving']-r['setup'])} for r in p['rows']])
    with st.expander(T('member_forecast')):
        grid([{T('year'):r['year'],T('member'):m.display_name,T('revenue'):usd(v['revenue']),T('annual_ind_net'):usd(v['independent_net']),T('shared_result'):usd(v['shared_net']-(v['setup'] if r['year']==1 else 0)),T('npv'):usd(p['member_npv'][i])} for r in p['rows'] for i,(m,v) in enumerate(zip(ms,r['members']))])
    say('forecast_note')
    st.markdown('[Illinois Secretary of State](https://www.ilsos.gov/) · [IRS Publication 541](https://www.irs.gov/publications/p541) · [Co-opLaw](https://www.co-oplaw.org/)')

elif page=='export':
    st.markdown(T('export_note'))
    if st.button(T('prepare')):
        st.session_state.built=(st.session_state.ed,lang,partnership_pdf(sc),workbook(sc,lang))
    built=st.session_state.get('built')
    if built and built[:2]==(st.session_state.ed,lang):
        st.download_button(T('download_pdf'),built[2],'ColectivaCapital_Partnership_Summary.pdf','application/pdf',on_click='ignore')
        st.download_button(T('download_xlsx'),built[3],'ColectivaCapital_Model.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',on_click='ignore')
    st.download_button(T('download_json'),snapshot(sc),'ColectivaCapital_Scenario.json','application/json',on_click='ignore')

elif page=='method':
    for k in ['logic1','logic2','logic3','logic4','logic5','glossary','limits']:
        st.markdown(T(k))
elif page=='about':
    st.markdown(T('about_text')); st.info(T('privacy')); say('sample_note')

