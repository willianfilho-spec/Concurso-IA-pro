"""Testes de interface com o AppTest do Streamlit (não precisam de rede nem de WebSocket)."""
import os, sys, warnings
sys.path.insert(0,os.path.dirname(__file__)); warnings.filterwarnings('ignore')
from streamlit.testing.v1 import AppTest
import engine as e
APP=os.path.join(os.path.dirname(os.path.abspath(__file__)),'app.py')
PAGES=['Projetos','Painel','Documentos','Edital verticalizado','Plano de estudos','Questões e simulados','Registro e revisões','Tutor IA','Dados e configuração']

def nav(at): return [r for r in at.radio if r.label=='Navegação'][0]
def project():
    p=e.new_project('X','Analista','Cebraspe',2,[0,1,2,3,4,5],'2027-03-01');p['subjects']=[e.subject('Português','Crase\nSintaxe',2,2),e.subject('Direito','Atos\nPoderes',1,4)]
    txt='1. Qual?\nA) um\nB) dois\n2. Outra?\nA) x\nB) y';p['docs']=[dict(id='d1',name='prova.txt',kind='Prova',text=txt,digest='a'),dict(id='d2',name='ed.txt',kind='Edital',text='LÍNGUA PORTUGUESA: Crase; Sintaxe',digest='b')]
    p['questions']=e.parse_questions(txt,'d1')
    for q in p['questions']:q['answer']='A';q['origin']='Importada — revisada'
    return p

def test_all_pages_without_and_with_data(monkeypatch):
    monkeypatch.delenv('APP_ACCESS_CODE',raising=False)
    at=AppTest.from_file(APP,default_timeout=60).run();assert not at.exception
    for pg in PAGES:nav(at).set_value(pg).run();assert not at.exception,pg
    p=project();at=AppTest.from_file(APP,default_timeout=60);at.session_state.projects=[p];at.session_state.selected=p['id'];at.run()
    for pg in PAGES:nav(at).set_value(pg).run();assert not at.exception,pg

def test_access_code_accepts_accents_without_crashing(monkeypatch):
    monkeypatch.setenv('APP_ACCESS_CODE','sênha-çã')
    at=AppTest.from_file(APP,default_timeout=30).run()
    at.text_input[0].set_value('errada-ç');at.button[0].click().run();assert not at.exception and at.error
    at.text_input[0].set_value('sênha-çã');at.button[0].click().run();assert not at.exception and at.session_state.authorized

def test_answering_same_question_three_times_scores_once(monkeypatch):
    monkeypatch.delenv('APP_ACCESS_CODE',raising=False)
    p=project();at=AppTest.from_file(APP,default_timeout=60);at.session_state.projects=[p];at.session_state.selected=p['id'];at.run();nav(at).set_value('Questões e simulados').run()
    for _ in range(3):
        r=[x for x in at.radio if x.label=='Sua resposta'][0];r.set_value(r.options[0]);[b for b in at.button if b.label=='Responder'][0].click().run()
    assert not at.exception
    assert len(at.session_state.projects[0]['attempts'])==3 and e.stats(at.session_state.projects[0])['total']==1

def test_validated_answer_shows_feedback_and_comment_without_exception(monkeypatch):
    """Regressão: o if/else de uma linha com st.success/st.error gerava 'If' object has no attribute 'value'."""
    monkeypatch.delenv('APP_ACCESS_CODE',raising=False)
    for escolha,esperado in [(0,'Correto!'),(1,'Incorreto. Gabarito: A')]:
        p=project();p['questions'][0]['explanation']='Comentário da questão.'
        at=AppTest.from_file(APP,default_timeout=60);at.session_state.projects=[p];at.session_state.selected=p['id'];at.run();nav(at).set_value('Questões e simulados').run()
        r=[x for x in at.radio if x.label=='Sua resposta'][0];r.set_value(r.options[escolha]);[b for b in at.button if b.label=='Responder'][0].click().run()
        assert not at.exception
        assert esperado in [x.value for x in at.success]+[x.value for x in at.error]
        assert any('Comentário da questão.' in m.value for m in at.markdown)

def _fake_openai(monkeypatch):
    import types
    class R:
        output_text='Material fictício.'
    class Resp:
        def create(self,**kw):return R()
    class Cli:
        def __init__(self,**kw):self.responses=Resp()
    m=types.ModuleType('openai');m.OpenAI=Cli;monkeypatch.setitem(sys.modules,'openai',m)

def test_global_daily_ai_limit_across_sessions(monkeypatch):
    import streamlit as st
    st.cache_resource.clear(); _fake_openai(monkeypatch)
    for k,v in dict(OPENAI_API_KEY='sk-fake',OPENAI_MODEL='m',APP_ACCESS_CODE='segredo',MAX_AI_CALLS_PER_SESSION='10',MAX_AI_CALLS_PER_DAY='2').items():monkeypatch.setenv(k,v)
    made=[]
    for _ in range(3):  # três sessões novas; cada uma tem o próprio contador, mas o limite diário é do servidor
        p=project();at=AppTest.from_file(APP,default_timeout=60);at.session_state.projects=[p];at.session_state.selected=p['id'];at.session_state.authorized=True;at.run()
        nav(at).set_value('Tutor IA').run();[c for c in at.checkbox if c.label.startswith('Autorizo')][0].check().run()
        [b for b in at.button if b.label=='Gerar material'][0].click().run();assert not at.exception
        made.append(len(at.session_state.projects[0]['materials']))
    assert made==[1,1,0]
    st.cache_resource.clear()

def test_certo_errado_import_through_the_interface(monkeypatch):
    monkeypatch.delenv('APP_ACCESS_CODE',raising=False)
    p=e.new_project('X','','Cebraspe',2,[0],'');p['subjects']=[e.subject('Adm','Atos',1,3)]
    p['docs']=[dict(id='d1',name='prova.txt',kind='Prova',text='51 O ato administrativo é presumidamente legítimo até prova em contrário.\n52 A competência administrativa é, em regra, renunciável pelo agente.',digest='a')]
    at=AppTest.from_file(APP,default_timeout=60);at.session_state.projects=[p];at.session_state.selected=p['id'];at.run();nav(at).set_value('Documentos').run()
    [s for s in at.selectbox if s.label=='Formato da prova'][0].set_value('Certo/Errado (Cebraspe)').run()
    [b for b in at.button if b.label=='Extrair questões'][0].click().run();assert not at.exception
    qs=at.session_state.projects[0]['questions'];assert len(qs)==2 and set(qs[0]['options'])=={'C','E'}
