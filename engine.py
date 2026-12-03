"""Motor independente da interface. Dados fornecidos pelo candidato, não inventados."""
import io, re, math, uuid
from datetime import date, timedelta
from collections import defaultdict

def uid(): return uuid.uuid4().hex

def extract_file(name, data):
    if len(data)>20*1024*1024: raise ValueError('Arquivo acima de 20 MB.')
    ext=name.lower().rsplit('.',1)[-1]
    if ext=='pdf':
        from pypdf import PdfReader
        reader=PdfReader(io.BytesIO(data))
        if reader.is_encrypted: raise ValueError('PDF protegido; envie uma cópia desbloqueada.')
        text='\n'.join(f'[Página {i+1}]\n{p.extract_text() or ""}' for i,p in enumerate(reader.pages[:300]))
    elif ext=='docx':
        from docx import Document
        d=Document(io.BytesIO(data)); text='\n'.join([p.text for p in d.paragraphs]+[' | '.join(c.text for c in r.cells) for t in d.tables for r in t.rows])
    elif ext=='txt': text=data.decode('utf-8-sig', errors='replace')
    else: raise ValueError('Formato não suportado.')
    return text[:250000]

def new_project(name, cargo='', banca='', hours=2, days=None, exam='', phase='Pré-edital'):
    return dict(id=uid(),name=name,cargo=cargo,banca=banca,hours=hours,days=days if days is not None else [0,1,2,3,4,5],exam=exam,phase=phase,subjects=[],docs=[],questions=[],attempts=[],sessions=[],reviews=[],materials=[])

def subject(name, topics='', weight=1, level=3, incidence=None):
    return dict(id=uid(),name=name,topics=[dict(id=uid(),name=t.strip(),done=False) for t in topics.split('\n') if t.strip()],weight=float(weight),level=int(level),incidence=incidence)

def heuristic_syllabus(text):
    hints=r'(?:L[IÍ]NGUA PORTUGUESA|PORTUGUÊS|DIREITO [A-ZÀ-Ú ]+|RACIOC[IÍ]NIO L[ÓO]GICO(?:-MATEM[ÁA]TICO)?|INFORM[ÁA]TICA|ADMINISTRA[ÇC][ÃA]O(?: P[ÚU]BLICA)?|CONTABILIDADE|MATEM[ÁA]TICA|ESTAT[ÍI]STICA|[ÉE]TICA|LEGISLA[ÇC][ÃA]O(?: [A-ZÀ-Ú ]+)?|NO[ÇC][ÕO]ES DE [A-ZÀ-Ú ]+)'
    out=[]; current=None
    for line in text.splitlines():
        line=line.strip()
        if not line or line.startswith('[Página'): continue
        m=re.match(r'^('+hints+r')\s*:\s*(.*)$',line,re.I)
        if m or (line==line.upper() and re.fullmatch(hints,line,re.I)):
            name=m.group(1) if m else line
            current={'name':name.strip().title(),'topics':[],'evidence':line};out.append(current)
            if m and m.group(2): current['topics'].extend(x.strip() for x in m.group(2).split(';') if x.strip())
        elif line.isupper() and len(line)>=4: current=None  # cabeçalho desconhecido (ex.: DAS DISPOSIÇÕES FINAIS): não anexar à disciplina anterior
        elif current and len(line)<=350 and len(current['topics'])<100:
            current['topics'].extend(x.strip() for x in line.split(';') if x.strip())
    return out[:40]

def parse_ce_questions(text, source):
    """Itens Certo/Errado (estilo Cebraspe): enunciado numerado, sem alternativas A–E. O candidato revisa a lista depois."""
    chunks=re.split(r'(?im)^\s*(?:quest[ãa]o\s+|item\s+)?(\d{1,3})\s*[.)\-:]?\s+(?=\S)',text); qs=[]
    for i in range(1,len(chunks)-1,2):
        body=re.sub(r'\s+',' ',chunks[i+1]).strip()
        if len(body)<25 or re.search(r'(?m)\bA\)\s.*\bB\)\s',body):continue
        qs.append(dict(id=uid(),number=chunks[i],statement=body,options={'C':'Certo','E':'Errado'},answer='',subject_id='',source=source,origin='Importada — revisar',explanation='',format='certo_errado'))
    return qs[:300]

def parse_questions(text, source, fmt='multipla'):
    if fmt=='certo_errado':return parse_ce_questions(text,source)
    chunks=re.split(r'(?im)^\s*(?:quest[ãa]o\s+)?(\d{1,3})\s*[.)\-:]\s*',text)
    qs=[]
    for i in range(1,len(chunks)-1,2):
        body=chunks[i+1].strip(); parts=re.split(r'(?im)^\s*\(?([A-E])\s*[).]\s*',body)
        if len(parts)<5: continue
        options={parts[j].upper():parts[j+1].strip() for j in range(1,len(parts)-1,2)}
        if len(options)<2: continue
        qs.append(dict(id=uid(),number=chunks[i],statement=parts[0].strip(),options=options,answer='',subject_id='',source=source,origin='Importada — revisar',explanation=''))
    return qs[:300]

_KEY_LINE=re.compile(r'(?:\s*\d{1,3}\s*[-–.:)]?\s*(?:ANULADA|(?i:certo|errado)|[A-E])\s*[,;|]?)+')
_KEY_PAIR=re.compile(r'(\d{1,3})\s*[-–.:)]?\s*(ANULADA|(?i:certo|errado)|[A-E])(?![A-Za-zÀ-ú])')
def parse_key(text):
    """Aceita linhas como '1-B', '1 B', '01 A 02 C 03 B' ou 'ANULADA'. Ignora prosa (ex.: '1. A banca divulgou...')."""
    key={}
    for line in text.splitlines():
        line=line.strip()
        if line and _KEY_LINE.fullmatch(line):
            for n,a in _KEY_PAIR.findall(line):key[str(int(n))]={'CERTO':'C','ERRADO':'E'}.get(a.upper(),a)
    return key

def apply_key(questions,key,source):
    count=0
    for q in questions:
        if q['source']==source and q['number'].isdigit() and str(int(q['number'])) in key:
            q['answer']=key[str(int(q['number']))];count+=1
    return count

def scored_attempts(p):
    """Respostas corrigidas; para cada questão vale só a primeira (repetir após ver o gabarito não prova domínio)."""
    seen=set(); out=[]
    for a in p['attempts']:
        if not isinstance(a.get('correct'),bool):continue
        qid=a.get('question_id')
        if qid is not None:
            if qid in seen:continue
            seen.add(qid)
        out.append(a)
    return out

def stats(p):
    scored=scored_attempts(p)
    total=len(scored); correct=sum(a['correct'] for a in scored)
    topics=[t for s in p['subjects'] for t in s['topics']]
    return dict(total=total,correct=correct,accuracy=correct/total if total else None,minutes=sum(s['minutes'] for s in p['sessions']),coverage=sum(bool(t['done']) for t in topics)/len(topics) if topics else None,topics=len(topics))

def priorities(p):
    ss=p['subjects']; maxw=max([s['weight'] for s in ss]+[1]); maxi=max([s['incidence'] or 0 for s in ss]+[1]); result=[]; valid=scored_attempts(p)
    for s in ss:
        ats=[a for a in valid if a.get('subject_id')==s['id']]
        # suavização: diagnóstico autodeclarado equivale a cinco observações iniciais
        prior=(s['level']-1)/4; mastery=(sum(a['correct'] for a in ats)+5*prior)/(len(ats)+5)
        ts=s['topics']; coverage=sum(t['done'] for t in ts)/len(ts) if ts else 0
        terms=[(.35,s['weight']/maxw),(.35,1-mastery),(.15,1-coverage)]
        if s['incidence'] is not None: terms.append((.15,s['incidence']/maxi))
        score=sum(w*v for w,v in terms)/sum(w for w,v in terms)
        result.append(dict(id=s['id'],name=s['name'],score=max(.05,score),mastery=mastery,attempts=len(ats),coverage=coverage))
    return sorted(result,key=lambda x:-x['score'])

def plan(p, start=None):
    start=start or date.today(); available=int(round(p['hours']*60)); days=sorted(set(p['days'])); priorities_=priorities(p)
    if not priorities_ or not days or available<=0:return []
    # alocação pelo maior déficit acumulado, em blocos de até 30 min; conserva minutos
    total_score=sum(s['score'] for s in priorities_); used=defaultdict(int); elapsed=0; result=[]
    deadline=date.fromisoformat(p['exam']) if p.get('exam') else None
    for offset in range(7):
        d=start+timedelta(days=offset)
        if d.weekday() not in days or (deadline and d>=deadline):continue
        remaining=available
        while remaining:
            n=min(30,remaining); target=elapsed+n
            s=max(priorities_,key=lambda x:target*x['score']/total_score-used[x['id']]); before=used[s['id']]; used[s['id']]+=n;elapsed+=n;remaining-=n
            sub=next(x for x in p['subjects'] if x['id']==s['id']); pending=[t['name'] for t in sub['topics'] if not t['done']]
            urgent=deadline and (deadline-d).days<=14
            if urgent or s['mastery']>=.8: mode='Questões e revisão'
            elif s['mastery']<.55: mode='Teoria e recuperação ativa'
            else: mode='Teoria aplicada e questões'
            result.append(dict(Data=d.isoformat(),Disciplina=s['name'],Minutos=n,Atividade=mode,Tópico=pending[(before//60)%len(pending)] if pending else 'Revisão dos conteúdos cadastrados'))
    return result

def mark_studied(p, sid, tid, minutes, studied=None):
    studied=studied or date.today(); s=next(s for s in p['subjects'] if s['id']==sid); t=next(t for t in s['topics'] if t['id']==tid);t['done']=True
    p['sessions'].append(dict(date=studied.isoformat(),subject=s['name'],topic=t['name'],minutes=int(minutes)))
    existing={(r['topic_id'],r['due']) for r in p['reviews']}
    for delta in (1,3,7,15,30):
        due=(studied+timedelta(days=delta)).isoformat()
        if (tid,due) not in existing:p['reviews'].append(dict(id=uid(),topic_id=tid,subject=s['name'],topic=t['name'],due=due,done=False))

_RECORD_FIELDS={'docs':{'id','name','kind','text','digest'},'questions':{'id','number','statement','options','answer','subject_id','source','origin','explanation'},'attempts':{'question_id','subject_id','response','correct','date'},'sessions':{'date','subject','topic','minutes'},'reviews':{'id','topic_id','subject','topic','due','done'},'materials':{'id','title','text'}}

def validate_backup(data):
    if not isinstance(data,dict) or data.get('version')!=1 or not isinstance(data.get('projects'),list):raise ValueError('Backup incompatível.')
    required={'id','name','cargo','banca','hours','days','exam','phase','subjects','docs','questions','attempts','sessions','reviews','materials'}
    for p in data['projects']:
        if not isinstance(p,dict) or not required.issubset(p) or not isinstance(p['hours'],(float,int)) or not 0<p['hours']<=16 or not isinstance(p['days'],list) or any(type(d)!=int or not 0<=d<=6 for d in p['days']):raise ValueError('Projeto inválido.')
        for k in ['subjects','docs','questions','attempts','sessions','reviews','materials']:
            if not isinstance(p[k],list) or any(not isinstance(x,dict) for x in p[k]):raise ValueError('Registro inválido: '+k)
        for k,fields in _RECORD_FIELDS.items():
            for x in p[k]:
                if not fields.issubset(x):raise ValueError(f'Registro incompleto em {k}.')
        if any(isinstance(x['minutes'],bool) or not isinstance(x['minutes'],(int,float)) or x['minutes']<0 for x in p['sessions']):raise ValueError('Minutos inválidos.')
        if any(a['correct'] not in (True,False,None) for a in p['attempts']):raise ValueError('Resposta inválida.')
        if p['exam']:date.fromisoformat(p['exam'])
        for s in p['subjects']:
            if not {'id','name','topics','weight','level','incidence'}.issubset(s) or not isinstance(s['topics'],list) or not isinstance(s['weight'],(int,float)) or not math.isfinite(s['weight']) or s['weight']<=0 or not 1<=s['level']<=5:raise ValueError('Disciplina inválida.')
            for t in s['topics']:
                if not {'id','name','done'}.issubset(t):raise ValueError('Tópico inválido.')
    return data['projects']
