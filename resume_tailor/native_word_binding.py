"""Apply a NativeText plan without replacing the source layout."""
from copy import deepcopy
from pathlib import Path
import re
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
from docx.shared import Pt
from .native_word_text import NativeText, HEADS, W, below, letters, clean_text, own_ancestor, strip_stock_stories, replace_portrait
from .native_support import open_source
from .native_support import tokens
from .native_support import master_tokens

def paper_kind(doc):
    w=doc.sections[-1].page_width.pt
    return 'Letter' if abs(w-612)<2 else 'A4'

def localized_type(p):
    # English stays in the exact source typeface. Set a matching CJK family only where
    # the named Latin face has no Chinese glyphs (e.g. the Cambria/Calibri pair).
    serif=('cambria','garamond','baskerville','times new roman','georgia','constantia','didot','bodoni')
    for font in p.xpath('.//w:rFonts'):
        latin=(font.get(W('ascii')) or font.get(W('hAnsi')) or '').casefold()
        east=font.get(W('eastAsia'),'')
        if latin and (not east or east.casefold()==latin) and latin.isascii():
            name='宋体' if any(s in latin for s in serif) else '微软雅黑'
            font.set(W('eastAsia'),name)
            font.attrib.pop(W('eastAsiaTheme'),None)

def fill_native(source,identity,master,word,photo):
    doc=open_source(source);body=doc.element.body
    original=dict(enumerate(body.iter(W('p'))))
    # The provider's horizontal-photo download is a collection of different people.
    # Its first complete native design is the printable starting page.
    if identity=='photo-header':
        for node in list(body)[11:]:
            if node.tag!=W('sectPr'):body.remove(node)
    # The former stock document used a manual page break between two tables.
    # Let Word flow them according to the length of the actual student text.
    if identity=='enhancv-stack':
        for node in list(body)[3:]:
            if node.tag!=W('sectPr'):body.remove(node)
        for br in body.xpath('.//w:br[@w:type="page"]'):br.getparent().remove(br)
    plan=NativeText(identity,master).design()
    index={node:i for i,node in original.items()}
    new_rows={}
    for virtual in [key for key in plan.actions if isinstance(key,tuple)]:
        head,cycle,i=virtual
        row=own_ancestor(original[i],'tr')
        group=(head,cycle,row)
        if group in new_rows:continue
        clone=deepcopy(row);row.getparent().append(clone);new_rows[group]=clone
        for old,new in zip(row.iter(W('p')),clone.iter(W('p'))):
            original[(head,cycle,index[old])]=new
    # Capture before writing: a prototype can be a field location in its own right.
    proto={i:deepcopy(original[i]) for seq in plan.actions.values() for i,_ in seq}
    old_text={i for i,p in original.items() if any((t.text or '').strip() for t in letters(p))}
    for i,p in original.items():
        if i not in old_text and i not in plan.actions:continue
        seq=plan.actions.get(i,[])
        if not seq:
            if p.xpath('.//w:drawing|.//w:pict'):clean_text(p,'')
            elif p.getparent() is not None:p.getparent().remove(p)
            continue
        for n,(j,text) in enumerate(seq):
            if i==j and n==0 and p.xpath('.//w:drawing|.//w:pict'):
                clean_text(p,text);continue
            clone=deepcopy(proto[j])
            for pic in clone.xpath('.//w:drawing|.//w:pict'):
                pic.getparent().remove(pic)
            clean_text(clone,text,paired=isinstance(text,tuple))
            if plan.zh:localized_type(clone)
            if identity=='g12' and plan.zh:
                for run in clone.xpath('.//w:r'):
                    if re.search(r'[\u3400-\u9fff]',''.join(run.xpath('./w:t/text()'))):
                        fonts=run.get_or_add_rPr().get_or_add_rFonts()
                        fonts.set(W('eastAsia'),'微软雅黑')
                        fonts.attrib.pop(W('eastAsiaTheme'),None)
            p.addprevious(clone)
        if p.xpath('.//w:drawing|.//w:pict'):clean_text(p,'')
        elif p.getparent() is not None:p.getparent().remove(p)
    for ctl in reversed(below(body,'sdt')):
        parent=ctl.getparent();content=ctl.find(W('sdtContent'))
        if parent is not None and content is not None:
            for item in list(content):ctl.addprevious(item)
            parent.remove(ctl)
    # Keep image frames and visual spacer rows; remove only stock data rows emptied above.
    for table in reversed(below(body,'tbl')):
        rows=table.findall(W('tr'))
        if identity=='global-career' and any(len(r.findall(W('tc')))==5 for r in rows) and own_ancestor(table,'tbl') is not None:
            # This source used five blocks to rate executives' languages. Keep the thin
            # segmented separator for each real skill without assigning invented levels.
            last_used=False
            for r in rows:
                cells=r.findall(W('tc'))
                if len(cells)==1:
                    last_used=any((t.text or '').strip() for t in below(r,'t'))
                    if not last_used:table.remove(r)
                elif last_used:
                    for shade in r.xpath('.//w:tcPr/w:shd'):shade.set(W('fill'),'B9A785')
                else:table.remove(r)
            continue
        for row in rows:
            if len(rows)>1 and not any((t.text or '').strip() for t in below(row,'t')) and not row.xpath('.//w:drawing|.//w:pict'):
                if identity in ('global-career','interim-projects','photo-header','career-thread','transaction-register','competency-notes','TimelessResume'):
                    table.remove(row)
        if not table.findall(W('tr')) and table.getparent() is not None:table.getparent().remove(table)
    for cell in below(body,'tc'):
        if len(cell)==0 or cell[-1].tag!=W('p'):cell.append(OxmlElement('w:p'))
    if identity in ('enhancv-stack','interim-projects','g12'):
        for p in body.xpath('./w:p'):
            if not any((t.text or '').strip() for t in letters(p)):
                pf=Paragraph(p,doc).paragraph_format
                pf.space_before=pf.space_after=Pt(0);pf.line_spacing=Pt(1)
                pf.keep_with_next=False;pf.page_break_before=False
    strip_stock_stories(doc,identity,plan.zh)
    name=next(p for p in body.iter(W('p')) if ''.join(t.text or '' for t in letters(p))==master['name'])
    if photo:
        replace_portrait(doc,identity,photo,name)
    else:
        for item in list(body.xpath('.//w:drawing | .//w:pict')):
            item.getparent().remove(item)
    doc.core_properties.title=doc.core_properties.author=master['name']
    doc.core_properties.keywords='native-text/'+identity
    expected=master_tokens({**master,'sections':[s for s in master['sections'] if s['entries']]})+tokens(' '.join(plan.captions))
    actual=tokens(' '.join(''.join(t.text or '' if t.tag==W('t') else ' ' for t in p.iter()
                                  if t.tag in (W('t'),W('tab')) and own_ancestor(t,'p') is p)
                           for p in body.iter(W('p'))))
    if expected!=actual:raise ValueError(f'{identity} 岗位字段与 Word 不一致：缺 {dict(expected-actual)}，多 {dict(actual-expected)}')
    word=Path(word);word.parent.mkdir(parents=True,exist_ok=True)
    with word.open('xb') as stream:doc.save(stream)
    return plan.captions
