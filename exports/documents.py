"""Four-page bilingual partnership brief."""
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak
from engine.model import *
GREEN=colors.HexColor('#33383C');INK=colors.HexColor('#222222'); MUTED=colors.HexColor('#4C5053'); PALE=colors.HexColor('#F4F4F4');LINE=colors.HexColor('#D7D7D7')
style={
 'label':ParagraphStyle('label',fontName='Helvetica-Bold',fontSize=9,leading=12,textColor=GREEN,spaceAfter=10),
 'h1':ParagraphStyle('h1',fontName='Helvetica-Bold',fontSize=20,leading=24,textColor=INK,spaceAfter=12),
 'h2':ParagraphStyle('h2',fontName='Helvetica-Bold',fontSize=13,leading=16,textColor=GREEN,spaceBefore=7,spaceAfter=6),
 'body':ParagraphStyle('body',fontSize=10,leading=14,textColor=INK,spaceAfter=7),
 'small':ParagraphStyle('small',fontSize=8.5,leading=11,textColor=MUTED,spaceAfter=6),
 'th':ParagraphStyle('th',fontName='Helvetica-Bold',fontSize=8.5,leading=10,textColor=INK),
 'td':ParagraphStyle('td',fontSize=8.5,leading=10,textColor=INK)}
def P(x,n='body'):return Paragraph(escape(str(x)).replace('\n','<br/>'),style[n])
def table(rows,widths):
    t=Table([[P(v,'th' if not i else 'td') for v in r] for i,r in enumerate(rows)],colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E6E6E6')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,PALE]),('LINEBELOW',(0,-1),(-1,-1),.5,LINE),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
    return t
def make_pdf(story,document_title):
    out=BytesIO()
    doc=SimpleDocTemplate(out,pagesize=letter,leftMargin=42,rightMargin=42,topMargin=42,bottomMargin=46,title=document_title,author='ColectivaCapital / ChiEAC')
    def footer(c,d):
        c.setStrokeColor(LINE);c.line(42,37,570,37);c.setFont('Helvetica',8);c.setFillColor(MUTED)
        c.drawString(42,24,'ColectivaCapital   /   Chicago Education Advocacy Cooperative'); c.drawRightString(570,24,str(d.page))
    doc.build(story,onFirstPage=footer,onLaterPages=footer); return out.getvalue()
def price(x):
    if x is None:return '—'
    return ('($'+f'{-x:,.2f}'+')') if x<0 else '$'+f'{x:,.2f}'
def percent(x):return '—' if x is None else f'{x:.1%}'

def partnership_pdf(sc,sample_label=False):
    s=sc.shared; c=compare(sc); r=c['rules'][s.allocation_rule]; e=equity_waterfall(sc,c); h=stress_tests(sc)
    proj={k:forecast(sc,k) for k in MODELS}; story=[]
    tr=json.loads((BASE/'i18n/translations.json').read_text())
    for lang in ['en','es']:
        es=lang=='es'; T=lambda k:tr.get(k,{}).get(lang,k); L=lambda en,es_:es_ if es else en
        story += [P('ColectivaCapital / ChiEAC: '+L('SCENARIO SUMMARY','RESUMEN DEL ESCENARIO'),'label'),
          P(L('Partnership financial summary','Resumen financiero de la alianza'),'h1'),
          P(L('Monthly comparison, estimated in USD. All values reflect the scenario entered.','Comparación mensual estimada en USD. Todas las cifras reflejan el escenario ingresado.')),
          P(L('ILLUSTRATIVE CHICAGO SCENARIO. Not based on actual instructor records.','ESCENARIO ILUSTRATIVO DE CHICAGO. No contiene datos reales de instructores.') if sample_label else L('Planning illustration. Not an audited statement or funding decision.','Ejemplo de planificación. No es un estado auditado ni una decisión de financiación.'),'small'),
          P(f"{T('allocation_rule')}: {T(s.allocation_rule)}  |  {T('business_model')}: {T(s.business_model)}  |  {T('members')}: {len(sc.members)}",'h2')]
        rows=[[T('member'),T('revenue'),T('ind_cost'),T('shared_cost'),T('saving'),T('saving_pct')]]
        for v in r['rows']: rows.append([v['name'],price(v['revenue']),price(v['ind_cost']),price(v['cost']),price(v['saving']),percent(v['saving_pct'])])
        sums={k:sum(v[k] for v in r['rows']) for k in ('revenue','ind_cost','cost','saving')}
        rows.append(['TOTAL',price(sums['revenue']),price(sums['ind_cost']),price(sums['cost']),price(sums['saving']),percent(ratio(sums['saving'],sums['ind_cost']))])
        cap=c['pool']['capacity']; checks=r['checks']
        story += [table(rows,[123,81,81,81,81,69]),Spacer(1,8),
          P(L(f"Capacity: {cap['requested']:g} of {cap['available']:g} hours/week requested. {len(cap['collisions'])} pairwise availability overlaps; {cap['missing']} missing availability grids.",
              f"Capacidad: {cap['requested']:g} de {cap['available']:g} horas semanales solicitadas. {len(cap['collisions'])} coincidencias entre pares; {cap['missing']} horarios no registrados.")),
          P(L(f"Fairness: {'all members save' if checks['all_better'] else 'not every member saves'}; {checks['use_flags']} cost/use flags and {checks['affordability_flags']} affordability flags. Savings-rate spread: {percent(checks['spread'])}.",
              f"Equidad: {'todos ahorran' if checks['all_better'] else 'no todos ahorran'}; {checks['use_flags']} alertas de uso y costo y {checks['affordability_flags']} de asequibilidad. Brecha de ahorro: {percent(checks['spread'])}.")),
          P(L('Before committing','Antes de comprometerse'),'h2'),
          P(L('Confirm the schedule and lease, compare two sharing rules, and agree in writing on reserves and exit repayment. Verify every assumption and seek professional advice before using the results to sign or borrow.',
              'Confirme horarios y contrato, compare dos reglas y acuerde por escrito la reserva y el reembolso por salida. Valide los supuestos y busque asesoría profesional antes de firmar o pedir financiación.')),
          PageBreak(),
          P('ColectivaCapital / ChiEAC: '+L('RISK AND OUTLOOK','RIESGO Y PROYECCIÓN'),'label'),
          P(L('Financial outlook & risks','Proyección financiera y riesgos'),'h1'),
          P(L(f"{s.forecast_years}-year horizon; discount rate {s.discount_rate_pct:g}%; annual rent escalation {s.rent_escalator_pct:g}%.",
              f"Horizonte de {s.forecast_years} años; descuento {s.discount_rate_pct:g}%; aumento anual de alquiler {s.rent_escalator_pct:g}%."))]
        rr=[[T('business_model'),T('upfront'),T('cumulative'),T('npv'),T('payback')]]
        for k,v in proj.items():rr.append([T(k),price(v['upfront']),price(v['cumulative']),price(v['npv']),T('not_reached') if v['payback'] is None else v['payback']])
        story+=[table(rr,[151,92,100,91,82]),Spacer(1,6),P(L('NPV deducts setup at time zero. Savings include shared equipment replacements. Results are before tax and exclude financing.',
          'El VPN resta la inversión en el momento cero. Se incluye reposición de equipo común. No se incluyen impuestos ni financiación.'),'small'),
          P(L('Capital and reserve','Capital y reserva'),'h2')]
        cc=[[T('member'),T('contribution'),T('ownership'),T('patronage'),T('capital_return')]]+[[m.display_name,price(e['contrib'][i]),percent(e['capital_weights'][i]),price(e['patronage'][i]),price(e['capital_return'][i])] for i,m in enumerate(sc.members)]
        if len(cc)>8: cc=cc[:7]+[[L('Remaining instructors','Instructores restantes'),price(sum(e['contrib'][6:])),percent(sum(e['capital_weights'][6:])),price(sum(e['patronage'][6:])),price(sum(e['capital_return'][6:]))]]
        story += [table(cc,[151,92,100,91,82]),Spacer(1,6),
          P(L(f"Monthly surplus: {price(e['surplus'])}; reserve contribution: {price(e['reserve_add'])}; ending reserve: {price(e['reserve_end'])}; target: {price(e['reserve_target'])}.",
              f"Excedente mensual: {price(e['surplus'])}; aporte a reserva: {price(e['reserve_add'])}; reserva final: {price(e['reserve_end'])}; meta: {price(e['reserve_target'])}."),'small'),
          P(L('Minimum reserve over 36 months','Reserva mínima en 36 meses'),'h2'),
          table([[T('shock_attendance'),T('shock_rent'),T('shock_cancel'),T('shock_exit')],
                 [price(h[x]['low_reserve']) for x in ('attendance','rent','cancel','exit')]],[129,129,129,129]),
          Spacer(1,6),P(L(f"Exit/cancellation: {sc.members[0].display_name}; exit in month 6, repay over 12 months. Negative reserve indicates a funding gap. In individual mode, the surplus is already-included savings, not additional income.",
          f"Salida o cancelación: {sc.members[0].display_name}; salida en el mes 6, reembolso en 12 meses. Una reserva negativa indica falta de fondos. Con ingresos individuales, el excedente ya está incluido en el ahorro."),'small')]
        if not es:story.append(PageBreak())
    return make_pdf(story,'ColectivaCapital | Partnership Financial Summary')

