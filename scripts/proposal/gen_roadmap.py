import os
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

pdf_path = r"C:\Users\Sinchana T Urs\OneDrive\Desktop\IBMHp\RuralPulse\MINISTERIAL_PROJECT_PROPOSAL\Project_Implementation_Roadmap.pdf"
doc = SimpleDocTemplate(
    pdf_path,
    pagesize=landscape(A4),
    leftMargin=36,
    rightMargin=36,
    topMargin=36,
    bottomMargin=36
)

styles = getSampleStyleSheet()

c_navy = colors.HexColor('#0A192F')
c_teal = colors.HexColor('#0D9488')
c_gold = colors.HexColor('#D97706')
c_dark = colors.HexColor('#1E293B')
c_border = colors.HexColor('#CBD5E1')
highlight_fill = colors.HexColor('#CCFBF1')

title_style = ParagraphStyle('DocTitle', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=18, leading=22, textColor=c_navy)
subtitle_style = ParagraphStyle('DocSubTitle', parent=styles['Normal'], fontName='Helvetica', fontSize=9, leading=12, textColor=c_teal, spaceAfter=8)
cell_header = ParagraphStyle('CellH', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=colors.white)
cell_body = ParagraphStyle('CellB', parent=styles['Normal'], fontName='Helvetica', fontSize=7.5, leading=10, textColor=c_dark)
cell_bold = ParagraphStyle('CellBold', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=7.5, leading=10, textColor=c_dark)

story = []

# Title Banner
story.append(Paragraph('RURALPULSE: STRATEGIC IMPLEMENTATION & DEPLOYMENT ROADMAP', title_style))
story.append(Paragraph('Structured 24-Month Phased Rollout Plan: From 5-District Prototype Validation to Statewide Scale Across All 31 Karnataka Districts', subtitle_style))
story.append(HRFlowable(width='100%', thickness=1, color=c_teal, spaceAfter=12))

# Roadmap Table
headers = ['Phase & Timeline', 'Operational Focus', 'Core Engineering & Security Deliverables', 'Field Deployment & Administrative Scope', 'Critical Governance Gates & Pre-Requisites']

data = [
    [
        'PHASE 1:\nPREPARATION\n(Months 1–3)',
        'Technical Hardening & Pilot Baseline Setup',
        '• Purge backdoor passwords from auth_service.py\n• Upgrade to Argon2id / bcrypt password hashing\n• Enforce Depends(get_current_user) on all endpoints\n• Migrate SQLite to Enterprise PostGIS / PostgreSQL\n• Ingest 5 pilot district baseline data (4,497 villages)',
        '• Engagement with CeG / NIC for SDC hosting\n• Formation of Project Steering Committee\n• Nomination of Departmental Nodal Officer (NHM)\n• Draft SOPs for risk-based MMU field dispatch\n• Finalize bilingual (Kannada/English) training manuals',
        'GATE 1:\n• Security remediation verified\n• In-principle pilot approval\n• Nodal Officer designated'
    ],
    [
        'PHASE 2:\nCONTROLLED PILOT\n(Months 4–9)',
        '5-District Multi-Terrain Field Validation',
        '• Deploy pilot instance on secure staging cloud\n• Set up daily IMD weather/flood feed parsing\n• Activate transactional SMS alert gateway\n• Enable real-time MMU mission tracking logs\n• Maintain tamper-evident audit ledger entries',
        '• Active deployment across 5 pilot districts:\n  - Dakshina Kannada (422 villages - Coastal/Ghats)\n  - Bengaluru Urban & Rural (2,064 villages - Peri-Urban)\n  - Mysuru (1,384 villages - Tribal/Forest hamlets)\n  - Bagalkote (627 villages - North Deccan Dry)\n• DHO & THO user workshops across all 37 taluks',
        'GATE 2 (Month 8):\n• Mid-Term Evaluation study\n• MMU outreach gains verified\n• DHO feedback incorporated'
    ],
    [
        'PHASE 3:\nPRODUCTION PREP\n(Months 10–12)',
        'CERT-In Audit & Enterprise Staging',
        '• Complete independent CERT-In empaneled VAPT\n• Resolve all identified security vulnerabilities\n• Stage high-availability cluster on Karnataka SDC\n• Implement vector tile server for all 30,771 villages\n• Set up geo-replicated automated disaster recovery',
        '• Consolidate pilot operational learnings\n• Publish Pilot Evaluation & Health Impact Report\n• Prepare State Cabinet Note for Statewide Scale\n• Conduct executive briefing for Health Minister\n• Finalize inter-departmental data-sharing protocols',
        'GATE 3:\n• CERT-In VAPT clearance cert\n• SDC hosting sanction\n• State Cabinet / Finance nod'
    ],
    [
        'PHASE 4:\nSTATEWIDE SCALE\n(Months 13–24)',
        'Full Karnataka Scale-Out (31 Districts)',
        '• Full deployment across all 31 Karnataka districts\n• Cover all 240 sub-district taluks & 30,771 LGD villages\n• Automated bi-directional sync with Karnataka HMIS\n• Poshan Tracker live Anganwadi caseload connector\n• Ayushman Bharat Digital Mission (ABDM) integration',
        '• Decentralized training for all 240 Taluk Health Officers\n• Standardize MMU dynamic dispatch across all state fleets\n• Mobile Progressive Web App (PWA) rollout for PHCs\n• Integrated emergency flood/epidemic command view\n• 24x7 dedicated state L2/L3 technical helpdesk',
        'GATE 4:\n• Statewide operational go-live\n• Annual independent audit\n• ABDM compliance signoff'
    ]
]

table_rows = []
table_rows.append([Paragraph(f'<b>{h}</b>', cell_header) for h in headers])

for r in data:
    row_cells = []
    for c_idx, cell_text in enumerate(r):
        text_with_br = cell_text.replace('\n', '<br/>')
        if c_idx == 0:
            row_cells.append(Paragraph(f'<b>{text_with_br}</b>', cell_bold))
        elif c_idx == 4:
            row_cells.append(Paragraph(f'<font color="#D97706"><b>{text_with_br}</b></font>', cell_bold))
        else:
            row_cells.append(Paragraph(text_with_br, cell_body))
    table_rows.append(row_cells)

t = Table(table_rows, colWidths=[95, 120, 235, 200, 115])
t.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,0), c_navy),
    ('BOX', (0,0), (-1,-1), 0.5, c_border),
    ('INNERGRID', (0,0), (-1,-1), 0.5, c_border),
    ('TOPPADDING', (0,0), (-1,-1), 6),
    ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ('LEFTPADDING', (0,0), (-1,-1), 6),
    ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ('BACKGROUND', (0,1), (0,-1), colors.HexColor('#F8FAFC')),
    ('BACKGROUND', (4,1), (4,-1), colors.HexColor('#FEF3C7')),
]))
story.append(t)
story.append(Spacer(1, 14))

# Footer Notes
footer_text = '''<b>GOVERNANCE PRINCIPLE & HUMAN-IN-THE-LOOP SAFEGUARD:</b><br/>
Throughout all phases, RuralPulse functions strictly as an administrative planning and spatial decision-support system. All vulnerability indices (0–100) are macro risk indicators, not clinical diagnoses. Every mobile medical unit dispatch, screening drive, or resource reallocation requires explicit review, modification, and sign-off by authorized departmental health officials (DHOs / THOs).'''
f_table = Table([[Paragraph(footer_text, ParagraphStyle('Foot', parent=styles['Normal'], fontName='Helvetica', fontSize=7.5, leading=10.5, textColor=c_dark))]], colWidths=[765])
f_table.setStyle(TableStyle([
    ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F0FDFA')),
    ('BOX', (0,0), (-1,-1), 0.8, c_teal),
    ('TOPPADDING', (0,0), (-1,-1), 5),
    ('BOTTOMPADDING', (0,0), (-1,-1), 5),
    ('LEFTPADDING', (0,0), (-1,-1), 8),
    ('RIGHTPADDING', (0,0), (-1,-1), 8),
]))
story.append(f_table)

doc.build(story)
print("Project_Implementation_Roadmap.pdf generated successfully!")
