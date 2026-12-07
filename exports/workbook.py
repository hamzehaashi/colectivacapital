"""Formula workbook. Calculated values are seeded for non-recalculating viewers."""
from io import BytesIO
import re
import xlsxwriter
from xlsxwriter.utility import xl_col_to_name as col
from engine.model import *

def workbook(sc,lang='en'):
    buf=BytesIO()
    w=xlsxwriter.Workbook(buf,{'strings_to_formulas':False,'strings_to_urls':False,'nan_inf_to_errors':False})
    w.set_properties({'title':'ColectivaCapital | Audit workbook','subject':'Cooperative finance planner'})
    tr=json.loads((BASE/'i18n/translations.json').read_text())
    def T(k): return tr.get(k,{}).get(lang,k)
    ES=lang=='es'
    def L(en,es):return es if ES else en
    head=w.add_format({'bold':True,'bg_color':'#E9EBED','font_color':'#202428','text_wrap':True,'valign':'vcenter'})
    big=w.add_format({'bold':True,'font_size':13,'font_color':'#292D30'})
    fmt=w.add_format({'num_format':'#,##0.00;(#,##0.00);–'})
    per=w.add_format({'num_format':'0.0%;(0.0%);–'})
    blue=w.add_format({'font_color':'#135aab','bg_color':'#FFF6DD','num_format':'#,##0.00;(#,##0.00);–'})
    wrap=w.add_format({'text_wrap':True,'valign':'vcenter','font_color':'#19364b'})
    def sheet(name,title,headers,width=19):
        a=w.add_worksheet(name);a.hide_gridlines(2);a.freeze_panes(3,1);a.set_column(0,0,26);a.set_column(1,max(1,len(headers)-1),width)
        a.write(0,0,title,big);a.set_row(2,34);a.write_row(2,0,headers,head);return a
    def F(a,row,column,expr,val='',style=fmt):
        a.write_formula(row-1,column-1,expr,style,'' if val is None else val)
    co=compare(sc); s=sc.shared; ms=sc.members; n=len(ms); last=n+3
    ass=sheet('Read Me',L('ColectivaCapital • Formula audit','ColectivaCapital • Auditoría de fórmulas'),[L('Start here','Para empezar'),L('What to do','Qué hacer')],88)
    notes=[
      ('1',L('Blue cells are editable. Instructors and Shared use reusable import headers. Keep the member rows in place; add or remove members in the app and export again.','Las celdas azules se pueden editar. Las hojas Instructors y Shared usan encabezados de importación. Para añadir o quitar miembros, exporte de nuevo desde la aplicación.')),
      ('2',T('logic1')),('3',T('logic2')),('4',T('logic3')),('5',T('logic4')),('6',T('logic5')),('7',T('limits')),
      ('8',L('Monthly comparison uses economic costs; forecast excludes equipment depreciation and carries equipment cash outlays separately. Forecast detail recomputes years 1–5; summary respects the selected horizon. The Sensitivity sheet changes lease level and attendance together. Equity is per month.','La comparación mensual usa costos económicos. La proyección excluye depreciación y contabiliza el equipo como desembolso. El detalle recalcula cinco años y el resumen usa el horizonte elegido. Sensibilidad cambia alquiler y asistencia. Capital usa cifras mensuales.')),
      ('9',L('Stress and Capacity Slots are static export snapshots. Rerun the app to test new exits, pauses or scheduling grids. The worksheet graph is a snapshot of the underlying formulas, not a certification.','Stress y Capacity Slots son copias del escenario exportado. Vuelva a la aplicación para probar nuevas salidas, cancelaciones y horarios.')),
      ('10',L('Do not send this editable workbook to lenders until assumptions and consent are confirmed. No real instructor records are included in the shipped examples.','No envíe el libro a prestamistas sin confirmar supuestos y consentimiento. Los ejemplos no contienen datos reales de instructores.'))
    ]
    for r,(k,v) in enumerate(notes,3):
        ass.write(r,0,k);ass.write(r,1,v.replace('**',''),wrap);ass.set_row(r,54)
    im=list(Member.model_fields); sm=list(Shared.model_fields)
    a=sheet('Instructors',T('members'),im,17)
    for i,m in enumerate(ms,3):
        for j,k in enumerate(im): a.write(i,j,getattr(m,k),blue)
    b=sheet('Shared',T('shared'),sm,17)
    for j,k in enumerate(sm): b.write(3,j,getattr(s,k),blue)
    for k,opts in [('allocation_rule',RULES),('business_model',MODELS),('patronage_basis',['hours','classes','revenue']),('revenue_mode',['individual','pooled'])]:
        b.data_validation(3,sm.index(k),3,sm.index(k),{'validate':'list','source':list(opts)})
    b.data_validation(3,sm.index('forecast_years'),3,sm.index('forecast_years'),{'validate':'integer','criteria':'between','minimum':3,'maximum':5})
    def M(k,r):return f'Instructors!{col(im.index(k))}{r}'
    def S(k):return f'Shared!${col(sm.index(k))}$4'
    def rnd(x):return f'ROUND({x},2)'
    def frac(x,y):return f'IF({y}>0,{x}/{y},"")'
    a=sheet('Monthly',T('compare'),[T('member'),T('classes'),T('attendance'),T('revenue'),L('Rent','Alquiler'),L('Admin','Administración'),L('Equipment','Equipo'),L('Insurance','Seguro'),L('Software','Software'),L('Marketing','Marketing'),L('Fixed cost','Costo fijo'),L('Direct costs + fees','Costos directos y comisiones'),T('ind_cost'),T('ind_net'),T('break_even_alone'),T('retained_cost'),T('usage')])
    for r,i in enumerate(co['ind'],4):
        g=lambda k:M(k,r)
        formulas=[g('display_name'),f"{g('classes_per_week')}*{g('weeks_per_year')}/12",f"B{r}*{g('avg_attendance')}",
        rnd(f"C{r}*{g('price_per_class')}+{g('other_monthly_income')}"),rnd(f"{g('space_hours_per_week')}*{g('current_space_cost_per_hour')}*{g('weeks_per_year')}/12"),
        rnd(f"{g('admin_hours_per_week')}*{g('admin_hourly_value')}*52/12"),rnd(f"{g('equipment_value')}/{g('equipment_life_months')}"),
        *[rnd(g(k)) for k in ['insurance_monthly','software_monthly','marketing_monthly']],rnd(f'SUM(E{r}:J{r})'),
        rnd(f"B{r}*{g('per_class_variable_cost')}+C{r}*{g('per_student_variable_cost')}+D{r}*{g('payment_fee_pct')}/100"),
        rnd(f'K{r}+L{r}'),rnd(f'D{r}-M{r}')]
        mar=f"B{r}*({g('price_per_class')}*(1-{g('payment_fee_pct')}/100)-{g('per_student_variable_cost')})"
        num=f"K{r}+B{r}*{g('per_class_variable_cost')}-{g('other_monthly_income')}*(1-{g('payment_fee_pct')}/100)"
        formulas += [f'IF({mar}>0,ROUNDUP(MAX(0,({num})/({mar}))-0.0000000001,0),"")',
                     rnd(f"L{r}+F{r}*{S('retained_admin_pct')}/100+G{r}*{S('retained_equipment_pct')}/100+H{r}*{S('retained_insurance_pct')}/100+I{r}*{S('retained_software_pct')}/100+J{r}*{S('retained_marketing_pct')}/100"),g('space_hours_per_week')]
        vals=[ms[r-4].display_name]+[i[k] for k in ['classes','attendance','revenue','rent','admin','dep','insurance','software','marketing','fixed','variable','cost','net','break_even']]+[retained(i,s),ms[r-4].space_hours_per_week]
        for j,(f,v) in enumerate(zip(formulas,vals),1): F(a,r,j,'='+f,v)
    pooled=sheet('Pool',L('Pooled costs and capacity','Costos comunes y capacidad'),[L('Metric','Métrica'),L('Value','Valor')])
    common='+'.join(S(k) for k in ['utilities_monthly','shared_insurance_monthly','shared_software_monthly','shared_marketing_monthly','shared_admin_monthly','events_budget_monthly'])
    cp=co['pool']; cap=cp['capacity']
    poolr=[
        ('Lease','Alquiler',S('shared_lease_monthly'),cp['lease']),
        ('Common operations','Operación común',common,cp['common']),
        ('Equipment amortization','Amortización del equipo',f"{S('shared_equipment_cost')}/{S('shared_equipment_life_months')}",cp['dep']),
        ('Buildout amortization','Amortización de adecuación',f"{S('buildout_setup_cost')}/({S('forecast_years')}*12)",cp['amort']),
        ('Gross fixed pool','Costo fijo común bruto',rnd('SUM(B4:B7)'),cp['fixed']),
        ('Requested hours','Horas solicitadas',f'SUM(Monthly!Q4:Q{last})',cap['requested']),
        ('Available hours','Horas disponibles',S('available_space_hours_per_week'),cap['available']),
        ('Unused hours','Horas libres','B10-B9',cap['unused']),
        ('Eligible sublet hours','Horas subarrendables',f"MIN(MAX(B11,0),{S('sublet_hours_per_week')})",cap['sublet']),
        ('Sublet income','Ingresos por subarriendo',rnd(f"B12*{S('sublet_rate')}*52/12"),cp['sublet']),
        ('Net pooled costs','Costo común neto',rnd('B8-B13'),cp['pool']),
        ('Schedule overlap count (snapshot)','Conflictos de horario (copia)',None,len(cap['collisions']))
    ]
    for r,(en,es,f,v) in enumerate(poolr,4):
        pooled.write(r-1,0,L(en,es)); F(pooled,r,2,'='+f,v) if f else pooled.write(r-1,1,v,fmt)
    sh={}
    headers=[T('member'),T('share'),T('usage'),T('gap'),T('allocated'),T('retained_cost'),T('shared_cost'),T('ind_cost'),T('saving'),T('saving_pct'),T('affordability'),L('Use flag','Alerta uso'),L('Affordability flag','Alerta asequibilidad'),T('shared_net'),T('break_even_shared')]
    def basis(letter,r): return f'IF(SUM(Monthly!${letter}$4:${letter}${last})>0,Monthly!{letter}{r}/SUM(Monthly!${letter}$4:${letter}${last}),1/{n})'
    for rule in RULES:
        name=rule.title(); a=sheet(name,T(rule),headers)
        rs=co['rules'][rule]['rows']; sh[rule]=name
        for r,v in enumerate(rs,4):
            g=lambda k:M(k,r)
            alt={'equal':f'1/{n}','usage':f'C{r}','revenue':basis('D',r),'attendance':basis('C',r),'hybrid':f"{S('hybrid_base_weight')}/{n}+(1-{S('hybrid_base_weight')})*C{r}"}
            cum=f'SUM(B$4:B{r})' if r<last else '1'
            prior=f'ROUND(Pool!$B$14*SUM(B$4:B{r-1}),2)' if r>4 else '0'
            margin=f"Monthly!B{r}*({g('price_per_class')}*(1-{g('payment_fee_pct')}/100)-{g('per_student_variable_cost')})"
            num=f"E{r}+F{r}-Monthly!L{r}+Monthly!B{r}*{g('per_class_variable_cost')}-{g('other_monthly_income')}*(1-{g('payment_fee_pct')}/100)"
            ff=[f'Monthly!A{r}',alt[rule],basis('Q',r),f'B{r}-C{r}',rnd(f'{rnd("Pool!$B$14*"+cum)}-{prior}'),f'Monthly!P{r}',rnd(f'E{r}+F{r}'),f'Monthly!M{r}',rnd(f'H{r}-G{r}'),frac(f'I{r}',f'H{r}'),frac(f'G{r}',f'Monthly!D{r}'),f"--(D{r}>{S('use_gap_threshold_pct')}/100+0.0000000001)",f"--IF(Monthly!D{r}>0,K{r}>{S('affordability_threshold_pct')}/100,G{r}>0)",rnd(f'Monthly!D{r}-G{r}'),f'IF({margin}>0,ROUNDUP(MAX(0,({num})/({margin}))-0.0000000001,0),"")']
            vv=[v[k] for k in ['name','share','usage','gap','part','retained','cost','ind_cost','saving','saving_pct','affordability']]+[int(v['gap']>s.use_gap_threshold_pct/100+1e-10),int(v['affordability']>s.affordability_threshold_pct/100 if v['affordability'] is not None else v['cost']>0),v['net'],v['break_even']]
            for j,(f,z) in enumerate(zip(ff,vv),1): F(a,r,j,'='+f,z,per if j in [2,3,4,10,11] else fmt)
    a=sheet('Dashboard',L('Fairness and decision dashboard','Panel de equidad y decisión'),[T('allocation_rule'),T('ind_cost'),T('shared_cost'),T('saving'),T('all_better'),T('gap_flags'),T('spread'),T('afford_flags'),L('Pooled penny check','Control de centavos')])
    for r,rule in enumerate(RULES,4):
        q=sh[rule]; rs=co['rules'][rule]['rows']; f=co['rules'][rule]['checks']
        a.write(r-1,0,rule)
        for j,(expr,val) in enumerate(zip([f'SUM({q}!H4:H{last})',f'SUM({q}!G4:G{last})',f'SUM({q}!I4:I{last})',f'--(COUNTIF({q}!I4:I{last},">0")={n})',
        f'SUM({q}!L4:L{last})',f'IF(COUNT({q}!J4:J{last})>0,MAX({q}!J4:J{last})-MIN({q}!J4:J{last}),"")',f'SUM({q}!M4:M{last})',rnd(f'SUM({q}!E4:E{last})-Pool!B14')],
        [sum(v['ind_cost'] for v in rs),sum(v['cost'] for v in rs),sum(v['saving'] for v in rs),int(f['all_better']),f['use_flags'],f['spread'],f['affordability_flags'],0]),2):F(a,r,j,'='+expr,val,per if j==7 else fmt)
    ch=w.add_chart({'type':'column'}); ch.add_series({'name':T('ind_cost'),'categories':'=Dashboard!$A$4:$A$8','values':'=Dashboard!$B$4:$B$8','fill':{'color':'#526A7E'}});ch.add_series({'name':T('shared_cost'),'categories':'=Dashboard!$A$4:$A$8','values':'=Dashboard!$C$4:$C$8','fill':{'color':'#A2ABB2'}});ch.set_title({'name':T('compare')});a.insert_chart('A11',ch)
    def select_rule(column,r):
        choices=[f'{q}!{column}{r}' for q in sh.values()]
        return 'CHOOSE(MATCH('+S('allocation_rule')+',{"equal","usage","revenue","attendance","hybrid"},0),'+','.join(choices)+')'
    eq=equity_waterfall(sc)
    a=sheet('Equity',T('equity'),[T('member'),T('available_capital'),T('in_kind_equipment_value'),T('sweat_value'),T('contribution'),T('ownership'),T('patronage_basis'),T('patronage'),T('capital_return'),T('saving'),T('shared_net')])
    q=last+3
    for r,m in enumerate(ms,4):
        i=r-4; contrib=f'E{r}'; pw=f'G{r}'; base=f'$B${q+4}'; capital=f'$B${q+5}'
        fdist=lambda amt,c,share,cum: rnd(f'{rnd(amt+"*"+cum)}-'+(rnd(f'{amt}*SUM({c}$4:{c}{r-1})') if r>4 else '0'))
        fs=[M('display_name',r),M('available_capital',r),M('in_kind_equipment_value',r),f"{M('sweat_equity_hours_per_month',r)}*{S('sweat_equity_rate')}",rnd(f'SUM(B{r}:D{r})'),f'IF(SUM(E$4:E${last})>0,{contrib}/SUM(E$4:E${last}),0)',
        f"IF({S('patronage_basis')}=\"hours\",{basis('Q',r)},IF({S('patronage_basis')}=\"classes\",{basis('B',r)},{basis('D',r)}))",
        fdist(base,'G',pw,'1' if r==last else f'SUM(G$4:G{r})'),fdist(capital,'F',f'F{r}','1' if r==last else f'SUM(F$4:F{r})'),select_rule('I',r),select_rule('N',r)]
        vv=[m.display_name,m.available_capital,m.in_kind_equipment_value,m.sweat_equity_hours_per_month*s.sweat_equity_rate,eq['contrib'][i],eq['capital_weights'][i],eq['patronage_weights'][i],eq['patronage'][i],eq['capital_return'][i],co['rules'][s.allocation_rule]['rows'][i]['saving'],co['rules'][s.allocation_rule]['rows'][i]['net']]
        for j,(f,z) in enumerate(zip(fs,vv),1):F(a,r,j,'='+f,z,per if j in [6,7] else fmt)
    totals=[
      ('surplus',f"IF({S('revenue_mode')}=\"individual\",SUM(J4:J{last}),SUM(K4:K{last}))",'surplus'),
      ('opening_reserve',S('opening_reserve'),'reserve_start'),('reserve_target',rnd(f"Pool!B8*{S('reserve_target_months')}"),'reserve_target'),
      ('reserve_add',rnd(f"MIN(MAX(0,B{q})*{S('reserve_set_aside_pct')}/100,MAX(0,B{q+2}-B{q+1}))"),'reserve_add'),
      ('patronage',rnd(f"(MAX(0,B{q})-B{q+3})*{S('patronage_payout_pct')}/100"),'patronage_total'),
      ('capital_return',f"IF({S('business_model')}=\"llc\",{rnd(f'MIN(MAX(0,B{q})-B{q+3}-B{q+4},SUM(E4:E{last})*{S("capital_return_pct")}/1200)')},0)",'capital_total'),
      ('retained_surplus',rnd(f'MAX(0,B{q})-SUM(B{q+3}:B{q+5})'),'retained'),
      ('reserve_end',rnd(f'B{q+1}+B{q+3}+MIN(0,B{q})'),'reserve_end'),
      ('runway',frac(f'MAX(0,B{q+7})','Pool!B8'),'runway')
    ]
    for r,(t,f,k) in enumerate(totals,q): a.write(r-1,0,T(t),head);F(a,r,2,'='+f,eq[k])
    def pg(name):
        if name=='informal':return S('informal_setup'),S('informal_admin_monthly')
        return S(name+'_setup'),S(name+'_admin_monthly')
    def full_sc():
        return Scenario(members=ms,shared=s.model_copy(update={'forecast_years':5}))
    # Forecast detail: independent annual operating costs exclude already-owned equipment amortization.
    proj=sheet('Forecast Detail',L('Five-year member model','Modelo por miembro a cinco años'),['Model','Year',T('member'),T('revenue'),L('Independent cost','Costo independiente'),L('Retained cost','Costos propios'),L('Pool and replacement','Fondo y reposición'),T('share'),T('allocated'),T('shared_cost'),T('saving'),L('Replacement pool','Fondo de reposición'),L('Open?','¿Activo?'),T('attendance'),T('upfront')])
    result=sheet('Forecast',T('forecast'),[T('business_model'),T('year'),T('revenue'),L('Independent net','Resultado independiente'),L('Shared net pre-setup','Resultado compartido sin inversión'),T('replacement'),T('saving'),T('upfront'),T('shared_result'),L('NPV term','VPN anual')])
    pay=sheet('Payback',L('Monthly payback model','Modelo de recuperación mensual'),[T('business_model'),T('month'),T('saving'),L('Cumulative after setup','Acumulado tras inversión'),L('First positive month','Primer mes positivo')])
    modelsum=sheet('Model Summary',L('Structure comparison','Comparación de estructuras'),[T('business_model'),T('upfront'),T('cumulative'),T('npv'),T('payback')])
    detail_r=4; yr_r=4; pay_r=4
    profiles={}
    for modidx,model in enumerate(MODELS):
        p=forecast(full_sc(),model); actual=forecast(sc,model); beg=yr_r
        pp=pay_r; profrows=[]; setup,admin=pg(model)
        up=rnd(f"{S('buildout_setup_cost')}+{S('shared_equipment_cost')}+{setup}")
        for y,rr in enumerate(p['rows'],1):
            start=detail_r; end=start+n-1; profrows.append((start,end)); yref=f'B{start}'
            for i,(m,v) in enumerate(zip(ms,rr['members']),4):
                r=detail_r; g=lambda k:M(k,i)
                infl=f"(1+{S('cost_inflation_pct')}/100)^(B{r}-1)"
                growth=f"(1+{S('attendance_growth_pct')}/100)^(B{r}-1)"
                price=f"(1+{S('price_growth_pct')}/100)^(B{r}-1)"
                rentgrowth=f"(1+{S('rent_escalator_pct')}/100)^(B{r}-1)"
                rv=rnd(f"N{r}*{g('price_per_class')}*{price}+{g('other_monthly_income')}")
                var=rnd(f"Monthly!B{i}*{g('per_class_variable_cost')}*{infl}+N{r}*{g('per_student_variable_cost')}*{infl}+{rv}*{g('payment_fee_pct')}/100")
                rent=rnd(f"{g('current_space_cost_per_hour')}*{g('space_hours_per_week')}*{g('weeks_per_year')}/12*{infl}")
                indiv=[rnd(f'{g(k)}*{infl}') for k in ['insurance_monthly','software_monthly','marketing_monthly']]
                adm=rnd(f"{g('admin_hours_per_week')}*{g('admin_hourly_value')}*52/12*{infl}")
                cashitems='+'.join([var,rent,adm]+indiv)
                kept=[f'{expr}*{S("retained_"+kind+"_pct")}/100' for expr,kind in zip(indiv+[adm],['insurance','software','marketing','admin'])]
                gross_op=rnd(f"{S('shared_lease_monthly')}*{rentgrowth}+({common})*{infl}")
                op_pool=rnd(f"12*({rnd(gross_op+'-Pool!B13')}+{admin}*{infl})")
                eq_w=f'1/{n}'; use=basis('Q',i)
                rev_w=f'IF(SUM(D${start}:D${end})>0,D{r}/SUM(D${start}:D${end}),{eq_w})'
                att_w=f'IF(SUM(N${start}:N${end})>0,N{r}/SUM(N${start}:N${end}),{eq_w})'
                selector=f"CHOOSE(MATCH({S('allocation_rule')},{{\"equal\",\"usage\",\"revenue\",\"attendance\",\"hybrid\"}},0),{eq_w},{use},{rev_w},{att_w},{S('hybrid_base_weight')}/{n}+(1-{S('hybrid_base_weight')})*({use}))"
                accum=f'SUM(H${start}:H{r})' if r<end else '1'
                prev=rnd(f'G{r}*SUM(H${start}:H{r-1})') if r>start else '0'
                prior_setup=rnd(f'{up}*SUM({sh[s.allocation_rule]}!B$4:B{i-1})') if i>4 else '0'
                setup_cumulative='1' if i==last else '+'.join(select_rule('B',mrow) for mrow in range(4,i+1))
                prior_setup=rnd(f"{up}*({'+'.join(select_rule('B',mrow) for mrow in range(4,i))})") if i>4 else '0'
                detail=[
                    M('display_name',i),rnd(f'12*{rv}'),rnd(f'12*{rnd(cashitems)}'),rnd(f"12*{rnd(var+'+'+'+'.join(kept))}"),
                    rnd(f'{op_pool}+L{r}'),selector,rnd(f'{rnd(f"G{r}*{accum}")}-{prev}'),
                    rnd(f'F{r}+I{r}'),rnd(f'E{r}-J{r}'),f"IF(AND(B{r}>1,MOD(B{r}-1,{S('equipment_cycle_years')})=0),{rnd(S('shared_equipment_cost')+'*'+infl)},0)",
                    f"--(B{r}<={S('forecast_years')})",f'Monthly!C{i}*{growth}',rnd(f'{rnd(f"{up}*({setup_cumulative})")}-{prior_setup}')
                ]
                cached=[m.display_name,v['revenue'],v['independent_cost'],money(v['shared_cost']-split(money(rr['pool']+rr['replacement']),[k['share'] for k in rr['members']])[i-4]),money(rr['pool']+rr['replacement']),v['share'],split(money(rr['pool']+rr['replacement']),[k['share'] for k in rr['members']])[i-4],v['shared_cost'],v['saving'],rr['replacement'],int(y<=s.forecast_years),co['ind'][i-4]['attendance']*(1+s.attendance_growth_pct/100)**(y-1),v['setup']]
                proj.write_row(r-1,0,[model,y])
                for j,(f,z) in enumerate(zip(detail,cached),3): F(proj,r,j,'='+f,z,per if j==8 else fmt)
                detail_r+=1
            r=yr_r; result.write_row(r-1,0,[model,y])
            sq="'Forecast Detail'"; sumf=lambda c:f'SUM({sq}!{c}{start}:{c}{end})'
            active=y<=s.forecast_years
            ff=[sumf('D'),f"C{r}-{sumf('E')}",f"C{r}-{sumf('J')}",f"{sq}!L{start}",sumf('K'),f"IF(B{r}=1,{up},0)",f'E{r}-H{r}',f"G{r}/(1+{S('discount_rate_pct')}/100)^B{r}"]
            vv=[rr['revenue'],rr['independent_net'],rr['shared_net'],rr['replacement'],rr['saving'],rr['setup'],money(rr['shared_net']-rr['setup']),rr['saving']/(1+s.discount_rate_pct/100)**y]
            for j,(f,v) in enumerate(zip(ff,vv),3):F(result,r,j,f'=IF(B{r}<={S("forecast_years")},{f},"")',v if active else '')
            yr_r+=1
        balance=-p['upfront']; first=0 if p['upfront']==0 else None
        for month in range(1,61):
            r=pay_r; y=(month-1)//12; active=month<=s.forecast_years*12
            savings=p['rows'][y]['saving']/12
            if active: balance+=savings
            flag=first is None and active and balance>=-1e-8
            if flag:first=month
            pay.write_row(r-1,0,[model,month])
            F(pay,r,3,f'=IF(B{r}<={S("forecast_years")}*12,Forecast!G{beg+y}/12,"")',savings if active else '')
            F(pay,r,4,f'=IF(ISNUMBER(C{r}),'+(f'C{r}-Forecast!H{beg}' if month==1 else f'D{r-1}+C{r}')+',"")',balance if active else '')
            F(pay,r,5,f'=IF(AND(ISNUMBER(D{r}),D{r}>=-0.00000001,COUNT(E${pp}:E${r-1})=0),B{r},"")' if month>1 else f'=IF(AND(ISNUMBER(D{r}),D{r}>=-0.00000001),B{r},"")',month if flag else '')
            pay_r+=1
        r=modidx+4; modelsum.write(r-1,0,model)
        summary=[f'Forecast!H{beg}',rnd(f'SUM(Forecast!G{beg}:G{yr_r-1})-B{r}'),rnd(f'SUM(Forecast!J{beg}:J{yr_r-1})-B{r}'),
                 f'IF(B{r}=0,0,IF(COUNT(Payback!E{pp}:E{pay_r-1})=0,"",MIN(Payback!E{pp}:E{pay_r-1})))']
        for j,(f,z) in enumerate(zip(summary,[actual['upfront'],actual['cumulative'],actual['npv'],actual['payback']]),2):F(modelsum,r,j,'='+f,z)
    sens=sheet('Sensitivity',L('Monthly savings: lease vs attendance','Ahorro mensual: alquiler y asistencia'),[L('Rent change','Variación del alquiler'),'-20%','0%','+20%'])
    for r,shift in enumerate([-.10,0,.10],4):
        sens.write(r-1,0,shift,per)
        for j,att in enumerate([-.20,0,.20],1):
            components=[]
            af=1+att
            # Group saving change from retained processing or direct costs nets to zero, as those costs are present on both sides.
            formula=f"ROUND(SUM(Monthly!M4:M{last})-SUM(Monthly!P4:P{last})-Pool!B14-Pool!B4*A{r}+0*({af}),2)"
            v=money(sum(x['saving'] for x in co['rules'][s.allocation_rule]['rows'])-cp['lease']*shift)
            F(sens,r,j+1,'='+formula,v)
    sens.write(8,0,L('Attendance adjusts group net income below, not pure cost savings. The same direct costs and fees are retained on both sides.','La asistencia cambia el resultado del grupo, no el ahorro puro; los costos directos y las comisiones se mantienen en ambos casos.'),wrap)
    sens.set_row(8,68)
    for r,shift in enumerate([-.1,0,.1],12):
        sens.write(r-1,0,shift,per)
        for j,att in enumerate([-.2,0,.2],1):
            af=1+att
            nfs=[]; nc=[]
            for i,m in enumerate(ms,4):
                rev=rnd(f"Monthly!C{i}*{af}*{M('price_per_class',i)}+{M('other_monthly_income',i)}")
                var=rnd(f"Monthly!B{i}*{M('per_class_variable_cost',i)}+Monthly!C{i}*{af}*{M('per_student_variable_cost',i)}+{rev}*{M('payment_fee_pct',i)}/100")
                nfs.append(f'{rev}-({var}+Monthly!P{i}-Monthly!L{i})')
            sim=compare(sc,af,1+shift)
            F(sens,r,j+1,'='+rnd('+'.join(nfs)+f'-Pool!B14-Pool!B4*A{r}'),money(sum(x['net'] for x in sim['rules'][s.allocation_rule]['rows'])))
    a=sheet('Capacity Slots',L('Schedule overlap snapshot','Copia de choques horarios'),[T('member'),T('affected_member'),T('day'),T('window')])
    for r,(m,k,d,x,y) in enumerate(cap['collisions'],3):a.write_row(r,0,[m,k,T(['Mon','Tue','Wed','Thu','Fri','Sat','Sun'][d]),f'{x//60:02}:{x%60:02}–{y//60:02}:{y%60:02}'])
    a=sheet('Stress',L('36-month stress snapshot: first member exits month 6, 12-month repayment','Copia a 36 meses: sale el primer miembro en el mes 6, reembolso de 12 meses'),[T('shock'),T('month'),T('reserve_end'),T('runway'),T('repayment')]+[m.display_name for m in ms])
    r=3
    for k,v in stress_tests(sc).items():
        for point in v['timeline']:
            a.write_row(r,0,[T('shock_'+k),point['month'],point['reserve'],point['runway'],point['payment'],*point['net']],fmt);r+=1
    w.close();return buf.getvalue()

