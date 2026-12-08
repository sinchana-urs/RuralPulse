import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

pdf_path = r"C:\Users\Sinchana T Urs\OneDrive\Desktop\IBMHp\RuralPulse\MINISTERIAL_PROJECT_PROPOSAL\Ministerial_Executive_Brief.pdf"
doc = SimpleDocTemplate(
    pdf_path,
    pagesize=A4,
    leftMargin=36,
    rightMargin=36,
    topMargin=32,
    bottomMargin=32
)

styles = getSampleStyleSheet()

c_navy = colors.HexColor('#0A192F')
c_teal = colors.HexColor('#0D9488')
c_gold = colors.HexColor('#D97706')
c_dark = colors.HexColor('#1E293B')
c_border = colors.HexColor('#CBD5E1')
highlight_fill = colors.HexColor('#CCFBF1')

title_style = ParagraphStyle('DocTitle', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=15, leading=19, textColor=c_navy, spaceAfter=2)
subtitle_style = ParagraphStyle('DocSubTitle', parent=styles['Normal'], fontName='Helvetica', fontSize=8, leading=11, textColor=c_teal, spaceAfter=5)
sec_heading = ParagraphStyle('SecHeading', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=9.5, leading=12, textColor=c_navy, spaceBefore=4, spaceAfter=2)
body_text = ParagraphStyle('BodyTextCustom', parent=styles['Normal'], fontName='Helvetica', fontSize=7.5, leading=10, textColor=c_dark)
bold_body = ParagraphStyle('BoldBody', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=7.5, leading=10, textColor=c_dark)

story = []

# Header
h1_p = Paragraph('<b>GOVERNMENT OF KARNATAKA</b><br/><font color="#0D9488">DEPARTMENT OF HEALTH & FAMILY WELFARE</font>', ParagraphStyle('H1', fontName='Helvetica', fontSize=7.5, leading=9.5, textColor=c_navy))
h2_p = Paragraph('<b>STRATEGIC POLICY MEMORANDUM</b><br/><font color="#D97706">CONFIDENTIAL // FOR MINISTERIAL CONSIDERATION</font>', ParagraphStyle('H2', fontName='Helvetica', fontSize=7.5, leading=9.5, textColor=c_dark, alignment=2))
hdr_table = Table([[h1_p, h2_p]], colWidths=[270, 252])
hdr_table.setStyle(TableStyle([
    ('BOTTOMPADDING', (0,0), (-1,-1), 2),
    ('TOPPADDING', (0,0), (-1,-1), 0),
    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ('LINEBELOW', (0,0), (-1,-1), 1.2, c_navy),
]))
story.append(hdr_table)
story.append(Spacer(1, 4))

story.append(Paragraph('RURALPULSE: KARNATAKA RURAL HEALTHCARE INTELLIGENCE SYSTEM', title_style))
story.append(Paragraph('Spatial Intelligence & Vulnerability Decision Support across 30,771 LGD Settlements', subtitle_style))
story.append(HRFlowable(width='100%', thickness=0.75, color=c_teal, spaceAfter=5))

# Executive Summary Box
sum_html = '<b>EXECUTIVE SUMMARY & CORE PROPOSITION:</b><br/>Karnataka operates 720+ Primary and Community Health Centres and an active Mobile Medical Unit (MMU) fleet. However, macro district health averages conceal acute, isolated vulnerabilities in remote unpaved hamlets, coastal cutoff zones, and tribal forest pockets. <b>RuralPulse</b> is an existing, verified software platform engineered to provide <b>settlement-level spatial intelligence across all 30,771 Local Government Directory (LGD) villages</b>. It synthesizes 10 healthcare and accessibility dimensions into an explainable 0–100 Vulnerability Index, shifting field health operations from static pre-planned tour calendars to risk-directed, evidence-based public health interventions.'
sum_table = Table([[Paragraph(sum_html, body_text)]], colWidths=[522])
sum_table.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F0FDFA')),
    ('BOX', (0,0), (-1,-1), 0.8, c_teal),
    ('TOPPADDING', (0,0), (-1,-1), 4),
    ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ('LEFTPADDING', (0,0), (-1,-1), 6),
    ('RIGHTPADDING', (0,0), (-1,-1), 6),
]))
story.append(sum_table)
story.append(Spacer(1, 4))

# Trinity
story.append(Paragraph('1. STRATEGIC OPERATIONAL TRINITY: HOW RURALPULSE DELIVERS PUBLIC VALUE', sec_heading))
t_col1 = Paragraph('<b>1. IDENTIFY</b><br/><font color="#0D9488">Granular Last-Mile Detection</font><br/>• Maps all 30,771 Karnataka LGD villages with geo-coordinates.<br/>• Eliminates statistical blind spots where high infant malnutrition or travel cutoffs are hidden by district averages.<br/>• Operates strictly on settlement-level aggregate indicators without individual patient records.', body_text)
t_col2 = Paragraph('<b>2. PRIORITISE</b><br/><font color="#0D9488">Explainable Scoring Engine</font><br/>• Computes an explainable 0–100 Vulnerability Index across 10 dimensions: travel time to PHC, flood barriers, ANC deficits, immunization dropouts, and SAM/MAM.<br/>• Explicitly identifies the root driver of distress so officers understand <i>why</i> a village is suffering.', body_text)
t_col3 = Paragraph('<b>3. COORDINATE</b><br/><font color="#0D9488">Dynamic Resource Routing</font><br/>• Replaces fixed monthly MMU tour dates with risk-prioritised routing.<br/>• Automatically generates auditable intervention plans for high-risk hamlets.<br/>• <b>Strict Human Oversight:</b> Purely decision support; dispatches require explicit DHO review and sign-off.', body_text)
trin_table = Table([[t_col1, t_col2, t_col3]], colWidths=[174, 174, 174])
trin_table.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F8FAFC')),
    ('BOX', (0,0), (-1,-1), 0.5, c_border),
    ('INNERGRID', (0,0), (-1,-1), 0.5, c_border),
    ('TOPPADDING', (0,0), (-1,-1), 3),
    ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ('LEFTPADDING', (0,0), (-1,-1), 4),
    ('RIGHTPADDING', (0,0), (-1,-1), 4),
    ('VALIGN', (0,0), (-1,-1), 'TOP'),
]))
story.append(trin_table)
story.append(Spacer(1, 4))

# Pilot Table
story.append(Paragraph('2. PROPOSED 5-DISTRICT CONTROLLED PILOT (4 GEOGRAPHICAL ARCHETYPES)', sec_heading))
pilot_data = [
    ['Archetype / Terrain', 'Constituent Districts', 'Taluks', 'LGD Villages', 'Rural Pop.', 'Primary Public Health Focus'],
    ['1. Coastal & Western Ghats', 'Dakshina Kannada (Code: 534)', '9', '422', '5,42,369', 'Monsoon flood barriers, road cutoffs, travel times to PHC'],
    ['2. Peri-Urban Corridor', 'Bengaluru Rural (526) & Urban (525)', '9', '2,064', '26,92,653', 'Migrant settlements, rapid density shifts, PHC load strain'],
    ['3. Southern Heritage / Forest', 'Mysuru (Code: 545)', '9', '1,384', '18,12,568', 'Tribal forest hamlets (Hunsur, HD Kote), maternal ANC gaps'],
    ['4. Northern Deccan Arid Plain', 'Bagalkote (Code: 524)', '10', '627', '8,22,407', 'Heatwave stress, malnutrition SAM/MAM, MMU route planning'],
    ['TOTAL PILOT COVERAGE', '5 Districts (4 Archetypes)', '37 Taluks', '4,497 Villages', '58,69,997', '14.61% of Karnataka rural villages | 15.42% of state PHCs']
]
p_table = Table([[Paragraph(c, bold_body if r_idx in [0, 5] else body_text) for c in row] for r_idx, row in enumerate(pilot_data)], colWidths=[105, 120, 38, 55, 64, 140])
p_table.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,0), c_navy),
    ('TEXTCOLOR', (0,0), (-1,0), colors.white),
    ('BACKGROUND', (0,-1), (-1,-1), highlight_fill),
    ('BOX', (0,0), (-1,-1), 0.5, c_border),
    ('INNERGRID', (0,0), (-1,-1), 0.5, c_border),
    ('TOPPADDING', (0,0), (-1,-1), 2),
    ('BOTTOMPADDING', (0,0), (-1,-1), 2),
    ('LEFTPADDING', (0,0), (-1,-1), 3),
    ('RIGHTPADDING', (0,0), (-1,-1), 3),
    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
]))
story.append(p_table)

story.append(PageBreak())

# PAGE 2
story.append(Paragraph('3. CURRENT TECHNICAL READINESS, DEPENDENCIES & REMEDIATION', sec_heading))
readiness_summary = [
    ['Component', 'Current Prototype Reality', 'Remediation Required for Pilot Launch', 'Mandatory Pre-Pilot?'],
    ['Authentication & Passwords', 'Single-iteration SHA-256 with prototype backdoor bypass.', 'Upgrade to Argon2id / bcrypt; completely purge bypass logic.', 'MANDATORY (Pre-Pilot)'],
    ['API Authorization', '/vulnerability/kpis lacks token check in prototype.', 'Enforce Depends(get_current_user) on ALL REST endpoints.', 'MANDATORY (Pre-Pilot)'],
    ['Database Layer', 'Single-file SQLite (66 MB) with 30,771 seeded villages.', 'Migrate to Enterprise PostgreSQL + PostGIS with spatial indexing.', 'MANDATORY (Pre-Pilot)'],
    ['External Data Connectors', 'Standalone scripts; falls back to deterministic rule engine.', 'Operate on monthly batch CSVs; live API sync planned for Phase 2.', 'Optional (Fallback Works)'],
    ['Third-Party Security Audit', 'No formal independent vulnerability assessment done.', 'Engage CERT-In empaneled auditor for formal VAPT certificate.', 'MANDATORY (Pre-Scale)']
]
r_table = Table([[Paragraph(c, bold_body if r_idx == 0 else body_text) for c in row] for r_idx, row in enumerate(readiness_summary)], colWidths=[110, 145, 185, 82])
r_table.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,0), c_teal),
    ('TEXTCOLOR', (0,0), (-1,0), colors.white),
    ('BOX', (0,0), (-1,-1), 0.5, c_border),
    ('INNERGRID', (0,0), (-1,-1), 0.5, c_border),
    ('TOPPADDING', (0,0), (-1,-1), 2.5),
    ('BOTTOMPADDING', (0,0), (-1,-1), 2.5),
    ('LEFTPADDING', (0,0), (-1,-1), 4),
    ('RIGHTPADDING', (0,0), (-1,-1), 4),
    ('VALIGN', (0,0), (-1,-1), 'TOP'),
]))
story.append(r_table)
story.append(Spacer(1, 4))

story.append(Paragraph('4. ITEMISED BUDGET ARCHITECTURE (PILOT VS. STATEWIDE SCALE)', sec_heading))
budget_data = [
    ['Expenditure Head', 'Phase 1: 5-District Pilot (12 Months)', 'Phase 2: Statewide Scale (24 Months)', 'Cost Basis & Standard Alignment'],
    ['Core Engineering & PostGIS Migration', '₹ 21,10,000', '₹ 36,00,000', 'CeG / NIC Senior Specialist Empanelment Norms'],
    ['Secure Cloud Hosting (KSDC / MeitY)', '₹ 7,20,000', '₹ 28,80,000', 'MeitY Cloud Empaneled Compute & DB Cluster Tariffs'],
    ['CERT-In Security Audit & VAPT', '₹ 5,00,000', '₹ 11,00,000', 'Mandatory Third-Party Auditor Certification Rates'],
    ['Capacity Building, DHO/THO Workshops', '₹ 12,20,000', '₹ 32,00,000', '5 District Workshops + Dedicated Helpdesk Engineer'],
    ['Independent Academic Evaluation & Study', '₹ 2,50,000', '₹ 6,50,000', 'Mid-Term & End-Term Public Health Institute Studies'],
    ['Administrative & Technical Contingency', '₹ 4,80,000', '₹ 12,00,000', 'Standard 10% Capital Contingency Buffer'],
    ['Base Estimated Outlay (Excl. Tax)', '₹ 52,80,000', '₹ 1,36,30,000', 'Direct Project Technical & Operational Expenditure'],
    ['Applicable GST (@ 18% Statutory)', '₹ 9,50,400', '₹ 24,53,400', 'Statutory Goods & Services Tax on Professional Services'],
    ['GROSS ESTIMATED BUDGET OUTLAY', '₹ 62,30,400 (~₹ 62.3 Lakhs)', '₹ 1,60,83,400 (~₹ 1.61 Crores)', 'Gross Sanction Envelope (Inclusive of Taxes & Contingency)'],
    ['Calculated Cost Per Rural Beneficiary', '₹ 1.06 per citizen (58.7L pop)', '₹ 0.40 per citizen (4.04 Cr pop)', 'High-efficiency public health infrastructure investment']
]
b_table = Table([[Paragraph(c, bold_body if r_idx in [0, 9] else body_text) for c in row] for r_idx, row in enumerate(budget_data)], colWidths=[150, 110, 115, 147])
b_table.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,0), c_navy),
    ('TEXTCOLOR', (0,0), (-1,0), colors.white),
    ('BACKGROUND', (0,9), (-1,9), highlight_fill),
    ('BOX', (0,0), (-1,-1), 0.5, c_border),
    ('INNERGRID', (0,0), (-1,-1), 0.5, c_border),
    ('TOPPADDING', (0,0), (-1,-1), 2),
    ('BOTTOMPADDING', (0,0), (-1,-1), 2),
    ('LEFTPADDING', (0,0), (-1,-1), 4),
    ('RIGHTPADDING', (0,0), (-1,-1), 4),
    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
]))
story.append(b_table)
story.append(Spacer(1, 4))

story.append(Paragraph('5. SPECIFIC ADMINISTRATIVE REQUESTS SUBMITTED TO THE HONOURABLE HEALTH MINISTER', sec_heading))
req_html = 'The Department of Health & Family Welfare is respectfully requested to consider the following initial administrative steps:<br/><b>1. In-Principle Consideration:</b> Grant in-principle consideration of the RuralPulse spatial intelligence framework for technical review by the Department.<br/><b>2. Departmental Nodal Officer:</b> Designate an officer (e.g., Joint Director - Planning or State Surveillance Officer, NHM) to steer technical evaluation and coordinate pilot modalities.<br/><b>3. Technical Architecture Review:</b> Refer the system architecture to the Centre for e-Governance (CeG) / NIC Karnataka for security, hosting, and compliance review.<br/><b>4. Permission for 5-District Pilot:</b> Sanction a controlled 12-month pilot across <b>Dakshina Kannada, Bengaluru Rural, Bengaluru Urban, Mysuru, and Bagalkote</b> under DHO administrative oversight.<br/><b>5. Identification of Data Access Pathways:</b> Provide guidance on official data-sharing mechanisms for monthly anonymised HMIS and Poshan Tracker reporting extracts.'
req_box = Table([[Paragraph(req_html, body_text)]], colWidths=[522])
req_box.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F8FAFC')),
    ('BOX', (0,0), (-1,-1), 0.8, c_navy),
    ('TOPPADDING', (0,0), (-1,-1), 4),
    ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ('LEFTPADDING', (0,0), (-1,-1), 6),
    ('RIGHTPADDING', (0,0), (-1,-1), 6),
]))
story.append(req_box)
story.append(Spacer(1, 6))

sign_p1 = Paragraph('<b>Submitted Respectfully for Consideration:</b><br/>Public Health Technology & Health Systems Strategic Advisory Team', body_text)
sign_p2 = Paragraph('<b>Dated:</b> November 2026<br/><b>Location:</b> Bengaluru, Karnataka', ParagraphStyle('D', fontName='Helvetica', fontSize=7.5, alignment=2))
s_table = Table([[sign_p1, sign_p2]], colWidths=[350, 172])
story.append(s_table)

doc.build(story)
print("Ministerial_Executive_Brief.pdf generated successfully!")
