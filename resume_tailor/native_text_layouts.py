"""Native paragraph addresses in the 20 source documents. The table grid and run styles stay in Word.

Each area uses the original heading, entry title, metadata and body paragraphs as typography
samples. The first number is the content anchor and can lie in a different cell from the heading.
"""
# (section kinds, heading, anchor, title sample, metadata sample, body sample)
LAYOUTS = {
    'folio-portrait': [( 'exp venture',5,6,6,7,8),('project other',17,18,18,7,19),('edu',21,22,22,22,22),('lead',23,24,24,24,24),('skills',25,26,26,26,26)],
    'transaction-register': [('edu',3,4,7,8,4),('exp venture',28,29,29,30,31),('lead other',37,38,38,38,38),('skills',39,40,40,40,40)],
    'tech-atlas': [('project',10,11,11,12,13),('exp venture',19,20,20,21,22),('edu',24,25,25,21,26),('lead other',None,26,20,21,22)],
    'career-thread':[('project other',3,4,24,9,4),('edu',23,24,24,9,25),('lead',27,28,8,9,25),('skills',29,30,29,9,30)],
    'competency-notes':[('exp venture',26,27,27,13,14),('edu',30,31,27,13,14),('lead other',32,33,27,13,14)],
    'campus-pairs':[('edu',3,4,4,9,5),('exp venture',22,23,23,24,25),('skills',30,31,13,24,31),('lead other',None,29,23,24,25)],
    'side-folio':[('exp venture',4,5,5,6,8),('project other',15,16,16,6,17),('edu',23,24,24,7,25),('lead',26,27,27,7,28),('skills',30,31,31,7,32)],
    'black-masthead':[('edu',11,17,17,18,19),('exp venture',13,22,22,23,25),('project other',9,10,22,23,10),('lead skills',33,36,17,18,36)],
    'engineering-skills':[('exp venture',32,34,34,36,38),('lead',59,61,61,63,65),('edu',73,76,76,78,80),('project other',93,95,95,63,97),('skills',111,114,85,87,114)],
    'photo-header':[('project other',11,12,18,19,12),('skills',13,14,42,19,47),('edu',37,38,38,39,43),('lead',42,43,38,39,43)],
    'interim-projects':[('edu',16,17,24,25,17),('lead other',83,84,86,86,86),('skills',90,91,91,91,91)],
    'global-career':[('project other',15,16,65,66,16),('lead',18,19,19,66,20),('skills',29,30,30,66,61),('edu',104,105,105,66,106)],
    'ceo-profile':[('exp venture',18,19,19,37,20),('lead',35,36,36,37,38),('skills',49,50,50,37,51)],
    'g12':[('project other',6,7,19,20,7),('exp venture',17,19,19,20,21),('lead',34,36,41,42,36),('edu',39,41,41,42,36),('skills',45,47,41,42,47)],
    'TimelessResume':[('skills',9,11,16,17,11),('exp venture',14,16,16,17,18),('edu',22,24,24,17,25),('project',26,28,16,17,28),('lead other',29,31,16,17,31)],
    'enhancv-stack':[('skills',19,25,25,25,25),('exp venture project lead other',28,31,31,33,35)],
    'field-grid':[('edu',3,4,4,5,6),('exp venture',22,23,23,24,25),('lead other',27,28,28,29,30),('skills',32,33,33,24,34)],
    'margin-fellow':[('edu',4,5,5,6,7),('exp venture',11,12,12,13,14),('project',16,17,17,18,19),('lead other',23,24,24,25,26),('skills',27,28,28,25,29)],
    'vermilion-lead':[('lead',12,13,13,14,15),('exp venture',16,17,17,18,19),('project other',21,22,22,23,24)],
    'pine-spine':[('edu',5,6,6,8,14),('skills',12,13,13,14,16),('exp venture',18,19,19,20,21),('project',24,25,25,26,27),('lead other',33,34,34,35,36)]
}
# Preserve the numbered rails, equal-width cells, printed column headings and row prototypes.
# (kinds, heading; each entry supplies title, subtitle, date and body positions in the actual source)
TABLE_AREAS = {
    'enhancv-stack':[('edu',66,[(69,71,72,73),(74,76,77,78)])],
    'transaction-register':[('project',11,[(17,18,16,19),(21,22,20,23),(25,26,24,27)])],
    'tech-atlas':[('skills',3,[(4,None,None,5),(6,None,None,7),(8,None,None,9)])],
    'career-thread':[('exp venture',5,[(8,9,6,10),(14,15,12,16),(20,21,18,22)])],
    'competency-notes':[('project',10,[(12,13,None,14),(17,18,None,19),(22,23,None,24)]),('skills',3,[(5,None,None,4),(7,None,None,6),(9,None,None,8)])],
    'campus-pairs':[('project',12,[(14,13,None,15),(19,18,None,20)])],
    'photo-header':[('exp venture',15,[(18,19,16,20),(26,27,24,28),(33,34,31,35)])],
    'interim-projects':[('project venture',18,[(24,25,20,27),(35,36,31,38),(46,47,42,49),(57,58,53,60)]),('exp',62,[(64,None,63,65),(67,None,66,68),(70,None,69,71),(73,None,72,74),(76,None,75,77),(79,None,78,80)])],
    'global-career':[('exp venture',62,[(65,66,64,67),(72,73,71,74),(79,80,78,81),(86,87,85,88),(93,94,92,95),(100,101,99,102)]),('lead',18,[(19,20,None,20),(21,22,None,22),(23,24,None,24),(25,26,None,26)]),('skills',29,[(30,None,None,30),(36,None,None,36),(42,None,None,42),(48,None,None,48),(54,None,None,54)])],
    'field-grid':[('project',10,[(11,13,12,15),(17,19,18,21)])],
    'vermilion-lead':[('edu',4,[(5,6,None,7),(9,10,None,11)]),('skills',28,[(29,None,None,30),(32,None,None,33)])],
}
# No source portrait in these five originals. Put the required photo next to their native name.
NO_PORTRAIT={'black-masthead','engineering-skills','g12','TimelessResume','enhancv-stack'}
HEADS={
'folio-portrait':(1,2),'transaction-register':(0,1),'tech-atlas':(0,1),'career-thread':(1,2),
'competency-notes':(0,1),'campus-pairs':(1,2),'side-folio':(0,1),'black-masthead':(1,5),
'engineering-skills':(8,17),'photo-header':(6,8),'interim-projects':(3,4),'global-career':(3,4),
'ceo-profile':(3,4),'g12':(1,12),'TimelessResume':(5,4),'enhancv-stack':(1,12),
'field-grid':(1,2),'margin-fellow':(0,1),'vermilion-lead':(0,1),'pine-spine':(1,4)}
