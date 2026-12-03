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

# ---- regressões encontradas no teste da interface (03/12/2026) ----
def test_key_ignores_prose_and_reads_tables():
    assert e.parse_key('1. A banca divulgou o resultado')=={}
    assert e.parse_key('01 A 02 C 03 B')=={'1':'A','2':'C','3':'B'}
    assert e.parse_key('Questão Gabarito\n1 A\n2 C\n3 - ANULADA\n4) E')=={'1':'A','2':'C','3':'ANULADA','4':'E'}
    assert e.parse_key('1 - B')=={'1':'B'}

def test_syllabus_stops_at_unknown_header_and_reads_nocoes():
    txt='LÍNGUA PORTUGUESA: Crase; Sintaxe\nNOÇÕES DE INFORMÁTICA: Redes; Segurança\nDAS DISPOSIÇÕES FINAIS\nO candidato deve comparecer com 1 hora de antecedência.'
    r=e.heuristic_syllabus(txt)
    assert [s['name'] for s in r]==['Língua Portuguesa','Noções De Informática']
    assert r[0]['topics']==['Crase','Sintaxe'] and r[1]['topics']==['Redes','Segurança']

def test_plan_cycles_through_pending_topics():
    p=e.new_project('T',hours=2);p['subjects']=[e.subject('Português','Crase\nSintaxe\nRegência\nPontuação')]
    topics=[x['Tópico'] for x in e.plan(p,date(2026,12,7))]
    assert set(topics)=={'Crase','Sintaxe','Regência','Pontuação'}
    assert sum(x['Minutos'] for x in e.plan(p,date(2026,12,7)))==720

def test_repeated_answers_do_not_inflate_stats():
    p=sample();s=p['subjects'][0];m0=e.priorities(p)[0]['mastery']
    p['attempts']=[dict(question_id='q1',subject_id=s['id'],correct=True) for _ in range(10)]
    assert e.stats(p)['total']==1 and e.stats(p)['accuracy']==1.0
    p['attempts'].append(dict(question_id='q2',subject_id=s['id'],correct=False));assert e.stats(p)['total']==2

def test_unscored_then_scored_counts_once():
    p=sample();s=p['subjects'][0]
    p['attempts']=[dict(question_id='q1',subject_id=s['id'],correct=None),dict(question_id='q1',subject_id=s['id'],correct=True),dict(question_id='q1',subject_id=s['id'],correct=False)]
    assert e.stats(p)['total']==1 and e.stats(p)['correct']==1

def test_backup_rejects_records_the_app_cannot_read():
    import pytest
    p=sample();p['sessions']=[{'date':'2026-12-01'}]
    with pytest.raises(ValueError):e.validate_backup({'version':1,'projects':[p]})
    p=sample();p['sessions']=[{'date':'2026-12-01','subject':'a','topic':'b','minutes':'x'}]
    with pytest.raises(ValueError):e.validate_backup({'version':1,'projects':[p]})
    p=sample();e.mark_studied(p,p['subjects'][0]['id'],p['subjects'][0]['topics'][0]['id'],30,date(2026,12,3))
    p['attempts']=[dict(date='2026-12-03',question_id='q',subject_id='s',response='A',correct=True)]
    assert e.validate_backup({'version':1,'projects':[p]})==[p]

# ---- provas Certo/Errado (Cebraspe) ----
CE='''PROVA
51 O ato administrativo é presumidamente legítimo até prova em contrário.
52 A competência administrativa é, em regra, renunciável pelo agente público.
Questão 53: Os princípios da administração pública são aplicáveis a todos os Poderes.
'''
def test_certo_errado_import_and_key():
    qs=e.parse_questions(CE,'p1','certo_errado')
    assert [q['number'] for q in qs]==['51','52','53'] and all(set(q['options'])=={'C','E'} for q in qs)
    assert all(q['origin']=='Importada — revisar' for q in qs)
    assert e.parse_key('51 C\n52 E\n53 Certo\n54 Errado')=={'51':'C','52':'E','53':'C','54':'E'}
    assert e.apply_key(qs,e.parse_key('51 C 52 E 53 Certo'),'p1')==3 and [q['answer'] for q in qs]==['C','E','C']

def test_multipla_format_is_not_confused_with_certo_errado():
    txt='1. Qual?\nA) um\nB) dois\nC) três'
    assert len(e.parse_questions(txt,'p'))==1 and e.parse_questions(CE,'p')==[]
    assert e.parse_questions(txt,'p','certo_errado')==[]  # itens com alternativas A–E não viram Certo/Errado
