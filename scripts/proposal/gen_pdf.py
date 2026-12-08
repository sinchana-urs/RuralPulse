import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas

pdf_path = r"C:\Users\Sinchana T Urs\OneDrive\Desktop\IBMHp\RuralPulse\MINISTERIAL_PROJECT_PROPOSAL\Complete_Project_Proposal.pdf"

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_page_decorations(self, page_count):
        if self._pageNumber == 1:
            return  # Suppress running header/footer on cover page

        self.saveState()
        self.setFont("Helvetica", 7.5)
        self.setFillColor(colors.HexColor("#475569"))

        # Running Header
        self.drawString(54, 800, "GOVERNMENT OF KARNATAKA // DEPARTMENT OF HEALTH & FAMILY WELFARE")
        self.drawRightString(541, 800, "RURALPULSE: STRATEGIC HEALTH INTELLIGENCE MEMORANDUM")
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.5)
        self.line(54, 794, 541, 794)

        # Running Footer
        self.line(54, 45, 541, 45)
        self.drawString(54, 34, "CONFIDENTIAL // FOR MINISTERIAL CONSIDERATION ONLY")
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(541, 34, page_text)
        self.restoreState()

def build_pdf():
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    c_navy = colors.HexColor('#0A192F')
    c_teal = colors.HexColor('#0D9488')
    c_gold = colors.HexColor('#D97706')
    c_dark = colors.HexColor('#1E293B')
    c_border = colors.HexColor('#CBD5E1')
    c_highlight = colors.HexColor('#CCFBF1')

    title_cov = ParagraphStyle('CovTitle', fontName='Helvetica-Bold', fontSize=24, leading=28, textColor=c_navy, alignment=1)
    sub_cov = ParagraphStyle('CovSub', fontName='Helvetica-Bold', fontSize=12, leading=16, textColor=c_gold, alignment=1)
    dept_cov = ParagraphStyle('CovDept', fontName='Helvetica-Bold', fontSize=9.5, leading=13, textColor=c_teal, alignment=1)
    
    h1 = ParagraphStyle('H1', fontName='Helvetica-Bold', fontSize=13, leading=17, textColor=c_navy, spaceBefore=14, spaceAfter=5, keepWithNext=True)
    h2 = ParagraphStyle('H2', fontName='Helvetica-Bold', fontSize=10.5, leading=14, textColor=c_teal, spaceBefore=10, spaceAfter=3, keepWithNext=True)
    
    body = ParagraphStyle('Body', fontName='Helvetica', fontSize=8, leading=11, textColor=c_dark, spaceAfter=4)
    body_bold = ParagraphStyle('BodyB', fontName='Helvetica-Bold', fontSize=8, leading=11, textColor=c_dark)
    bullet = ParagraphStyle('Bull', fontName='Helvetica', fontSize=8, leading=11, textColor=c_dark, spaceAfter=2.5, leftIndent=12)

    def add_callout(text, heading="STRATEGIC GOVERNANCE PRINCIPLE"):
        p_head = Paragraph(f"<b>{heading}</b>", ParagraphStyle('CH', fontName='Helvetica-Bold', fontSize=8.5, leading=11, textColor=c_teal))
        p_text = Paragraph(f"<i>{text}</i>", ParagraphStyle('CT', fontName='Helvetica', fontSize=8, leading=10.5, textColor=c_dark))
        t = Table([[p_head], [p_text]], colWidths=[487])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F0FDFA')),
            ('BOX', (0,0), (-1,-1), 0.75, c_teal),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
            ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ]))
        return t

    def format_table(headers, data, col_widths, highlight_total=False):
        th = [Paragraph(f"<b>{h}</b>", ParagraphStyle('TH', fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, textColor=colors.white, alignment=1)) for h in headers]
        rows = [th]
        for r_idx, row in enumerate(data):
            r_cells = []
            is_last = (r_idx == len(data) - 1) and highlight_total
            for c_idx, val in enumerate(row):
                align = 2 if ('₹' in str(val) or '%' in str(val) or (c_idx > 1 and str(val).replace(',', '').isdigit())) else (1 if c_idx == 0 and len(str(val)) < 8 else 0)
                st = ParagraphStyle('TC', fontName='Helvetica-Bold' if (is_last or c_idx == 0) else 'Helvetica', fontSize=7, leading=9, textColor=c_dark, alignment=align)
                r_cells.append(Paragraph(str(val).replace('\n', '<br/>'), st))
            rows.append(r_cells)

        t = Table(rows, colWidths=col_widths)
        t_style = [
            ('BACKGROUND', (0,0), (-1,0), c_navy),
            ('BOX', (0,0), (-1,-1), 0.5, c_border),
            ('INNERGRID', (0,0), (-1,-1), 0.5, c_border),
            ('TOPPADDING', (0,0), (-1,-1), 2.5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 2.5),
            ('LEFTPADDING', (0,0), (-1,-1), 4),
            ('RIGHTPADDING', (0,0), (-1,-1), 4),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ]
        for r_i in range(1, len(rows)):
            bg = colors.HexColor('#CCFBF1') if (r_i == len(rows)-1 and highlight_total) else (colors.HexColor('#F8FAFC') if r_i % 2 == 1 else colors.white)
            t_style.append(('BACKGROUND', (0, r_i), (-1, r_i), bg))
        t.setStyle(TableStyle(t_style))
        return t

    story = []

    # ==========================================
    # COVER PAGE
    # ==========================================
    story.append(Spacer(1, 40))
    story.append(Paragraph("GOVERNMENT OF KARNATAKA<br/>DEPARTMENT OF HEALTH & FAMILY WELFARE<br/>NATIONAL HEALTH MISSION (KARNATAKA)", dept_cov))
    story.append(Spacer(1, 60))
    story.append(Paragraph("RURALPULSE", title_cov))
    story.append(Spacer(1, 8))
    story.append(Paragraph("KARNATAKA RURAL HEALTHCARE INTELLIGENCE &<br/>SPATIAL DECISION SUPPORT SYSTEM", sub_cov))
    story.append(Spacer(1, 20))
    story.append(Paragraph(
        "A Comprehensive Project Proposal for Multi-Terrain Public Health Vulnerability Mapping,<br/>"
        "Explainable Needs-Based Resource Allocation, and Dynamic Mobile Medical Unit (MMU) Dispatch<br/>"
        "Covering 30,771 Local Government Directory (LGD) Villages Across 31 Districts",
        ParagraphStyle('CovDesc', fontName='Helvetica', fontSize=9.5, leading=14, textColor=c_dark, alignment=1)
    ))
    story.append(Spacer(1, 100))

    cov_meta = [
        [
            Paragraph("<b>SUBMITTED RESPECTFULLY TO:</b><br/>The Honourable Minister for Health & Family Welfare<br/>Government of Karnataka<br/>Vidhana Soudha, Bengaluru", body),
            Paragraph("<b>PROPOSAL COORDINATION:</b><br/>Office of the Mission Director<br/>National Health Mission (NHM) Karnataka<br/>Directorate of Health & Family Welfare", body)
        ],
        [
            Paragraph("<b>PROPOSED PILOT FOOTPRINT:</b><br/>5 Districts (4 Regional Archetypes):<br/>Dakshina Kannada, Bengaluru Rural,<br/>Bengaluru Urban, Mysuru & Bagalkote", body),
            Paragraph("<b>DOCUMENT CLASSIFICATION:</b><br/>Strategic Policy Memorandum<br/>November 2026 // Version 1.0 Final<br/>Ref: KA-HFW-RURALPULSE-2026", body)
        ]
    ]
    t_cov = Table(cov_meta, colWidths=[243, 244])
    t_cov.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F8FAFC')),
        ('BOX', (0,0), (-1,-1), 1, c_border),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
    ]))
    story.append(t_cov)
    story.append(PageBreak())

    # ==========================================
    # SECTION 1: EXECUTIVE SUMMARY
    # ==========================================
    story.append(Paragraph("1. EXECUTIVE SUMMARY & STRATEGIC RATIONALE", h1))
    story.append(Paragraph(
        "Karnataka's public healthcare infrastructure is recognized among the most progressive in India, operating over 720 "
        "Primary Health Centres (PHCs) and Community Health Centres (CHCs), 30,771 rural settlements, and active Mobile Medical "
        "Unit (MMU) fleets. However, administrative monitoring currently relies on macro district-level aggregations that "
        "inevitably mask acute, localized health distress in deeply isolated rural pockets.", body
    ))
    story.append(Paragraph(
        "<b>RuralPulse</b> is an existing, verified healthcare spatial intelligence platform designed to eliminate this blind spot. "
        "Built upon the 30,771 official Local Government Directory (LGD) villages of Karnataka, RuralPulse computes an explainable "
        "10-dimensional Vulnerability Index (0–100 scale) for every single settlement. By synthesizing travel barriers to PHCs, "
        "unpaved road cutoffs, monsoon flood hazards, infant malnutrition (SAM/MAM), and maternal care deficits, the system enables "
        "district leaders to shift from static calendar-based mobile unit scheduling to dynamic, risk-prioritized healthcare outreach.", body
    ))
    story.append(add_callout(
        "RuralPulse is engineered strictly as an administrative planning and spatial decision-support system. It operates on "
        "settlement-level aggregate indicators without individual patient records. It does not replace registered medical practitioners "
        "or make autonomous dispatch decisions; all recommendations require explicit sign-off by designated District Health Officers (DHOs).",
        "HUMAN-IN-THE-LOOP HEALTH SYSTEMS GOVERNANCE"
    ))
    story.append(Spacer(1, 4))
    story.append(Paragraph("1.1 The Operational Trinity: Identify • Prioritise • Coordinate", h2))
    story.append(Paragraph("• <b>1. IDENTIFY:</b> Settlement-level spatial visibility across 30,771 Karnataka LGD villages, unmasking hidden vulnerability clusters obscured by district averages.", bullet))
    story.append(Paragraph("• <b>2. PRIORITISE:</b> Multi-criteria explainable scoring engine synthesizing 10 health and infrastructure dimensions into an auditable 0–100 index.", bullet))
    story.append(Paragraph("• <b>3. COORDINATE:</b> Dynamic routing and actionable mission plans for Mobile Medical Unit (MMU) fleets and outreach camps, backed by tamper-evident audit logging.", bullet))

    # ==========================================
    # SECTION 2: 5-DISTRICT PILOT ARCHETYPES
    # ==========================================
    story.append(Paragraph("2. VALIDATED 5-DISTRICT PILOT GEOGRAPHICAL ARCHETYPES", h1))
    story.append(Paragraph(
        "To rigorously validate RuralPulse under real-world conditions prior to statewide rollout, a 12-month controlled pilot is "
        "proposed across five representative districts grouped into four distinct geographical archetypes:", body
    ))

    pilot_headers = ["Geographical Archetype", "Constituent Districts", "Code", "Taluks", "Villages", "Rural Pop.", "PHCs/CHCs"]
    pilot_data = [
        ["1. Coastal & Western Ghats", "Dakshina Kannada", "534", "9", "422", "5,42,369", "27"],
        ["2. Peri-Urban Corridor Hub", "Bengaluru Urban", "525", "5", "960", "12,34,278", "15"],
        ["", "Bengaluru Rural", "526", "4", "1,104", "14,58,375", "12"],
        ["3. Southern Heritage & Forest", "Mysuru", "545", "9", "1,384", "18,12,568", "27"],
        ["4. Northern Deccan Plain", "Bagalkote", "524", "10", "627", "8,22,407", "30"],
        ["TOTAL PILOT FOOTPRINT", "5 Target Districts", "—", "37", "4,497", "58,69,997", "111"],
        ["TOTAL KARNATAKA PROVENANCE", "All 31 Districts", "—", "240", "30,771", "4,03,83,263", "720"]
    ]
    story.append(format_table(pilot_headers, pilot_data, [105, 110, 32, 38, 48, 76, 50], highlight_total=True))
    story.append(Paragraph("<i>The pilot encompasses 14.61% of all Karnataka rural villages (4,497 / 30,771) and 15.42% of state PHCs/CHCs (111 / 720), directly impacting 58.70 Lakh rural citizens.</i>", body))

    # ==========================================
    # SECTION 3: SCORING METHODOLOGY
    # ==========================================
    story.append(Paragraph("3. SYSTEM ARCHITECTURE & 10-DIMENSIONAL SCORING METHODOLOGY", h1))
    story.append(Paragraph(
        "RuralPulse is built upon a verified FastAPI asynchronous core (26 endpoints) paired with an enterprise Next.js 14 web portal. "
        "At its analytical core lies a deterministic, multi-criteria vulnerability evaluation engine operating across 10 dimensions:", body
    ))

    score_headers = ["Dimension", "Weight", "Primary Data Source", "Key Operational Indicators Evaluated"]
    score_data = [
        ["1. Healthcare Accessibility", "20%", "GIS Accessibility Matrix", "Physical distance (km) and travel time (min) to nearest PHC/CHC; unpaved road penalty."],
        ["2. Maternal & Child Health", "15%", "HMIS District Catchment", "District ANC registration deficit; institutional delivery gap; high-risk pregnancy concentration."],
        ["3. Immunization Coverage", "15%", "HMIS Child Health Stream", "Full childhood immunization deficit (Pentavalent/MR dropouts under 5 years)."],
        ["4. Nutrition & Malnutrition", "10%", "Poshan Tracker Anganwadi", "Active Severe Acute Malnutrition (SAM) and Moderate Acute Malnutrition (MAM) cases."],
        ["5. Infrastructure Amenities", "10%", "Census Infrastructure", "Lack of tap drinking water, unpaved kutcha roads, electricity deficit, poor telecom connectivity."],
        ["6. Demographic Burden", "10%", "Census Demographics", "Ratio of children under 5, elderly population dependency, female literacy deficit."],
        ["7. Operational Resources", "5%", "Health Facility Master", "Medical officer and staff nurse vacancy rates at designated catchment PHC."],
        ["8. Weather Hazards", "5%", "IMD Meteorological Stream", "Real-time rainfall anomaly, flood hazard alerts, seasonal heatwave vulnerability."],
        ["9. Service Utilization", "5%", "HMIS PHC Outpatient", "PHC Outpatient Department (OPD) attendance deficit compared to rural population norm."],
        ["10. Historical Trend", "5%", "Epidemiological Registry", "Seasonal outbreak history (dengue, cholera, malaria spikes in preceding 24 months)."],
        ["TOTAL SCORE", "100%", "Integrated Framework", "0–100 Composite Score: Low (0-29), Medium (30-49), High (50-69), Critical (70-100)"]
    ]
    story.append(format_table(score_headers, score_data, [105, 42, 115, 225], highlight_total=True))

    story.append(PageBreak())

    # ==========================================
    # SECTION 4: TECHNICAL READINESS MATRIX
    # ==========================================
    story.append(Paragraph("4. CURRENT PROJECT STATUS & TECHNICAL READINESS MATRIX", h1))
    story.append(Paragraph(
        "RuralPulse is presented as an existing developed solution with proven functional capabilities, accompanied by a clearly "
        "identified engineering and compliance pathway toward pilot execution and statewide deployment:", body
    ))

    read_headers = ["Component", "Current Codebase Status", "Required to Complete Implementation", "Government Support Required"]
    read_data = [
        [
            "Core Software",
            "VERIFIED BASELINE:\nFastAPI backend (26 endpoints active)\nNext.js 14 App Router (10 routes)\nDeterministic 10-D scoring engine\n4-tier JWT RBAC authentication\nLocal SQLite database operational",
            "REMAINING ENGINEERING:\nMigrate to Enterprise PostGIS / PostgreSQL\nImplement vector tile clustering for 30,771 map points\nHardened Celery/Redis nightly rescoring queues",
            "Health Department sanction for official deployment architecture and technical steering review."
        ],
        [
            "External APIs",
            "VERIFIED FALLBACK:\nRecommender falls back to deterministic rule engine cleanly\nWeather sync exists but uses demo endpoints",
            "OFFICIAL API INTEGRATION:\nIMD Weather & Cyclone alert credentials\nEnterprise AI model access (watsonx / NIC Cloud)\nGovernment SMS Gateway for ANM alerts",
            "Official API access approvals and inter-departmental MOUs with IMD, NIC, and CeG."
        ],
        [
            "Govt Integration",
            "VERIFIED LGD BASELINE:\nSeeded with official 30,771 Karnataka LGD villages, 720 PHCs, 240 taluks\nStandardized CSV structures",
            "PRODUCTION DATA SYNC:\nAutomated read-only sync with Karnataka HMIS\nPoshan Tracker Anganwadi caseload connector\n108 Arogya Kavacha fleet tracker GPS link\nDVDMS medicine stock API linkage",
            "Principal Secretary (Health) authorization directing HMIS, WCD, and NHM IT divisions to provision read-only connectors."
        ],
        [
            "Hosting & Infra",
            "VERIFIED LOCAL EXECUTION:\nRuns on 127.0.0.1:8008 and localhost:3000\nDocker container specifications exist",
            "PRODUCTION HOSTING:\nStaging on Karnataka SDC or MeitY Cloud\nDual-zone failover, SSL TLS 1.3, HAProxy",
            "Server allocation within Karnataka State Data Centre (KSDC) managed by CeG."
        ],
        [
            "Security & Audit",
            "VERIFIED CRYPTO BASE:\nSHA-256 hash-chained audit ledger\nZero plain-text passwords\nRole-guarded API dependencies",
            "MANDATORY AUDIT & REMEDIATION:\nCERT-In VAPT audit certificate\nUpgrade to Argon2id / bcrypt hashing\nPurge prototype backdoor password bypass\nABDM compliance & DPDP Act 2023 review",
            "Departmental empanelment of CERT-In certifying agency and issuance of formal security clearance."
        ],
        [
            "Pilot Deployment",
            "VERIFIED PERSONAS:\nState Admin, DHO, MMU Coord, Sys Admin personas verified locally",
            "FIELD ROLLOUT:\nReal user accounts for DHOs/THOs across 5 pilot districts\nSOP manual for dynamic MMU dispatch\n2-day capacity building training workshops",
            "Government Order (GO) notifying the 5-District Pilot, mandating DHOs and MMU fleet supervisors to adopt scores."
        ]
    ]
    story.append(format_table(read_headers, read_data, [75, 137, 137, 138]))

    # ==========================================
    # SECTION 5: SECURITY REMEDIATION PLAN
    # ==========================================
    story.append(Paragraph("5. SECURITY REVIEW & MANDATORY REMEDIATION CHECKLIST", h1))
    story.append(Paragraph(
        "A rigorous line-by-line security review revealed prototype-stage vulnerabilities that must be remediated prior to government deployment:", body
    ))

    sec_headers = ["Security Control Area", "Current Prototype Reality in Codebase", "Required Production Remediation", "Mandatory for Pilot?"]
    sec_data = [
        ["1. Password Verification", "Line 17 of auth_service.py contains hardcoded bypass: if password in ['admin123', 'dho123']: return True", "Completely remove backdoor bypass; validate strictly against salted slow hash.", "MANDATORY (Pre-Pilot)"],
        ["2. Password Hashing Algorithm", "Line 11 uses single-iteration SHA-256 with static salt: sha256(salt:password).", "Upgrade to Argon2id or bcrypt (cost factor >= 12), conforming to MeitY guidelines.", "MANDATORY (Pre-Pilot)"],
        ["3. API Route Authorization", "/vulnerability/kpis and /geography/villages lack Depends(get_current_user) token check.", "Enforce strict JWT bearer authorization across ALL data endpoints.", "MANDATORY (Pre-Pilot)"],
        ["4. Cryptographic Secret Keys", "Default fallback JWT secret stored in plaintext config: 'karnataka-health-secret...'.", "Store JWT signing secret in external State Data Centre KeyVault / HSM.", "MANDATORY (Pre-Pilot)"],
        ["5. Token Lifecycle & Expiry", "Tokens issued with fixed 24-hour expiration and no token revocation or blacklist.", "Implement short-lived access tokens (60 min) with sliding refresh tokens and Redis blacklist.", "Recommended (Pilot)\nMandatory (Scale)"],
        ["6. Audit Log Immutability", "Audit logs stored in local SQLite database; vulnerable to local DB administrator tampering.", "Stream audit logs to write-once, read-many (WORM) storage or remote syslog server.", "Recommended (Pilot)\nMandatory (Scale)"],
        ["7. Independent VAPT Audit", "No third-party vulnerability assessment or penetration testing has been conducted.", "Engage CERT-In empaneled auditor for formal VAPT security clearance certificate.", "Mandatory for Production Go-Live"]
    ]
    story.append(format_table(sec_headers, sec_data, [85, 150, 165, 87]))

    # ==========================================
    # SECTION 6: BUDGET & FINANCIAL PLAN
    # ==========================================
    story.append(Paragraph("6. ITEMIZED BUDGET ARCHITECTURE (PILOT VS. STATEWIDE SCALE)", h1))
    story.append(Paragraph(
        "All budget estimates are derived from established Karnataka State Centre for e-Governance (CeG) empanelment rates, "
        "National Informatics Centre (NIC) compute standards, and CERT-In audit tariff norms:", body
    ))

    b_headers = ["Expenditure Head", "Phase 1: 5-District Pilot (12M)", "Phase 2: Statewide Scale (24M)", "Basis & Benchmark Alignment"]
    b_data = [
        ["Core Engineering & PostGIS Migration", "₹ 21,10,000", "₹ 36,00,000", "CeG / NIC Senior Specialist Empanelment Norms"],
        ["Secure Cloud Hosting (KSDC / MeitY)", "₹ 7,20,000", "₹ 28,80,000", "MeitY Cloud Empaneled Compute & DB Cluster Tariffs"],
        ["CERT-In Security Audit & VAPT", "₹ 5,00,000", "₹ 11,00,000", "Mandatory Third-Party Auditor Certification Rates"],
        ["Capacity Building, DHO/THO Workshops", "₹ 12,20,000", "₹ 32,00,000", "5 District Workshops + Dedicated Helpdesk Engineer"],
        ["Independent Academic Evaluation Study", "₹ 2,50,000", "₹ 6,50,000", "Mid-Term & End-Term Public Health Institute Studies"],
        ["Administrative & Technical Contingency", "₹ 4,80,000", "₹ 12,00,000", "Standard 10% Capital Contingency Buffer"],
        ["Base Estimated Outlay (Excl. Tax)", "₹ 52,80,000", "₹ 1,36,30,000", "Direct Technical & Operational Project Outlay"],
        ["Applicable GST (@ 18% Statutory)", "₹ 9,50,400", "₹ 24,53,400", "Statutory Goods & Services Tax on Professional Services"],
        ["GROSS ESTIMATED BUDGET OUTLAY", "₹ 62,30,400 (~₹ 62.3 Lakhs)", "₹ 1,60,83,400 (~₹ 1.61 Crores)", "Gross Sanction Envelope (Inclusive of Taxes & Contingency)"],
        ["Calculated Cost Per Rural Beneficiary", "₹ 1.06 per citizen (58.7L pop)", "₹ 0.40 per citizen (4.04 Cr pop)", "High-efficiency public health infrastructure investment"]
    ]
    story.append(format_table(b_headers, b_data, [145, 110, 115, 117], highlight_total=True))

    # ==========================================
    # SECTION 7: ACTIONABLE MINISTERIAL REQUESTS
    # ==========================================
    story.append(Paragraph("7. SPECIFIC ACTIONABLE PRAYERS SUBMITTED TO THE HEALTH MINISTER", h1))
    story.append(Paragraph(
        "To operationalize this initiative with appropriate administrative rigor and governance oversight, the Department of Health & "
        "Family Welfare is respectfully requested to consider the following initial administrative steps:", body
    ))
    story.append(Paragraph("• <b>1. In-Principle Consideration:</b> Grant in-principle consideration of the RuralPulse spatial intelligence framework for technical review by the Department.", bullet))
    story.append(Paragraph("• <b>2. Departmental Nodal Officer:</b> Designate an officer (e.g., Joint Director - Planning or State Surveillance Officer, NHM) to steer technical evaluation and coordinate pilot modalities.", bullet))
    story.append(Paragraph("• <b>3. Technical Architecture Review:</b> Refer the system architecture to the Centre for e-Governance (CeG) / NIC Karnataka for security, hosting, and compliance review on the Karnataka State Data Centre (KSDC).", bullet))
    story.append(Paragraph("• <b>4. Permission for 5-District Pilot:</b> Sanction a controlled 12-month pilot across <b>Dakshina Kannada, Bengaluru Rural, Bengaluru Urban, Mysuru, and Bagalkote</b> under DHO administrative oversight.", bullet))
    story.append(Paragraph("• <b>5. Identification of Data Access Pathways:</b> Provide guidance on official data-sharing mechanisms for monthly anonymised HMIS and Poshan Tracker reporting extracts.", bullet))

    story.append(Spacer(1, 10))
    story.append(add_callout(
        "Submitted respectfully for official consideration by the Public Health Technology & Health Systems Strategic Advisory Team.\n"
        "Bengaluru, Karnataka // November 2026",
        "OFFICIAL SUBMISSION MEMORANDUM"
    ))

    doc.build(story, canvasmaker=NumberedCanvas)
    print("Complete_Project_Proposal.pdf generated successfully!")

if __name__ == "__main__":
    build_pdf()
