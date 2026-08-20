import os
import sys
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted, PageBreak, Table, TableStyle, HRFlowable
from reportlab.pdfgen import canvas

# Workspace root
WORKSPACE_DIR = r"c:\Users\Miraclene Diandra.J\OneDrive\Documents\code_craze\FinGuard"
CODE_CRAZE_DIR = r"c:\Users\Miraclene Diandra.J\Downloads\code_craze\code_craze"
ARTIFACT_DIR = r"C:\Users\Miraclene Diandra.J\.gemini\antigravity-ide\brain\a504fd1d-652e-4efa-b32c-72f3442e296d"

DOCX_OUTPUT = os.path.join(WORKSPACE_DIR, "FinGuard_Complete_Codebase.docx")
PDF_OUTPUT = os.path.join(WORKSPACE_DIR, "FinGuard_Complete_Codebase.pdf")

# Files to collect
FILES_TO_INCLUDE = [
    ("FinGuard", r"c:\Users\Miraclene Diandra.J\OneDrive\Documents\code_craze\FinGuard", [
        "README.md",
        "render.yaml",
        "pyrightconfig.json",
        "database/schema.sql",
        "backend/main.py",
        "backend/database.py",
        "backend/input_processor.py",
        "backend/orchestrator.py",
        "backend/train_model.py",
        "backend/test_finguard.py",
        "backend/requirements.txt",
        "backend/pyrightconfig.json",
        "backend/agents/__init__.py",
        "backend/agents/communication_agent.py",
        "backend/agents/investment_agent.py",
        "backend/agents/manipulation_agent.py",
        "backend/agents/transaction_agent.py",
        "backend/models/fraud_model.py",
        "frontend/index.html",
        "frontend/styles.css",
        "frontend/app.js",
    ]),
    ("code_craze (Dashboard)", r"c:\Users\Miraclene Diandra.J\Downloads\code_craze\code_craze", [
        "dashboard/app.py",
        "backend/velocity_agent.py",
        "backend/fraud_model.py",
    ])
]

def load_file_contents():
    code_files = []
    for proj_name, base_path, file_list in FILES_TO_INCLUDE:
        for rel_path in file_list:
            full_path = os.path.join(base_path, rel_path.replace("/", os.sep))
            if os.path.exists(full_path) and os.path.isfile(full_path):
                try:
                    with open(full_path, "r", encoding="utf-8", errors="replace") as f:
                        content = f.read()
                    code_files.append({
                        "project": proj_name,
                        "rel_path": rel_path,
                        "full_path": full_path,
                        "content": content,
                        "lines": len(content.splitlines()),
                        "size": len(content.encode('utf-8'))
                    })
                except Exception as e:
                    print(f"Error reading {full_path}: {e}")
    return code_files

def create_docx(code_files):
    doc = Document()

    # Page margins
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)

    # Styles
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Segoe UI'
    normal_style.font.size = Pt(10.5)

    # Title Page
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.space_before = Pt(36)
    title_p.paragraph_format.space_after = Pt(12)
    run_title = title_p.add_run("FinGuard")
    run_title.font.name = 'Segoe UI Semibold'
    run_title.font.size = Pt(32)
    run_title.font.bold = True
    run_title.font.color.rgb = RGBColor(24, 43, 73) # Navy blue

    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_p.paragraph_format.space_after = Pt(24)
    run_sub = sub_p.add_run("Complete Project Source Code & Technical Documentation")
    run_sub.font.name = 'Segoe UI'
    run_sub.font.size = Pt(16)
    run_sub.font.color.rgb = RGBColor(100, 116, 139) # Muted slate

    meta_p = doc.add_paragraph()
    meta_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta_p.paragraph_format.space_after = Pt(48)
    run_meta = meta_p.add_run("Generated for FinGuard AI Financial Fraud Detection & Analytics System\nDate: August 20, 2026")
    run_meta.font.size = Pt(10)
    run_meta.font.italic = True
    run_meta.font.color.rgb = RGBColor(148, 163, 184)

    # Divider
    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    # Table of Contents Summary
    toc_heading = doc.add_heading(level=1)
    toc_run = toc_heading.add_run("Table of Contents / Included Modules")
    toc_run.font.name = 'Segoe UI'
    toc_run.font.color.rgb = RGBColor(30, 58, 138)

    toc_table = doc.add_table(rows=1, cols=4)
    toc_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr_cells = toc_table.rows[0].cells
    hdr_titles = ["Module / File", "Project Scope", "Lines", "Size (KB)"]
    for i, title in enumerate(hdr_titles):
        hdr_cells[i].text = title
        hdr_cells[i].paragraphs[0].runs[0].font.bold = True
        hdr_cells[i].paragraphs[0].runs[0].font.size = Pt(9.5)
        # Background shading for header
        shading = parse_xml(r'<w:shd {} w:fill="1E3A8A"/>'.format(nsdecls('w')))
        hdr_cells[i]._tc.get_or_add_tcPr().append(shading)
        hdr_cells[i].paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)

    total_lines = 0
    total_size = 0
    for cf in code_files:
        row_cells = toc_table.add_row().cells
        row_cells[0].text = cf['rel_path']
        row_cells[1].text = cf['project']
        row_cells[2].text = str(cf['lines'])
        row_cells[3].text = f"{cf['size'] / 1024:.1f} KB"
        
        total_lines += cf['lines']
        total_size += cf['size']
        
        for c in row_cells:
            c.paragraphs[0].runs[0].font.size = Pt(9)
            c.paragraphs[0].runs[0].font.name = 'Consolas' if c == row_cells[0] else 'Segoe UI'

    summary_p = doc.add_paragraph()
    summary_p.paragraph_format.space_before = Pt(12)
    summary_p.paragraph_format.space_after = Pt(24)
    run_sum = summary_p.add_run(f"Total Source Code Files: {len(code_files)}  |  Total Lines of Code: {total_lines:,}  |  Total Code Size: {total_size/1024:.1f} KB")
    run_sum.font.bold = True
    run_sum.font.size = Pt(10)
    run_sum.font.color.rgb = RGBColor(30, 58, 138)

    doc.add_page_break()

    # Code Content Sections
    for cf in code_files:
        h = doc.add_heading(level=2)
        h.paragraph_format.space_before = Pt(18)
        h.paragraph_format.space_after = Pt(4)
        run_h = h.add_run(f"📄 {cf['rel_path']}")
        run_h.font.name = 'Segoe UI Semibold'
        run_h.font.size = Pt(14)
        run_h.font.color.rgb = RGBColor(30, 58, 138)

        sub_info = doc.add_paragraph()
        sub_info.paragraph_format.space_after = Pt(8)
        r_info = sub_info.add_run(f"Project: {cf['project']}  |  Path: {cf['full_path']}  |  Lines: {cf['lines']}")
        r_info.font.size = Pt(8.5)
        r_info.font.italic = True
        r_info.font.color.rgb = RGBColor(100, 116, 139)

        # Code Block as single-cell table with background and monospace font
        tbl = doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        
        # Light gray background for code cell
        shd = parse_xml(r'<w:shd {} w:fill="F8FAFC"/>'.format(nsdecls('w')))
        cell._tc.get_or_add_tcPr().append(shd)
        
        # Border style
        borders = parse_xml(r'''
            <w:tcBorders {} >
                <w:top w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>
                <w:left w:val="single" w:sz="12" w:space="0" w:color="3B82F6"/>
                <w:bottom w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>
                <w:right w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>
            </w:tcBorders>
        '''.format(nsdecls('w')))
        cell._tc.get_or_add_tcPr().append(borders)

        cp = cell.paragraphs[0]
        cp.paragraph_format.space_before = Pt(4)
        cp.paragraph_format.space_after = Pt(4)
        cp.paragraph_format.line_spacing = Pt(12)

        # Add lines with line numbers
        content_lines = cf['content'].splitlines()
        if not content_lines:
            content_lines = ["# (Empty File)"]
            
        code_text_buf = []
        for idx, line in enumerate(content_lines, 1):
            code_text_buf.append(f"{idx:4d} |  {line}")
        
        full_code_text = "\n".join(code_text_buf)
        
        c_run = cp.add_run(full_code_text)
        c_run.font.name = 'Consolas'
        c_run.font.size = Pt(8.5)
        c_run.font.color.rgb = RGBColor(15, 23, 42)

        doc.add_paragraph().paragraph_format.space_after = Pt(12)

    doc.save(DOCX_OUTPUT)
    print(f"Saved DOCX: {DOCX_OUTPUT}")

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_page_number(self, page_count):
        if self._pageNumber == 1:
            return  # Skip cover page header/footer
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        
        # Header
        self.drawString(54, 750, "FinGuard — Complete Project Source Code")
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.5)
        self.line(54, 742, 558, 742)
        
        # Footer
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 36, page_str)
        self.drawString(54, 36, "CONFIDENTIAL & PROPRIETARY — FINGUARD AI")
        self.line(54, 48, 558, 48)
        self.restoreState()

def create_pdf(code_files):
    doc = SimpleDocTemplate(
        PDF_OUTPUT,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'CoverTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=28,
        leading=34,
        textColor=colors.HexColor('#1E3A8A'),
        alignment=1, # Center
        spaceAfter=12
    )

    subtitle_style = ParagraphStyle(
        'CoverSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor('#475569'),
        alignment=1,
        spaceAfter=24
    )

    meta_style = ParagraphStyle(
        'CoverMeta',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#94A3B8'),
        alignment=1,
        spaceAfter=36
    )

    h1_style = ParagraphStyle(
        'Heading1_Custom',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=16,
        leading=20,
        textColor=colors.HexColor('#1E3A8A'),
        spaceBefore=14,
        spaceAfter=8,
        keepWithNext=True
    )

    h2_style = ParagraphStyle(
        'Heading2_Custom',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#1E40AF'),
        spaceBefore=14,
        spaceAfter=4,
        keepWithNext=True
    )

    code_meta_style = ParagraphStyle(
        'CodeMeta',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#64748B'),
        spaceAfter=6,
        keepWithNext=True
    )

    code_pre_style = ParagraphStyle(
        'CodePreformatted',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=7.5,
        leading=9.5,
        textColor=colors.HexColor('#0F172A'),
        backColor=colors.HexColor('#F8FAFC'),
        borderColor=colors.HexColor('#CBD5E1'),
        borderWidth=0.5,
        borderPadding=6,
        spaceBefore=4,
        spaceAfter=12,
        wordWrap='CJK'
    )

    story = []

    # Title Page
    story.append(Spacer(1, 40))
    story.append(Paragraph("FinGuard System", title_style))
    story.append(Paragraph("Complete Source Code & Technical Documentation", subtitle_style))
    story.append(HRFlowable(width="80%", thickness=1, color=colors.HexColor('#3B82F6'), spaceAfter=20, spaceBefore=10))
    story.append(Paragraph("Generated for FinGuard AI Financial Fraud Detection System<br/>Date: August 20, 2026", meta_style))
    story.append(Spacer(1, 20))

    # Summary Table
    story.append(Paragraph("Project Summary & File Index", h1_style))
    story.append(Spacer(1, 6))

    table_data = [["Module / File", "Project", "Lines", "Size (KB)"]]
    total_lines = 0
    total_size = 0
    for cf in code_files:
        table_data.append([
            cf['rel_path'],
            cf['project'],
            str(cf['lines']),
            f"{cf['size']/1024:.1f}"
        ])
        total_lines += cf['lines']
        total_size += cf['size']

    t = Table(table_data, colWidths=[230, 130, 60, 60])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3A8A')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 8.5),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 5),
        ('TOPPADDING', (0, 0), (-1, 0), 5),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('FONTNAME', (0, 1), (0, -1), 'Courier'),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')])
    ]))
    story.append(t)

    summary_text = f"<b>Total Files:</b> {len(code_files)} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Total Code Lines:</b> {total_lines:,} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Total Code Size:</b> {total_size/1024:.1f} KB"
    story.append(Spacer(1, 10))
    story.append(Paragraph(summary_text, styles['Normal']))

    story.append(PageBreak())

    # Code Sections
    for cf in code_files:
        story.append(Paragraph(f"File: {cf['rel_path']}", h2_style))
        story.append(Paragraph(f"Project Scope: {cf['project']} | Absolute Path: {cf['full_path']} | Lines: {cf['lines']}", code_meta_style))
        
        lines = cf['content'].splitlines()
        if not lines:
            lines = ["# (Empty File)"]

        # Format code with line numbers
        numbered_lines = []
        for idx, l in enumerate(lines, 1):
            # Escape XML entities for ReportLab Paragraph/Preformatted
            l_clean = l.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            numbered_lines.append(f"{idx:4d} | {l_clean}")
            
        formatted_code = "\n".join(numbered_lines)

        # Chunk large code files if necessary to prevent flowable overflow
        chunk_size = 150
        code_chunks = [numbered_lines[i:i + chunk_size] for i in range(0, len(numbered_lines), chunk_size)]
        
        for chunk in code_chunks:
            chunk_str = "\n".join(chunk)
            story.append(Preformatted(chunk_str, code_pre_style))

        story.append(Spacer(1, 10))

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Saved PDF: {PDF_OUTPUT}")

if __name__ == "__main__":
    files = load_file_contents()
    print(f"Loaded {len(files)} code files.")
    create_docx(files)
    create_pdf(files)
    
    # Copy output files to ARTIFACT_DIR so user has easy access
    import shutil
    if os.path.exists(ARTIFACT_DIR):
        shutil.copy(DOCX_OUTPUT, os.path.join(ARTIFACT_DIR, "FinGuard_Complete_Codebase.docx"))
        shutil.copy(PDF_OUTPUT, os.path.join(ARTIFACT_DIR, "FinGuard_Complete_Codebase.pdf"))
        print("Copied outputs to artifacts directory.")
