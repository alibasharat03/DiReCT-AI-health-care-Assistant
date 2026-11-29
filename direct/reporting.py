"""Printable handover PDF; no unverified diagnosis or probability claims."""
from io import BytesIO
from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.lib.pagesizes import A4
from .intake import QUESTIONS
FONT_DIR=Path(__file__).resolve().parents[1]/'assets/fonts'
pdfmetrics.registerFont(TTFont('DirectSans',str(FONT_DIR/'DejaVuSans.ttf')))
pdfmetrics.registerFont(TTFont('DirectBold',str(FONT_DIR/'DejaVuSans-Bold.ttf')))

def pdf_bytes(summary):
    buf=BytesIO();styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name='Brand',fontName='DirectBold',fontSize=28,leading=32,textColor=colors.HexColor('#12374a'),spaceAfter=7))
    styles.add(ParagraphStyle(name='Label',fontName='DirectSans',fontSize=10,leading=14,textColor=colors.HexColor('#557180')))
    styles.add(ParagraphStyle(name='Copy',fontName='DirectSans',fontSize=10,leading=15,spaceAfter=7,textColor=colors.HexColor('#203d50')))
    styles.add(ParagraphStyle(name='Section2',fontName='DirectBold',keepWithNext=True,fontSize=13,leading=18,spaceBefore=14,spaceAfter=8,textColor=colors.HexColor('#087f8c')))
    def para(text,style='Copy'):return Paragraph(escape(str(text)).replace('\n','<br/>'),styles[style])
    doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=17*mm,bottomMargin=20*mm,title='DiReCT pre-assessment '+summary['token'],author='DiReCTcare')
    story=[para('DiReCTcare','Brand'),para('PATIENT PRE-ASSESSMENT | FOR DOCTOR REVIEW','Label'),Spacer(1,7*mm)]
    t=Table([[para('Patient name'),para(summary.get('patient_name') or 'Not recorded')],[para('Patient ID'),para(summary.get('patient_id') or 'Not recorded')],[para('Visit reference'),para(summary['token'])],[para('Created (UTC)'),para(summary['created'][:19].replace('T',' '))],[para('Review status'),para(summary['urgency']['level'])]],colWidths=[45*mm,129*mm])
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),colors.HexColor('#eef6f7')),('PADDING',(0,0),(-1,-1),9),('VALIGN',(0,0),(-1,-1),'TOP')]))
    story+=[t,Spacer(1,5*mm),para(summary['status']),para(summary['next_step'])]
    if summary.get('selected_doctor'):
        d=summary['selected_doctor'];story.extend([para('Doctor preference','Section2'),para(d['name']+' - '+d['specialty']),para(d['status'])])
        if d.get('availability'):story.append(para('Clinic hours shown at selection: '+d['availability'],'Label'))
    story.append(para('What needs attention','Section2'))
    for item in summary['urgency']['reasons']:story.append(para('- '+item))
    story.append(para('Patient details','Section2'))
    a=summary['answers'];rows=[]
    for key,label in [('height','Height range'),('age','Age (years)'),('weight','Weight range'),('gender','Gender')]:rows.append([para(label),para(a.get(key,'Not collected'))])
    t=Table(rows,colWidths=[45*mm,129*mm]);t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,-1),.4,colors.HexColor('#dce7ec')),('PADDING',(0,0),(-1,-1),7)]));story.append(t)
    story.append(para('Symptoms and answers','Section2'))
    for event in summary['events']:
        if event['question_id'] in ('height','age','weight','gender','review'):continue
        content=[para(event['question']),para(event['answer'])]
        if event.get('raw') and event['raw']!=event['answer']:content.append(para('Patient said: '+event['raw'],'Label'))
        content.append(Spacer(1,3*mm));story.extend([KeepTogether(content)] if len(event['answer'])<1400 else content)
    story.append(para('Possible patterns for the clinician to consider','Section2'))
    if not summary['patterns']:story.append(para('No specific pattern established by this limited knowledge base. This does not rule out illness or an urgent problem.'))
    for item in summary['patterns']:
        story.extend([para(item['name']),para(item['basis'])])
        if item.get('source'):story.append(para('Reference: '+item['source'],'Label'))
    story.extend([para('Clinician notes','Section2'),para('Assessment / examination: __________________________________________________'),para('Plan / clinician name: _____________________________________________________'),Spacer(1,3*mm),para('Assessment scope: symptoms and demographics are self-reported. No examination, vital signs, ECG, lab tests or calibrated risk model were used. Height and weight are ranges; BMI was not calculated. This report must not be used as clearance to wait or as a confirmed diagnosis.','Label')])
    def footer(canvas,doc):
        canvas.saveState();canvas.setFillColor(colors.HexColor('#607a89'));canvas.setFont('DirectSans',8)
        canvas.drawString(18*mm,12*mm,'DiReCTcare | '+summary['token']+' | Preliminary information only')
        canvas.drawRightString(192*mm,12*mm,str(doc.page));canvas.restoreState()
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return buf.getvalue()
