import os, json, hmac, hashlib, threading, time
from datetime import date, timedelta
import streamlit as st
import engine as e
import ai

st.set_page_config(page_title='CONCURSO IA PRO',page_icon='🎓',layout='wide')

@st.cache_resource
def shared_state():
    """Estado compartilhado por todas as sessões deste servidor (reinicia quando o app reinicia)."""
    return {'lock':threading.Lock(),'day':'','calls':0}

def daily_ai_slot():
    """Limite global diário de chamadas à IA: protege o orçamento mesmo que cada sessão reinicie o próprio contador."""
    g=shared_state(); today=date.today().isoformat(); limit=int(secret('MAX_AI_CALLS_PER_DAY','200'))
    with g['lock']:
        if g['day']!=today:g['day']=today;g['calls']=0
        if g['calls']>=limit:raise ValueError('Limite diário de chamadas à IA deste aplicativo atingido.')
        g['calls']+=1

def slow_down_wrong_code():
    """Serializa e atrasa códigos errados (cerca de uma tentativa por segundo em todo o servidor)."""
    with shared_state()['lock']:time.sleep(1)

def secret(name, default=''):
    try:return str(st.secrets.get(name,os.getenv(name,default)))
    except Exception:return os.getenv(name,default)

access=secret('APP_ACCESS_CODE')
if access and not st.session_state.get('authorized'):
    st.title('CONCURSO IA PRO');st.caption('Acesso protegido por código compartilhado')
    with st.form('access'):
        password=st.text_input('Código de acesso',type='password'); submitted=st.form_submit_button('Entrar')
    if submitted:
        if hmac.compare_digest(password.encode('utf-8'),access.encode('utf-8')):st.session_state.authorized=True;st.rerun()
        else:slow_down_wrong_code();st.error('Código inválido.')
    st.stop()

key=secret('OPENAI_API_KEY');model=secret('OPENAI_MODEL'); ai_ready=bool(key and model and access)
if 'projects' not in st.session_state:st.session_state.projects=[]
if 'api_calls' not in st.session_state:st.session_state.api_calls=0
projects=st.session_state.projects

def run_ai(task, context, analyze=False):
    if not ai_ready:raise ValueError('IA indisponível: configure a chave, modelo e código de acesso no servidor.')
    limit=int(secret('MAX_AI_CALLS_PER_SESSION','10'))
    if st.session_state.api_calls>=limit:raise ValueError('Limite de chamadas desta sessão atingido.')
    daily_ai_slot();st.session_state.api_calls+=1
    return ai.analyze(key,model,context) if analyze else ai.ask(key,model,task,context)

def safe_ai(task,context,analyze=False):
    try:
        with st.spinner('Processando...'):return run_ai(task,context,analyze)
    except Exception as ex:
        st.error('Não foi possível concluir a operação. Verifique modelo, créditos, conexão ou formato de resposta. ('+type(ex).__name__+')');return None

def backup():return json.dumps({'version':1,'projects':projects},ensure_ascii=False,indent=2)

def pick(items,label,fmt,k):
    return st.selectbox(label,items,format_func=fmt,key=k) if items else None

with st.sidebar:
    st.title('CONCURSO IA PRO');st.caption('CENTRAL DE PREPARAÇÃO • 1.0')
    st.caption('IA configurada' if ai_ready else 'Modo sem IA • motor local')
    ids=[p['id'] for p in projects]
    selected=st.session_state.get('selected')
    if selected not in ids:st.session_state.selected=ids[0] if ids else None
    if ids:st.selectbox('Projeto ativo',ids,format_func=lambda x:next(p['name'] for p in projects if p['id']==x),key='selected')
    page=st.radio('Navegação',['Projetos','Painel','Documentos','Edital verticalizado','Plano de estudos','Questões e simulados','Registro e revisões','Tutor IA','Dados e configuração'])
    st.divider();st.caption('Dados isolados por sessão. Exporte seu backup antes de fechar o aplicativo. Não há conta ou banco de dados nesta versão.')
    st.download_button('Salvar backup JSON',backup(),'concurso_backup.json','application/json',width='stretch')
p=next((p for p in projects if p['id']==st.session_state.get('selected')),None)
st.title(page)
if page=='Projetos':
    st.markdown('**Crie um projeto para cada concurso.** Comece pelos dados disponíveis e depois importe os documentos.')
    with st.form('new_project'):
        name=st.text_input('Concurso / órgão');cargo=st.text_input('Cargo');banca=st.text_input('Banca (opcional)')
        a,b=st.columns(2);hours=a.number_input('Horas por dia',.5,16.,2.,.5);phase=b.selectbox('Fase',['Pré-edital','Pós-edital'])
        labels=['Segunda','Terça','Quarta','Quinta','Sexta','Sábado','Domingo'];days=st.multiselect('Dias de estudo',labels,default=labels[:6]);known=st.checkbox('Data da prova conhecida');exam=st.date_input('Data da prova',value=date.today()+timedelta(days=90))
        submitted=st.form_submit_button('Criar projeto',type='primary')
    if submitted:
        if not name.strip() or not days:st.error('Informe concurso e dias de estudo.')
        else:projects.append(e.new_project(name.strip(),cargo,banca,hours,[labels.index(d) for d in days],exam.isoformat() if known else '',phase));st.success('Projeto criado. Selecione-o na barra lateral.');st.rerun()
    if projects:
        st.subheader('Seus projetos');st.dataframe([{'Concurso':x['name'],'Cargo':x['cargo'],'Banca':x['banca'],'Horas/semana':x['hours']*len(x['days']),'Disciplinas':len(x['subjects'])} for x in projects],hide_index=True,width='stretch')
        if p:
            with st.expander('Editar projeto ativo'):
                with st.form('edit'+p['id']):
                    n=st.text_input('Nome',p['name']);c=st.text_input('Cargo',p['cargo']);b=st.text_input('Banca',p['banca']);h=st.number_input('Horas/dia',.5,16.,float(p['hours']),.5);ph=st.selectbox('Fase',['Pré-edital','Pós-edital'],index=int(p['phase']=='Pós-edital'));ds=st.multiselect('Dias',labels,default=[labels[d] for d in p['days']]);ex=st.text_input('Data da prova (AAAA-MM-DD, ou vazio)',p['exam']);save=st.form_submit_button('Salvar alterações')
                if save:
                    try:
                        if ex:date.fromisoformat(ex)
                        if not n.strip() or not ds:raise ValueError()
                        p.update(name=n,cargo=c,banca=b,hours=h,phase=ph,days=[labels.index(d) for d in ds],exam=ex);st.rerun()
                    except ValueError:st.error('Confira nome, dias e data.')
elif page=='Dados e configuração':
    st.info('O aplicativo não utiliza banco de dados nesta versão. O backup guarda textos extraídos, tópicos, questões, registros e materiais gerados, mas não os arquivos originais. Guarde-o em local privado.')
    st.download_button('Exportar todos os projetos',backup(),'concurso_backup.json','application/json')
    f=st.file_uploader('Restaurar backup',type=['json']);confirm=st.checkbox('Substituir todos os projetos da sessão por este backup')
    if st.button('Restaurar',disabled=not(f and confirm)):
        try:
            if f.size>25*1024*1024:raise ValueError('Backup acima de 25 MB.')
            st.session_state.projects=e.validate_backup(json.loads(f.getvalue()));st.session_state.pop('selected',None);st.rerun()
        except Exception:st.error('Backup inválido. Nenhuma alteração aplicada.')
    st.subheader('Integração com IA');st.write('Disponível' if ai_ready else 'Não configurada');st.caption('O administrador deve configurar OPENAI_API_KEY, OPENAI_MODEL, APP_ACCESS_CODE e MAX_AI_CALLS_PER_SESSION em secrets. Não inclua credenciais no GitHub. O código de acesso é uma barreira básica, não autenticação individual. Limites por sessão não substituem controle de orçamento da API.')
elif not p:st.info('Crie um projeto na seção Projetos para começar.')
else:
    st.caption(f"{p['name']}  •  {p['cargo'] or 'Cargo a definir'}  •  {p['banca'] or 'Banca a definir'}")
    if page=='Painel':
        x=e.stats(p);cols=st.columns(4);cols[0].metric('Aproveitamento',f"{x['accuracy']:.0%}" if x['accuracy'] is not None else '—');cols[1].metric('Questões corrigidas',x['total']);cols[2].metric('Cobertura registrada',f"{x['coverage']:.0%}" if x['coverage'] is not None else '—');cols[3].metric('Horas registradas',f"{x['minutes']/60:.1f}h")
        st.subheader('Prioridades calculadas');pr=e.priorities(p)
        if pr:st.bar_chart([{'Disciplina':r['name'],'Prioridade':r['score']} for r in pr],x='Disciplina',y='Prioridade');st.dataframe([{'Disciplina':r['name'],'Prioridade':round(r['score'],3),'Domínio estimado':f"{r['mastery']:.0%}",'Questões avaliadas':r['attempts']} for r in pr],hide_index=True)
        else:st.info('Cadastre disciplinas ou importe um edital.')
        st.subheader('Revisões pendentes');st.write(sum(not r['done'] and r['due']<=date.today().isoformat() for r in p['reviews']));st.caption('Estimativas usam o nível declarado e respostas corrigidas; não medem domínio comprovado sem amostra suficiente.')
    elif page=='Documentos':
        st.caption('PDF textual, DOCX ou TXT, até 20 MB; PDFs escaneados precisam de OCR externo. Extração limitada a 300 páginas de PDF e 250 mil caracteres por arquivo.')
        kind=st.selectbox('Tipo de documento',['Edital','Retificação','Prova','Gabarito','Material']);files=st.file_uploader('Selecione documentos',type=['pdf','docx','txt'],accept_multiple_files=True)
        if st.button('Importar e extrair texto',disabled=not files,type='primary'):
            for f in files:
                try:
                    data=f.getvalue();digest=hashlib.sha256(data).hexdigest()
                    if any(d['digest']==digest for d in p['docs']):st.warning(f'{f.name}: já importado.');continue
                    text=e.extract_file(f.name,data)
                    if len(text.strip())<30 or not any(c.isalpha() for c in text.replace('Página','')):st.warning(f'{f.name}: texto insuficiente; utilize OCR.');continue
                    doc=dict(id=e.uid(),name=f.name,kind=kind,text=text,digest=digest);p['docs'].append(doc);st.success(f'{f.name}: importado.')
                except Exception as ex:st.error(f'{f.name}: {type(ex).__name__} durante extração.')
        d=pick(p['docs'],'Documento para analisar',lambda d:f"{d['kind']} — {d['name']}",'doc'+p['id'])
        if d:
            with st.expander('Texto extraído'):st.text_area('Prévia',d['text'][:12000],height=250,disabled=True,key='preview'+d['id'])
            if d['kind'] in ['Edital','Retificação','Material']:
                a,b=st.columns(2)
                if a.button('Extrair disciplinas por padrões'):st.session_state['suggest_'+d['id']]=e.heuristic_syllabus(d['text'])
                if b.button('Analisar com IA',disabled=not ai_ready):
                    if st.session_state.get('consent'):
                        if len(d['text'])>90000:st.warning(f"Documento com {len(d['text']):,} caracteres: a IA lerá só os primeiros 90.000. Disciplinas do restante não serão sugeridas; confira o edital.".replace(',','.'))
                        result=safe_ai('',d['text'],True)
                        if result is not None:st.session_state['suggest_'+d['id']]=result
                    else:st.warning('Autorize o envio de texto à API abaixo.')
                if ai_ready:st.checkbox('Autorizo enviar o texto deste documento à API de IA',key='consent')
                suggestions=st.session_state.get('suggest_'+d['id'])
                if suggestions is not None:
                    if not suggestions:st.warning('Nenhuma disciplina identificada. Cadastre manualmente.')
                    else:
                        st.write('Revise antes de importar. Retificações não substituem automaticamente tópicos antigos.')
                        for idx,s in enumerate(suggestions):
                            with st.expander(s['name']):st.write(s['topics']);st.caption('Evidência: '+s.get('evidence',''));st.caption('Peso: '+str(s.get('weight') or 'não identificado'));st.caption('Correspondência literal: '+str(s.get('evidence_found','não verificada')))
                        if st.button('Adicionar sugestões ao edital',key='apply'+d['id']):
                            for s in suggestions:
                                if not any(x['name'].casefold()==s['name'].casefold() for x in p['subjects']):p['subjects'].append(e.subject(s['name'],'\n'.join(s['topics']),s.get('weight') or 1))
                            st.success('Novas disciplinas adicionadas. Confira tópicos e pesos na seção Edital verticalizado.')
            if d['kind']=='Prova':
                fmt=st.selectbox('Formato da prova',['Múltipla escolha (A–E)','Certo/Errado (Cebraspe)'],key='fmt'+d['id'])
                if st.button('Extrair questões'):
                    if any(q['source']==d['id'] for q in p['questions']):st.warning('Esta prova já possui questões importadas.')
                    else:
                        qs=e.parse_questions(d['text'],d['id'],'certo_errado' if fmt.startswith('Certo') else 'multipla');p['questions'].extend(qs);st.write(f'{len(qs)} questões candidatas. Revise antes de usar; o extrator não cobre todos os formatos.')
            if d['kind']=='Gabarito':
                source=pick([x for x in p['docs'] if x['kind']=='Prova'],'Vincular exclusivamente à prova',lambda x:x['name'],'key'+d['id'])
                if source and st.button('Vincular gabarito preliminar'):
                    n=e.apply_key(p['questions'],e.parse_key(d['text']),source['id']);st.success(f'{n} respostas vinculadas. Confira com o gabarito oficial e a versão da prova.')
    elif page=='Edital verticalizado':
        st.caption('Pesos inicialmente iguais quando não informados. Incidência: informe contagem revisada de questões anteriores, se disponível.')
        with st.form('subject'+p['id']):
            name=st.text_input('Disciplina');topics=st.text_area('Tópicos — um por linha');a,b,c=st.columns(3);w=a.number_input('Peso relativo',.01,1000.,1.);level=b.slider('Nível declarado',1,5,3);inc=c.number_input('Incidência (-1 = desconhecida)',-1,100000,-1);sub=st.form_submit_button('Adicionar disciplina')
        if sub and name.strip():p['subjects'].append(e.subject(name.strip(),topics,w,level,inc if inc>=0 else None));st.rerun()
        for s in p['subjects']:
            with st.expander(s['name']+f" • {len(s['topics'])} tópicos"):
                with st.form('edit_s'+s['id']):
                    sn=st.text_input('Nome',s['name']);sw=st.number_input('Peso',.01,1000.,float(s['weight']));sl=st.slider('Nível',1,5,s['level']);si=st.number_input('Incidência (-1 desconhecida)',-1,100000,int(s['incidence']) if s['incidence'] is not None else -1);new=st.text_area('Acrescentar tópicos (um por linha)');save=st.form_submit_button('Salvar')
                if save and sn.strip():
                    s.update(name=sn,weight=sw,level=sl,incidence=si if si>=0 else None);existing={t['name'].casefold() for t in s['topics']};s['topics'].extend({'id':e.uid(),'name':t.strip(),'done':False} for t in new.splitlines() if t.strip() and t.strip().casefold() not in existing);st.rerun()
                for t in s['topics']:
                    t['done']=st.checkbox(t['name'],value=t['done'],key='done'+t['id'])
    elif page=='Plano de estudos':
        st.write('O plano é recalculado ao alterar disciplinas, disponibilidade ou desempenho. Blocos de até 30 minutos, sem exceder o orçamento de horas.')
        start=st.date_input('Início do ciclo',value=date.today());rows=e.plan(p,start)
        if rows:
            st.dataframe(rows,hide_index=True,width='stretch');st.metric('Horas planejadas nos próximos 7 dias',sum(r['Minutos'] for r in rows)/60)
            import csv,io
            buf=io.StringIO();writer=csv.DictWriter(buf,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows);st.download_button('Exportar plano CSV',buf.getvalue().encode('utf-8-sig'),'plano_estudos.csv','text/csv')
        else:st.info('Cadastre disciplinas e confira os dias disponíveis e a data da prova.')
        if p['exam']:st.caption(f"Dias até a prova: {(date.fromisoformat(p['exam'])-date.today()).days}. Nas duas últimas semanas, o plano privilegia questões e revisão.")
        st.subheader('Critérios de prioridade');st.dataframe(e.priorities(p),hide_index=True);st.caption('Peso: 35%; lacuna: 35%; cobertura: 15%; incidência: 15% quando informada. Sem incidência, os demais fatores são renormalizados. Parâmetros heurísticos, não garantia de aprovação.')
    elif page=='Questões e simulados':
        st.caption('Questões importadas exigem revisão de enunciado, alternativas e gabarito. Questões manuais devem ter fonte indicada.')
        with st.expander('Cadastrar questão manualmente'):
            with st.form('manualq'+p['id']):
                statement=st.text_area('Enunciado');opts={l:st.text_input('Alternativa '+l) for l in 'ABCDE'};ans=st.selectbox('Resposta',['','A','B','C','D','E','ANULADA']);ss=st.selectbox('Disciplina',['']+[s['id'] for s in p['subjects']],format_func=lambda v:next((s['name'] for s in p['subjects'] if s['id']==v),'Não classificada'));source=st.text_input('Fonte');explanation=st.text_area('Comentário');add=st.form_submit_button('Cadastrar')
            if add:
                opts={k:v for k,v in opts.items() if v.strip()}
                if statement.strip() and len(opts)>=2 and (ans in opts or ans in ['','ANULADA']):p['questions'].append(dict(id=e.uid(),number=str(len(p['questions'])+1),statement=statement,options=opts,answer=ans,subject_id=ss,source=source,origin='Manual',explanation=explanation));st.rerun()
                else:st.error('Confira enunciado, alternativas e resposta.')
        q=pick(p['questions'],'Questão',lambda q:f"{q['number']} • {q['statement'][:75]}",'question'+p['id'])
        if q:
            st.write(q['statement']);st.caption(q['origin']);st.caption('Fonte: '+next((d['name'] for d in p['docs'] if d['id']==q['source']),q['source'] or 'Não informada'))
            with st.expander('Revisar e classificar questão'):
                with st.form('verify'+q['id']):
                    answer=st.selectbox('Gabarito revisado',['','A','B','C','D','E','ANULADA'],index=['','A','B','C','D','E','ANULADA'].index(q['answer']) if q['answer'] in ['','A','B','C','D','E','ANULADA'] else 0);sid=st.selectbox('Disciplina',['']+[s['id'] for s in p['subjects']],format_func=lambda v:next((s['name'] for s in p['subjects'] if s['id']==v),'Não classificada'),index=(['']+[s['id'] for s in p['subjects']]).index(q['subject_id']) if q['subject_id'] in ['']+[s['id'] for s in p['subjects']] else 0);v=st.form_submit_button('Confirmar revisão')
                if v:q.update(answer=answer,subject_id=sid,origin='Importada — revisada' if q['origin'].startswith('Importada') else q['origin']);st.rerun()
            with st.form('attempt'+q['id']):
                choice=st.radio('Sua resposta',list(q['options']),format_func=lambda k:k+' — '+q['options'][k],index=None);submit=st.form_submit_button('Responder')
            if submit and choice:
                valid=q['answer'] in q['options'] and q['origin']!='Importada — revisar';correct=choice==q['answer'] if valid else None;p['attempts'].append(dict(date=date.today().isoformat(),question_id=q['id'],subject_id=q['subject_id'],response=choice,correct=correct))
                if valid:
                    if correct:st.success('Correto!')
                    else:st.error('Incorreto. Gabarito: '+q['answer'])
                    st.write(q['explanation'] or 'Sem comentário cadastrado.')
                else:st.info('Resposta registrada sem pontuação: gabarito não validado ou questão anulada.')
        else:st.info('Importe uma prova ou cadastre questões manualmente.')
        st.subheader('Resultado acumulado');x=e.stats(p);st.write(f"{x['correct']} acertos em {x['total']} respostas corrigidas. Só a primeira resposta corrigida de cada questão entra no aproveitamento; repetições ficam registradas, mas não pontuam. Nesta versão, pratique as questões individualmente; simulado cronometrado ainda não implementado.")
    elif page=='Registro e revisões':
        s=pick(p['subjects'],'Disciplina estudada',lambda s:s['name'],'study'+p['id']);t=pick(s['topics'],'Tópico estudado',lambda t:t['name'],'topic'+s['id']) if s else None
        if t:
            minutes=st.number_input('Minutos efetivos',1,960,30);when=st.date_input('Data do estudo',value=date.today(),max_value=date.today())
            if st.button('Registrar sessão e gerar revisões',type='primary'):e.mark_studied(p,s['id'],t['id'],minutes,when);st.success('Sessão registrada.')
        st.subheader('Revisões pendentes');pending=sorted([r for r in p['reviews'] if not r['done']],key=lambda r:r['due'])
        for r in pending:
            a,b=st.columns([4,1]);a.write(f"{r['due']} — {r['subject']}: {r['topic']}")
            if b.button('Concluir',key='rev'+r['id']):r['done']=True;st.rerun()
        if not pending:st.caption('Nenhuma revisão pendente.')
        st.subheader('Caderno de erros');errors=[a for a in p['attempts'] if a['correct'] is False]
        st.dataframe([{'Data':a['date'],'Questão':next((q['statement'][:200] for q in p['questions'] if q['id']==a['question_id']),'Questão removida'),'Resposta':a['response']} for a in errors],hide_index=True)
        st.subheader('Sessões registradas');st.dataframe(p['sessions'],hide_index=True)
    elif page=='Tutor IA':
        st.info('A IA utiliza os tópicos cadastrados e, opcionalmente, um trecho de documento. Pode cometer erros. Confirme legislação e jurisprudência nas fontes oficiais.')
        s=pick(p['subjects'],'Disciplina',lambda s:s['name'],'tutor'+p['id']);t=pick(s['topics'],'Tópico',lambda t:t['name'],'tutort'+s['id']) if s else None
        kind=st.selectbox('Material',['Aula interativa com exemplos','Resumo e revisão ativa','10 questões inéditas comentadas','Flashcards','Treino discursivo']);doc=pick([None]+p['docs'],'Documento de apoio (opcional)',lambda x:x['name'] if x else 'Sem documento','tutord'+p['id']);consent=st.checkbox('Autorizo enviar os dados selecionados à API de IA');
        if doc and len(doc['text'])>60000:st.caption('O documento de apoio é longo: só os primeiros 60.000 caracteres serão enviados.')
        if st.button('Gerar material',type='primary',disabled=not(ai_ready and t and consent)):
            result=safe_ai('Gere '+kind+' sobre o tópico indicado. Cite apenas fontes verificáveis no texto fornecido; diferencie material inédito e oficial. Não revele gabarito antes das questões; coloque-o em seção final.',f"Concurso: {p['name']}; banca: {p['banca']}; disciplina: {s['name']}; tópico: {t['name']}.\n"+(doc['text'][:60000] if doc else ''))
            if result:p['materials'].append(dict(id=e.uid(),title=kind+' — '+t['name'],text=result));st.success('Material gerado.')
        if not ai_ready:st.warning('IA ainda não configurada no servidor. As demais funções estão disponíveis sem API.')
        for m in reversed(p['materials']):
            with st.expander(m['title']):st.markdown(m['text']);st.download_button('Exportar material',m['text'],'material.md',key='material'+m['id'])
