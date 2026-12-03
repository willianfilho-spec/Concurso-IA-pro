# CONCURSO IA PRO — Manual de instalação e uso

Versão 1.0 — 03/12/2026

[Aplicativo web](https://concurso-ia-pro-egsoupwgi3tffh3tsejdqe.streamlit.app/) | [Código-fonte](https://github.com/willianfilho-spec/Concurso-IA-pro)

## 1. Objetivo

Plataforma para cadastrar concursos, importar documentos, gerar ciclos de estudo adaptativos e acompanhar desempenho. O motor de planejamento funciona sem IA; a geração de materiais e a análise semântica exigem API configurada.

## 2. Instalação local

Recomenda-se Python 3.11 ou 3.12. Baixe o ZIP pelo GitHub (Code > Download ZIP), extraia e execute iniciar.bat no Windows. O script instala as dependências e inicia o servidor.

Alternativa no PowerShell, a partir da pasta extraída:

~~~powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
~~~

Linux/macOS:

~~~bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
~~~

Abra http://localhost:8501. Exporte os dados antes de encerrar com Ctrl+C.

## 3. Hospedagem e compartilhamento

Acesse https://share.streamlit.io/, conecte o GitHub e crie um aplicativo a partir de um repositório existente.

| Campo | Valor |
|---|---|
| Repository | willianfilho-spec/Concurso-IA-pro |
| Branch | main |
| Main file path | app.py |
| App URL | Subdomínio disponível |

Clique em Deploy e confira os logs. Compartilhe o endereço do aplicativo após testar a interface. Alterações no branch main podem disparar nova implantação. O endereço indicado no início deste manual foi identificado na hospedagem; o funcionamento integral ainda não foi validado.

## 4. Configuração da IA

Localmente, copie .streamlit/secrets.example.toml para .streamlit/secrets.toml. No Streamlit Cloud, abra as configurações administrativas e a seção Secrets. Preencha:

~~~toml
OPENAI_API_KEY = "SUA_CHAVE_PRIVADA"
OPENAI_MODEL = "MODELO_DISPONIVEL_NA_SUA_CONTA"
APP_ACCESS_CODE = "CODIGO_FORTE_E_PRIVADO"
MAX_AI_CALLS_PER_SESSION = "10"
~~~

Os três primeiros parâmetros são obrigatórios para ativar a IA. Obtenha a chave no [painel OpenAI](https://platform.openai.com/) e escolha modelo compatível com Responses API. Nunca publique a chave ou secrets.toml no GitHub. Salve e reinicie se necessário.

A barra lateral indicará IA configurada, mas é preciso testar uma geração. A API tem custos próprios, separados do ChatGPT. O código de acesso compartilhado não é login individual. O limite padrão de dez chamadas por sessão inclui tentativas malsucedidas e reinicia em nova sessão. Há também um limite diário para todo o aplicativo (`MAX_AI_CALLS_PER_DAY`, padrão 200), que reinicia quando o servidor reinicia. Nenhum dos dois substitui o limite de gastos configurado no painel da OpenAI. Códigos de acesso errados são atrasados em cerca de um segundo por tentativa. Monitore o consumo e proteja o acesso.

## 5. Criar projeto

Em Projetos, informe concurso/órgão, cargo, banca (se conhecida), fase pré ou pós-edital, horas diárias (0,5 a 16), dias da semana e data da prova, se conhecida. Clique em Criar projeto e escolha Projeto ativo na barra lateral. É possível manter vários concursos separados na sessão. Use Editar projeto ativo para atualizar os dados.

## 6. Documentos

1. Abra Documentos e escolha o tipo: Edital, Retificação, Prova, Gabarito ou Material.
2. Selecione arquivos do mesmo tipo e clique em Importar e extrair texto.
3. Escolha o documento e confira a prévia.
4. Para edital, retificação ou material, clique em Extrair disciplinas por padrões. Com IA disponível, autorize o envio de texto e use Analisar com IA.
5. Revise tópicos, pesos e evidências antes de clicar em Adicionar sugestões ao edital.

Aceita PDF textual, DOCX e TXT, até 20 MB por arquivo. A extração limita-se a 300 páginas de PDF e 250 mil caracteres; a análise IA usa até 90 mil caracteres de contexto, e o tutor até 60 mil caracteres do documento de apoio. PDFs escaneados exigem OCR externo. Documentos protegidos devem ser desbloqueados legitimamente. Divida arquivos longos e confira a integridade do conteúdo.

A importação acrescenta apenas disciplinas novas. Retificações não substituem automaticamente tópicos existentes.

## 7. Edital verticalizado

Cadastre ou revise disciplinas, tópicos (um por linha), peso relativo, nível declarado (1 a 5) e incidência revisada nas provas anteriores (-1 se desconhecida). Peso 1 é igualdade provisória, não peso oficial. Expanda a disciplina para alterar parâmetros e acrescentar tópicos. As caixas de seleção registram cobertura declarada; para registrar tempo e criar revisões, use Registro e revisões. Não há exclusão direta de tópicos na interface atual.

## 8. Plano de estudos

Selecione a data de início em Plano de estudos. O motor gera uma janela de sete dias em blocos de até 30 minutos, respeitando a disponibilidade e excluindo a data da prova e os dias posteriores. Exporte em CSV.

| Critério de prioridade | Peso heurístico |
|---|---:|
| Peso da disciplina | 35% |
| Lacuna de aprendizagem | 35% |
| Cobertura pendente | 15% |
| Incidência informada | 15% |

Sem incidência, os demais pesos são renormalizados. O domínio estimado combina nível declarado e respostas válidas, com suavização de cinco observações iniciais. O plano recalcula prioridades conforme os dados mudam. Nas duas últimas semanas antes da prova, privilegia questões e revisão. Cada disciplina percorre seus tópicos pendentes, cerca de 60 minutos por tópico. A fase pré/pós-edital não altera diretamente os pesos nesta versão. Não é um calendário integral até a prova.

## 9. Questões e gabaritos

Importe a prova, selecione-a e escolha o formato (múltipla escolha A–E ou Certo/Errado, estilo Cebraspe) e clique em Extrair questões. Em provas Certo/Errado, o gabarito pode usar `C`/`E` ou as palavras Certo/Errado. Importe o gabarito oficial separadamente, escolha a prova correspondente e clique em Vincular gabarito preliminar.

Em Questões e simulados, selecione uma questão, abra Revisar e classificar questão, confira o gabarito, atribua disciplina e confirme a revisão. Escolha sua alternativa e clique em Responder. Questões anuladas ou sem correção validada não pontuam, e só a primeira resposta corrigida de cada questão entra no aproveitamento. Também é possível cadastrar manualmente questões, fontes e comentários.

A extração é preliminar, até 300 questões por prova, e não cobre todos os formatos. A incidência deve ser informada pelo candidato; simulado cronometrado não está implementado.

## 10. Registro e revisões

Selecione disciplina e tópico, informe minutos efetivos e data. Clique em Registrar sessão e gerar revisões. Os intervalos são D+1, D+3, D+7, D+15 e D+30. Clique em Concluir após cada revisão. A seção apresenta sessões e caderno de erros com respostas incorretas avaliadas. Não há notificações automáticas.

## 11. Tutor IA

Com a API configurada, selecione disciplina, tópico e tipo de material: aula com exemplos, resumo e revisão ativa, dez questões inéditas comentadas, flashcards ou treino discursivo. Escolha documento de apoio opcional, autorize o envio à API e clique em Gerar material. Exporte o resultado em Markdown.

As questões e os flashcards são materiais textuais, não entram automaticamente no banco interativo. Confira conteúdos e legislação em fontes oficiais; a IA pode cometer erros.

## 12. Painel

| Indicador | Definição |
|---|---|
| Aproveitamento | Acertos / respostas corrigidas |
| Questões corrigidas | Tentativas com pontuação válida |
| Cobertura | Tópicos marcados como concluídos / cadastrados |
| Horas registradas | Minutos efetivamente registrados / 60 |
| Prioridade | Escore heurístico |
| Revisões pendentes | Revisões vencidas ou previstas para hoje, não concluídas |

A ausência de dados não significa desempenho zero. Cobertura declarada não prova domínio.

## 13. Backup e privacidade

**Não há login individual nem banco persistente nesta versão.** Os dados ficam na sessão e podem desaparecer ao fechar, recarregar ou reiniciar. Antes de sair, clique em Salvar backup JSON na barra lateral. O backup contém os textos extraídos, questões, tópicos, registros e materiais, mas não os arquivos originais.

Para restaurar, abra Dados e configuração, selecione o JSON (até 25 MB), confirme a substituição dos projetos e clique em Restaurar. Guarde o backup em local privado. Não envie dados pessoais ou confidenciais à API sem autorização apropriada.

## 14. Exemplo prático

Crie um projeto fictício de Analista Administrativo, pré-edital, duas horas diárias, segunda a sábado. Cadastre Português, Direito Administrativo e Constitucional, com tópicos e pesos provisórios, ou importe edital de referência. Gere o plano: sem data-limite próxima, a carga total esperada é 12 horas por semana. Registre 30 minutos de estudo, confira cinco revisões, responda a uma questão validada, consulte o painel e exporte um backup.

## 15. Solução de problemas

| Problema | Providência |
|---|---|
| Python não reconhecido | Instale Python e abra novo terminal |
| Dependências ausentes | Instale requirements.txt no ambiente virtual |
| App não abre | Verifique logs da hospedagem, branch e app.py |
| PDF sem texto | Faça OCR externo |
| Disciplinas não extraídas | Revise o texto ou cadastre manualmente |
| Plano vazio | Confira disciplinas, disponibilidade e data da prova |
| Gabarito incorreto | Confira prova e versão oficial antes de pontuar |
| IA indisponível | Confira segredos, modelo, saldo e limite de sessão |
| Dados desapareceram | Restaure o último backup |
| Backup inválido | Confira versão 1, tamanho e integridade |

## 16. Manutenção

app.py contém a interface; engine.py, o motor de planejamento; ai.py, a integração OpenAI; requirements.txt, as dependências; test_engine.py e test_app.py, os testes; iniciar.bat, a inicialização Windows.

As versões do `requirements.txt` estão fixadas nas que foram testadas (Python 3.11 a 3.14), para que uma versão nova de biblioteca não quebre a hospedagem sem aviso. Para atualizar, altere o arquivo, rode os testes e só então publique.

Após instalar dependências, execute no ambiente virtual:

~~~bash
python -m pip install pytest
python -m pytest -q
~~~

Os testes (`test_engine.py` e `test_app.py`, este com o `AppTest` do Streamlit) não substituem testes no navegador, no Windows, com a API real e na hospedagem.

## 17. Limitações

Não implementados ou ainda não validados integralmente: login individual, banco persistente, OCR nativo, incidência automática completa, simulados cronometrados, calendário regressivo integral, notificações, validação jurídica em tempo real e testes de ponta a ponta da hospedagem/API. O sistema não garante aprovação.

**Fluxo recomendado:** cadastrar concurso → importar documentos → validar conteúdos → gerar plano → estudar → registrar → revisar → salvar backup.
