# Coletor de Vagas — Tecnologia, IA e Design

Script Python para localizar oportunidades públicas de emprego, contratação e prestação de serviços nas áreas de Tecnologia, Inteligência Artificial e Design. O programa executa uma coleta pontual, organiza os resultados e gera um relatório TXT para análise e abordagem manual, facilitando o contato direto com empresas e responsáveis.

> **Status:** versão em desenvolvimento. A coleta depende da disponibilidade, indexação e estrutura das fontes consultadas. Os resultados precisam ser conferidos na publicação original antes de qualquer contato.

## Objetivo

Reunir, em uma única execução, oportunidades que normalmente ficam espalhadas entre repositórios de vagas, quadros de carreira, sites de empresas e publicações públicas indexadas.

O coletor procura dois tipos principais de oportunidade:

- **Vagas e contratações:** anúncios de emprego, estágio, recrutamento e expansão de equipes.
- **Projetos e pedidos de serviço:** publicações como “preciso de uma arte”, “procuro designer”, “preciso de identidade visual”, “procuro desenvolvedor” ou pedidos semelhantes.

Os dois tipos são classificados separadamente no relatório. O projeto não é um CRM, não mantém banco de dados e não envia mensagens automaticamente.

## Funcionalidades

- Pesquisa oportunidades relacionadas a Tecnologia, IA, Dados, Engenharia, Produto, Suporte e Design.
- Reconhece pedidos de serviço de Design, incluindo criação de artes, logotipos, identidade visual, materiais gráficos, UX/UI, edição e modelagem 3D.
- Classifica resultados por área, tipo de oportunidade e tags identificadas.
- Tenta identificar empresa, localização, data, autor ou responsável quando essas informações aparecem na fonte.
- Extrai e-mails e telefones publicados em anúncios ou páginas institucionais acessíveis.
- Procura possíveis responsáveis profissionais em páginas públicas de empresas e em resultados públicos indexados.
- Gera atalhos para pesquisas manuais de pessoas e publicações no LinkedIn.
- Gera pesquisas Google com operadores de busca (Google Dorks) para consulta manual.
- Remove resultados duplicados e cria um relatório TXT com links e observações.

## Como a coleta funciona

O fluxo principal está concentrado na função `main()` do arquivo `Coletor_Vagas.py`.

```text
Configurações e janela de datas
              │
              ▼
       Criar sessão HTTP
              │
              ▼
   GitHub Issues ────── Remotive API
              │               │
              └───────┬───────┘
                      ▼
         Busca pública indexada
       DuckDuckGo → fallback Bing RSS
                      │
          ┌───────────┴───────────┐
          ▼                       ▼
    Identificar quadros       Tentativa de leitura
    Greenhouse/Lever/Ashby    do índice público Wellfound
          │                       │
          └───────────┬───────────┘
                      ▼
        Normalização, classificação
             e identificação de tags
                      │
                      ▼
             Deduplicação por URL
               ou empresa/título
                      │
                      ▼
       Pesquisa de possíveis responsáveis
        em fontes públicas e sites oficiais
                      │
                      ▼
        Enriquecimento de páginas públicas
           de contato das empresas
                      │
                      ▼
             Geração do relatório TXT
```

### 1. Fontes consultadas

| Fonte | Uso no projeto | Observação |
|---|---|---|
| GitHub | Issues abertas de repositórios comunitários de vagas | A consulta usa a API pública do GitHub. |
| Remotive | Vagas remotas | Usa o endpoint público de vagas; confira se a vaga aceita candidaturas do Brasil. |
| DuckDuckGo | Busca pública de anúncios, projetos, sites de carreira e publicações indexadas | É o primeiro mecanismo tentado na busca web automática. |
| Bing RSS | Alternativa quando a busca no DuckDuckGo não retorna resultados | É usado como fallback. |
| Greenhouse | Consulta de quadros públicos identificados nos resultados | O quadro só é consultado quando seu endereço é encontrado na busca. |
| Lever | Consulta de quadros públicos identificados nos resultados | O quadro só é consultado quando seu endereço é encontrado na busca. |
| Ashby | Consulta de quadros públicos identificados nos resultados | O quadro só é consultado quando seu endereço é encontrado na busca. |
| Wellfound | Tentativa de leitura do índice público e descoberta por busca indexada | Algumas páginas e recursos podem exigir login ou não apresentar dados completos. |
| Sites de empresas | Consulta de páginas públicas, como contato, sobre e equipe | O enriquecimento é limitado a uma quantidade configurada de sites e páginas. |
| X | Descoberta de resultados públicos indexados por mecanismos de busca | Não há coleta garantida de todo o conteúdo da plataforma. |
| LinkedIn | Geração de atalhos de busca de pessoas e publicações | A pesquisa é aberta manualmente no LinkedIn. O script não raspa perfis ou posts. |
| Google Dorks | Links de pesquisas com operadores e filtros de data | Os links são gerados para consulta manual; a coleta automática não usa a página de resultados do Google. |

Os repositórios GitHub configurados atualmente são:

- `backend-br/vagas`
- `frontendbr/vagas`
- `react-brasil/vagas`
- `datascience-br/vagas`
- `pydevbr/vagas`
- `nodejsdevbr/vagas`
- `soujava/vagas-java`
- `remotejobsbr/design-ux-vagas`

A lista pode ser alterada diretamente em `REPOSITORIOS_GITHUB` no código.

### 2. Lógica de classificação

A classificação é feita pelas listas `TAGS_TECNOLOGIA` e `TAGS_DESIGN`. O código normaliza acentos, diferenças entre maiúsculas e minúsculas e espaços antes de comparar os termos, permitindo reconhecer variações como automação e automacao.

As categorias de Tecnologia incluem:

- Cargos e desenvolvimento;
- Especialidades de desenvolvimento;
- Linguagens;
- Frameworks e bibliotecas;
- Dados, BI e IA;
- Cloud, infraestrutura e operações;
- Segurança, suporte e qualidade;
- Produto, análise e gestão.

As categorias de Design incluem:

- Cargos e direção criativa;
- UX, UI e produto digital;
- Identidade visual, branding e design gráfico;
- Tipografia e editorial;
- Web, redes sociais e conteúdo;
- Motion, vídeo e animação;
- 3D, ilustração e jogos;
- Design de interiores e ambientes;
- Ferramentas e produção visual;
- Pedidos e demandas de serviço.

A lista completa de termos fica no código e também é incluída no final de cada relatório TXT. Assim, a taxonomia pode ser reutilizada futuramente em filtros e categorias de uma eventual versão web.

#### Vagas versus pedidos de serviço

O código verifica sinais de contratação, como “estamos contratando”, “vaga aberta”, “processo seletivo” e equivalentes. Também possui listas próprias de sinais de demanda, como “preciso de uma arte”, “procuro designer”, “preciso de uma logo” e “procuro desenvolvedor”.

Quando encontra um sinal explícito de contratação — ou um anúncio ativo retornado por um quadro público — a oportunidade é classificada como **Vaga / contratação**. Caso contrário, sinais de demanda podem classificar o resultado como **Projeto / pedido de serviço em Design** ou **Projeto / pedido de serviço em Tecnologia**. Resultados ambíguos ficam como **Oportunidade a confirmar**.

Essa classificação é baseada em palavras-chave e contexto limitado do resultado. Ela não substitui a leitura da publicação original.

### 3. Data e atualidade

O valor inicial de `DIAS_MAXIMOS` é `21`. Quando a fonte informa uma data, o coletor usa essa data para aplicar a janela de busca. Algumas fontes, índices e snippets não fornecem data confiável; nesses casos, o resultado pode permanecer no relatório com a indicação de data não confirmada.

Uma vaga aparecer em um quadro público não significa necessariamente que seja recente. O relatório diferencia anúncios encontrados em quadros públicos e resultados cuja data precisa ser conferida manualmente.

### 4. Identificação de empresas e responsáveis

O script tenta obter informações a partir do título, descrição, endereço do site e páginas públicas da empresa. Entre os cargos procurados estão CTO, CIO, CISO, CDO, CPO, Tech Lead, liderança de Engenharia, liderança de Design, RH, recrutamento, Talent Acquisition, CEO e Founder.

Um nome ou cargo extraído de um trecho de busca é apenas uma **possível identificação**. Confirme o nome, o cargo e o vínculo atual na página original antes de abordar a pessoa.

E-mails e telefones só são registrados quando encontrados em conteúdo público consultado. O programa não adivinha e-mails, não procura números particulares e não trata um telefone geral como WhatsApp pessoal de recrutador. Um telefone institucional pode aparecer acompanhado de uma observação para confirmar se é canal adequado de recrutamento.

## Requisitos

- Windows, Linux ou macOS com suporte ao Python indicado abaixo.
- **Python 3.10 ou superior.** O código usa anotações de tipo e recursos da linguagem que exigem essa versão mínima.
- Acesso à internet para consultar as fontes públicas.
- Dependências listadas em `requirements.txt`.

O projeto não utiliza banco de dados. O relatório é gerado em texto simples.

## Instalação do projeto no Windows

## OBS.: .exe não precisa desses passos

Abra o PowerShell ou o terminal na pasta do projeto.

1. Crie um ambiente virtual:

   ```powershell
   py -3.10 -m venv .venv
   ```

2. Ative o ambiente:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   Se estiver usando o Prompt de Comando (`cmd.exe`), use:

   ```bat
   .\.venv\Scripts\activate.bat
   ```

3. Atualize o instalador e instale as dependências:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

## Execução

Na pasta do projeto, com o ambiente virtual ativado:

```powershell
python coletor_vagas.py
```

O script executa a coleta uma vez e cria um relatório com nome semelhante a:

```text
oportunidades_diretas_2026-12-11_10-30.txt
```

O arquivo é salvo na pasta definida por `PASTA_SAIDA` — atualmente, a pasta do próprio script.

Ao terminar com sucesso, o programa mostra um resumo no terminal e encerra sem aguardar uma tecla. Em caso de erro inesperado, exibe a mensagem e o traceback e aguarda Enter para fechar a janela. `Ctrl + C` interrompe a execução.

## Configurações

As opções ficam no início de `coletor_prospeccao_direta.py`, na seção `AJUSTES`.

| Constante | Padrão | Função |
|---|---:|---|
| `DIAS_MAXIMOS` | `21` | Janela de datas desejada. |
| `MAX_VAGAS` | `300` | Limite de oportunidades no relatório. |
| `MAX_PAGINAS_GITHUB` | `4` | Máximo de páginas consultadas por repositório GitHub. |
| `MAX_RESULTADOS_POR_BUSCA` | `6` | Máximo de resultados lidos por consulta pública. |
| `MAX_QUERIES_BUSCA` | `18` | Máximo de consultas do conjunto predefinido. |
| `MAX_SITES_CONTATO` | `10` | Limite de domínios enriquecidos com informações institucionais. |
| `MAX_PAGINAS_SITE` | `2` | Limite-base de páginas adicionais por site. |
| `MAX_EMPRESAS_PROSPECTADAS` | `15` | Máximo de empresas para pesquisa de possíveis responsáveis. |
| `MAX_RESULTADOS_RESPONSAVEIS` | `5` | Máximo de resultados considerados por busca de responsáveis. |
| `PROSPECTAR_RESPONSAVEIS` | `True` | Ativa ou desativa a pesquisa de possíveis responsáveis. |
| `ENRIQUECER_SITES` | `True` | Ativa ou desativa a consulta a páginas institucionais. |
| `TIMEOUT` | `8` | Tempo limite das requisições HTTP, em segundos. |
| `PAUSA_BUSCA` | `1.0` | Pausa entre consultas públicas, em segundos. |

Alterar os limites pode aumentar a duração da execução e o volume de requisições. Respeite os limites e as condições de uso das fontes consultadas.

### Token opcional do GitHub

A API pública do GitHub possui limites de requisição. Um token pessoal pode elevar a cota disponível. O token é opcional e deve ser configurado como variável de ambiente — nunca grave o valor diretamente no código ou no repositório.

PowerShell:

```powershell
$env:GITHUB_TOKEN = "SEU_TOKEN"
python Coletor_Vagas.py
```

Prompt de Comando:

```bat
set GITHUB_TOKEN=SEU_TOKEN
python Coletor_Vagas.py
```

Linux/macOS:

```bash
export GITHUB_TOKEN="SEU_TOKEN"
python Coletor_Vagas.py
```

## Estrutura do relatório TXT

O relatório contém, conforme os dados disponíveis:

- Resumo da execução e janela de datas;
- Título, empresa, área e tipo de oportunidade;
- Tags identificadas pelo classificador;
- Data de publicação e indicação de confirmação;
- Localização e modalidade, quando identificadas;
- Fonte e endereço original;
- Pessoas, cargos, e-mails e telefones encontrados;
- Possíveis responsáveis e páginas de origem;
- Links de pesquisa de pessoas e publicações no LinkedIn;
- Links de pesquisas Google Dorks;
- Atalhos para X e Wellfound;
- Limitações das fontes e taxonomia completa de Tecnologia e Design.

Os campos não encontrados são indicados como não identificados ou não confirmados. Não interprete ausência de telefone ou e-mail como falha do programa: muitas empresas não publicam esses dados em páginas abertas.

## Privacidade, segurança e uso responsável

- O programa não solicita login de LinkedIn, não raspa perfis ou publicações da plataforma e não automatiza mensagens.
- Os links do LinkedIn abrem pesquisas para conferência manual dentro da plataforma.
- O programa não contorna autenticação, paywalls, CAPTCHA ou bloqueios de acesso.
- Não envia mensagens por WhatsApp, e-mail ou redes sociais.
- Utilize apenas contatos profissionais publicados para finalidades compatíveis com o contexto da oportunidade.
- Confira a fonte original e a atualidade das informações antes de qualquer abordagem.
- O código aplica validações de URL e bloqueios de endereços locais nas rotinas usadas para acessar páginas institucionais externas. Isso reduz riscos, mas não substitui uma auditoria de segurança.
- Não publique relatórios TXT com dados de contato no repositório. Eles são arquivos gerados localmente e podem conter informações pessoais ou profissionais.

## Limitações conhecidas

- Nenhuma busca indexa toda a internet. Publicações recentes podem ainda não aparecer em mecanismos de busca.
- A disponibilidade e a estrutura de páginas de terceiros podem mudar sem aviso.
- Algumas fontes limitam acesso automatizado, exigem autenticação ou podem retornar páginas incompletas.
- O acesso ao Wellfound tenta usar apenas o índice público; não garante acesso a todos os anúncios.
- Quadros Greenhouse, Lever e Ashby são consultados quando o endereço do quadro é identificado nos resultados públicos. O script não possui uma lista universal de todas as empresas que usam esses serviços.
- O LinkedIn não é fonte de coleta automática nesta versão.
- A identificação de empresa, localização, data, nome e cargo é heurística e pode exigir correção manual.
- O coletor não garante que uma oportunidade ainda esteja aberta, nem que a empresa aceite candidatos de qualquer localização.

## Preparação para GitHub e próximas etapas

Antes de publicar o repositório:

1. Revise o código, este README e o `requirements.txt`.
2. Confirme que nenhum token, senha, arquivo `.env` ou relatório de prospecção está sendo enviado.
3. Escolha e adicione uma licença em um arquivo `LICENSE` antes de declarar o projeto como open source.
4. Faça uma execução local e confira o TXT gerado.
5. Publique o código-fonte no GitHub.

## Solução de problemas

Um coletor de vagas para áreas específicas de Tecnologia, Inteligência Artificial e Design publicados no mercado brasileiro, onde evita não depender de terceiros para aplicação e uma comunicação mais direta com contratante.

**`ModuleNotFoundError: No module named 'requests'` ou `bs4`**

Ative o ambiente virtual e execute novamente:

```powershell
pip install -r requirements.txt
```

**Erro de fuso horário ou `ZoneInfoNotFoundError` no Windows**

Confirme que `tzdata` foi instalado:

```powershell
pip install tzdata
```

**Nenhum resultado encontrado**

Isso não significa necessariamente que não existam vagas. Confira a conexão, tente novamente em outro momento e use os links de pesquisas manuais incluídos no TXT.

**Limite da API do GitHub**

Aguarde a renovação da cota ou configure `GITHUB_TOKEN` como variável de ambiente.

**Data não confirmada**

Abra o link original e confira a data diretamente na publicação ou no quadro de vagas.

**Links Whasapp**

O coletor não gera links de WhatsApp para números institucionais genéricos, pois não é possível confirmar se pertencem a recrutadores ou responsáveis pela contratação. Os telefones encontrados são apresentados para conferência manual.

---

## Licença

- LICENSE — MIT License.

- Copyright: 2026 Arthur das Chagas Ramos.

<p align="center">
  <img
    src="https://raw.githubusercontent.com/ArthurDCRamos/Portifolio/main/public/images/FavLogo.svg"
    alt="Arthur DC Ramos"
    width="110"
  />
</p>