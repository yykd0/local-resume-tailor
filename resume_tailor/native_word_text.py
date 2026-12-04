"""Place the student master into actual paragraphs of a provider Word document.

The source supplies every paragraph, table, drawing, header, font and spacing setting.
Only text and the candidate portrait are bound. Repeated entries reuse the local
paragraph prototype. There is no page-wide font scaling or page reconstruction.
"""
from collections import defaultdict
from copy import deepcopy
from pathlib import Path
import re
from .native_support import open_source
from .native_text_layouts import HEADS, LAYOUTS, TABLE_AREAS, NO_PORTRAIT
from .native_support import section_kind
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
from docx.shared import Mm
from PIL import Image

W = lambda s: qn('w:'+s)
def below(node,kind):
    return list(node.iter(W(kind)))

def letters(p):
    return [t for t in below(p,'t') if next(t.iterancestors(W('p')),None) is p]

def clean_text(p, text, *, paired=False):
    """Write into existing runs, keeping the separate date tab and its styling."""
    ts=letters(p)
    for t in ts:t.text=''
    if not ts:
        if not text:return
        t=OxmlElement('w:t')
        r=OxmlElement('w:r');r.append(t);p.append(r);ts=[t]
    for tab in p.xpath('.//w:r/w:tab'):
        if not paired:tab.getparent().remove(tab)
    parts=text if isinstance(text,tuple) else (text,)
    for i,v in enumerate(parts):
        if not v:continue
        t=ts[i] if len(parts)==3 and len(ts)>=3 else ts[0] if i==0 else ts[-1]
        if i==1 and len(parts)==3 and len(ts)>=3:
            t.text='  ·  '+v
        elif i and (t is ts[0] or not p.xpath('.//w:r/w:tab')):
            t.text=(t.text or '')+'  ·  '+v
        else:t.text=v
        t.set('{http://www.w3.org/XML/1998/namespace}space','preserve')

FORMATIX_PROFILES={'ceo-profile','global-career','interim-projects','photo-header'}

def running_title(identity,chinese):
    return ('个人履历' if chinese else 'Student profile') if identity in FORMATIX_PROFILES else ''

def strip_stock_stories(doc,identity,chinese):
    for part in doc.part.package.parts:
        name=str(part.partname)
        if not re.fullmatch(r'/word/(?:header|footer)\d+\.xml',name):continue
        # Keep the ruled masthead and foot; remove supplier wording and recruitment-only fields.
        title_target=next((t for t in part.element.iter(W('t')) if (t.text or '').strip()),None)
        badge_run=None
        if '/header' in name and identity in FORMATIX_PROFILES:
            logo=next((n for n in part.element.iter() if n.tag==qn('pic:cNvPr') and 'logo' in n.get('name','').lower()),None)
            if logo is not None:badge_run=next(logo.iterancestors(W('r')),None)
        for item in list(part.element.iter()):
            kind=item.tag.split('}')[-1]
            if kind in ('t','instrText'):item.text=''
            if kind in ('drawing','pict','fldChar','fldSimple') and item.getparent() is not None:
                item.getparent().remove(item)
        if title_target is not None and '/header' in name:
            title_target.text=running_title(identity,chinese)
        if badge_run is not None:
            from docx.text.run import Run
            from docx.shared import Pt,RGBColor
            run=Run(badge_run,part)
            run.text='  STUDENT CV  ';run.font.name='Calibri';run.font.size=Pt(7)
            run.font.color.rgb=RGBColor.from_string('52606A')
            props=run._r.get_or_add_rPr()
            border=OxmlElement('w:bdr')
            for key,val in [('val','single'),('sz','3'),('color','B9BFC2'),('space','1')]:border.set(W(key),val)
            props.append(border)
            shade=OxmlElement('w:shd');shade.set(W('fill'),'F1F2F3');props.append(shade)

def own_ancestor(n,k):
    return next(n.iterancestors(W(k)),None)

def replace_portrait(doc, identity, photo, name_paragraph):
    if identity in NO_PORTRAIT:
        # Anchor beside the name; it must not push down the source's masthead.
        run=Paragraph(name_paragraph,doc).add_run()
        from docx.shared import Pt
        run.font.size=Pt(1)
        pic=run.add_picture(str(photo),height=Mm(17))._inline
        from docx.oxml import parse_xml
        from docx.oxml.ns import nsdecls
        # position relative to the text area, independent of the name's alignment or containing cell.
        anchor=parse_xml(('<wp:anchor %s distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="251660288" behindDoc="0" locked="0" layoutInCell="0" allowOverlap="1"><wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="margin"><wp:align>right</wp:align></wp:positionH><wp:positionV relativeFrom="margin"><wp:posOffset>0</wp:posOffset></wp:positionV></wp:anchor>') % nsdecls('wp'))
        coords={'black-masthead':(446,0),'engineering-skills':(316,0),'g12':(493,16),'TimelessResume':(63,20),'enhancv-stack':(481,1)}
        for tag,points in zip(('positionH','positionV'),coords[identity]):
            pos=anchor.find(qn('wp:'+tag));pos.set('relativeFrom','page')
            for child in list(pos):pos.remove(child)
            offset=OxmlElement('wp:posOffset');offset.text=str(round(points*12700));pos.append(offset)
        for child in list(pic):
            if child.tag==qn('wp:docPr'):anchor.append(parse_xml('<wp:wrapNone '+nsdecls('wp')+'/>'))
            anchor.append(child)
        pic.getparent().replace(pic,anchor)
        return
    rid,_=doc.part.get_or_add_image(str(photo))
    with Image.open(photo) as im: aspect=im.width/im.height
    pics=doc.element.body.xpath('.//pic:pic')
    for pic in pics:
        blips=pic.xpath('./pic:blipFill/a:blip');xfrm=pic.xpath('./pic:spPr/a:xfrm/a:ext')
        if not blips or not xfrm:continue
        blips[0].set(qn('r:embed'),rid)
        x=xfrm[0];box=float(x.get('cx'))/float(x.get('cy'))
        fill=blips[0].getparent()
        for old in fill.findall(qn('a:srcRect')):fill.remove(old)
        rect=OxmlElement('a:srcRect')
        if aspect>box:
            gap=round((1-box/aspect)*50000);rect.set('l',str(gap));rect.set('r',str(gap))
        else:
            gap=round((1-aspect/box)*50000);rect.set('t',str(gap));rect.set('b',str(gap))
        blips[0].addnext(rect)
        if identity in ('ceo-profile','global-career','interim-projects'):
            for geom in pic.xpath('./pic:spPr/a:prstGeom'):geom.set('prst','ellipse')

class NativeText:
    def __init__(self, identity, master):
        self.key=identity
        self.master=master
        self.actions=defaultdict(list)
        self.captions=[]
        self.zh=bool(re.search(r'[\u3400-\u9fff]',master['name']+''.join(s['title'] for s in master['sections'])))
        self.groups=defaultdict(list)
        for s in self.master['sections']:
            if s.get('entries'):
                self.groups[section_kind(s)].append({**s,'entries':[deepcopy(e) for e in s['entries']]})

    def say(self,idx,value,proto=None):
        if value and idx is not None:
            base=idx[-1] if isinstance(idx,tuple) else idx
            self.actions[idx].append((base if proto is None else proto,value))
    def cap(self,idx,zh,en):
        label=zh if self.zh else en
        self.say(idx,label);self.captions.append(label)
    def take(self,kinds):
        return [s for kind in kinds.split() for s in self.groups.pop(kind,[])]
    def first_value(self,kinds,field):
        for kind in kinds.split():
            for s in self.groups.get(kind,[]):
                for e in s['entries']:
                    if field=='bullet' and e.get('bullets'):return e['bullets'].pop(0)
                    if field!='bullet' and e.get(field):return e.pop(field)
        return ''
    def real_summary(self,idx,kinds):
        self.say(idx,self.first_value(kinds,'bullet'))
    def highlight(self,idx,kind,field,number=0):
        entries=[e for s in self.groups.get(kind,[]) for e in s['entries'] if e.get(field)]
        if len(entries)<=number:return False
        value=entries[number][field];self.say(idx,value);self.captions.append(value)
        return True
    def flow(self,sections,head,anchor,title,meta,body):
        for n,s in enumerate(sections):
            self.say(head if n==0 and head is not None else anchor,s['title'],head if head is not None else title)
            for e in s['entries']:
                org,role,date=(e.get(k,'') for k in ('title','subtitle','date'))
                tab_titles={'field-grid':(4,23),'margin-fellow':(5,12,17,24),'vermilion-lead':(13,17,22),'pine-spine':(19,25,34),'folio-portrait':(18,), 'tech-atlas':(25,),'career-thread':(24,),'campus-pairs':(4,)}
                if self.key=='ceo-profile' and title==19:
                    self.say(anchor,(role or org,org if role else '',date),title)
                elif title in tab_titles.get(self.key,()):
                    self.say(anchor,(org,date) if date and org else org or date,title)
                    self.say(anchor,role,meta)
                elif self.key in ('folio-portrait','tech-atlas','campus-pairs','transaction-register') and meta in (7,8,21,24) and title!=meta:
                    self.say(anchor,org,title);self.say(anchor,(role,date) if role and date else role or date,meta)
                elif title==meta==body:
                    self.say(anchor,'  ·  '.join(v for v in (org,role,date) if v),title)
                else:
                    self.say(anchor,org,title);self.say(anchor,'  ·  '.join(v for v in (role,date) if v),meta)
                for line in e.get('bullets',[]):self.say(anchor,line,body)
    def tables(self,kinds,head,entries):
        groups=self.take(kinds)
        offset=0
        for s in groups:
            self.say(head if offset==0 else entries[min(offset,len(entries)-1)][0],s['title'],head)
            for e in s['entries']:
                cycle,slot=divmod(offset,len(entries))
                a,b,c,d=[(head,cycle,v) if cycle and v is not None else v for v in entries[slot]]
                self.say(a,e.get('title'));self.say(b if b is not None else d,e.get('subtitle'))
                self.say(c if c is not None else (b if b is not None else d),e.get('date'))
                for line in e.get('bullets',[]):self.say(d,line)
                offset+=1
    def design(self):
        k=self.key;m=self.master
        h,c=HEADS[k];self.say(h,m['name'])
        contact=[v.strip() for v in re.split(r'\s+(?:[|·/]|　)\s+',m['contact']) if v.strip()]
        if k=='ceo-profile' and len(contact)==3:
            self.say(c,self.first_value('edu','subtitle'))
            self.cap(59,'联系信息','Contact')
            for i,(value,labels) in enumerate(zip(contact,[('所在地','Location'),('电话','Phone'),('邮箱','Email')])):
                self.cap(60+i,*labels);self.say(63+i,value)
        elif k in ('black-masthead','pine-spine','engineering-skills','g12','TimelessResume') and len(contact)==3:
            slots={'black-masthead':[7,3,5],'pine-spine':[2,3,4],'engineering-skills':[20,23,17],'g12':[15,13,12],'TimelessResume':[1,2,4]}
            for a,v in zip(slots[k],contact):self.say(a,v)
        else:self.say(c,m['contact'])
        if k=='ceo-profile':
            self.cap(2,'个人履历','Curriculum vitae')
            self.real_summary(5,'edu project')
            for i,(zh,en,kind,field) in enumerate([('在读院校','University','edu','title'),('在读期间','Dates','edu','date'),('校园组织','Campus organisation','lead','title'),('校园职务','Campus role','lead','subtitle')]):
                if self.highlight(11+i,kind,field):self.cap(7+i,zh,en)
            self.cap(16,'研究与实践','Research profile');self.real_summary(17,'project edu')
            projects=self.take('project other')
            for j,s in enumerate(projects):
                self.say(29 if j==0 else 30,s['title'],29)
                for e in s['entries']:
                    self.say(30,e.get('title'),19)
                    self.say(30,' · '.join(e[f] for f in ('subtitle','date') if e.get(f)),37)
                    for line in e.get('bullets',[]):self.say(30,line,30)
            self.flow(self.take('edu'),45,46,46,37,48)
            closing='';closing_title=''
            for s in self.groups.get('skills',[]):
                for e in reversed(s['entries']):
                    if e.get('bullets'):
                        closing=e['bullets'].pop()
                        if not e['bullets'] and not e.get('subtitle') and not e.get('date'):
                            closing_title=e.pop('title','')
                        break
                if closing:break
            if closing:
                if closing_title:self.say(57,closing_title)
                else:self.cap(57,'个人专长','Skills in practice')
                self.say(58,closing)
        elif k in ('interim-projects','global-career'):
            self.cap(2,'个人履历','Curriculum vitae')
            self.say(5,self.first_value('edu','subtitle'))
            positions=[(6,7),(8,9),(10,11),(12,13),(14,15)] if k=='interim-projects' else [(7,11),(8,12),(9,13),(10,14)]
            labels=[('在读院校','University','edu','title'),('学位时间','Degree dates','edu','date'),('校园职务','Campus role','lead','subtitle'),('所属组织','Organisation','lead','title'),('任职期间','Term','lead','date')]
            for (a,b),(zh,en,kind,field) in zip(positions,labels):
                if self.highlight(b,kind,field):self.cap(a,zh,en)
            if k=='interim-projects':
                count=sum(len(s['entries']) for group in ('project','venture') for s in self.groups.get(group,[]))
                for i,idx in enumerate((19,30,41,52)[:count],1):
                    self.cap(idx,f'{i:02d}',f'{i:02d}')
            end=98 if k=='interim-projects' else 109
            text=self.first_value('edu project','bullet')
            if text:self.cap(end,'研究摘记','Research note');self.say(end+1,text)
        elif k=='folio-portrait':
            self.say(3,'“');self.real_summary(4,'edu skills project');self.cap(20,'教育与专长','Education & interests')
        elif k=='transaction-register':
            for a,b,kind,field,zh,en in [(5,6,'edu','title','院校','University'),(7,8,'edu','subtitle','学位','Degree'),(9,10,'edu','date','学业时间','Dates')]:
                v=self.first_value(kind,field)
                if v:self.cap(a,zh,en);self.say(b,v)
            for a,zh,en in [(12,'时间','Period'),(13,'项目','Project'),(14,'职责','Role'),(15,'成果','Contribution')]:self.cap(a,zh,en)
            self.cap(36,'校园与专长','Campus & skills')
        elif k=='side-folio':
            self.cap(2,'个人概况','Profile');self.real_summary(3,'edu project');self.cap(22,'背景','Background')
        elif k=='competency-notes':
            self.cap(29,'教育与实践','Background')
            for i,a in enumerate([11,16,21]):
                count=sum(len(s['entries']) for s in self.groups['project'])
                if i<count:self.say(a,{'zh':['Ⅰ','Ⅱ','Ⅲ'],'en':['Ⅰ','Ⅱ','Ⅲ']}['zh'][i]);self.captions.append(['Ⅰ','Ⅱ','Ⅲ'][i])
        elif k=='campus-pairs':
            for a,b,field,zh,en in [(6,7,'title','院校','University'),(8,9,'subtitle','学位','Degree'),(10,11,'date','修读时间','Dates')]:
                v=self.first_value('edu',field)
                if v:self.cap(a,zh,en);self.say(b,v)
        elif k in ('photo-header','g12','engineering-skills','enhancv-stack','TimelessResume'):
            if k=='photo-header':self.cap(5,'个人履历','Curriculum vitae');self.say(7,self.first_value('edu','subtitle'))
            elif k=='g12':self.say(2,self.first_value('edu','subtitle'))
            elif k=='engineering-skills':self.cap(27,'研究方向','Profile');self.real_summary(30,'edu project')
            elif k=='enhancv-stack':self.say(5,self.first_value('edu','subtitle'))
            else:self.cap(6,'学业概况','Academic profile');self.real_summary(8,'edu')
        for kinds,head,patterns in TABLE_AREAS.get(k,[]):self.tables(kinds,head,patterns)
        for kinds,head,anchor,title,meta,body in LAYOUTS[k]:self.flow(self.take(kinds),head,anchor,title,meta,body)
        if any(self.groups.values()):raise ValueError('存在未分配的数据栏目：'+k)
        return self

def native_captions(identity,master):
    return NativeText(identity,master).design().captions
