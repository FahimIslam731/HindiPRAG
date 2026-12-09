"""Render the generated Markdown report as a readable PDF and LaTeX source."""
from pathlib import Path
import sys,re,html
sys.path.insert(0,str(Path('runs/report-tools').resolve()))
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT

import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--date',default='December 2, 2026')
parser.add_argument('--source',default='Report/final_report.md')
parser.add_argument('--output-stem',default='Report/final_report')
args=parser.parse_args()
source=Path(args.source).read_text()
styles=getSampleStyleSheet();styles['BodyText'].fontSize=9;styles['BodyText'].leading=12
styles['BodyText'].spaceAfter=7
styles['Heading2'].keepWithNext=True
story=[];tex=[r'\documentclass[11pt]{article}',r'\usepackage[margin=1in]{geometry}',r'\usepackage[T1]{fontenc}',r'\usepackage[utf8]{inputenc}',r'\usepackage{longtable,booktabs,hyperref}',r'\begin{document}']
def clean(s):return s.replace('**','').replace('`','')
def texescape(s):
 return ''.join({'\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$','#':r'\#','_':r'\_','{':r'\{','}':r'\}','~':r'\textasciitilde{}','^':r'\textasciicircum{}'}.get(c,c) for c in clean(s))
def paragraph(s,style='BodyText'):
 s=clean(s).replace('–','-').replace('—','-').replace('’',"'").replace('“','"').replace('”','"')
 return Paragraph(html.escape(s),styles[style])
lines=source.splitlines();i=0
while i<len(lines):
 line=lines[i]
 if not line.strip():i+=1;continue
 if line.startswith('|'):
  rows=[]
  while i<len(lines) and lines[i].startswith('|'):
   cells=[c.strip() for c in lines[i].strip('|').split('|')]
   if not all(re.fullmatch(r'[:\- ]+',c) for c in cells):rows.append(cells)
   i+=1
  n=len(rows[0]);width=480/n
  table=Table([[paragraph(c) for c in row] for row in rows],colWidths=[width]*n,repeatRows=1,hAlign='LEFT')
  table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e6edf3')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,0),.5,colors.grey),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
  story += [table,Spacer(1,10)]
  tex += [r'\begin{longtable}{'+('p{'+str(round(.92/n-.018,3))+r'\textwidth}')*n+'}',r'\toprule']
  for k,row in enumerate(rows):
   tex.append(' & '.join(texescape(c) for c in row)+r' \\')
   if k==0:tex.append(r'\midrule')
  tex += [r'\bottomrule',r'\end{longtable}'];continue
 if line.startswith('# '):
  story.append(paragraph(line[2:],'Title'));tex += [r'\title{'+texescape(line[2:])+'}',r'\date{'+args.date+'}',r'\maketitle']
 elif line.startswith('## '):
  story.append(paragraph(line[3:],'Heading2'));tex.append(r'\section*{'+texescape(line[3:])+'}')
 else:
  story.append(paragraph(line));tex.append(texescape(line)+'\n')
 i+=1
tex.append(r'\end{document}')
Path(args.output_stem+'.tex').write_text('\n'.join(tex)+'\n')
def footer(canvas,doc):
 canvas.saveState();canvas.setFont('Helvetica',8);canvas.drawString(54,32,'HindiPRAG - exploratory ranking study');canvas.drawRightString(558,32,str(doc.page));canvas.restoreState()
SimpleDocTemplate(args.output_stem+'.pdf',rightMargin=54,leftMargin=54,topMargin=45,bottomMargin=50).build(story,onFirstPage=footer,onLaterPages=footer)
print('Rendered '+args.output_stem+'.pdf and .tex')
