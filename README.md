# CONCURSO IA PRO

Aplicação web independente para preparação personalizada de concursos públicos brasileiros.

## Execução

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Publicação

No Streamlit Community Cloud, escolha este repositório, branch `main` e arquivo `app.py`. Configure os segredos opcionais `OPENAI_API_KEY`, `OPENAI_MODEL`, `APP_ACCESS_CODE` e `MAX_AI_CALLS_PER_SESSION`. Não coloque credenciais no GitHub. A IA é opcional; dados permanecem na sessão e podem ser exportados em JSON. A publicação exige a autorização da conta de hospedagem.
