#!/usr/bin/env python3
"""Format a reviewed, sanitized QA ledger into DOCX, Markdown, CSV and JSON."""
import argparse
import csv
import json
import math
import re
from collections import Counter
from pathlib import Path

from recording_bounds import RECORDING_DURATION_SLACK

PRIORITIES = {'P0','P1','P2','P3'}
FEATURE_STATES = {'observed_working','partial','failed','reported_only','not_shown','verified_missing'}
ISSUE_STATES = {'review','verify','decision','fixed_verified'}
CATEGORIES = {'functional','ui_ux','design_mismatch','missing_feature','change_request','performance','localization','security_privacy','decision','verification'}
EVIDENCE_STATES = {'visible','spoken_only','inference','mixed'}


def check(ok, msg):
    if not ok: raise ValueError(msg)


def seconds(t):
    check(isinstance(t,str) and bool(re.fullmatch(r'\d{2,}:\d{2}:\d{2}(?:\.\d{1,3})?',t)), f'Invalid timestamp: {t}')
    h,m,s = t.split(':'); check(int(m)<60 and float(s)<60,f'Invalid timestamp: {t}')
    return int(h)*3600+int(m)*60+float(s)


def validate(data, root):
    check(data['language'] in ('ar','en'),'language must be ar or en')
    for k in ['app','date','environment','summary','release_recommendation']:
        check(isinstance(data[k],str) and data[k].strip(), f'Missing {k}')
    for k in ['scope','method','references','limitations','privacy','recordings','features','issues','decisions','timeline','previous_review_delta']:
        check(isinstance(data[k],list),f'{k} must be a list')
    videos={}
    for r in data['recordings']:
        check(bool(re.fullmatch(r'V\d+',r['id'])) and r['id'] not in videos,'Invalid/duplicate recording ID')
        duration=r['duration_seconds']; check(isinstance(duration,(float,int)) and math.isfinite(duration) and duration>0,'Invalid duration')
        videos[r['id']]=duration
        for k in ['file','details']: check(isinstance(r[k],str),f'Invalid recording {k}')
    check(videos,'At least one recording required')
    ids=set(); evidence_ids=set(); evidence_paths=set()
    for f in data['features']:
        check(bool(re.fullmatch(r'F-\d{3,}',f['id'])) and f['id'] not in ids,'Invalid/duplicate feature ID')
        ids.add(f['id']); check(f['status'] in FEATURE_STATES,f'Invalid feature status: {f["id"]}')
    for i in data['issues']:
        check(i['source'] in ('QA','AI') and bool(re.fullmatch(i['source']+r'-\d{3,}',i['id'])) and i['id'] not in ids,'Invalid/duplicate issue ID/source')
        ids.add(i['id'])
        for key, allowed in [('priority',PRIORITIES),('status',ISSUE_STATES),('category',CATEGORIES),('evidence_state',EVIDENCE_STATES),('confidence',{'high','medium','low'})]:
            check(i[key] in allowed,f'Invalid {key}: {i["id"]}')
        if i['source']=='AI':
            check(not i['comment_times'],f'AI issue must not attribute comments: {i["id"]}')
        check(bool(i['comment_times'] or i['event_times']),f'No timestamped evidence: {i["id"]}')
        if i['evidence_state']=='visible':
            check(bool(i['event_times']),f'Visible issue missing event time: {i["id"]}')
        if i['evidence_state']=='spoken_only':
            check(bool(i['comment_times']),f'Spoken issue missing comment time: {i["id"]}')
        for k in ['title','priority_reason','action','screen','owner','preconditions','confidence_reason','reviewer_note','visual_observation','ai_analysis','actual','expected','expected_source','impact','retest_expected']:
            check(isinstance(i[k],str),f'{i["id"]}: {k} must be text')
        for k in ['observed_steps','guidance','acceptance','retest_steps','regression','evidence','related','comment_times','event_times']:
            check(isinstance(i[k],list),f'{i["id"]}: {k} must be list')
        if i['status'] != 'decision':
            for k in ['acceptance','retest_steps']:
                check(i[k],f'{i["id"]}: {k} cannot be empty; conditional if decision pending')
    def links(items):
        check(isinstance(items,list), 'Related IDs must be a list')
        for x in items: check(x in ids,f'Unknown related ID: {x}')
    def interval(t):
        check(t['video'] in videos, f'Unknown video: {t["video"]}')
        start,end=seconds(t['start']),seconds(t['end'])
        check(0<=start<=end<=videos[t['video']]+RECORDING_DURATION_SLACK,f'Time outside recording: {t}')
    for f in data['features']:
        links(f['related'])
        for t in f['times']: interval(t)
        if f['status'] in {'observed_working','partial','failed','reported_only','verified_missing'}:
            check(f['times'],f'Feature status requires evidence: {f["id"]}')
    for i in data['issues']:
        links(i['related'])
        for t in i['comment_times']+i['event_times']: interval(t)
        for e in i['evidence']:
            check(bool(re.fullmatch(r'E-\d{3,}',e['id'])) and e['id'] not in evidence_ids,f'Duplicate/invalid evidence ID: {e["id"]}')
            evidence_ids.add(e['id'])
            interval({'video':e['video'],'start':e['time'],'end':e['time']})
            check(e['privacy_reviewed'] is True,f'Privacy review required: {e["id"]}')
            check(e['kind'] in {'actual','reference','before','after','context'},'Invalid evidence kind')
            rel=Path(e['file']); base=(root/'evidence').resolve()
            check(len(rel.parts)==2 and rel.parts[0]=='evidence' and bool(re.fullmatch(r'[A-Za-z0-9_-]+\.(png|jpg|jpeg)',rel.name,re.I)), f'Unsafe evidence path: {rel}')
            src=(root/rel).resolve()
            check(src.parent==base and not (root/'evidence').is_symlink() and not (root/rel).is_symlink() and src.is_file(),f'Missing/unsafe evidence: {rel}')
            check(str(rel) not in evidence_paths,'Use unique evidence file per evidence entry')
            evidence_paths.add(str(rel))
    dids=set()
    for d in data['decisions']:
        check(bool(re.fullmatch(r'D-\d{3,}',d['id'])) and d['id'] not in dids,'Invalid/duplicate decision ID'); dids.add(d['id']); links(d['related'])
    for t in data['timeline']: interval(t); links(t['related'])
    return evidence_paths


LABELS = {
'functional':'خطأ وظيفي','ui_ux':'واجهة وتجربة استخدام','design_mismatch':'فرق عن التصميم','missing_feature':'ميزة ناقصة مؤكدة','change_request':'طلب تعديل','performance':'أداء','localization':'ترجمة','security_privacy':'أمان وخصوصية','decision':'قرار','verification':'تحقق',
'observed_working':'ظهر أنه يعمل','partial':'منفذ جزئيًا / نجاح جزئي ظاهر','failed':'فشل ظاهر','reported_only':'مذكور شفهيًا فقط','not_shown':'لم يظهر / لم يختبر','verified_missing':'غياب مثبت ضمن النطاق',
'review':'للمراجعة','verify':'يحتاج تحققًا','fixed_verified':'دليل إصلاح في مراجعة متابعة','visible':'ظاهر في التسجيل','spoken_only':'مذكور شفهيًا فقط','inference':'استنتاج يحتاج تحققًا','mixed':'دليل مختلط','high':'عالية','medium':'متوسطة','low':'منخفضة','actual':'الحالي','reference':'المرجع','before':'قبل','after':'بعد','context':'السياق', 'QA':'ملاحظات المراجع','AI':'ملاحظات مستقلة من AI'}


def build(data, root, out, paths):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
    from docx.shared import Inches, Pt, RGBColor
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from PIL import Image
    ar=data['language']=='ar'
    def tr(a,e): return a if ar else e
    def label(s): return LABELS.get(s,s) if ar else s.replace('_',' ')
    def times(ts): return '; '.join(t['video']+' '+t['start']+(' - '+t['end'] if t['end']!=t['start'] else '') for t in ts) or tr('غير متاح','Not available')
    def related(x): return ', '.join(x) or tr('لا يوجد','None')
    out.mkdir(parents=True,exist_ok=False)
    if paths: (out/'evidence').mkdir()
    for rel in paths:
        with Image.open(root/rel) as im:
            rgb=im.convert('RGB'); flat=Image.new('RGB',rgb.size); flat.paste(rgb)
            dest=out/rel
            flat.save(dest, format='PNG' if dest.suffix.lower()=='.png' else 'JPEG', **({} if dest.suffix.lower()=='.png' else {'quality':95}))
    doc=Document(); sec=doc.sections[0]; sec.page_width=Inches(8.27); sec.page_height=Inches(11.69)
    sec.top_margin=sec.bottom_margin=Inches(.72); sec.left_margin=sec.right_margin=Inches(.72)
    doc.core_properties.title=tr('تقرير مراجعة جودة','QA review')+' - '+data['app']; doc.core_properties.author='QA Review'; doc.core_properties.comments=''
    normal=doc.styles['Normal']; normal.font.name='Arial'; normal.font.size=Pt(10.5)
    normal.paragraph_format.space_after=Pt(4)
    normal.paragraph_format.line_spacing=1.08
    for name,size in [('Title',24),('Heading 1',17),('Heading 2',14),('Heading 3',11.5)]:
        st=doc.styles[name]; st.font.name='Arial'; st.font.size=Pt(size); st.font.color.rgb=RGBColor.from_string('173B5B'); st.font.bold=True
        st.paragraph_format.keep_with_next=True
        st.paragraph_format.space_before=Pt(8 if name!='Title' else 0); st.paragraph_format.space_after=Pt(4)
        for border in st.element.xpath('.//w:pBdr'): border.getparent().remove(border)
        for node in st.element.xpath('.//w:szCs'): node.set(qn('w:val'), str(int(size*2)))
    md=[]
    def format_p(p, center=False):
        p.alignment=WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
        if ar:
            prop=p._p.get_or_add_pPr(); bidi=OxmlElement('w:bidi'); bidi.set(qn('w:val'),'1'); prop.insert_element_before(bidi,'w:jc');
            if not center: prop.find(qn('w:jc')).set(qn('w:val'),'start')
        for r in p.runs:
            r.font.name='Arial'
            fonts=r._element.get_or_add_rPr().rFonts
            if fonts is not None: fonts.set(qn('w:cs'),'Arial')
            if ar:
                # RTL paragraph sets base direction; keep ASCII runs LTR naturally.
                cs=OxmlElement('w:szCs'); cs.set(qn('w:val'),str(int((r.font.size.pt if r.font.size else (p.style.font.size.pt if p.style.font.size else 10.5))*2))); r._element.get_or_add_rPr().append(cs)
        return p
    def p(text, style=None):
        text=str(text); obj=doc.add_paragraph(text,style=style); format_p(obj); md.append(text+'\n'); return obj
    def h(text, level=1):
        obj=doc.add_heading(text,level=level); format_p(obj); md.append('#'*(level+1)+' '+text+'\n'); return obj
    def field(name,val):
        obj=doc.add_paragraph(); obj.add_run(name+': ').bold=True; obj.add_run(str(val) or '—'); format_p(obj); md.append('**'+name+':** '+str(val or '—')+'\n')
    def seq(name,values):
        if not values: return
        h(name,3)
        for n,txt in enumerate(values,1):
            obj=doc.add_paragraph(f'{n}. {txt}'); format_p(obj); md.append(f'{n}. {txt}')
        md.append('')
    def mcell(s): return str(s).replace('|','\\|').replace('\n',' ')
    def table(headers,rows,widths=None):
        if not rows: p(tr('لا توجد بنود.','No entries.')); return
        t=doc.add_table(rows=1,cols=len(headers)); t.style='Table Grid'; t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.autofit=False
        if ar: t.table_direction=__import__('docx').enum.table.WD_TABLE_DIRECTION.RTL
        if widths:
            for col,w in zip(t.columns,widths): col.width=Inches(w)
        all_rows=[headers]+rows
        for n, row in enumerate(all_rows):
            cells=t.rows[0].cells if n==0 else t.add_row().cells
            for j,(cell,txt) in enumerate(zip(cells,row)):
                if widths: cell.width=Inches(widths[j])
                cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
                cell.text=str(txt); cp=cell.paragraphs[0]; cp.paragraph_format.space_after=Pt(4); cp.paragraph_format.space_before=Pt(4)
                for r in cp.runs:
                    r.font.size=Pt(9.5); r.bold=n==0
                    if n==0: r.font.color.rgb=RGBColor.from_string('FFFFFF')
                format_p(cp)
                if n==0:
                    shade=OxmlElement('w:shd'); shade.set(qn('w:fill'),'173B5B'); cell._tc.get_or_add_tcPr().append(shade)
            props=t.rows[n]._tr.get_or_add_trPr(); cant=OxmlElement('w:cantSplit'); props.append(cant)
            if n==0: props.append(OxmlElement('w:tblHeader'))
        spacer=doc.add_paragraph(); spacer.paragraph_format.space_after=Pt(0); spacer.paragraph_format.line_spacing=Pt(3); spacer.add_run(' ').font.size=Pt(3)
        md.append('| '+' | '.join(map(mcell,headers))+' |'); md.append('| '+' | '.join(['---']*len(headers))+' |')
        for row in rows: md.append('| '+' | '.join(map(mcell,row))+' |')
        md.append('')
    def image(e):
        cap=f'{e["id"]} | {e["video"]} {e["time"]} | {label(e["kind"])} — {e["caption"]}'
        with Image.open(out/e['file']) as im: w,hh=im.size
        width=min(6.35, 4.5*w/hh)
        if w<500: width=min(width,w/100)
        obj=doc.add_paragraph(); obj.paragraph_format.keep_with_next=True; obj.add_run().add_picture(str(out/e['file']),width=Inches(width)); format_p(obj,True)
        obj=doc.add_paragraph(cap); format_p(obj,True)
        for run in obj.runs: run.italic=True; run.font.size=Pt(9)
        md.append(f'![{cap.replace("]", "")}]({e["file"]})\n\n{cap}\n')
    title=tr('تقرير مراجعة جودة التطبيق','Application QA review')+' — '+data['app']; format_p(doc.add_heading(title,0)); md.append('# '+title+'\n')
    p(data['date']); h(tr('الملخص التنفيذي','Executive summary')); p(data['summary']); field(tr('توصية الإصدار (مقترحة)','Release recommendation (proposed)'),data['release_recommendation'])
    issues=data['issues']; counts=Counter((i['priority'],i['source']) for i in issues)
    table([tr('الأولوية','Priority'),'QA','AI',tr('المجموع','Total')],[[k,counts[k,'QA'],counts[k,'AI'],counts[k,'QA']+counts[k,'AI']] for k in ['P0','P1','P2','P3']]+[[tr('المجموع','Total'),sum(i['source']=='QA' for i in issues),sum(i['source']=='AI' for i in issues),len(issues)]],[2.6,1.4,1.4,1.4])
    field(tr('التصنيفات','Categories'),'; '.join(f'{label(k)}: {v}' for k,v in sorted(Counter(i['category'] for i in issues).items())))
    h(tr('نطاق المراجعة والمنهجية','Scope and method')); field(tr('البيئة','Environment'),data['environment'])
    table([tr('الرمز','ID'),tr('التسجيل','Recording'),tr('المدة (ث)','Seconds'),tr('البيانات','Details')],[[r['id'],r['file'],r['duration_seconds'],r['details']] for r in data['recordings']],[.65,2.1,.85,3.2])
    for k,a,e in [('scope','النطاق','Scope'),('method','المنهجية','Method'),('references','المراجع','References')]: seq(tr(a,e),data[k])
    h(tr('حالة تنفيذ الميزات','Feature status')); p(tr('الحالة تخص ما تثبته الأدلة، ولا تعني اكتمال الاختبارات.','Status is scoped to supplied evidence, not full test completion.'))
    table(['ID',tr('الميزة','Feature'),tr('الحالة','Status'),tr('المشاهد / الدليل','Observation / evidence'),tr('المتبقي / البنود','Remaining / links')],[[f['id'],f['name'],label(f['status']),f['observed']+'\n'+times(f['times']),f['remaining']+'\n'+related(f['related'])] for f in data['features']],[.6,1.25,1.15,2.0,1.8])
    h(tr('جدول تتبع البنود','Issue tracker'))
    table(['ID',tr('العنوان / الشاشة','Title / screen'),tr('الأولوية','Priority'),tr('الإجراء / الحالة','Action / status'),tr('المالك المقترح','Proposed owner')],[[i['id'],i['title']+'\n'+i['screen'],i['priority'],i['action']+'\n'+label(i['status']),i['owner']] for i in issues],[.8,2.65,.7,1.6,1.05])
    for source in ['QA','AI']:
        h(label(source)); group=[i for i in issues if i['source']==source]
        if not group: p(tr('لا توجد ملاحظات ضمن التغطية.','No findings within reviewed coverage.'))
        for i in group:
            h(i['id']+' — '+i['title'],2)
            pairs=[(tr('المصدر / التصنيف','Source / category'),i['source']+' / '+label(i['category'])),(tr('الشاشة والشروط','Screen / preconditions'),i['screen']+' | '+i['preconditions']), (tr('وقت التعليق','Comment time'),times(i['comment_times'])),(tr('وقت الحدث','Event time'),times(i['event_times'])),(tr('حالة الدليل','Evidence state'),label(i['evidence_state'])),(tr('الثقة','Confidence'),label(i['confidence'])+' — '+i['confidence_reason']),(tr('الأولوية','Priority'),i['priority']+' — '+i['priority_reason']),(tr('الإجراء والمالك والحالة','Action / proposed owner / status'),i['action']+' | '+i['owner']+' | '+label(i['status'])),(tr('بنود مرتبطة','Related'),related(i['related']))]
            table([tr('العنصر','Field'),tr('التفاصيل','Details')],pairs,[1.7,5.1])
            if source=='QA': field(tr('ملاحظة المراجع','Reviewer note'),i['reviewer_note'])
            field(tr('ما يظهر في التسجيل','Visual observation'),i['visual_observation']); seq(tr('الخطوات كما ظهرت','Observed steps'),i['observed_steps']); field(tr('النتيجة الفعلية','Actual'),i['actual']); field(tr('المتوقع ومصدره','Expected and authority'),i['expected']+' | '+i['expected_source'])
            if i['evidence']:
                h(tr('الدليل المرئي','Visual evidence'),3)
                for e in i['evidence']: image(e)
            field(tr('تحليل الذكاء الاصطناعي (لا يثبت السبب)','AI analysis (not proof of cause)'),i['ai_analysis']); field(tr('الأثر على المستخدم','Impact'),i['impact']);
            if i.get('objective_assessment'): field(tr('التقييم الموضوعي','Objective assessment'),i['objective_assessment'])
            if i.get('user_scenario'): field(tr('سيناريو استخدام افتراضي','Hypothetical user scenario'),i['user_scenario'])
            seq(tr('توجيهات للمطور','Developer guidance'),i['guidance']); seq(tr('معايير القبول المقترحة','Proposed acceptance criteria'),i['acceptance']); seq(tr('إعادة الاختبار المقترحة — لم تنفذ','Proposed retest — not run'),i['retest_steps']); field(tr('النتيجة المتوقعة','Retest expected'),i['retest_expected']); seq(tr('اختبارات عدم التأثر / الحالات الحدية','Regression / edge cases'),i['regression'])
    h(tr('القرارات والأسئلة المفتوحة','Open decisions'))
    if not data['decisions']: p(tr('لا توجد قرارات محددة ضمن المراجعة.','No decisions identified within this review.'))
    for d in data['decisions']:
        h(d['id']+' — '+d['question'],2); field(tr('البنود','Issues'),related(d['related'])); seq(tr('البدائل','Options'),d['options']); field(tr('التوصية المقترحة','Proposed recommendation'),d['recommendation']); field(tr('المالك','Owner'),d['owner']); field(tr('الأثر','Impact'),d['impact'])
    h(tr('خطة إعادة الاختبار — مقترحة ولم تنفذ','Retest plan — proposed, not run'))
    p(tr('الترتيب الافتراضي حسب الأولوية؛ راجع الاعتماديات والقرارات قبل التنفيذ.','Default order by priority; review dependencies and decisions before implementation.'))
    table(['ID',tr('الأولوية','Priority'),tr('التحقق المقترح','Proposed check'),tr('النتيجة المتوقعة','Expected')],[[i['id'],i['priority'],'; '.join(i['retest_steps']),i['retest_expected']] for i in sorted(issues,key=lambda i:i['priority'])],[.85,.75,2.6,2.6])
    if data['previous_review_delta']: h(tr('مقارنة بالمراجعة السابقة','Previous review delta')); seq(tr('التغيرات','Changes'),data['previous_review_delta'])
    h(tr('ملحق: الخط الزمني','Appendix: timeline'))
    table([tr('التوقيت','Time'),tr('المشاهدة والتغطية','Observation and coverage'),tr('البنود','Links')],[[times([t]),t['note'],related(t['related'])] for t in data['timeline']],[1.55,4.1,1.15])
    h(tr('حدود التغطية والخصوصية','Coverage limits and privacy')); field(tr('الحدود','Limitations'),'\n'.join(data['limitations'])); field(tr('الحجب','Redaction'),'\n'.join(data['privacy']))
    footer=sec.footer.paragraphs[0]; footer.add_run(tr('صفحة ','Page ')); fld=OxmlElement('w:fldSimple'); fld.set(qn('w:instr'),'PAGE'); footer._p.append(fld); format_p(footer,True)
    stem='App-QA-Review-'+data['language'].upper(); doc.save(out/(stem+'.docx')); (out/(stem+'.md')).write_text('\n'.join(md)+'\n',encoding='utf-8')
    def safe_csv(v):
        v=str(v); return "'"+v if v.lstrip().startswith(('=','+','-','@')) else v
    with (out/'issues.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f); keys=['id','source','title','screen','category','priority','status','action','owner','evidence_state','confidence']; w.writerow(keys)
        for i in issues: w.writerow([safe_csv(i[k]) for k in keys])
    (out/'report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Wrote {len(issues)} issues and {len(data["features"])} feature records to {out}. Render and review every page before delivery.')


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('data',type=Path); p.add_argument('--out',required=True,type=Path); a=p.parse_args()
    path=a.data.resolve(strict=True); data=json.loads(path.read_text(encoding='utf-8')); paths=validate(data,path.parent); build(data,path.parent,a.out.resolve(),paths)


if __name__=='__main__': main()
