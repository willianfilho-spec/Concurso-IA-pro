from datetime import date
import io
import engine as e

def sample():
    p=e.new_project('Teste',hours=2,days=[0,1,2,3,4,5]);p['subjects']=[e.subject('Português','Sintaxe\nCrase',2,2),e.subject('Direito','Atos administrativos',1,4)];return p

def test_minutes_and_dates():
    p=sample();r=e.plan(p,date(2026,12,7));assert sum(x['Minutos'] for x in r)==720
    assert len({x['Data'] for x in r})==6
    p['exam']='2026-12-09';assert sum(x['Minutos'] for x in e.plan(p,date(2026,12,7)))==240

def test_reviews_stats():
    p=sample();s=p['subjects'][0];e.mark_studied(p,s['id'],s['topics'][0]['id'],30,date(2026,12,3));assert len(p['reviews'])==5;assert e.stats(p)['minutes']==30;assert e.stats(p)['coverage']==1/3
    p['attempts']=[{'subject_id':s['id'],'correct':True},{'subject_id':s['id'],'correct':False},{'correct':None}];assert e.stats(p)['accuracy']==.5

def test_parse_documents():
    txt='LÍNGUA PORTUGUESA: Crase; Sintaxe\nDIREITO ADMINISTRATIVO: Atos administrativos; Poderes'
    assert len(e.heuristic_syllabus(txt))==2
    assert e.extract_file('test.txt',txt.encode())==txt
    from docx import Document
    d=Document();d.add_paragraph(txt);b=io.BytesIO();d.save(b);assert 'Crase' in e.extract_file('test.docx',b.getvalue())

def test_key_isolation():
    txt='1. Questão sobre gramática\nA) Primeira\nB) Segunda\nC) Terceira';q=e.parse_questions(txt,'prova1');q+=e.parse_questions(txt,'prova2');assert len(q)==2;assert e.apply_key(q,e.parse_key('1 - B'),'prova1')==1;assert q[0]['answer']=='B' and q[1]['answer']==''

def test_backup():
    p=sample();assert e.validate_backup({'version':1,'projects':[p]})==[p]

def test_adaptation():
    p=sample();s=p['subjects'][0];before=next(x['mastery'] for x in e.priorities(p) if x['id']==s['id']);p['attempts']=[{'subject_id':s['id'],'correct':True} for _ in range(10)];after=next(x['mastery'] for x in e.priorities(p) if x['id']==s['id']);assert after>before
