import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def create_full_proposal():
    doc = docx.Document()
    
    # Page setup - Standard A4 with 0.8 inch margins
    sections = doc.sections
    for section in sections:
        section.page_width = Inches(8.27)
        section.page_height = Inches(11.69)
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    # Style colors (Navy, Teal, Gold, Slate)
    c_navy = RGBColor(10, 25, 47)       # #0A192F
    c_teal = RGBColor(13, 148, 136)     # #0D9488
    c_gold = RGBColor(217, 119, 6)      # #D97706
    c_dark = RGBColor(30, 41, 59)       # #1E293B
    c_muted = RGBColor(100, 116, 139)   # #64748B

    def set_cell_background(cell, hex_color):
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
        cell._tc.get_or_add_tcPr().append(shading)

    def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
        tcPr = cell._tc.get_or_add_tcPr()
        tcMar = OxmlElement('w:tcMar')
        for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
            node = OxmlElement(f'w:{m}')
            node.set(qn('w:w'), str(val))
            node.set(qn('w:type'), 'dxa')
            tcMar.append(node)
        tcPr.append(tcMar)

    def add_callout(text, title="STRATEGIC PRINCIPLE & POLICY SAFEGUARD"):
        tbl = doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        set_cell_background(cell, "F0FDFA")
        set_cell_margins(cell, top=140, bottom=140, left=200, right=200)
        
        # Border
        tcPr = cell._tc.get_or_add_tcPr()
        tcBorders = parse_xml(f'''
            <w:tcBorders {nsdecls("w")}>
                <w:top w:val="none"/>
                <w:left w:val="single" w:sz="24" w:space="0" w:color="0D9488"/>
                <w:bottom w:val="none"/>
                <w:right w:val="none"/>
            </w:tcBorders>
        ''')
        tcPr.append(tcBorders)

        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        
        run_t = p.add_run(f"{title}\n")
        run_t.font.name = "Calibri"
        run_t.font.size = Pt(9.5)
        run_t.font.bold = True
        run_t.font.color.rgb = c_teal

        run_b = p.add_run(text)
        run_b.font.name = "Calibri"
        run_b.font.size = Pt(9.5)
        run_b.font.italic = True
        run_b.font.color.rgb = c_dark
        doc.add_paragraph().paragraph_format.space_after = Pt(6)

    def add_heading_1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(16)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(15)
        run.font.bold = True
        run.font.color.rgb = c_navy
        return p

    def add_heading_2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(12)
        run.font.bold = True
        run.font.color.rgb = c_teal
        return p

    def add_heading_3(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(10.5)
        run.font.bold = True
        run.font.color.rgb = c_gold
        return p

    def add_body(text, space_after=6, bold=False):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(10)
        run.font.color.rgb = c_dark
        run.font.bold = bold
        return p

    def add_bullet(text, bold_prefix=""):
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.15
        if bold_prefix:
            run_p = p.add_run(bold_prefix)
            run_p.font.name = "Calibri"
            run_p.font.size = Pt(10)
            run_p.font.bold = True
            run_p.font.color.rgb = c_dark
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(10)
        run.font.color.rgb = c_dark
        return p

    def create_table(headers, data, col_widths, highlight_total=False):
        tbl = doc.add_table(rows=len(data) + 1, cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        
        # Header Row
        hdr_row = tbl.rows[0]
        for idx, h in enumerate(headers):
            cell = hdr_row.cells[idx]
            cell.width = Inches(col_widths[idx])
            set_cell_background(cell, "0A192F")
            set_cell_margins(cell, top=100, bottom=100, left=120, right=120)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(h)
            run.font.name = "Calibri"
            run.font.size = Pt(8.5)
            run.font.bold = True
            run.font.color.rgb = RGBColor(255, 255, 255)

        # Data Rows
        for r_idx, row_vals in enumerate(data):
            row = tbl.rows[r_idx + 1]
            is_last = (r_idx == len(data) - 1) and highlight_total
            bg_color = "F1F5F9" if r_idx % 2 == 1 else "FFFFFF"
            if is_last:
                bg_color = "CCFBF1"

            for c_idx, val in enumerate(row_vals):
                cell = row.cells[c_idx]
                cell.width = Inches(col_widths[c_idx])
                set_cell_background(cell, bg_color)
                set_cell_margins(cell, top=80, bottom=80, left=120, right=120)
                p = cell.paragraphs[0]
                run = p.add_run(str(val))
                run.font.name = "Calibri"
                run.font.size = Pt(8.5)
                run.font.color.rgb = c_dark
                if is_last or c_idx == 0:
                    run.font.bold = True
                if c_idx in [2, 3, 4] and ('₹' in str(val) or str(val).isdigit() or '%' in str(val)):
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                elif c_idx == 0 and len(str(val)) < 15:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                else:
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # ==========================================
    # 1. PREMIUM COVER PAGE
    # ==========================================
    doc.add_paragraph().paragraph_format.space_before = Pt(40)
    
    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_meta = p_meta.add_run("GOVERNMENT OF KARNATAKA\nDEPARTMENT OF HEALTH & FAMILY WELFARE\nNATIONAL HEALTH MISSION (KARNATAKA)")
    run_meta.font.name = "Calibri"
    run_meta.font.size = Pt(11)
    run_meta.font.bold = True
    run_meta.font.color.rgb = c_teal

    doc.add_paragraph().paragraph_format.space_before = Pt(50)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_title = p_title.add_run("RURALPULSE\n")
    run_title.font.name = "Calibri"
    run_title.font.size = Pt(32)
    run_title.font.bold = True
    run_title.font.color.rgb = c_navy

    run_sub = p_title.add_run("KARNATAKA RURAL HEALTHCARE INTELLIGENCE &\nSPATIAL DECISION SUPPORT SYSTEM")
    run_sub.font.name = "Calibri"
    run_sub.font.size = Pt(15)
    run_sub.font.bold = True
    run_sub.font.color.rgb = c_gold

    p_desc = doc.add_paragraph()
    p_desc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_desc.paragraph_format.space_before = Pt(20)
    run_desc = p_desc.add_run(
        "A Comprehensive Project Proposal for Multi-Terrain Public Health Vulnerability Mapping,\n"
        "Explainable Needs-Based Resource Allocation, and Dynamic Mobile Medical Unit (MMU) Dispatch\n"
        "Covering 30,771 Local Government Directory (LGD) Villages Across 31 Districts"
    )
    run_desc.font.name = "Calibri"
    run_desc.font.size = Pt(10.5)
    run_desc.font.color.rgb = c_dark

    doc.add_paragraph().paragraph_format.space_before = Pt(90)

    # Sign-off box on cover
    cover_box = doc.add_table(rows=2, cols=2)
    cover_box.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    c00 = cover_box.cell(0, 0)
    c00.width = Inches(3.3)
    p00 = c00.paragraphs[0]
    r00 = p00.add_run("SUBMITTED RESPECTFULLY TO:")
    r00.font.bold = True
    r00.font.size = Pt(9)
    r00.font.color.rgb = c_teal
    p00.add_run("\nThe Honourable Minister for Health & Family Welfare\nGovernment of Karnataka\nVidhana Soudha, Bengaluru")

    c01 = cover_box.cell(0, 1)
    c01.width = Inches(3.3)
    p01 = c01.paragraphs[0]
    r01 = p01.add_run("PROPOSAL COORDINATION:")
    r01.font.bold = True
    r01.font.size = Pt(9)
    r01.font.color.rgb = c_teal
    p01.add_run("\nOffice of the Mission Director\nNational Health Mission (NHM) Karnataka\nDirectorate of Health & Family Welfare Services")

    c10 = cover_box.cell(1, 0)
    p10 = c10.paragraphs[0]
    p10.paragraph_format.space_before = Pt(8)
    r10 = p10.add_run("PROPOSED PILOT FOOTPRINT:")
    r10.font.bold = True
    r10.font.size = Pt(9)
    r10.font.color.rgb = c_teal
    p10.add_run("\n5 Districts (4 Regional Archetypes):\nDakshina Kannada, Bengaluru Rural,\nBengaluru Urban, Mysuru & Bagalkote")

    c11 = cover_box.cell(1, 1)
    p11 = c11.paragraphs[0]
    p11.paragraph_format.space_before = Pt(8)
    r11 = p11.add_run("DATE & DOCUMENT VERSION:")
    r11.font.bold = True
    r11.font.size = Pt(9)
    r11.font.color.rgb = c_teal
    p11.add_run("\nNovember 2026 // Version 1.0 Final\nClassification: Official Strategic Memorandum\nRef: KA-HFW-RURALPULSE-2026-V1")

    for row in cover_box.rows:
        for cell in row.cells:
            set_cell_background(cell, "F8FAFC")
            set_cell_margins(cell, 80, 80, 100, 100)
            for p_in in cell.paragraphs:
                for r_in in p_in.runs:
                    r_in.font.name = "Calibri"
                    if not r_in.font.size:
                        r_in.font.size = Pt(9)

    doc.add_page_break()

    # ==========================================
    # 2. EXECUTIVE BRIEFING
    # ==========================================
    add_heading_1("1. EXECUTIVE SUMMARY & STRATEGIC RATIONALE")
    add_body(
        "Karnataka's public healthcare infrastructure is recognized among the most comprehensive in the Indian Union. "
        "With over 720 mapped Primary Health Centres (PHCs) and Community Health Centres (CHCs), 30,771 rural Local "
        "Government Directory (LGD) settlements, and an active fleet of Mobile Medical Units (MMUs) operating under "
        "the National Health Mission (NHM), the state possesses the physical assets required to deliver universal primary care. "
        "However, administrative monitoring currently relies on macro district-level aggregations that inevitably mask acute, "
        "localized public health distress in deeply isolated rural pockets."
    )
    add_body(
        "RuralPulse is an existing, verified healthcare spatial intelligence and decision-support platform designed to bridge this "
        "last-mile divide. Developed around the 30,771 official LGD rural villages of Karnataka, RuralPulse computes an explainable "
        "10-dimensional Vulnerability Index (0–100 scale) for every single settlement. By synthesizing physical travel times to "
        "the nearest PHC, unpaved road cutoffs, monsoon flood hazards, infant malnutrition (SAM/MAM) burdens, and maternal ANC deficits, "
        "the system enables state and district health leaders to shift from static, calendar-based mobile unit scheduling to dynamic, "
        "risk-prioritized healthcare outreach."
    )
    add_callout(
        "RuralPulse is engineered strictly as an administrative planning and spatial decision-support system. It operates on "
        "settlement-level aggregate indicators without individual patient records. It does not replace registered medical practitioners "
        "or make autonomous dispatch decisions; all recommendations require explicit sign-off by designated District Health Officers (DHOs).",
        "HUMAN-IN-THE-LOOP HEALTH SYSTEMS GOVERNANCE"
    )

    add_heading_2("1.1 The Operational Trinity: Identify • Prioritise • Coordinate")
    add_bullet("Settlement-level spatial visibility across 30,771 Karnataka LGD villages, unmasking hidden vulnerability clusters obscured by district averages.", "1. IDENTIFY: ")
    add_bullet("Multi-criteria explainable scoring engine synthesizing 10 health and infrastructure dimensions into an auditable 0–100 index.", "2. PRIORITISE: ")
    add_bullet("Dynamic routing and actionable mission plans for Mobile Medical Unit (MMU) fleets and outreach camps, backed by tamper-evident audit logging.", "3. COORDINATE: ")

    # ==========================================
    # 3. BACKGROUND & PUBLIC HEALTH CONTEXT
    # ==========================================
    add_heading_1("2. BACKGROUND & PUBLIC HEALTH CONTEXT IN KARNATAKA")
    add_body(
        "Under the leadership of the Department of Health & Family Welfare, Karnataka has made commendable strides in maternal, "
        "infant, and primary healthcare delivery. Programmes such as Ayushman Bharat - Arogya Karnataka (AB-ArK), the Suvarna Arogya "
        "Suraksha Trust (SAST), and the expansion of Ayushman Bharat Health and Wellness Centres (AB-HWCs) have significantly expanded "
        "financial protection and institutional delivery rates."
    )
    add_body(
        "Despite these systemic advances, significant spatial disparities persist across Karnataka's diverse agro-climatic zones. "
        "The Western Ghats and coastal belt face severe seasonal monsoon cutoffs; the northern Deccan plains experience acute seasonal "
        "heatwave stress and elevated child malnutrition; southern forest fringes house isolated tribal communities with severe travel "
        "barriers; and peri-urban corridors around Bengaluru undergo rapid demographic shifts that overwhelm legacy primary health centres."
    )

    add_heading_2("2.1 The Last-Mile Spatial Divide & The 'Average District' Fallacy")
    add_body(
        "Under current administrative reporting mechanisms (such as HMIS and NFHS-5), data is consolidated at the district or taluk "
        "level. While administratively convenient, this aggregation creates a dangerous 'statistical masking' effect. A district reporting "
        "an institutional delivery rate of 94% may conceal interior forest hamlets where the delivery rate is under 60% due to an unpaved "
        "40-minute riverine travel barrier. RuralPulse resolves this challenge by operating at the village level—the true unit of healthcare access."
    )

    # ==========================================
    # 4. 4-REGION PILOT ARCHETYPE PROFILE
    # ==========================================
    add_heading_1("3. VALIDATED 5-DISTRICT PILOT GEOGRAPHICAL ARCHETYPES")
    add_body(
        "To rigorously validate RuralPulse under real-world conditions prior to statewide rollout, a 12-month controlled pilot is "
        "proposed across five representative districts grouped into four distinct geographical archetypes. This structure ensures that "
        "the system is validated across all terrain, climatic, and demographic realities of Karnataka."
    )

    pilot_headers = ["Geographical Archetype", "Constituent Districts", "LGD Code", "Taluks", "LGD Villages", "Rural Population", "PHCs/CHCs"]
    pilot_table_data = [
        ["1. Coastal & Western Ghats", "Dakshina Kannada", "534", "9 Taluks", "422", "5,42,369", "27"],
        ["2. Peri-Urban Economic Hub", "Bengaluru Urban", "525", "5 Taluks", "960", "12,34,278", "15"],
        ["", "Bengaluru Rural", "526", "4 Taluks", "1,104", "14,58,375", "12"],
        ["3. Southern Heritage & Forest", "Mysuru", "545", "9 Taluks", "1,384", "18,12,568", "27"],
        ["4. Northern Deccan Plain", "Bagalkote", "524", "10 Taluks", "627", "8,22,407", "30"],
        ["TOTAL PILOT FOOTPRINT", "5 Target Districts", "—", "37 Taluks", "4,497", "58,69,997", "111"],
        ["TOTAL KARNATAKA PROVENANCE", "All 31 Districts", "—", "240 Taluks", "30,771", "4,03,83,263", "720"]
    ]
    create_table(pilot_headers, pilot_table_data, [1.5, 1.3, 0.6, 0.7, 0.7, 1.0, 0.6], highlight_total=True)

    add_body(
        "The proposed pilot encompasses exactly 14.61% of all Karnataka rural villages (4,497 / 30,771) and 15.42% of mapped primary "
        "healthcare facilities (111 / 720), directly impacting 58.70 Lakh rural citizens across 37 sub-district taluks."
    )

    # ==========================================
    # 5. CORE SYSTEM ARCHITECTURE
    # ==========================================
    add_heading_1("4. SYSTEM ARCHITECTURE & 10-DIMENSIONAL SCORING METHODOLOGY")
    add_body(
        "RuralPulse is built upon a resilient, modern technology stack: a Python 3.12 / FastAPI asynchronous core delivering 26 verified "
        "RESTful API endpoints, paired with an enterprise Next.js 14 App Router web portal styled with government design tokens. "
        "At its analytical core lies a deterministic, multi-criteria vulnerability evaluation engine."
    )

    add_heading_2("4.1 The 10-Dimensional Vulnerability Index (0–100 Scale)")
    add_body(
        "Rather than relying on uninterpretable 'black-box' artificial intelligence, RuralPulse calculates vulnerability using transparent, "
        "statistically grounded multi-factor weighting. Every village score can be audited by health officers down to its exact point contributions:"
    )

    scoring_headers = ["Dimension", "Weight", "Primary Data Source", "Key Operational Indicators Evaluated"]
    scoring_data = [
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
        ["TOTAL VULNERABILITY SCORE", "100%", "Integrated Framework", "0–100 Composite Score: Low (0-29), Medium (30-49), High (50-69), Critical (70-100)"]
    ]
    create_table(scoring_headers, scoring_data, [1.4, 0.6, 1.4, 3.0], highlight_total=True)

    # ==========================================
    # 6. DEDICATED SECTION 15: TECHNICAL READINESS
    # ==========================================
    add_heading_1("5. CURRENT PROJECT STATUS, TECHNICAL READINESS AND FULL-SCALE REQUIREMENTS")
    add_body(
        "In strict compliance with standards of technical integrity, RuralPulse is presented not as an unverified turnkey product, "
        "but as an existing developed solution with proven functional capabilities, accompanied by a clearly identified engineering "
        "and compliance pathway toward pilot execution and statewide deployment."
    )

    add_heading_2("5.1 Dedicated Readiness & Technical Dependency Matrix")
    
    comp_headers = ["Component", "Current Codebase Status", "Required to Complete Full Implementation", "Specific Government Support Required"]
    comp_data = [
        [
            "Core Software",
            "VERIFIED FUNCTIONAL BASELINE\n• FastAPI backend (26 endpoints active)\n• Next.js 14 App Router UI (10 routes)\n• Deterministic 10-D scoring engine\n• 4-tier JWT RBAC authentication\n• Local SQLite database operational",
            "REMAINING ENGINEERING\n• Migrate SQLite to Enterprise PostGIS / PostgreSQL on State Data Centre\n• Implement vector tile clustering for simultaneous 30,771-point map rendering\n• Hardened Celery/Redis nightly rescoring queues",
            "Department of Health & Family Welfare sanction for official state deployment architecture and technical steering committee review."
        ],
        [
            "External APIs",
            "VERIFIED FALLBACK ARCHITECTURE\n• Recommender gracefully falls back to zero-downtime deterministic rule engine\n• Standalone weather sync module exists but uses public demo endpoints",
            "OFFICIAL API INTEGRATION\n• IMD Weather & Cyclone alert API credentials\n• Enterprise AI model access (watsonx.ai or NIC AI Cloud) for generative recommendations\n• Government SMS Gateway for ANM alerts",
            "Official API access approvals and inter-departmental data exchange MOUs with IMD, NIC, and Center for e-Governance (CeG)."
        ],
        [
            "Government Integration",
            "VERIFIED LGD CENSUS BASELINE\n• Seeded with official 30,771 Karnataka LGD villages, 720 PHCs/CHCs, 240 taluks\n• Uses standardized CSV structures based on NHM reporting formats",
            "PRODUCTION DATA SYNC\n• Automated read-only sync with Karnataka HMIS\n• Poshan Tracker Anganwadi caseload connector\n• Live GPS telemetry link with 108 Arogya Kavacha fleet tracker\n• DVDMS medicine stock API linkage",
            "Principal Secretary (Health) authorization directing HMIS, WCD (Poshan Tracker), and NHM IT divisions to provision secure read-only connectors."
        ],
        [
            "Hosting & Infrastructure",
            "VERIFIED LOCAL EXECUTION\n• Runs on 127.0.0.1:8008 and localhost:3000\n• Docker container specifications exist",
            "PRODUCTION HOSTING\n• Staging on Karnataka State Data Centre (KSDC) or MeitY Cloud (NIC MeghRaj / AWS GovCloud)\n• Dual-zone failover, SSL TLS 1.3, HAProxy",
            "Sanction and server resource allocation within Karnataka State Data Centre (KSDC) managed by CeG."
        ],
        [
            "Security & Compliance",
            "VERIFIED CRYPTOGRAPHIC BASE\n• SHA-256 hash-chained audit ledger\n• Zero plain-text passwords (salted)\n• Role-guarded API dependencies",
            "MANDATORY AUDIT & FIXES\n• Complete Third-Party VAPT by CERT-In empaneled auditor\n• Upgrade to Argon2id / bcrypt hashing\n• Purge prototype backdoor pass bypass\n• ABDM compliance & DPDP Act 2023 review",
            "Departmental empanelment of CERT-In certifying agency and issuance of formal security clearance certificate for portal go-live."
        ],
        [
            "Pilot Deployment",
            "VERIFIED 4-ROLE PERSONAS\n• State Admin, DHO, MMU Coordinator, Sys Admin personas verified locally",
            "FIELD ROLLOUT EXECUTION\n• Real user accounts for DHOs/THOs across 5 pilot districts\n• Standard Operating Procedure (SOP) manual for dynamic MMU dispatch\n• 2-day capacity building training workshops",
            "Official Government Order (GO) notifying the 5-District Pilot, mandating DHOs and MMU fleet supervisors to adopt vulnerability scores for routing."
        ]
    ]
    create_table(comp_headers, comp_data, [1.1, 1.8, 1.8, 1.7])

    add_heading_2("5.2 Four-Stage Implementation Maturity Model")
    add_bullet("Local SQLite database, hardcoded prototype auth fallbacks, offline deterministic scoring, 500-village map render cap. (COMPLETED & VERIFIED)", "Stage 1: Working Prototype (Current State) — ")
    add_bullet("PostgreSQL/PostGIS migration, Argon2id hashing, complete removal of password backdoors, token checks enforced across all API routes, 5-district field accounts. (MONTHS 1–3)", "Stage 2: Pilot-Ready System (Phase 1 Target) — ")
    add_bullet("Staging on Karnataka SDC, CERT-In VAPT clearance certificate, high-availability cluster, vector tile clustering for all 30,771 villages, automated nightly rescoring. (MONTHS 4–9)", "Stage 3: Production-Ready System (Pre-Scale Target) — ")
    add_bullet("Deployment across all 31 Karnataka districts, live automated HMIS/Poshan Tracker/DVDMS connectors, full ABDM ABHA ID integration, mobile PWA for PHCs. (MONTHS 10–24)", "Stage 4: Statewide Scale (Phase 2 Target) — ")

    # ==========================================
    # 7. SECURITY REMEDIATION PLAN
    # ==========================================
    add_heading_1("6. SECURITY REVIEW & MANDATORY REMEDIATION CHECKLIST")
    add_body(
        "A rigorous, line-by-line security review of the prototype codebase revealed specific prototype-stage vulnerabilities. "
        "The table below itemizes the mandatory remediations that must be implemented prior to deploying RuralPulse in any government environment:"
    )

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
    create_table(sec_headers, sec_data, [1.3, 2.0, 2.1, 1.0])

    # ==========================================
    # 8. FINANCIAL ARCHITECTURE & BUDGET
    # ==========================================
    add_heading_1("7. ITEMIZED BUDGET & FINANCIAL ARCHITECTURE")
    add_body(
        "All budget estimates are derived from established Karnataka State Centre for e-Governance (CeG) empanelment rates, National "
        "Informatics Centre (NIC) compute standards, and CERT-In audit tariff norms. Figures are presented transparently with quantities, "
        "unit metrics, statutory taxes, and contingency allocations."
    )

    add_heading_2("7.1 Phase 1: 5-District Pilot Budget Breakdown (12 Months)")
    
    b1_headers = ["Head", "Line Item Description", "Quantity / Metric", "Unit Rate (INR)", "Total Amount (INR)", "Expense Type"]
    b1_data = [
        ["1.1", "Lead Full-Stack Software Architect & System Integrator", "3 Man-Months", "₹ 2,20,000", "₹ 6,60,000", "CapEx"],
        ["1.2", "Senior Spatial Data Engineer (PostgreSQL/PostGIS Migration)", "4 Man-Months", "₹ 1,60,000", "₹ 6,40,000", "CapEx"],
        ["1.3", "Frontend Geospatial Engineer (Leaflet Vector Tile Clustering)", "3 Man-Months", "₹ 1,50,000", "₹ 4,50,000", "CapEx"],
        ["1.4", "Cybersecurity Engineer (Argon2id, Secret Mgmt, Auth Fixes)", "2 Man-Months", "₹ 1,80,000", "₹ 3,60,000", "CapEx"],
        ["2.1", "High-Performance Application Server (4 vCPU, 16GB RAM, SSD)", "12 Months (Primary+Staging)", "₹ 18,000", "₹ 2,16,000", "OpEx"],
        ["2.2", "Managed Enterprise PostGIS Database Cluster (8 vCPU, 32GB RAM)", "12 Months", "₹ 28,000", "₹ 3,36,000", "OpEx"],
        ["2.3", "Disaster Recovery Geo-Replicated Object Storage & Backup Vault", "12 Months (1 TB Vault)", "₹ 5,000", "₹ 60,000", "OpEx"],
        ["2.4", "Enterprise WAF, SSL TLS 1.3 & DDoS Mitigation Gateway", "12 Months", "₹ 9,000", "₹ 1,08,000", "OpEx"],
        ["3.1", "Comprehensive Third-Party Application VAPT Audit (Pre-Go-Live)", "1 Lumpsum Audit", "₹ 3,50,000", "₹ 3,50,000", "CapEx"],
        ["3.2", "Vulnerability Remediation Validation & Final Clearance Certificate", "1 Lumpsum Retest", "₹ 1,50,000", "₹ 1,50,000", "CapEx"],
        ["4.1", "IMD Weather & Monsoon Warning Feed Parser Module", "1 Lumpsum Connector", "₹ 1,20,000", "₹ 1,20,000", "CapEx"],
        ["4.2", "High-Volume Transactional Government SMS & Alert Gateway", "2,40,000 SMS Credits", "₹ 0.15/SMS", "₹ 3,60,000", "OpEx"],
        ["5.1", "District Capacity Workshops (DK, Blr U, Blr R, Mys, Bagalkote)", "5 District Sessions", "₹ 75,000", "₹ 3,75,000", "OpEx"],
        ["5.2", "Bilingual Operating Manuals, Video SOPs & Mobile Field Guides", "1 Bilingual Suite", "₹ 1,25,000", "₹ 1,25,000", "OpEx"],
        ["5.3", "Dedicated L2/L3 Field Operations Support Specialist & Helpdesk", "12 Months", "₹ 60,000", "₹ 7,20,000", "OpEx"],
        ["6.1", "Independent Academic Mid-Term Evaluation & Impact Study", "1 Study (Public Health Inst.)", "₹ 2,50,000", "₹ 2,50,000", "Evaluation"],
        ["7.1", "Administrative & Technical Contingency Buffer (10% of CapEx)", "10% CapEx Allocation", "Lumpsum", "₹ 4,80,000", "Contingency"],
        ["SUBTOTAL", "Direct Pilot Expenditure (Excl. Taxes)", "12 Months Duration", "—", "₹ 52,80,000", "Base Outlay"],
        ["GST", "Applicable Goods & Services Tax (GST @ 18% Statutory)", "Statutory Tax Rate", "18%", "₹ 9,50,400", "Tax"],
        ["TOTAL", "GROSS PHASE 1 PILOT BUDGET ENVELOPE (INCL. GST & CONTINGENCY)", "All Inclusive", "—", "₹ 62,30,400", "Gross Sanction"]
    ]
    create_table(b1_headers, b1_data, [0.6, 2.5, 1.2, 0.9, 1.0, 0.8], highlight_total=True)

    add_heading_2("7.2 Phase 2: Statewide Expansion Budget Summary (24 Months)")
    add_body(
        "Following successful pilot evaluation, Phase 2 scales RuralPulse across all 31 districts, 240 taluks, and 30,771 villages. "
        "The gross estimated statewide budget envelope is ₹ 1,60,83,400 (~₹ 1.61 Crores), inclusive of automated HMIS/Poshan connectors, "
        "ABDM certification, statewide district workshops, 2 years of 24x7 L2/L3 helpdesk support, and statutory GST."
    )

    add_callout(
        "COST-PER-BENEFICIARY INVESTMENT METRICS:\n"
        "• Phase 1 Pilot: ₹ 1.06 per rural citizen across 58.7 Lakh population in the 4,497 pilot villages.\n"
        "• Phase 2 Statewide: ₹ 0.40 per rural citizen across 4.04 Crore rural population in all 30,771 villages.\n"
        "This positions RuralPulse as one of the most cost-effective digital public health infrastructure investments in Karnataka.",
        "EXECUTIVE FINANCIAL EFFICIENCY ANALYSIS"
    )

    # ==========================================
    # 9. ACTIONABLE MINISTERIAL REQUESTS
    # ==========================================
    add_heading_1("8. SPECIFIC ACTIONABLE PRAYERS SUBMITTED TO THE HEALTH MINISTER")
    add_body(
        "To operationalize this initiative with appropriate administrative rigor and governance oversight, the Department of Health & "
        "Family Welfare is respectfully requested to consider the following phased administrative steps:"
    )

    add_bullet("Formal acceptance of the RuralPulse concept note for technical review by the Department of Health & Family Welfare.", "1. In-Principle Consideration: ")
    add_bullet("Nomination of a senior officer (e.g., Joint Director - Planning or State Surveillance Officer, NHM) to coordinate technical evaluation, review pilot parameters, and oversee security remediation.", "2. Designation of Departmental Nodal Officer: ")
    add_bullet("Referral of the system architecture to the Centre for e-Governance (CeG) and National Informatics Centre (NIC) Karnataka for hosting, security, and infrastructure evaluation on the Karnataka State Data Centre (KSDC).", "3. Technical Architecture Evaluation: ")
    add_bullet("Sanction for a controlled 12-month pilot deployment across Dakshina Kannada, Bengaluru Rural, Bengaluru Urban, Mysuru, and Bagalkote under District Health Officer (DHO) administrative oversight.", "4. Permission for Controlled 5-District Pilot: ")
    add_bullet("Departmental guidance and procedural clearance to establish official data-sharing mechanisms for monthly anonymised HMIS and Poshan Tracker reporting extracts.", "5. Identification of Data Access Pathways: ")

    # ==========================================
    # 10. ANNEXURES
    # ==========================================
    add_heading_1("9. ANNEXURE: 31-DISTRICT CENSUS BASELINE SUMMARY")
    add_body(
        "The complete Karnataka state health intelligence baseline comprises 31 districts, 240 taluks, 720 facilities, and 30,771 LGD settlements. "
        "The top 10 districts by village density are summarized below:"
    )

    ann_headers = ["Rank", "District Name", "District Code", "Mapped LGD Villages", "Mapped Primary Facilities", "Baseline Status"]
    ann_data = [
        ["1", "Tumakuru", "548", "2,744", "45 Facilities", "Baseline Census Mapped"],
        ["2", "Hassan", "538", "2,602", "36 Facilities", "Baseline Census Mapped"],
        ["3", "Kolar", "541", "1,825", "30 Facilities", "Baseline Census Mapped"],
        ["4", "Shivamogga", "546", "1,633", "27 Facilities", "Baseline Census Mapped"],
        ["5", "Chikkaballapura", "531", "1,558", "24 Facilities", "Baseline Census Mapped"],
        ["6", "Mandya", "544", "1,528", "28 Facilities", "Baseline Census Mapped"],
        ["7", "Chikkamagaluru", "532", "1,442", "25 Facilities", "Baseline Census Mapped"],
        ["8", "Belagavi", "527", "1,398", "42 Facilities", "Baseline Census Mapped"],
        ["9", "Mysuru (Pilot)", "545", "1,384", "27 Facilities", "Active Pilot District"],
        ["10", "Davanagere", "535", "1,265", "22 Facilities", "Baseline Census Mapped"],
        ["—", "All Other 21 Districts", "—", "13,392", "414 Facilities", "Baseline Census Mapped"],
        ["STATEWIDE", "Karnataka Statewide Total", "State Code: 29", "30,771 Villages", "720 Facilities", "100% Karnataka Provenance"]
    ]
    create_table(ann_headers, ann_data, [0.6, 1.8, 1.0, 1.4, 1.4, 1.4], highlight_total=True)

    out_docx = r"C:\Users\Sinchana T Urs\OneDrive\Desktop\IBMHp\RuralPulse\MINISTERIAL_PROJECT_PROPOSAL\Complete_Project_Proposal.docx"
    doc.save(out_docx)
    print("Complete_Project_Proposal.docx generated successfully!")

if __name__ == "__main__":
    create_full_proposal()
