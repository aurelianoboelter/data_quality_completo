# Qualidade de Dados na Prática: um laboratório completo com Pandera, dbt, Great Expectations e Soda

> **Tutorial de treinamento** · Nível intermediário · ~45 min de leitura e prática

---

## Por que qualidade de dados ainda é o maior problema do dado

Pipelines quebram silenciosamente. Dashboards mostram números errados. Decisões são tomadas com base em dados que ninguém verificou. Esse é o dia a dia de grande parte dos times de dados no Brasil — e no mundo.

A boa notícia: existe um conjunto de ferramentas maduro para resolver isso. A má notícia: a maioria dos tutoriais mostra cada ferramenta isolada, sem explicar como elas se encaixam numa estratégia de defesa em camadas.

Este laboratório resolve exatamente isso. Você vai montar, do zero, um ambiente de qualidade de dados com **cinco camadas de validação**, cada uma com um propósito diferente:

| Camada | Ferramenta | Quando protege você |
|--------|-----------|---------------------|
| 0 — Código | Ruff + SQLFluff via pre-commit | Antes do `git commit` |
| 1 — Lógica | pytest + Pandera (unitários) | Em cada push, sem banco |
| 2 — Integração | pytest + Pandera (banco real) | No CI com Postgres real |
| 3 — SQL | dbt tests | Após transformações no data warehouse |
| 4 — Produção | Great Expectations | Antes de publicar dados |
| 5 — Monitoramento | Soda Core | Varredura diária agendada |

Ao final, você vai entender **quando usar cada ferramenta** e por que elas se complementam — não competem.

---

## O que você vai aprender

- Como estruturar um projeto de qualidade de dados com separação clara de responsabilidades
- Por que testes de dados são diferentes de testes de software (e quais padrões importam)
- Como o Pandera funciona como um "contrato de dados" em código Python
- A diferença entre testes genéricos e testes singulares no dbt
- Como o Soda Core permite que analistas de negócio definam checks sem escrever Python
- Como conectar tudo isso num pipeline de CI com GitHub Actions
- Uma armadilha comum do Docker Compose que confunde muita gente (spoiler: `localhost` vs nome de serviço)

---

## A estratégia: defesa em profundidade

No mundo da segurança, existe o conceito de **defense in depth**: você não confia em uma única barreira — você cria várias camadas, cada uma capturando uma classe diferente de problema. A qualidade de dados funciona da mesma forma.

Cada camada deste laboratório tem uma responsabilidade específica:

**Camada de código (pre-commit):** garante que SQL mal formatado e Python sujo não chegam nem ao repositório. É rápida, barata e educa o desenvolvedor imediatamente.

**Camada de lógica (pytest unitário):** verifica se as funções de transformação de dados se comportam corretamente com entradas controladas. Roda em milissegundos, sem banco, sem Docker.

**Camada de integração (pytest + banco real):** aqui entra o Pandera como um *schema contract* — uma declaração explícita do que cada coluna deve conter. Não é documentação; é código executável que falha quando o dado viola o contrato.

**Camada SQL (dbt tests):** os dados já transformados são verificados diretamente no banco. Testes genéricos (`not_null`, `unique`, `accepted_values`) cobrem 80% dos casos; testes singulares em SQL puro cobrem regras de negócio complexas.

**Camada de produção (Great Expectations + Soda):** validação *antes* de publicar dados para consumidores finais. O GE é mais expressivo para analistas de dados; o Soda é mais legível para stakeholders que entendem YAML mas não Python.

> A chave da estratégia é que **cada camada captura o que a anterior não consegue**. Pre-commit não sabe se um `user_id` existe. Pandera não sabe se o dado de produção de hoje tem o mesmo volume de ontem. Soda monitora isso continuamente.

---

## Por que essas ferramentas? O ambiente escolhido

### Postgres 16 via Docker

Postgres é o banco padrão de facto para laboratórios e projetos de dados. Rodar via Docker elimina instalação local, garante reprodutibilidade e permite destruir e recriar o ambiente com um único comando. A porta padrão `5432` é mantida — sem surpresas.

### Adminer (não pgAdmin)

O Adminer é uma interface web leve para o banco, servida por um container. Escolhemos ele em vez do pgAdmin porque sobe instantaneamente, não exige configuração e funciona para inspecionar dados rapidamente durante o lab. Para projetos em produção, pgAdmin ou DBeaver são mais adequados.

### Python local (fora do Docker)

Os testes rodam no seu **Python local**, não dentro de um container. Isso reflete o fluxo real de desenvolvimento: você edita código, roda testes e vê o resultado imediatamente. O banco está no Docker; o código está no seu ambiente. Essa separação é intencional.

### Pandera em vez de pydantic para dados tabulares

Pydantic valida objetos Python. Pandera valida DataFrames. Para dados tabulares vindos de SQL, CSVs ou APIs, o Pandera é mais expressivo: você declara tipos de coluna, ranges, unicidade, e checks customizados num único `DataFrameSchema`.

### Soda Core como alternativa ao Great Expectations

Great Expectations tem uma curva de aprendizado mais alta e uma API que mudou bastante entre versões. Soda Core tem uma sintaxe YAML intuitiva que qualquer analista entende. Ambos estão no lab — você decide qual se encaixa melhor no seu contexto.

---

## Pré-requisitos

- Docker Desktop instalado e rodando
- Python 3.12+ com `venv` disponível
- Git Bash ou terminal bash (no Windows, use Git Bash ou WSL2)
- Conhecimento básico de Python, pytest e SQL

Não é necessário ter dbt, Great Expectations ou Soda instalados previamente — o lab instala tudo.

---

## Estrutura do projeto

Antes de rodar qualquer comando, entenda o que cada pasta faz:

```
lab_data_quality/
├── docker-compose.yml           # Postgres 16 + Adminer — sua infraestrutura local
├── .env.example                 # Template das variáveis de conexão
│
├── schemas/                     # Contratos de dados (Pandera)
│   ├── orders_schema.py         # O que fct_orders DEVE conter
│   └── revenue_schema.py        # O que a receita diária DEVE conter
│
├── src/transformations/
│   └── orders.py                # Funções de transformação testáveis
│
├── tests/
│   ├── conftest.py              # Fixtures compartilhadas (conexão com banco)
│   ├── test_unit/               # Testes sem banco (rápidos, puros)
│   └── test_integration/        # Testes com Postgres real (detectam anomalias)
│
├── dbt/
│   ├── packages.yml             # dbt-expectations + dbt_utils
│   ├── models/                  # Schemas com testes genéricos e expectations
│   └── tests/                   # Testes singulares SQL (regras de negócio)
│
├── scripts/
│   ├── seed_db.py               # Popula banco com dados reais + anomalias propositais
│   └── create_expectations.py   # Cria suite e checkpoint do Great Expectations
│
├── soda/
│   ├── configuration.yml        # Conexão Soda → Postgres via variáveis de ambiente
│   └── checks/                  # Checks de qualidade em YAML puro
│
└── .github/workflows/
    ├── ci-tests.yml             # CI completo: lint → unit → integração
    └── data-quality.yml         # Agendamento diário do Soda scan
```

---

## Módulo 0 — Setup do ambiente

### Passo 1: Subir o banco de dados com Docker

Na raiz do projeto, execute:

```bash
docker compose up -d
```

A flag `-d` sobe os containers em background (modo detached). O Docker vai baixar as imagens `postgres:16` e `adminer:4` na primeira execução — isso pode levar alguns minutos dependendo da sua conexão.

Verifique se os containers estão rodando:

```bash
docker compose ps
```

Você deve ver exatamente dois containers com status `Up`:

```
NAME          IMAGE        STATUS
dq_postgres   postgres:16  Up (healthy)
dq_adminer    adminer:4    Up
```

> **O que é o healthcheck?** O arquivo `docker-compose.yml` configura um healthcheck no Postgres que roda `pg_isready` a cada 5 segundos. O Adminer só sobe depois que esse check passa — ou seja, nunca vai subir apontando para um banco que ainda não está pronto para aceitar conexões.

### Passo 2: Acessar o Adminer para inspecionar o banco

Abra o navegador em **http://localhost:8080** e preencha o formulário:

| Campo | Valor |
|-------|-------|
| System | `PostgreSQL` |
| Server | `postgres` |
| Username | `dq_user` |
| Password | `dq_pass` |
| Database | `dq_lab` |

**Por que `postgres` no campo Server e não `localhost`?**

Aqui está uma armadilha clássica que confunde quem está começando com Docker Compose.

O Adminer é um container que roda *dentro* da rede Docker criada pelo Compose. Nessa rede interna, cada serviço é identificado pelo seu nome (`postgres`, `adminer`). Quando o Adminer tenta conectar no banco, ele usa o nome `postgres` — que resolv para o IP interno do container correto.

Quando *você*, do seu navegador ou do seu terminal local, tenta conectar no banco, usa `localhost:5432` — porque o Docker mapeou essa porta para o host.

```
Seu navegador → http://localhost:8080 → container Adminer → postgres:5432 (rede interna)
Seu Python    → localhost:5432        → porta mapeada    → postgres (rede Docker)
```

Esse entendimento vai salvar horas de debugging em projetos futuros.

### Passo 3: Criar o ambiente virtual Python

```bash
# Criar o venv
python -m venv .venv

# Ativar no Linux/Mac/Git Bash
source .venv/bin/activate

# Ativar no Windows PowerShell
# .venv\Scripts\Activate.ps1
```

Instalar as dependências:

```bash
pip install -r requirements.txt
```

O `requirements.txt` inclui: pytest, pandas, numpy, pandera, hypothesis, sqlalchemy, psycopg2-binary e great-expectations. O soda-core-postgres está comentado — você descomenta quando chegar no Módulo 5.

### Passo 4: Configurar as variáveis de ambiente

```bash
# Copiar o template
cp .env.example .env

# Exportar no terminal (Git Bash / bash / zsh)
export DB_URL="postgresql+psycopg2://dq_user:dq_pass@localhost:5432/dq_lab"
export PGHOST="localhost"
export PGPORT="5432"
export PGDATABASE="dq_lab"
export PGUSER="dq_user"
export PGPASSWORD="dq_pass"

# Alternativa: carregar tudo de uma vez do .env
set -a; source .env; set +a
```

Nunca commite credenciais em arquivos de código. O `.env` deve estar no `.gitignore`. As variáveis de ambiente são a forma correta de passar segredos para scripts locais.

### Passo 5: Popular o banco com dados de exemplo

```bash
python scripts/seed_db.py
```

Saída esperada:

```
OK: 50 usuários inseridos em stg_users
OK: ~3000 pedidos inseridos em fct_orders
OK: ~8000 itens inseridos em fct_order_items

Anomalias inseridas para treino:
  - 47 pedidos com user_id inválido (51-55)
  - 89 pedidos com total errado (2.9%)
```

**O seed insere anomalias de propósito.** Isso é fundamental para o laboratório: você precisa ver seus validadores *detectando problemas reais*. As anomalias são:

1. **Integridade referencial quebrada**: pedidos com `user_id` entre 51 e 55, que não existem na tabela de usuários. Isso simula o que acontece quando uma carga parcial falha ou quando sistemas distintos têm IDs dessincronizados.

2. **Totais inconsistentes**: ~3% dos pedidos têm `order_total` diferente da soma dos itens. Isso simula um bug de cálculo num pipeline de transformação.

Depois de rodar o seed, vá ao Adminer e execute:

```sql
SELECT COUNT(*) FROM fct_orders;
SELECT COUNT(*) FROM stg_users;
```

Você deve ver os dados que acabou de inserir.

---

## Módulo 1 — Pre-commit: qualidade antes do commit

O pre-commit é a primeira linha de defesa. Ele roda hooks automaticamente toda vez que você executa `git commit`, garantindo que código mal formatado ou SQL inválido nunca chegue ao repositório.

### Instalar e ativar

```bash
pip install pre-commit
pre-commit install
```

O `pre-commit install` registra os hooks no seu repositório Git local (cria scripts em `.git/hooks/`). A partir deste momento, cada `git commit` vai disparar automaticamente:

- **Ruff**: verificação e formatação do código Python em `src/`, `tests/`, `schemas/` e `scripts/`
- **SQLFluff**: lint dos arquivos SQL em `dbt/models/` e `dbt/tests/`

### Testar em todos os arquivos

```bash
pre-commit run --all-files
```

Critério de sucesso: todos os hooks mostram `Passed`.

> **Por que Ruff em vez de Flake8 + Black + isort separados?** O Ruff substitui esses três com performance muito superior (é escrito em Rust). Para novos projetos em 2024+, Ruff é a escolha padrão.

---

## Módulo 2 — Pytest + Pandera: contratos de dados

### O que é o Pandera e por que ele importa

O Pandera permite declarar o *contrato* de um DataFrame em código Python. Em vez de documentar em Confluence "essa coluna deve ser positiva", você escreve:

```python
"order_total": Column(
    dtype=float,
    checks=[
        Check.greater_than_or_equal_to(0.0, error="order_total não pode ser negativo"),
    ],
    nullable=False,
)
```

E esse contrato é *executável*. Quando alguém muda o pipeline e passa a gerar totais negativos, o teste falha com uma mensagem clara. Não é documentação que fica desatualizada — é código que protege.

### Testes unitários: sem banco, sem Docker

```bash
pytest tests/test_unit/ -v
```

Estes testes verificam as funções de transformação em `src/transformations/orders.py` usando DataFrames criados em memória. Rodam em segundos. Não precisam de infraestrutura.

O arquivo `test_transformations_hypothesis.py` usa **property-based testing** com o Hypothesis. Em vez de escrever casos manuais, você declara *propriedades* que devem valer para qualquer entrada:

```python
@given(orders_strategy)
def test_row_count_never_changes(self, df):
    """Propriedade: normalizar não deve adicionar nem remover linhas."""
    result = normalize_order_status(df)
    assert len(result) == len(df)
```

O Hypothesis gera centenas de DataFrames aleatórios e verifica se a propriedade sempre se mantém. Isso detecta edge cases que você nunca pensaria em testar manualmente — strings vazias, valores extremos, tipos mistos.

### Testes de integração: com o banco Postgres real

```bash
pytest tests/test_integration/ -v
```

Aqui o pytest se conecta ao Postgres via fixture `db_connection` (definida em `conftest.py`). Se `DB_URL` não estiver exportado, todos os testes de integração são pulados automaticamente com `pytest.skip` — sem falha confusa, sem traceback sem sentido.

**Atenção: alguns testes vão falhar de propósito.**

`test_orders_referential_integrity` vai encontrar os pedidos com `user_id` 51-55 que o seed inseriu. `test_total_matches_items_sum` vai encontrar os ~3% de pedidos com total errado. Isso é o laboratório funcionando corretamente — você está vendo seus validadores detectarem anomalias reais.

A validação com lazy=True coleta *todos* os erros antes de levantar a exceção:

```python
try:
    orders_schema.validate(orders_df, lazy=True)
except SchemaErrors as e:
    # e.failure_cases tem todas as violações em um DataFrame
    print(e.failure_cases)
```

Em produção, isso é muito mais útil do que parar no primeiro erro: você consegue ver o panorama completo dos problemas de uma vez.

---

## Módulo 3 — dbt tests: qualidade no SQL

O dbt tem um sistema de testes nativo que funciona diretamente sobre as tabelas do banco. Existem dois tipos:

**Testes genéricos** são declarados em YAML e aplicam checks comuns:

```yaml
- name: order_id
  tests:
    - unique
    - not_null
    - relationships:
        to: ref('stg_users')
        field: user_id
```

**Testes singulares** são arquivos SQL onde você escreve a query que *retorna os problemas*. O dbt considera que o teste passou quando a query retorna zero linhas:

```sql
-- assert_order_total_matches_items.sql
-- Se retornar linhas, o teste falha com essas linhas como evidência
SELECT o.order_id, o.stored_total, i.computed_total
FROM orders o
INNER JOIN item_totals i USING (order_id)
WHERE ABS(o.stored_total - i.computed_total) > 0.01
```

Essa convenção é elegante: o teste documenta o problema E o detecta ao mesmo tempo.

### Configurar e rodar

Crie `~/.dbt/profiles.yml`:

```yaml
lab_data_quality:
  target: dev
  outputs:
    dev:
      type: postgres
      host: localhost
      port: 5432
      user: dq_user
      password: dq_pass
      dbname: dq_lab
      schema: public
      threads: 4
```

```bash
pip install dbt-postgres
cd dbt
dbt deps   # baixa dbt-expectations e dbt_utils
dbt test   # roda todos os testes
```

---

## Módulo 4 — Great Expectations: validação pré-publicação

O Great Expectations organiza validações em *Expectation Suites* (conjuntos de regras) e *Checkpoints* (pontos de verificação que você executa antes de publicar dados).

### Inicializar

```bash
great_expectations init
```

Isso cria a pasta `great_expectations/` com a estrutura padrão do framework.

### Criar a suite conectada ao Postgres

```bash
python scripts/create_expectations.py
```

O script usa a Fluent API do GE 0.18 para conectar direto no Postgres (sem CSV), criar a suite e registrar um checkpoint. Internamente, ele declara expectations como:

```python
validator.expect_column_values_to_not_be_null("order_id")
validator.expect_column_values_to_be_unique("order_id")
validator.expect_column_values_to_be_in_set(
    "order_status",
    value_set=["pending", "completed", "cancelled", "refunded"]
)
```

### Rodar o checkpoint

```bash
python -c "
import great_expectations as gx
ctx = gx.get_context()
result = ctx.run_checkpoint('orders_checkpoint')
print('Sucesso:', result['success'])
"
```

Em produção, esse checkpoint seria uma task no Airflow executada *antes* do load — se falhar, o pipeline para.

---

## Módulo 5 — Soda Core: monitoramento em YAML

O Soda Core tem uma proposta diferente do GE: checks definidos em YAML simples, legíveis por qualquer pessoa do time — inclusive analistas de negócio e stakeholders.

### Instalar

Descomente `soda-core-postgres==3.*` no `requirements.txt`, depois:

```bash
pip install soda-core-postgres
```

### Os checks em YAML

```yaml
checks for fct_orders:
  - row_count > 100:
      name: "Tabela deve ter volume mínimo de 100 pedidos"
  - duplicate_count(order_id) = 0:
      name: "order_id deve ser único"
  - min(order_total) >= 0:
      name: "order_total não pode ser negativo"
  - failed rows:
      name: "Sem pedidos com data futura"
      fail query: |
        SELECT order_id, order_date
        FROM fct_orders
        WHERE order_date > NOW()
```

Note que `failed rows` permite embutir SQL diretamente no YAML — você especifica exatamente qual query identifica os registros problemáticos.

### Executar

```bash
# Checks de schema
soda scan -d my_postgres -c soda/configuration.yml soda/checks/schema_checks.yml

# Checks de qualidade
soda scan -d my_postgres -c soda/configuration.yml soda/checks/orders_checks.yml
```

Exit codes do Soda são determinísticos:
- `0` → todos os checks passaram
- `2` → algum check falhou

Isso é projetado para CI: um script shell pode usar `$?` para parar o pipeline quando qualquer check falha.

---

## CI/CD: juntando tudo no GitHub Actions

O repositório inclui dois workflows:

**`ci-tests.yml`** roda em todo push e pull request:
1. Lint (Ruff) e testes unitários — sem banco, rápido
2. Sobe um container Postgres temporário no próprio runner do GitHub
3. Roda o seed e depois os testes de integração
4. Só passa para o passo 2 se o passo 1 passou (`needs: lint-and-unit-tests`)

**`data-quality.yml`** roda todo dia às 7h UTC (4h de Brasília):
1. Sobe Postgres temporário
2. Roda seed
3. Executa os scans do Soda Core

Esse segundo workflow simula monitoramento contínuo em produção: mesmo sem deploy novo, você verifica diariamente se os dados ainda estão dentro dos parâmetros esperados.

---

## Roteiro completo: faça agora

```bash
# 1. Infraestrutura
docker compose up -d
docker compose ps  # aguarde Status: Up (healthy)

# 2. Ambiente Python
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 3. Variáveis de conexão
export DB_URL="postgresql+psycopg2://dq_user:dq_pass@localhost:5432/dq_lab"
export PGHOST=localhost PGPORT=5432 PGDATABASE=dq_lab PGUSER=dq_user PGPASSWORD=dq_pass

# 4. Popular banco com dados + anomalias
python scripts/seed_db.py

# 5. Pre-commit
pre-commit install && pre-commit run --all-files

# 6. Testes unitários (sem banco, rápidos)
pytest tests/test_unit/ -v

# 7. Testes de integração (com banco — vai detectar anomalias propositais!)
pytest tests/test_integration/ -v

# 8. dbt
pip install dbt-postgres
cd dbt && dbt deps && dbt test && cd ..

# 9. Great Expectations
great_expectations init
python scripts/create_expectations.py

# 10. Soda Core (descomente soda-core-postgres no requirements.txt primeiro)
pip install soda-core-postgres
soda scan -d my_postgres -c soda/configuration.yml soda/checks/orders_checks.yml
```

---

## Parar e limpar o ambiente

```bash
# Parar containers (mantém dados no volume para retomar depois)
docker compose stop

# Destruir tudo: containers + volume + dados do banco
docker compose down -v
```

---

## Próximos passos: o que construir depois deste laboratório

Este lab estabelece a fundação. A partir daqui, os caminhos naturais de evolução são:

### 1. Alertas e observabilidade
Integre o Soda Cloud (versão gerenciada do Soda) ou o Elementary Data para ter dashboards de qualidade, histórico de checks e alertas no Slack quando um check falha em produção. A pergunta a responder aqui é: como o time de dados sabe que os dados estão ruins **antes** dos usuários reclamarem?

### 2. Qualidade de dados em streaming
Todos os exemplos deste lab assumem dados em batch. Em pipelines com Kafka ou Flink, a qualidade precisa ser verificada em tempo real, antes do dado ser publicado no tópico ou na tabela de destino. O Pandera tem suporte experimental para PySpark; o Soda tem conectores para streaming.

### 3. Data contracts entre times
À medida que o time cresce, schemas Pandera evoluem para *data contracts* formais entre produtores e consumidores de dados. Ferramentas como o [Data Contract CLI](https://github.com/datacontract/datacontract-cli) permitem versionar contratos, gerar documentação e validar automaticamente que um producer ainda respeita o contrato que assinou.

### 4. Testes de regressão de dados (data diffing)
Após uma refatoração de pipeline, como você garante que o output é idêntico ao anterior? Ferramentas como `data-diff` e `piperider` comparam distribuições estatísticas entre versões, detectando regressões que passariam em testes unitários.

### 5. Qualidade em produção com Airflow
Integre as validações como tasks no Airflow: uma task `validate_orders` que roda o checkpoint do GE *antes* da task `load_to_warehouse`. Se a validação falhar, o pipeline para e o time recebe um alerta — os dados ruins nunca chegam ao destino.

### 6. Anomaly detection automatizada
O Soda e o GE permitem definir checks estáticos ("receita > 0"). O próximo nível é detecção automática de anomalias: "receita de hoje está mais de 3 desvios padrão abaixo da média das últimas 4 semanas". Ferramentas como Monte Carlo e Bigeye fazem isso sem configuração manual — mas entender os checks manuais primeiro (como neste lab) é fundamental para interpretar os alertas automáticos.

---

## Conclusão

Qualidade de dados não é um produto que você compra — é uma prática que você constrói. Ferramentas ajudam, mas a decisão de *onde* e *o que* validar exige entendimento do negócio e do pipeline.

O que este laboratório tentou mostrar é que **o custo de descobrir um problema sobe exponencialmente quanto mais tarde você descobre**. Um check de pré-commit que falha em segundos é infinitamente mais barato do que um dashboard errado que influencia uma decisão de negócio.

As ferramentas mudam. Os princípios — validar cedo, validar em múltiplas camadas, tornar os contratos explícitos e executáveis — permanecem.

---

*Repositório do laboratório: disponível no GitHub com toda a estrutura descrita neste artigo.*

*Tem dúvidas ou encontrou um bug? Deixa nos comentários.*
