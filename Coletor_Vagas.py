"""Coletor de oportunidades e prospecção profissional em Tecnologia e Design.

O que consulta:
- GitHub: issues abertas dos repositórios comunitários configurados.
- Remotive: API pública de vagas remotas.
- Quadros públicos de empresas: Greenhouse, Lever e Ashby, quando encontrados.
- Busca pública: X, Wellfound, sites de carreira, software houses e consultorias.
- LinkedIn: gera pesquisas manuais específicas de pessoas e publicações; não raspa perfis/posts.

Saída:
- Um arquivo TXT na mesma pasta deste script.
- Links de pesquisa Google para abrir manualmente quando uma plataforma exigir login.

Instalação (Windows):
    py -m pip install requests beautifulsoup4 tzdata

Execução:
    py Coletor_Vagas.py

Opcional:
    set GITHUB_TOKEN=seu_token     (aumenta a cota da API do GitHub)

Observações:
- Não usa banco de dados, não envia mensagens e não tenta contornar logins/bloqueios.
- LinkedIn não é consultado nem raspado automaticamente; o relatório gera pesquisas manuais.
- X pode aparecer apenas em resultados públicos indexados por mecanismos externos.
- Identifica possíveis lideranças de TI, IA, Dados, Engenharia, Produto, Design e recrutamento em fontes públicas.
- Classifica separadamente vagas de emprego e pedidos de serviço/projeto, inclusive posts como “preciso de uma arte”.
- Não adivinha e-mails nem procura celulares particulares.
- Dados e cargos de pessoas são candidatos a confirmar na fonte; não envia mensagens automaticamente.
"""

from __future__ import annotations

import html
import ipaddress
import os
import re
import socket
import sys
import traceback
import unicodedata
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import parse_qs, quote, unquote, urljoin, urlparse
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup


# ================================ AJUSTES ===================================

DIAS_MAXIMOS = 21
MAX_VAGAS = 300
MAX_PAGINAS_GITHUB = 4
MAX_RESULTADOS_POR_BUSCA = 6
MAX_QUERIES_BUSCA = 18
MAX_SITES_CONTATO = 10
MAX_PAGINAS_SITE = 2
MAX_EMPRESAS_PROSPECTADAS = 15
MAX_RESULTADOS_RESPONSAVEIS = 5
PROSPECTAR_RESPONSAVEIS = True
ENRIQUECER_SITES = True
TIMEOUT = 8
PAUSA_BUSCA = 1.0
# Em execução normal, salva ao lado do .py. No EXE onefile, salva ao lado do executável
# (e não na pasta temporária usada internamente pelo PyInstaller).
if getattr(sys, "frozen", False):
    PASTA_SAIDA = os.path.dirname(os.path.abspath(sys.executable))
else:
    PASTA_SAIDA = os.path.dirname(os.path.abspath(__file__))
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
FUSO = ZoneInfo("America/Sao_Paulo")

REPOSITORIOS_GITHUB = [
    "backend-br/vagas",
    "frontendbr/vagas",
    "react-brasil/vagas",
    "datascience-br/vagas",
    "pydevbr/vagas",
    "nodejsdevbr/vagas",
    "soujava/vagas-java",
    "remotejobsbr/design-ux-vagas",
]

URL_REMOTIVE = "https://remotive.com/api/remote-jobs"

# Taxonomia ampla. Os grupos preservam as categorias para a futura versão web;
# TECNOLOGIA e DESIGN são listas planas usadas pelo classificador deste script.
TAGS_TECNOLOGIA = {
    "Cargos e desenvolvimento": [
        "desenvolvedor", "desenvolvedora", "desenvolvedores", "developer", "developers", "programador", "programadora", "programadores",
        "software engineer", "engenheiro de software", "engenheira de software",
        "analista de sistemas", "analista de ti", "analista de tecnologia",
        "arquiteto de software", "software architect", "tech lead", "technical lead",
        "líder técnico", "lider tecnico", "coordenador de desenvolvimento",
        "gerente de engenharia", "engineering manager", "head of engineering",
        "diretor de tecnologia", "diretora de tecnologia", "cto", "cio",
        "consultor de ti", "consultora de ti", "especialista em sistemas",
        "engenheiro de computação", "engenheira de computação", "cientista da computação",
        "estágio em desenvolvimento", "estagiário de ti", "estagiaria de ti",
    ],
    "Especialidades de desenvolvimento": [
        "backend", "back-end", "back end", "frontend", "front-end", "front end",
        "full stack", "fullstack", "full-stack", "desenvolvimento web", "web developer",
        "desenvolvedor web", "desenvolvedora web", "desenvolvimento mobile",
        "mobile developer", "desenvolvedor mobile", "desenvolvedor android",
        "desenvolvedor ios", "ios developer", "android developer", "desenvolvedor desktop",
        "desktop developer", "desenvolvedor de jogos", "game developer", "game programmer",
        "desenvolvedor de sistemas", "embedded developer", "desenvolvedor embarcado",
        "firmware developer", "iot developer", "blockchain developer", "web3 developer",
        "smart contract developer", "solidity developer", "rpa developer",
        "robotic process automation", "low-code developer", "no-code developer",
        "automation engineer", "engenheiro de automação", "engenheira de automação",
        "automação de processos", "automacao de processos", "automação industrial", "automacao industrial",
        "robotics engineer", "engenheiro de robótica", "engenheiro de robotica", "robotics",
        "plc programmer", "programador plc", "clp", "scada", "sistemas supervisórios", "sistemas supervisorios",
        "iot engineer", "industrial iot", "internet das coisas", "engenharia de controle e automação",
    ],
    "Linguagens": [
        "python", "java", "javascript", "typescript", "php", "ruby", "rust",
        "kotlin", "swift", "dart", "scala", "groovy", "elixir", "erlang",
        "haskell", "clojure", "perl", "lua", "julia", "matlab", "fortran",
        "cobol", "objective-c", "visual basic", "vb.net", "f#", "zig", "ocaml",
        "solidity", "assembly", "linguagem c", "linguagem r", "golang",
        "linguagem go", "programador go", "desenvolvedor go", "go developer",
        "c#", "c++", ".net", "asp.net", "sql", "pl/sql", "html", "css",
        "bash", "shell script", "powershell", "apex salesforce",
    ],
    "Frameworks e bibliotecas": [
        "react", "react native", "next.js", "nextjs", "angular", "vue.js", "vuejs",
        "svelte", "nuxt", "node.js", "nodejs", "express.js", "nestjs", "nest.js",
        "django", "flask", "fastapi", "pytorch", "tensorflow", "keras", "scikit-learn",
        "spring boot", "spring framework", "hibernate", "quarkus", "micronaut",
        "asp.net core", "blazor", "laravel", "symfony", "codeigniter", "wordpress",
        "drupal", "magento", "ruby on rails", "rails", "flutter", "ionic", "xamarin",
        "maUI", "electron", "tauri", "unity", "unreal engine", "godot",
    ],
    "Dados, BI e IA": [
        "inteligência artificial", "inteligencia artificial", "artificial intelligence",
        "machine learning", "deep learning", "generative ai", "genai", "ia generativa",
        "engenheiro de ia", "engenheira de ia", "ai engineer", "engenheiro de machine learning",
        "ml engineer", "mlops", "llm", "large language model", "modelos de linguagem",
        "prompt engineer", "engenheiro de prompt", "prompt engineering", "nlp",
        "processamento de linguagem natural", "computer vision", "visão computacional",
        "robotica", "robótica", "data scientist", "cientista de dados", "data science",
        "data analyst", "analista de dados", "data engineer", "engenheiro de dados",
        "engenheira de dados", "analytics engineer", "engenheiro de analytics",
        "business intelligence", "bi analyst", "analista de bi", "power bi",
        "tableau", "lookml", "dbt", "etl", "elt", "big data", "engenharia de dados",
        "engenharia de machine learning", "cientista de ia", "pesquisador de ia",
        "research scientist", "data governance", "governança de dados", "data quality",
    ],
    "Cloud, infraestrutura e operações": [
        "devops", "devsecops", "sre", "site reliability engineer", "platform engineer",
        "engenheiro de plataforma", "cloud engineer", "engenheiro cloud", "cloud architect",
        "arquiteto cloud", "solution architect", "arquiteto de soluções", "infraestrutura",
        "infraestrutura de ti", "analista de infraestrutura", "administrador de redes",
        "network engineer", "engenheiro de redes", "sysadmin", "system administrator",
        "administrador de sistemas", "linux administrator", "windows server", "docker",
        "kubernetes", "terraform", "ansible", "jenkins", "github actions", "gitlab ci",
        "azure", "aws", "amazon web services", "google cloud", "gcp", "oracle cloud",
        "cloud computing", "virtualização", "virtualizacao", "observabilidade",
        "monitoramento de sistemas", "banco de dados", "database administrator", "dba",
        "administrador de banco de dados", "mysql", "postgresql", "mongodb", "redis",
        "elasticsearch", "oracle database", "sql server", "mariadb",
    ],
    "Segurança, suporte e qualidade": [
        "segurança da informação", "seguranca da informacao", "cybersecurity",
        "cibersegurança", "ciberseguranca", "cyber security", "security engineer",
        "engenheiro de segurança", "analista de segurança", "analista de seguranca",
        "pentest", "penetration tester", "ethical hacker", "hacker ético", "soc analyst",
        "analista soc", "blue team", "red team", "application security", "appsec",
        "iso 27001", "lgpd", "governança de ti", "it governance", "qa", "quality assurance",
        "analista de qa", "qa engineer", "quality engineer", "software tester", "tester",
        "testador de software", "teste de software", "testes automatizados", "automação de testes",
        "automacao de testes", "sdet", "selenium", "cypress", "playwright", "postman",
        "suporte técnico", "suporte tecnico", "suporte de ti", "help desk", "helpdesk",
        "service desk", "analista de suporte", "técnico de informática", "tecnico de informatica",
        "field service", "implantação de sistemas", "implantacao de sistemas", "erp",
        "sap", "salesforce", "servicenow", "totvs", "protheus", "rm totvs",
    ],
    "Produto, análise e gestão": [
        "product manager", "gerente de produto", "product owner", "product analyst",
        "analista de produto", "business analyst", "analista de negócios", "analista de negocios",
        "scrum master", "agile coach", "agile master", "project manager", "gerente de projetos",
        "coordenador de projetos de ti", "pmo", "product operations", "product ops",
        "delivery manager", "release manager", "analista de requisitos", "engenheiro de requisitos",
        "technical writer", "redator técnico", "redatora tecnica", "documentação técnica",
    ],
}

TAGS_DESIGN = {
    "Cargos e direção criativa": [
        "designer", "designers", "designer gráfico", "designer grafico", "designers gráficos", "designers graficos", "graphic designer", "graphic designers", "visual designer",
        "creative designer", "diretor de arte", "diretora de arte", "art director",
        "diretor criativo", "diretora criativa", "creative director", "head de design",
        "design lead", "design manager", "gerente de design", "coordenador de design",
        "coordenadora de design", "supervisor de criação", "supervisora de criacao",
        "diretor de criação", "diretora de criação", "diretor de criacao", "diretora de criacao",
        "designer pleno", "designer junior", "designer júnior", "designer senior", "designer sênior",
        "assistente de arte", "assistente de criação", "assistente de criacao", "arte-finalista",
        "arte finalista", "produtor gráfico", "produtora gráfica", "creative strategist",
    ],
    "UX, UI e produto digital": [
        "ux", "ui", "ux/ui", "ux designer", "ui designer", "ux/ui designer",
        "product designer", "digital product designer", "designer de produto",
        "ux researcher", "pesquisador ux", "pesquisadora ux", "ux research",
        "user experience", "user interface", "interaction design", "designer de interação",
        "service design", "service designer", "design de serviços", "content designer",
        "ux writer", "writer ux", "designer de conteúdo", "design system", "design systems",
        "design ops", "ux engineer", "information architect", "arquiteto de informação",
        "acessibilidade digital", "web accessibility", "usabilidade", "prototipação",
        "prototipagem", "wireframe", "figma", "sketch app", "invision",
    ],
    "Identidade visual, branding e gráfico": [
        "design gráfico", "design grafico", "graphic design", "identidade visual",
        "brand identity", "branding", "brand designer", "designer de marca",
        "estratégia de marca", "estrategia de marca", "brand strategy", "rebranding",
        "logotipo", "logo design", "criação de logo", "criacao de logo", "criação de logotipo",
        "criacao de logotipo", "manual de marca", "brandbook", "brand book", "sistema de identidade",
        "sistema visual", "key visual", "direção de arte", "direcao de arte", "comunicação visual",
        "comunicacao visual", "peças gráficas", "pecas graficas", "material gráfico", "material grafico",
        "design promocional", "design publicitário", "design publicitario", "campanha publicitária",
        "campanha publicitaria", "designer de embalagens", "packaging designer", "packaging design",
        "design de embalagem", "embalagem", "rótulos", "rotulos", "sinalização", "sinalizacao",
        "design de informação", "design de informacao", "infográfico", "infografico", "infografia",
    ],
    "Tipografia e editorial": [
        "tipografia", "typography", "typographer", "tipógrafo", "tipografo", "type designer",
        "type design", "designer de tipos", "desenho de tipos", "design de fontes", "font design",
        "lettering", "caligrafia", "calligraphy", "letter designer", "design editorial",
        "editorial design", "designer editorial", "diagramação", "diagramacao", "diagramador",
        "diagramadora", "paginação", "paginacao", "editoração", "editoracao", "layout editorial",
        "projeto gráfico", "projeto grafico", "livro", "revista", "catálogo", "catalogo",
        "e-book", "ebook", "pré-impressão", "pre-impressao", "prepress", "fechamento de arquivo",
    ],
    "Web, redes sociais e conteúdo": [
        "web designer", "web design", "designer web", "landing page designer", "landing page",
        "design de landing page", "email designer", "designer de email", "email marketing design",
        "designer de social media", "social media designer", "design para redes sociais",
        "arte para instagram", "posts para instagram", "criativos para redes sociais",
        "criativos para tráfego pago", "criativos para trafego pago", "designer de performance",
        "banner", "banners", "thumbnail", "thumbmaker", "apresentação comercial",
        "apresentacao comercial", "design de apresentações", "design de apresentacoes",
        "slides", "powerpoint design", "pitch deck", "newsletter design", "content creator",
        "criador de conteúdo visual", "criadora de conteudo visual", "visual content designer",
    ],
    "Motion, vídeo e animação": [
        "motion designer", "motion design", "motion graphics", "motion graphic designer",
        "animador", "animadora", "animação", "animacao", "2d animation", "3d animation",
        "editor de vídeo", "editor de video", "editora de vídeo", "editora de video",
        "video editor", "videomaker", "video maker", "produtor audiovisual", "produção audiovisual",
        "producao audiovisual", "pós-produção", "pos-producao", "colorista", "color grading",
        "compositor vfx", "vfx artist", "compositor de vídeo", "compositor de video",
        "roteirista audiovisual", "storyboard artist", "storyboard", "diretor de fotografia",
    ],
    "3D, ilustração e jogos": [
        "ilustrador", "ilustradora", "illustrator", "ilustração", "ilustracao", "ilustração digital",
        "ilustracao digital", "concept artist", "character designer", "character artist",
        "3d artist", "artista 3d", "modelagem 3d", "modelador 3d", "modeladora 3d",
        "3d modeling", "3d modeling artist", "3d generalist", "generalista 3d", "3d animator",
        "renderização 3d", "renderizacao 3d", "visualização arquitetônica", "visualizacao arquitetonica",
        "archviz", "level artist", "environment artist", "game artist", "game design",
        "game designer", "interface de jogos", "ui game designer", "pixel artist", "pixel art",
        "escultura digital", "digital sculpting", "texturização", "texturizacao", "rigging",
    ],
    "Design de interiores e ambientes": [
        "designer de interiores", "design de interiores", "interior designer", "interior design",
        "design de ambientes", "ambientação", "ambientacao", "design de espaços", "design de espacos",
        "cenografia", "cenógrafo", "cenografo", "expografia", "vitrinismo", "visual merchandising",
        "fachadas", "design de stands", "stand design", "design de exposição", "design de exposicao",
    ],
    "Ferramentas e produção visual": [
        "adobe photoshop", "photoshop", "adobe illustrator", "illustrator", "indesign",
        "adobe indesign", "after effects", "premiere pro", "premiere", "affinity designer",
        "affinity photo", "affinity publisher", "coreldraw", "corel draw", "figma", "canva",
        "blender", "cinema 4d", "c4d", "zbrush", "substance painter", "substance designer",
        "unreal engine", "unity", "sketchup", "autocad", "revit", "rhino 3d", "solidworks",
        "keyshot", "davinci resolve", "final cut pro", "capcut", "toon boom", "animate cc",
    ],
}

TECNOLOGIA = list(dict.fromkeys(tag for grupo in TAGS_TECNOLOGIA.values() for tag in grupo))
DESIGN = list(dict.fromkeys(tag for grupo in TAGS_DESIGN.values() for tag in grupo))

# Pedidos de serviço também são oportunidades, mas não devem ser confundidos com emprego.
SINAIS_DEMANDA_DESIGN = [
    "preciso de um designer", "preciso de designer", "preciso de uma designer", "preciso de design",
    "preciso de uma arte", "preciso de arte", "fazer uma arte", "fazer arte para",
    "alguém faz uma arte", "alguem faz uma arte", "alguém faz arte", "alguem faz arte",
    "estou precisando de uma arte", "estou precisando de arte", "preciso contratar um designer",
    "preciso contratar designer", "quero contratar um designer", "buscando profissional para identidade visual",
    "preciso de uma peça gráfica", "preciso de peca grafica", "procuro social media designer",
    "alguém consegue fazer uma arte", "alguem consegue fazer uma arte", "quem faz arte",
    "quem faz logo", "alguém que faça logo", "alguem que faca logo", "orçamento de arte",
    "orcamento de arte", "orçamento para arte", "orcamento para arte", "procuro profissional de design",
    "preciso de um profissional de design", "preciso de material gráfico", "preciso de material grafico",
    "arte para cardápio", "arte para cardapio", "arte para cartaz", "arte para flyer", "arte para panfleto",
    "alguém para fazer uma arte", "alguem para fazer uma arte", "alguém que faça uma arte",
    "alguem que faca uma arte", "procuro designer", "procuro um designer", "procuro uma designer",
    "busco designer", "busco um designer", "buscando designer", "estou buscando designer",
    "alguém indica designer", "alguem indica designer", "indicação de designer", "indicacao de designer",
    "preciso de identidade visual", "preciso criar uma identidade visual", "criação de identidade visual",
    "criacao de identidade visual", "preciso de uma logo", "preciso de logo", "preciso criar um logo",
    "criação de logo", "criacao de logo", "criação de logotipo", "criacao de logotipo",
    "alguém para criar uma logo", "alguem para criar uma logo", "orçamento para logo", "orcamento para logo",
    "preciso de social media", "preciso de artes para instagram", "arte para instagram",
    "posts para instagram", "design para redes sociais", "criativos para tráfego pago",
    "criativos para trafego pago", "designer freelancer", "freelancer de design", "freela de design",
    "freelancer para arte", "freelancer para identidade visual", "contratar designer freelancer",
    "preciso de um ux designer", "preciso de ui designer", "procuro ux designer", "procuro ui designer",
    "preciso de um profissional de ux", "procuro profissional de ui", "projeto de ux",
    "preciso de um site", "preciso de uma landing page", "criação de banner", "criacao de banner",
    "preciso diagramar", "preciso de diagramação", "preciso de diagramacao", "projeto de embalagem",
    "preciso de apresentação", "preciso de apresentacao", "procuro ilustrador", "preciso de ilustrador",
    "procuro editor de vídeo", "procuro editor de video", "preciso editar um vídeo", "preciso editar um video",
    "preciso de modelagem 3d", "preciso de render 3d", "procuro motion designer",
    "need a designer", "looking for a designer", "looking for graphic designer", "need a logo designer",
]

SINAIS_DEMANDA_TECNOLOGIA = [
    "preciso de um desenvolvedor", "preciso de desenvolvedor", "procuro desenvolvedor",
    "busco desenvolvedor", "preciso de um programador", "procuro programador",
    "preciso de um freelancer de ti", "freelancer de programação", "freelancer de programacao",
    "preciso desenvolver um sistema", "preciso de um sistema", "preciso criar um aplicativo",
    "preciso de um aplicativo", "preciso de um site", "procuro alguém que programe",
    "procuro alguem que programe", "preciso de ajuda com python", "preciso de ajuda com java",
    "looking for a developer", "need a developer", "looking for a programmer",
]

# Inclui pedidos de serviço como tags de Design para que sejam encontrados mesmo sem
# palavras tradicionais de vaga, por exemplo: “preciso de uma arte para Instagram”.
TAGS_DESIGN["Pedidos e demandas de serviço"] = SINAIS_DEMANDA_DESIGN
DESIGN = list(dict.fromkeys(tag for grupo in TAGS_DESIGN.values() for tag in grupo))

SINAIS_CONTRATACAO = [
    "estamos contratando", "estamos com vaga", "estamos com vagas", "vaga aberta", "vagas abertas",
    "vaga para", "vaga de", "vaga clt", "vaga pj", "vagas para", "oportunidade para",
    "recrutando profissional", "buscamos profissional", "buscamos um profissional",
    "buscamos uma pessoa", "estamos buscando profissional", "estágio em", "estagio em",
    "temos uma vaga", "temos vagas", "oportunidade aberta", "oportunidades abertas",
    "oportunidade de emprego", "contratando", "contratação", "contratacao", "recrutamento",
    "processo seletivo", "selecao aberta", "seleção aberta", "venha fazer parte do time",
    "junte-se ao nosso time", "faça parte do nosso time", "faca parte do nosso time",
    "estamos aumentando o time", "crescendo nosso time", "nosso time está crescendo",
    "nosso time esta crescendo", "banco de talentos", "envie seu currículo", "envie seu curriculo",
    "mande seu currículo", "mande seu curriculo", "envie seu cv", "mande seu cv",
    "trabalhe conosco", "carreiras", "careers", "we're hiring", "we are hiring", "hiring",
    "join our team", "open position", "open role", "job opening", "career opportunity",
    "looking for", "seeking candidates", "send your cv", "apply now", "apply here",
    "expanding our team", "now hiring", "we are recruiting",
]

PALAVRAS_CONTATO = [
    "contato", "falar com", "recrutador", "recrutamento", "rh", "cto", "tech lead",
    "head of", "gestor", "responsável", "responsavel", "hiring manager",
    "talent acquisition", "people team", "recruiter", "founder", "co-founder",
]

DOMINIOS_NAO_EMPRESA = {
    "github.com", "linkedin.com", "lnkd.in", "instagram.com", "facebook.com",
    "x.com", "twitter.com", "youtube.com", "youtu.be", "wa.me", "whatsapp.com",
    "glassdoor.com", "glassdoor.com.br", "gupy.io", "catho.com.br", "vagas.com.br",
    "indeed.com", "remotive.com", "wellfound.com", "greenhouse.io", "lever.co",
    "ashbyhq.com", "workday.com", "workdayjobs.com", "workable.com",
    "smartrecruiters.com", "personio.com", "teamtailor.com", "breezy.hr",
    "duckduckgo.com", "bing.com", "google.com", "bit.ly", "tinyurl.com",
}

RE_EMAIL = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)
RE_URL = re.compile(r"https?://[^\s\])>\"'<>]+", re.I)
RE_FONE = re.compile(
    r"(?<!\d)(?:\+?55[\s.-]*)?(?:\(?\d{2}\)?[\s.-]*)?(?:9\d{4}|[2-5]\d{3})[\s.-]?\d{4}(?!\d)"
)
RE_CONTATO = re.compile(
    r"(?im)^\s*[*_`#]*(contato|falar com|recrutador(?:a)?|recrutamento|rh|cto|cio|ciso|cdo|cpo|"
    r"tech\s*lead|líder técnico|lider tecnico|diretor(?:a)? de tecnologia|diretor(?:a)? de ti|"
    r"gerente de engenharia|head de design|design lead|gerente de design|diretor(?:a)? de arte|"
    r"head of [\w /-]+|gestor(?:a)?|responsável|responsavel|hiring manager|talent acquisition|"
    r"people team|recruiter|founder|co-founder)[*_`#]*\s*[:\-]\s*(.{2,120})$"
)

# Fontes sociais/portais que serão buscadas por indexação pública, sem login/scraping interno.
QUERIES_MODELO = [
    ("X — pedidos de Design", 'site:x.com OR site:twitter.com ("preciso de designer" OR "preciso de uma arte" OR "procuro designer" OR "identidade visual" OR "criação de logo") Brasil'),
    ("X — contratação em Design", 'site:x.com OR site:twitter.com ("estamos contratando" OR "vaga aberta" OR "buscamos designer") (designer OR UX OR branding OR tipografia) Brasil'),
    ("X — contratação em Tecnologia", 'site:x.com OR site:twitter.com ("estamos contratando" OR "vaga aberta" OR "procuro desenvolvedor") (software OR Python OR Java OR backend OR dados OR IA) Brasil'),
    ("Pedidos de Design — posts públicos", '("preciso de designer" OR "preciso de uma arte" OR "fazer uma arte" OR "procuro designer" OR "busco designer" OR "preciso de uma logo") -site:linkedin.com -site:facebook.com Brasil'),
    ("Identidade visual e branding — projetos", '("preciso de identidade visual" OR "criação de logo" OR "criação de logotipo" OR "manual de marca" OR "brandbook") (freelancer OR orçamento OR procuro OR preciso) Brasil'),
    ("Design gráfico e redes sociais — projetos", '("arte para instagram" OR "posts para instagram" OR "designer freelancer" OR "freela de design" OR "criativos para redes sociais") (procuro OR preciso OR orçamento OR contratar) Brasil'),
    ("UX/UI e produto digital — oportunidades", '("preciso de ux designer" OR "procuro ui designer" OR "product designer" OR "UX designer") (vaga OR contratação OR freelancer OR projeto) Brasil'),
    ("Tipografia e editorial — oportunidades", '(tipografia OR tipógrafo OR "type designer" OR diagramação OR diagramador OR "design editorial") (vaga OR freelancer OR projeto OR contratação) Brasil'),
    ("Tecnologia — pedidos e projetos", '("preciso de desenvolvedor" OR "procuro programador" OR "preciso de um sistema" OR "preciso de um aplicativo") Brasil'),
    ("Contratação — Tecnologia", '("estamos contratando" OR "vaga aberta" OR "processo seletivo" OR "buscamos desenvolvedor") (backend OR frontend OR fullstack OR Python OR Java OR C# OR dados OR IA) Brasil'),
    ("Wellfound — Tecnologia", 'site:wellfound.com/jobs (developer OR engineer OR backend OR full-stack OR Python OR Java OR data OR AI) (remote OR Brazil OR Brasil)'),
    ("Wellfound — Design", 'site:wellfound.com/jobs (designer OR "product design" OR "UX designer" OR "graphic designer" OR branding) (remote OR Brazil OR Brasil)'),
    ("Software houses e consultorias", '("software house" OR "fábrica de software" OR "consultoria de tecnologia" OR "consultoria de software") (carreiras OR vagas OR "trabalhe conosco" OR hiring) Brasil'),
    ("Sites próprios — Tecnologia", '("trabalhe conosco" OR carreiras OR careers OR vagas) (software OR desenvolvimento OR tecnologia OR sistemas) Brasil (Python OR Java OR backend OR suporte OR frontend OR dados OR IA)'),
    ("Sites próprios — Design", '("trabalhe conosco" OR carreiras OR careers OR vagas) ("design gráfico" OR designer OR UX OR branding OR tipografia OR "direção de arte") Brasil'),
    ("Quadros ATS — vagas de Tecnologia", '(site:boards.greenhouse.io OR site:job-boards.greenhouse.io OR site:jobs.lever.co OR site:jobs.ashbyhq.com) (software OR developer OR engineer OR data OR Brazil OR Brasil)'),
    ("Quadros ATS — vagas de Design", '(site:boards.greenhouse.io OR site:jobs.lever.co OR site:jobs.ashbyhq.com) (designer OR UX OR "product design" OR branding OR typography)'),
]


# ============================ HTTP E SEGURANÇA ==============================

def criar_sessao() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8"})
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if token:
        s.headers["Authorization"] = f"Bearer {token}"
    return s


def url_publica_segura(url: str) -> bool:
    """Bloqueia HTTP, localhost, IP privado e destinos internos antes de abrir URL."""
    try:
        p = urlparse(url)
        if p.scheme != "https" or not p.hostname or p.username or p.password:
            return False
        host = p.hostname.lower().rstrip(".")
        if host == "localhost" or host.endswith((".local", ".internal", ".lan")):
            return False
        try:
            return ipaddress.ip_address(host).is_global
        except ValueError:
            ips = socket.getaddrinfo(host, p.port or 443, type=socket.SOCK_STREAM)
            return bool(ips) and all(ipaddress.ip_address(x[4][0]).is_global for x in ips)
    except (ValueError, OSError):
        return False


def get_seguro(s: requests.Session, url: str, *, max_bytes: int = 1_500_000, redirects: int = 3) -> requests.Response | None:
    atual = url
    for _ in range(redirects + 1):
        if not url_publica_segura(atual):
            return None
        try:
            r = s.get(atual, timeout=TIMEOUT, allow_redirects=False, stream=True)
            if r.status_code in (301, 302, 303, 307, 308):
                destino = r.headers.get("Location")
                r.close()
                if not destino:
                    return None
                atual = urljoin(atual, destino)
                continue
            r.raise_for_status()
            tamanho = r.headers.get("Content-Length")
            if tamanho and int(tamanho) > max_bytes:
                r.close()
                return None
            conteudo = r.raw.read(max_bytes + 1, decode_content=True)
            r.close()
            if len(conteudo) > max_bytes:
                return None
            # Preenche ._content para que requests/BeautifulSoup leiam normalmente.
            r._content = conteudo
            r._content_consumed = True
            return r
        except (requests.RequestException, ValueError, OSError):
            return None
    return None


# ================================ EXTRAÇÃO ==================================

def data_utc(valor) -> datetime | None:
    if not valor:
        return None
    if isinstance(valor, (int, float)):
        # Alguns ATS retornam milissegundos Unix.
        try:
            n = float(valor)
            if n > 10_000_000_000:
                n /= 1000
            return datetime.fromtimestamp(n, tz=timezone.utc)
        except (ValueError, OSError, OverflowError):
            return None
    try:
        texto = str(valor).strip()
        try:
            dt = datetime.fromisoformat(texto.replace("Z", "+00:00"))
        except ValueError:
            dt = parsedate_to_datetime(texto)
        return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError):
        return None


def data_relativa(texto: str) -> datetime | None:
    t = (texto or "").casefold()
    agora = datetime.now(timezone.utc)
    if re.search(r"\b(hoje|today)\b", t):
        return agora
    if re.search(r"\b(ontem|yesterday)\b", t):
        return agora - timedelta(days=1)
    m = re.search(r"\b(há|ha|about|around)?\s*(\d{1,2})\s*(hora|horas|hour|hours|dia|dias|day|days|semana|semanas|week|weeks)\b", t)
    if m:
        n = int(m.group(2))
        unidade = m.group(3)
        if unidade.startswith(("hora", "hour")):
            return agora - timedelta(hours=n)
        if unidade.startswith(("semana", "week")):
            return agora - timedelta(weeks=n)
        return agora - timedelta(days=n)
    m = re.search(r"\b(\d{4})[-/](\d{1,2})[-/](\d{1,2})\b", t)
    if m:
        try:
            return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), tzinfo=timezone.utc)
        except ValueError:
            return None
    return None


def normalizar_texto(texto: str) -> str:
    """Normaliza acentos e espaços sem alterar o conteúdo original exibido no TXT."""
    texto = unicodedata.normalize("NFKD", str(texto or "").casefold())
    texto = "".join(ch for ch in texto if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", texto).strip()


def termo_encontrado(termo: str, texto_normalizado: str) -> bool:
    termo_n = normalizar_texto(termo)
    if not termo_n:
        return False
    especiais = {
        "c#": r"(?<!\w)c\s*#(?!\w)",
        "c++": r"(?<!\w)c\s*\+\+(?!\w)",
        ".net": r"(?<!\w)(?:\.net|asp\.net)(?!\w)",
        "go": r"(?<!\w)(?:golang|linguagem go|programador go|desenvolvedor go|go developer)(?!\w)",
        "c": r"(?<!\w)(?:linguagem c|programador c|desenvolvedor c|c developer)(?!\w)",
        "r": r"(?<!\w)(?:linguagem r|programador r|r developer|r programming)(?!\w)",
        "f#": r"(?<!\w)f\s*#(?!\w)",
        "ux": r"(?<!\w)ux(?!\w)",
        "ui": r"(?<!\w)ui(?!\w)",
        "qa": r"(?<!\w)qa(?!\w)",
        "bi": r"(?<!\w)bi(?!\w)",
        "3d": r"(?<!\w)3d(?!\w)",
    }
    if termo_n in especiais:
        return bool(re.search(especiais[termo_n], texto_normalizado))
    padrao = re.escape(termo_n).replace(r"\ ", r"\s+")
    return bool(re.search(r"(?<![a-z0-9])" + padrao + r"(?![a-z0-9])", texto_normalizado))


def tags_encontradas(titulo: str, descricao: str) -> list[str]:
    texto_n = normalizar_texto(f"{titulo} {descricao}")
    tags = []
    for grupo in (TAGS_TECNOLOGIA, TAGS_DESIGN):
        for termos in grupo.values():
            for termo in termos:
                if termo_encontrado(termo, texto_n) and termo not in tags:
                    tags.append(termo)
    return tags


def areas_da_vaga(titulo: str, descricao: str) -> list[str]:
    tags = set(tags_encontradas(titulo, descricao))
    areas = []
    if any(tag in tags for tag in TECNOLOGIA):
        areas.append("Tecnologia")
    if any(tag in tags for tag in DESIGN):
        areas.append("Design")
    return areas


def tem_sinal_contratacao(texto: str) -> bool:
    t = normalizar_texto(texto)
    return any(termo_encontrado(p, t) for p in SINAIS_CONTRATACAO)


def tipo_de_oportunidade(texto: str, areas: list[str], ativo_confirmado: bool = False) -> str:
    # Sinais explícitos de vaga têm prioridade sobre verbos como “procuro designer”.
    if tem_sinal_contratacao(texto) or ativo_confirmado:
        return "Vaga / contratação"
    t = normalizar_texto(texto)
    if "Design" in areas and any(termo_encontrado(p, t) for p in SINAIS_DEMANDA_DESIGN):
        return "Projeto / pedido de serviço em Design"
    if "Tecnologia" in areas and any(termo_encontrado(p, t) for p in SINAIS_DEMANDA_TECNOLOGIA):
        return "Projeto / pedido de serviço em Tecnologia"
    return "Oportunidade a confirmar"


def extrair_urls(texto: str) -> list[str]:
    saida = []
    for url in RE_URL.findall(texto or ""):
        url = url.rstrip(".,;:!?)]}")
        if url not in saida:
            saida.append(url)
    return saida


def extrair_emails(texto: str) -> list[str]:
    return list(dict.fromkeys(RE_EMAIL.findall(texto or "")))


def normalizar_fone(bruto: str) -> str | None:
    n = re.sub(r"\D", "", bruto)
    if n.startswith("55") and len(n) in (12, 13):
        n = n[2:]
    if len(n) not in (10, 11):
        return None
    return n


def extrair_telefones(texto: str) -> list[str]:
    return list(dict.fromkeys(f for x in RE_FONE.findall(texto or "") if (f := normalizar_fone(x))))


def extrair_contatos(texto: str) -> list[str]:
    texto = re.sub(r"[*_`]", "", texto or "")
    saida = []
    for m in RE_CONTATO.finditer(texto):
        valor = f"{m.group(1).upper()}: {m.group(2).strip()}"[:150]
        if valor not in saida:
            saida.append(valor)
    return saida


def dominio_empresa(url: str) -> bool:
    try:
        p = urlparse(url)
        host = (p.hostname or "").lower().removeprefix("www.")
        return bool(p.scheme == "https" and "." in host and not any(
            host == d or host.endswith("." + d) for d in DOMINIOS_NAO_EMPRESA
        ))
    except ValueError:
        return False


def nome_empresa_por_url(url: str) -> str:
    host = (urlparse(url).hostname or "").lower().removeprefix("www.")
    if not host:
        return "Não identificada no anúncio"
    partes = host.split(".")
    nome = partes[-2] if len(partes) >= 2 else partes[0]
    return nome.replace("-", " ").replace("_", " ").title()


def extrair_empresa(titulo: str, descricao: str, url: str = "") -> str:
    m = re.search(r"(?im)^\s*(?:empresa|company|contratante)\s*[:\-]\s*(.{2,90})$", descricao or "")
    if m:
        return m.group(1).strip(" -*_`#")[:90]
    m = re.search(r"\b(?:at|na empresa|na|no)\s+([A-ZÀ-Ý][\wÀ-ÿ&.' -]{1,55})$", titulo or "", re.I)
    if m:
        return m.group(1).strip(" []-.,")[:90]
    if url and dominio_empresa(url):
        return nome_empresa_por_url(url)
    return "Não identificada no anúncio"


def extrair_local(titulo: str, descricao: str) -> str:
    m = re.search(r"(?im)^\s*(?:local|localização|localizacao|cidade|location|modelo)\s*[:\-]\s*(.{2,90})$", descricao or "")
    if m:
        return re.sub(r"\s+", " ", m.group(1)).strip()[:90]
    texto = f"{titulo} {descricao}".casefold()
    if any(x in texto for x in ("remoto", "remote", "worldwide", "anywhere")):
        return "Remoto (verificar restrição geográfica)"
    if any(x in texto for x in ("híbrido", "hibrido", "hybrid")):
        return "Híbrido (cidade não identificada)"
    if any(x in texto for x in ("são paulo", "sao paulo", "sp, brasil", "são paulo, sp")):
        return "São Paulo (inferido do anúncio)"
    m = re.match(r"\s*\[([^\]]{2,50})\]", titulo or "")
    return m.group(1).strip() if m else "Não informado"


def criar_vaga(titulo: str, descricao: str, url: str, fonte: str, publicada=None,
               empresa: str | None = None, local: str | None = None, ativo_confirmado: bool = False) -> dict | None:
    titulo = re.sub(r"\s+", " ", html.unescape(str(titulo or "Sem título"))).strip()
    descricao = BeautifulSoup(str(descricao or ""), "html.parser").get_text(" ", strip=True)
    descricao = re.sub(r"\s+", " ", html.unescape(descricao)).strip()
    areas = areas_da_vaga(titulo, descricao)
    if not areas:
        return None
    tags = tags_encontradas(titulo, descricao)
    urls = extrair_urls(descricao)
    site = next((u for u in urls if dominio_empresa(u)), "")
    if not site and url and dominio_empresa(url):
        parsed = urlparse(url)
        site = f"{parsed.scheme}://{parsed.netloc}/"
    dt = data_utc(publicada)
    tipo = tipo_de_oportunidade(f"{titulo} {descricao}", areas, ativo_confirmado)
    return {
        "titulo": titulo[:220],
        "empresa": empresa or extrair_empresa(titulo, descricao, url),
        "local": local or extrair_local(titulo, descricao),
        "publicada": dt.isoformat() if dt else None,
        "ativo_confirmado": ativo_confirmado,
        "areas": areas,
        "tags": tags,
        "tipo_oportunidade": tipo,
        "fonte": fonte,
        "url": url,
        "descricao": descricao,
        "contatos": extrair_contatos(descricao),
        "autor_publicacao": "",
        "emails": extrair_emails(descricao),
        "telefones": extrair_telefones(descricao),
        "site": site,
        "notas": [],
    }


# ============================== FONTES DIRETAS =============================

def buscar_github(s: requests.Session, limite: datetime) -> list[dict]:
    vagas = []
    for repo in REPOSITORIOS_GITHUB:
        print(f"[GitHub] {repo}")
        for pagina in range(1, MAX_PAGINAS_GITHUB + 1):
            try:
                r = s.get(f"https://api.github.com/repos/{repo}/issues", params={
                    "state": "open", "sort": "created", "direction": "desc",
                    "per_page": 100, "page": pagina,
                }, timeout=TIMEOUT)
                if r.status_code == 404:
                    print("  Repositório indisponível; ignorando.")
                    break
                if r.status_code == 403 and "rate limit" in r.text.casefold():
                    print("  Limite da API atingido; configure GITHUB_TOKEN para aumentar a cota.")
                    return vagas
                r.raise_for_status()
                itens = r.json()
            except (requests.RequestException, ValueError) as e:
                print(f"  Falha: {e}")
                break
            if not itens:
                break
            antigas = False
            for item in itens:
                if "pull_request" in item:
                    continue
                dt = data_utc(item.get("created_at"))
                if not dt or dt < limite:
                    antigas = True
                    continue
                v = criar_vaga(item.get("title"), item.get("body") or "", item.get("html_url", ""),
                               f"GitHub / {repo}", dt)
                if v:
                    vagas.append(v)
            if antigas or len(itens) < 100:
                break
            time.sleep(0.25)
    return vagas


def buscar_remotive(s: requests.Session, limite: datetime) -> list[dict]:
    print("[Remotive] Vagas remotas")
    try:
        r = s.get(URL_REMOTIVE, timeout=TIMEOUT)
        r.raise_for_status()
        itens = r.json().get("jobs", [])
    except (requests.RequestException, ValueError) as e:
        print(f"  Falha: {e}")
        return []
    vagas = []
    for item in itens:
        dt = data_utc(item.get("publication_date"))
        if not dt or dt < limite:
            continue
        local = item.get("candidate_required_location") or "Não informado"
        loc = local.casefold()
        if local != "Não informado" and not any(x in loc for x in (
            "brazil", "brasil", "worldwide", "anywhere", "latin america", "south america", "americas", "remote"
        )):
            continue
        descricao_html = item.get("description") or ""
        v = criar_vaga(item.get("title"), descricao_html, item.get("url", ""),
                       "Remotive (API pública)", dt, empresa=item.get("company_name"), local=local, ativo_confirmado=True)
        if v:
            v["notas"].append("Fonte remota internacional; confira se aceita candidatura do Brasil.")
            vagas.append(v)
    return vagas


# ========================= BUSCA WEB / GOOGLE DORKS =========================

def url_resultado_normalizada(url: str) -> str:
    url = html.unescape(url or "").strip()
    p = urlparse(url)
    if p.hostname and (p.hostname.endswith("duckduckgo.com") or p.hostname.endswith("bing.com")):
        qs = parse_qs(p.query)
        if "uddg" in qs:
            url = unquote(qs["uddg"][0])
    if url.startswith("//"):
        url = "https:" + url
    return url


def buscar_duckduckgo(s: requests.Session, consulta: str) -> list[dict]:
    url = "https://html.duckduckgo.com/html/"
    try:
        r = s.get(url, params={"q": consulta}, timeout=TIMEOUT)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        resultados = []
        for bloco in soup.select(".result")[:MAX_RESULTADOS_POR_BUSCA]:
            a = bloco.select_one("a.result__a")
            sn = bloco.select_one(".result__snippet")
            if not a:
                continue
            destino = url_resultado_normalizada(a.get("href", ""))
            if not destino.startswith("https://"):
                continue
            resultados.append({
                "titulo": a.get_text(" ", strip=True),
                "url": destino,
                "snippet": sn.get_text(" ", strip=True) if sn else "",
                "publicada": None,
            })
        return resultados
    except requests.RequestException:
        return []


def buscar_bing_rss(s: requests.Session, consulta: str) -> list[dict]:
    url = "https://www.bing.com/search"
    try:
        r = s.get(url, params={"format": "rss", "q": consulta}, timeout=TIMEOUT)
        r.raise_for_status()
        root = ET.fromstring(r.content)
        resultados = []
        for item in root.findall(".//item")[:MAX_RESULTADOS_POR_BUSCA]:
            link = item.findtext("link") or ""
            if not link.startswith("https://"):
                continue
            resultados.append({
                "titulo": item.findtext("title") or "Resultado sem título",
                "url": link,
                "snippet": item.findtext("description") or "",
                "publicada": item.findtext("pubDate"),
            })
        return resultados
    except (requests.RequestException, ET.ParseError, ValueError):
        return []


def link_google(consulta: str) -> str:
    return "https://www.google.com/search?q=" + quote(consulta)


def e_rede_social(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in ("linkedin.com", "x.com", "twitter.com"))


def extrair_autor_publicacao(titulo: str, url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    padroes = []
    if "linkedin.com" in host:
        padroes = [r"^(.{2,80}?)\s+(?:on LinkedIn|no LinkedIn|via LinkedIn)\s*[:|]", r"^(.{2,80}?)\s+\|\s+LinkedIn"]
    elif host.endswith("x.com") or host.endswith("twitter.com"):
        padroes = [r"^(.{2,70}?)\s+\(@[A-Za-z0-9_]{1,20}\)\s+(?:on X|on Twitter)", r"^(.{2,70}?)\s+(?:on X|on Twitter)\s*[:|]"]
    for padrao in padroes:
        m = re.search(padrao, titulo or "", re.I)
        if m:
            nome = re.sub(r"\s+", " ", m.group(1)).strip(" -|:")
            if 2 <= len(nome) <= 80:
                return nome
    return ""


def classificar_resultado_busca(item: dict, nome_busca: str, limite: datetime,
                                s: requests.Session) -> dict | None:
    titulo = item.get("titulo", "")
    snippet = item.get("snippet", "")
    url = item.get("url", "")
    host = (urlparse(url).hostname or "").lower()
    # Não copiamos dados de perfis/publicações do LinkedIn por mecanismos terceiros.
    if host == "linkedin.com" or host.endswith(".linkedin.com"):
        return None
    conjunto = f"{titulo} {snippet}"
    areas = areas_da_vaga(titulo, snippet)
    nome_busca_lower = normalizar_texto(nome_busca)
    if not areas:
        return None
    tipo = tipo_de_oportunidade(conjunto, areas)
    eh_quadro_ou_portal = any(x in nome_busca_lower for x in ("wellfound", "ats", "sites proprios", "software houses", "consultorias"))
    # Aceita contratação tradicional ou pedido explícito de serviço/projeto.
    if tipo == "Oportunidade a confirmar" and not eh_quadro_ou_portal:
        return None
    dt = data_utc(item.get("publicada")) or data_relativa(conjunto)
    if dt and dt < limite:
        return None
    empresa = extrair_empresa(titulo, snippet, url)
    local = extrair_local(titulo, snippet)
    v = criar_vaga(titulo, snippet, url, f"Busca pública / {nome_busca}", dt,
                   empresa=empresa, local=local)
    if not v:
        return None
    v["areas"] = areas
    v["tags"] = tags_encontradas(titulo, snippet)
    v["tipo_oportunidade"] = tipo
    if not dt:
        v["notas"].append("Data de publicação não confirmada; resultado localizado em busca indexada.")
    if e_rede_social(url):
        v["notas"].append("Publicação social identificada em índice público; confirme o post e a autoria na fonte original.")
    host = (urlparse(url).hostname or "").lower()
    if "wellfound" in host:
        v["notas"].append("Confira localização, restrição geográfica e data diretamente no anúncio do Wellfound.")
    autor = extrair_autor_publicacao(titulo, url)
    if autor:
        v["autor_publicacao"] = autor
        v["notas"].append("Possível autor extraído apenas do título do resultado indexado; confirme no post original.")
    if dominio_empresa(url):
        v["site"] = url
    return v


def executar_buscas_publicas(s: requests.Session, limite: datetime) -> tuple[list[dict], list[tuple[str, str, str]]]:
    vagas = []
    pesquisas = []
    after = limite.astimezone(FUSO).date().isoformat()
    queries = [(nome, consulta + f" after:{after}") for nome, consulta in QUERIES_MODELO][:MAX_QUERIES_BUSCA]
    for nome, consulta in queries:
        print(f"[Busca pública] {nome}")
        google_link = link_google(consulta)
        resultados = buscar_duckduckgo(s, consulta)
        mecanismo = "DuckDuckGo"
        if not resultados:
            resultados = buscar_bing_rss(s, consulta)
            mecanismo = "Bing RSS" if resultados else "sem resultado (consulta manual disponível)"
        pesquisas.append((nome, google_link, mecanismo))
        for item in resultados:
            v = classificar_resultado_busca(item, nome, limite, s)
            if v:
                vagas.append(v)
        time.sleep(PAUSA_BUSCA)
    return vagas, pesquisas


# ========================= WELLFOUND E QUADROS ATS =========================

def buscar_wellfound_publico(s: requests.Session, limite: datetime) -> list[dict]:
    """Tenta ler somente o índice público de empregos do Wellfound; sem login."""
    print("[Wellfound] Índice público de vagas")
    vagas = []
    r = get_seguro(s, "https://wellfound.com/jobs", max_bytes=2_000_000)
    if not r or "html" not in r.headers.get("Content-Type", "").lower():
        return vagas
    soup = BeautifulSoup(r.text, "html.parser")
    vistos = set()
    for a in soup.find_all("a", href=True):
        href = urljoin("https://wellfound.com", a["href"])
        texto = a.get_text(" ", strip=True)
        if "wellfound.com" not in (urlparse(href).hostname or ""):
            continue
        if not re.search(r"/jobs?/", urlparse(href).path) and "/company/" not in urlparse(href).path:
            continue
        if href in vistos or len(vistos) >= 35:
            continue
        vistos.add(href)
        if not texto or not areas_da_vaga(texto, ""):
            continue
        # A página pública pode não expor data por item; não fazemos dezenas de
        # requisições extras. A data fica como não confirmada até checagem manual.
        dt = None
        v = criar_vaga(texto, "", href, "Wellfound / índice público", dt,
                       empresa=extrair_empresa(texto, "", href), local="Ver anúncio no Wellfound",
                       ativo_confirmado=False)
        if v:
            v["notas"].append("Índice público; se não houver dados suficientes, consulte a busca do Wellfound manualmente.")
            vagas.append(v)
    return vagas


def extrair_slug_ats(url: str) -> tuple[str, str] | None:
    p = urlparse(url)
    host = (p.hostname or "").lower()
    partes = [x for x in p.path.split("/") if x]
    if not partes:
        return None
    if host in ("boards.greenhouse.io", "job-boards.greenhouse.io"):
        return ("greenhouse", partes[0])
    if host in ("jobs.lever.co", "jobs.eu.lever.co"):
        return ("lever", partes[0])
    if host == "jobs.ashbyhq.com":
        return ("ashby", partes[0])
    return None


def buscar_quadro_ats(s: requests.Session, tipo: str, slug: str, limite: datetime) -> list[dict]:
    vagas = []
    slug = re.sub(r"[^A-Za-z0-9_-]", "", slug)[:100]
    if not slug:
        return vagas
    try:
        if tipo == "greenhouse":
            endpoint = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
            r = s.get(endpoint, timeout=TIMEOUT)
            r.raise_for_status()
            itens = r.json().get("jobs", [])
            for item in itens:
                dt = data_utc(item.get("first_published") or item.get("updated_at"))
                if dt and dt < limite:
                    continue
                desc = item.get("content") or ""
                loc = (item.get("location") or {}).get("name") or "Não informado"
                v = criar_vaga(item.get("title"), desc, item.get("absolute_url") or f"https://boards.greenhouse.io/{slug}",
                               f"Quadro público Greenhouse / {slug}", dt, empresa=item.get("company_name") or slug.replace("-", " ").title(), local=loc,
                               ativo_confirmado=True)
                if v:
                    if not dt:
                        v["notas"].append("Vaga atualmente publicada no quadro; data de publicação não retornada.")
                    vagas.append(v)
        elif tipo == "lever":
            base = "https://api.eu.lever.co" if "eu" in slug.casefold() else "https://api.lever.co"
            r = s.get(f"{base}/v0/postings/{slug}?mode=json", timeout=TIMEOUT)
            r.raise_for_status()
            itens = r.json()
            for item in itens:
                dt = data_utc(item.get("createdAt"))
                if dt and dt < limite:
                    continue
                cats = item.get("categories") or {}
                loc = cats.get("location") or ("Remoto" if item.get("workplaceType") == "remote" else "Não informado")
                desc = item.get("descriptionPlain") or item.get("description") or ""
                v = criar_vaga(item.get("text"), desc, item.get("hostedUrl") or item.get("applyUrl") or "",
                               f"Quadro público Lever / {slug}", dt, empresa=slug.replace("-", " ").title(), local=loc,
                               ativo_confirmado=True)
                if v:
                    if not dt:
                        v["notas"].append("Vaga atualmente publicada no quadro; data não retornada.")
                    vagas.append(v)
        elif tipo == "ashby":
            endpoint = f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=false"
            r = s.get(endpoint, timeout=TIMEOUT)
            r.raise_for_status()
            itens = r.json().get("jobs", [])
            for item in itens:
                if item.get("isListed") is False:
                    continue
                dt = data_utc(item.get("publishedAt") or item.get("publishedDate") or item.get("createdAt"))
                if dt and dt < limite:
                    continue
                desc = item.get("descriptionPlain") or item.get("descriptionHtml") or ""
                loc = item.get("location") or ("Remoto" if item.get("isRemote") else "Não informado")
                v = criar_vaga(item.get("title"), desc, item.get("jobUrl") or item.get("applyUrl") or "",
                               f"Quadro público Ashby / {slug}", dt, empresa=slug.replace("-", " ").title(), local=loc,
                               ativo_confirmado=True)
                if v:
                    if not dt:
                        v["notas"].append("Vaga listada no quadro público; a API não expôs data de publicação.")
                    vagas.append(v)
    except (requests.RequestException, ValueError, TypeError) as e:
        print(f"  [ATS {tipo}/{slug}] Não foi possível consultar: {e}")
    return vagas


def consultar_quadros_encontrados(s: requests.Session, vagas_busca: list[dict], limite: datetime) -> list[dict]:
    alvos = {}
    for v in vagas_busca:
        alvo = extrair_slug_ats(v.get("url", ""))
        if alvo:
            alvos[alvo] = True
    vagas = []
    for (tipo, slug) in list(alvos)[:30]:
        print(f"[Quadro da empresa] {tipo}: {slug}")
        vagas.extend(buscar_quadro_ats(s, tipo, slug, limite))
        time.sleep(0.4)
    return vagas


# =========================== CONTATOS / EMPRESAS ===========================

def ler_site_publico(s: requests.Session, url: str) -> str:
    r = get_seguro(s, url, max_bytes=1_200_000)
    if not r or "html" not in r.headers.get("Content-Type", "").lower():
        return ""
    soup = BeautifulSoup(r.text, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    extras = [a.get("href", "").split(":", 1)[-1].split("?", 1)[0]
              for a in soup.select('a[href^="tel:"], a[href^="mailto:"]')]
    return soup.get_text("\n", strip=True) + "\n" + "\n".join(extras)


def enriquecer_site(s: requests.Session, vaga: dict) -> None:
    if not ENRIQUECER_SITES or not vaga.get("site"):
        return
    base = vaga["site"]
    host_base = urlparse(base).hostname
    paginas = [base, urljoin(base, "/contato"), urljoin(base, "/contact"), urljoin(base, "/fale-conosco")]
    for pagina in paginas[:MAX_PAGINAS_SITE + 2]:
        if urlparse(pagina).hostname != host_base:
            continue
        texto = ler_site_publico(s, pagina)
        if not texto:
            continue
        novos = False
        emails_atuais = {x.casefold() for x in vaga["emails"]}
        for email in extrair_emails(texto):
            if email.casefold() not in emails_atuais:
                vaga["emails"].append(email)
                emails_atuais.add(email.casefold())
                vaga["notas"].append("E-mail encontrado no site institucional público.")
                novos = True
        for fone in extrair_telefones(texto):
            if fone not in vaga["telefones"]:
                vaga["telefones"].append(fone)
                vaga["notas"].append("Telefone institucional; não confirmado como contato de RH/recrutador.")
                novos = True
        for contato in extrair_contatos(texto):
            if contato not in vaga["contatos"]:
                vaga["contatos"].append(contato)
                novos = True
        if novos:
            break


# ====================== PROSPECÇÃO DE RESPONSÁVEIS =========================

CARGOS_RESPONSAVEIS = [
    ("CTO / Tecnologia", re.compile(r"\b(?:CTO|Chief Technology Officer|Chief Technical Officer|CIO|Chief Information Officer|Diretor(?:a)? de Tecnologia|Diretor(?:a)? de TI|Diretor(?:a)? de Sistemas)\b", re.I)),
    ("CISO / Segurança", re.compile(r"\b(?:CISO|Chief Information Security Officer|Head of Security|Head de Segurança|Diretor(?:a)? de Segurança da Informação)\b", re.I)),
    ("Liderança de Engenharia", re.compile(r"\b(?:VP of Engineering|Head of Engineering|Engineering Manager|Gerente de Engenharia|Gerente de Desenvolvimento|Tech Lead|Technical Lead|Líder Técnico|Lider Tecnico|Lead Developer|Lead Engineer|Software Architect|Arquiteto(?:a)? de Software)\b", re.I)),
    ("Liderança de Dados / IA", re.compile(r"\b(?:Chief Data Officer|CDO|Head of Data|Head de Dados|Head of AI|Head de IA|AI Lead|Líder de IA|Gerente de Dados|Data Science Manager|Machine Learning Manager)\b", re.I)),
    ("Liderança de Produto", re.compile(r"\b(?:Chief Product Officer|CPO|Head of Product|Head de Produto|Product Director|Diretor(?:a)? de Produto|Product Manager|Gerente de Produto|Product Owner)\b", re.I)),
    ("Liderança de Design", re.compile(r"\b(?:Head of Design|Head de Design|Design Lead|Design Manager|Gerente de Design|Diretor(?:a)? de Design|Creative Director|Diretor(?:a)? Criativo|Diretor(?:a)? de Arte|Art Director|UX Lead|UI Lead|Product Design Lead)\b", re.I)),
    ("RH / Recrutamento", re.compile(r"\b(?:Talent Acquisition|Talent Partner|Tech Recruiter|IT Recruiter|Design Recruiter|Recruiter|Recruitment|People & Culture|People Partner|People Director|HR Manager|Human Resources|Gerente de RH|Diretor(?:a)? de RH|Recursos Humanos|Recrutador(?:a)?|Analista de RH|Analista de Recursos Humanos|Business Partner)\b", re.I)),
    ("CEO / Founder", re.compile(r"\b(?:CEO|Chief Executive Officer|Founder|Co-Founder|Fundador(?:a)?|Sócio(?:a)?[- ]fundador(?:a)?)\b", re.I)),
]

PALAVRAS_NAO_NOME = {
    "cto", "chief", "technology", "technical", "officer", "tech", "lead", "head",
    "engineering", "manager", "design", "creative", "director", "recruiter", "recruitment",
    "talent", "acquisition", "people", "culture", "founder", "co-founder", "ceo",
    "empresa", "company", "equipe", "team", "carreiras", "careers", "sobre", "about",
}


def detectar_cargo(texto: str) -> str:
    for nome, padrao in CARGOS_RESPONSAVEIS:
        if padrao.search(texto or ""):
            return nome
    return ""


def parece_nome_pessoa(texto: str, empresa: str = "") -> bool:
    candidato = re.sub(r"\s+", " ", (texto or "")).strip(" -|:·,()[]")
    if not candidato or len(candidato) > 65:
        return False
    if empresa and candidato.casefold() in empresa.casefold():
        return False
    palavras = candidato.split()
    if not 2 <= len(palavras) <= 5:
        return False
    particulas = {"de", "da", "do", "das", "dos", "e"}
    if any(p.casefold().strip(".,") in PALAVRAS_NAO_NOME for p in palavras):
        return False
    # Aceita partículas comuns em nomes brasileiros, como "das Chagas".
    return all(p.casefold() in particulas or re.match(r"^[A-ZÀ-Ý][A-Za-zÀ-ÿ'’-]+\.?$", p) for p in palavras)


def inferir_nome_responsavel(titulo: str, snippet: str, cargo: str, empresa: str = "") -> str:
    texto = f"{titulo} | {snippet}"
    partes = [re.sub(r"\s+", " ", x).strip(" -|:·") for x in re.split(r"\s+(?:[|–—•-])\s+", texto)]
    for parte in partes:
        limpa = re.sub(r"\b" + re.escape(cargo) + r"\b", "", parte, flags=re.I).strip(" -|:·") if cargo else parte
        limpa = re.sub(r"\b(?:at|na|no|da|do|de)\s+" + re.escape(empresa) + r"\b", "", limpa, flags=re.I).strip(" -|:·") if empresa else limpa
        if parece_nome_pessoa(limpa, empresa):
            return limpa
    # Padrões como "CTO: Nome Sobrenome" ou "Tech Lead - Nome Sobrenome".
    m = re.search(r"(?:CTO|Tech Lead|Technical Lead|Head of Engineering|Head of Design|Recruiter|Recrutador(?:a)?|Talent Acquisition)\s*[:\-]\s*([A-ZÀ-Ý][A-Za-zÀ-ÿ'’-]+(?:\s+[A-ZÀ-Ý][A-Za-zÀ-ÿ'’-]+){1,3})", texto, re.I)
    if m and parece_nome_pessoa(m.group(1), empresa):
        return m.group(1)
    return "Nome não confirmado"


CARGOS_LINKEDIN_TI = (
    'CTO OR CIO OR "Diretor de Tecnologia" OR "Diretor de TI" OR '
    '"Head de Engenharia" OR "Gerente de Engenharia" OR "Tech Lead" OR '
    '"Líder Técnico" OR "Arquiteto de Software" OR "Engenheiro de Software" OR '
    '"Gerente de Desenvolvimento" OR "Gerente de Infraestrutura" OR '
    '"Head de Dados" OR "Engenheiro de IA" OR "Cientista de Dados" OR "Engenheiro de Dados" OR '
    '"Analista de QA" OR "QA Engineer" OR DevOps OR SRE OR "Engenheiro Cloud" OR '
    '"Analista de Segurança" OR "Analista de Suporte" OR "Analista de Sistemas" OR '
    '"Product Manager" OR "Product Owner" OR "Scrum Master" OR "Gerente de Projetos de TI" OR '
    '"Tech Recruiter" OR "Recrutador de TI"'
)
CARGOS_LINKEDIN_DESIGN = (
    '"Head de Design" OR "Gerente de Design" OR "Diretor de Design" OR '
    '"Diretor de Arte" OR "Diretor Criativo" OR "Design Lead" OR "Product Designer" OR '
    '"UX Designer" OR "UI Designer" OR "Designer Gráfico" OR "Designer de Marca" OR '
    '"Brand Designer" OR "UX Researcher" OR "Designer Editorial" OR "Motion Designer" OR "Tipógrafo"'
)


def linkedin_people_search(empresa: str, area: str = "") -> str:
    cargos = CARGOS_LINKEDIN_DESIGN if area == "Design" else CARGOS_LINKEDIN_TI
    termo = f'"{empresa}" ({cargos})'
    return "https://www.linkedin.com/search/results/people/?keywords=" + quote(termo)


def linkedin_posts_search(empresa: str, area: str = "") -> str:
    if area == "Design":
        termos = '"preciso de designer" OR "preciso de uma arte" OR "procuro designer" OR "identidade visual" OR "criação de logo" OR "designer freelancer"'
    else:
        termos = '"estamos contratando" OR "vaga aberta" OR "procuro desenvolvedor" OR "preciso de programador" OR "processo seletivo"'
    termo = f'"{empresa}" ({termos})'
    return "https://www.linkedin.com/search/results/content/?keywords=" + quote(termo)


def linkedin_buscas_manuais() -> list[tuple[str, str]]:
    """Sugestões de pesquisas nativas do LinkedIn; são atalhos, não coleta automática."""
    pesquisas = [
        ("LinkedIn — Pessoas: cargos de Tecnologia", CARGOS_LINKEDIN_TI),
        ("LinkedIn — Pessoas: cargos de Design", CARGOS_LINKEDIN_DESIGN),
        ("LinkedIn — Publicações: pedidos de Design", '"preciso de designer" OR "preciso de uma arte" OR "fazer uma arte" OR "procuro designer" OR "preciso de identidade visual" OR "criação de logo" OR "designer freelancer"'),
        ("LinkedIn — Publicações: pedidos de UX/UI", '"procuro UX designer" OR "preciso de UI designer" OR "preciso de product designer" OR "projeto de UX"'),
        ("LinkedIn — Publicações: contratação em Tecnologia", '"estamos contratando" OR "vaga aberta" OR "procuro desenvolvedor" OR "preciso de programador" OR "processo seletivo"'),
    ]
    return [(nome, "https://www.linkedin.com/search/results/" + ("people" if "Pessoas" in nome else "content") + "/?keywords=" + quote(termo)) for nome, termo in pesquisas]


def extrair_responsaveis_site(s: requests.Session, site: str, empresa: str) -> list[dict]:
    """Lê páginas públicas do próprio domínio da empresa, nunca perfis privados."""
    if not site or not dominio_empresa(site):
        return []
    base_host = urlparse(site).hostname
    fila = [site]
    palavras_pagina = ("sobre", "about", "equipe", "team", "people", "lideranca", "liderança",
                       "leadership", "management", "gestao", "gestão", "contato", "contact")
    home = get_seguro(s, site, max_bytes=1_200_000)
    if home and "html" in home.headers.get("Content-Type", "").lower():
        soup_home = BeautifulSoup(home.text, "html.parser")
        for a in soup_home.find_all("a", href=True):
            href = urljoin(site, a["href"])
            texto_link = (a.get_text(" ", strip=True) + " " + urlparse(href).path).casefold()
            if urlparse(href).hostname == base_host and any(k in texto_link for k in palavras_pagina):
                fila.append(href)
    for caminho in ("/sobre", "/about", "/equipe", "/team", "/leadership", "/people", "/contato"):
        fila.append(urljoin(site, caminho))
    paginas = list(dict.fromkeys(fila))[:MAX_PAGINAS_SITE + 5]
    achados = {}
    for pagina in paginas:
        if urlparse(pagina).hostname != base_host:
            continue
        r = get_seguro(s, pagina, max_bytes=1_200_000)
        if not r or "html" not in r.headers.get("Content-Type", "").lower():
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.decompose()
        blocos = [re.sub(r"\s+", " ", e.get_text(" ", strip=True)) for e in soup.select("h1,h2,h3,h4,p,li,dt,dd,a")]
        blocos = [b for b in blocos if b]
        for i, bloco in enumerate(blocos):
            contexto = " | ".join(blocos[max(0, i-1):min(len(blocos), i+2)])[:700]
            cargo = detectar_cargo(contexto)
            if not cargo:
                continue
            nome = "Nome não confirmado"
            for parte in re.split(r"\s*[|–—•]\s*", contexto):
                parte_limpa = re.sub(r"\b(?:CTO|CIO|CISO|CDO|CPO|Tech Lead|Technical Lead|Head of Engineering|Engineering Manager|Head of Design|Design Lead|Creative Director|Diretor de Tecnologia|Diretor de TI|Gerente de Engenharia|Gerente de Design|Diretor de Arte|Talent Acquisition|Recruiter|Recrutador|RH|CEO|Founder|Product Manager|Product Owner|Arquiteto de Software)\b", "", parte, flags=re.I).strip(" -|:·")
                if parece_nome_pessoa(parte_limpa, empresa):
                    nome = parte_limpa
                    break
            emails = extrair_emails(contexto)
            telefones = extrair_telefones(contexto)
            chave = (nome.casefold(), cargo.casefold(), pagina)
            achados[chave] = {
                "empresa": empresa, "nome": nome, "cargo": cargo,
                "email": next((e for e in emails if email_profissional(e, site)), ""),
                "telefone": telefones[0] if telefones else "",
                "fonte": pagina,
                "tipo_fonte": "Página pública do próprio site da empresa",
            }
        time.sleep(0.15)
    return list(achados.values())


def email_profissional(email: str, site: str = "") -> bool:
    dominio_email = (email.rsplit("@", 1)[-1] if "@" in email else "").casefold()
    gratuitos = {"gmail.com", "hotmail.com", "outlook.com", "yahoo.com", "icloud.com", "live.com", "proton.me", "protonmail.com"}
    if not dominio_email or dominio_email in gratuitos:
        return False
    dominio_site = (urlparse(site).hostname or "").lower().removeprefix("www.") if site else ""
    return not dominio_site or dominio_email == dominio_site or dominio_email.endswith("." + dominio_site)


def criar_link_mailto(email: str, empresa: str, titulo: str, mensagem: str) -> str:
    assunto = f"Interesse na oportunidade — {empresa}: {titulo}"
    return f"mailto:{email}?subject={quote(assunto)}&body={quote(mensagem)}"


def buscar_responsaveis_empresa(s: requests.Session, empresa: str, site: str = "") -> list[dict]:
    cargos = '(CTO OR "Chief Technology Officer" OR "Tech Lead" OR "Head of Engineering" OR "Engineering Manager" OR "Head of Design" OR "Design Lead" OR "Talent Acquisition" OR recruiter OR recrutador OR RH)'
    if site and dominio_empresa(site):
        dominio = urlparse(site).hostname.removeprefix("www.")
        consulta = f'site:{dominio} {cargos}'
    else:
        consulta = f'"{empresa}" {cargos} -site:linkedin.com -site:x.com -site:twitter.com'
    resultados = buscar_duckduckgo(s, consulta)
    if not resultados:
        resultados = buscar_bing_rss(s, consulta)
    achados = []
    for item in resultados[:MAX_RESULTADOS_RESPONSAVEIS]:
        url = item.get("url", "")
        host = (urlparse(url).hostname or "").lower()
        if host == "linkedin.com" or host.endswith(".linkedin.com") or host.endswith(("x.com", "twitter.com")):
            continue
        texto = f"{item.get('titulo','')} {item.get('snippet','')}"
        cargo = detectar_cargo(texto)
        if not cargo:
            continue
        nome = inferir_nome_responsavel(item.get("titulo", ""), item.get("snippet", ""), cargo, empresa)
        emails = [e for e in extrair_emails(texto) if email_profissional(e, site)]
        achados.append({
            "empresa": empresa, "nome": nome, "cargo": cargo,
            "email": emails[0] if emails else "", "telefone": "",
            "fonte": url, "tipo_fonte": "Resultado de busca pública externa; confirmar no site original",
        })
    return achados


def prospectar_responsaveis(s: requests.Session, vagas: list[dict]) -> dict[str, list[dict]]:
    """Localiza responsáveis em páginas corporativas e fontes externas indexadas."""
    empresas = {}
    for vaga in vagas:
        empresa = vaga.get("empresa", "")
        if not empresa or empresa == "Não identificada no anúncio":
            continue
        if empresa not in empresas:
            empresas[empresa] = vaga.get("site", "")
        elif not empresas[empresa] and vaga.get("site"):
            empresas[empresa] = vaga["site"]
    resultado = {}
    for i, (empresa, site) in enumerate(list(empresas.items())[:MAX_EMPRESAS_PROSPECTADAS], 1):
        print(f"[Responsáveis] {i}/{min(len(empresas), MAX_EMPRESAS_PROSPECTADAS)} — {empresa}")
        pessoas = []
        if site:
            pessoas.extend(extrair_responsaveis_site(s, site, empresa))
        pessoas.extend(buscar_responsaveis_empresa(s, empresa, site))
        unicos = {}
        for pessoa in pessoas:
            chave = (pessoa.get("nome", "").casefold(), pessoa.get("cargo", "").casefold(), pessoa.get("fonte", ""))
            unicos[chave] = pessoa
        resultado[empresa] = list(unicos.values())[:8]
        time.sleep(0.35)
    return resultado


def mensagem_abordagem(empresa: str, cargo: str, vaga: dict) -> str:
    nome_vaga = vaga.get("titulo", "uma oportunidade")
    areas = vaga.get("areas", [])
    tipo = vaga.get("tipo_oportunidade", "")
    nome_empresa = empresa if empresa != "Não identificada no anúncio" else "vocês"

    if tipo.startswith("Projeto") and "Design" in areas:
        texto = (f"Olá, [Nome]. Vi sua publicação sobre {nome_vaga} e gostaria de me colocar à disposição. "
                 "Sou formado em Design Gráfico e trabalho com identidade visual, peças gráficas, web design, "
                 "edição de vídeo e modelagem 3D. Posso enviar meu portfólio e entender melhor o escopo do projeto?")
    elif "Design" in areas and "Tecnologia" not in areas:
        texto = (f"Olá, [Nome]. Vi a oportunidade de {nome_vaga} na {nome_empresa} e gostaria de me apresentar. "
                 "Sou formado em Design Gráfico e tenho experiência com identidade visual, web design, "
                 "edição de vídeo e modelagem 3D. Posso encaminhar meu currículo e portfólio para avaliação?")
    elif tipo.startswith("Projeto"):
        texto = (f"Olá, [Nome]. Vi sua publicação sobre {nome_vaga} e gostaria de entender melhor a demanda. "
                 "Tenho experiência com desenvolvimento web, Java, Python, PHP e bancos de dados. "
                 "Posso conversar sobre o escopo e verificar se consigo ajudar?")
    else:
        texto = (f"Olá, [Nome]. Vi a oportunidade de {nome_vaga} na {nome_empresa} e gostaria de me apresentar. "
                 "Tenho experiência com Java, Python, PHP, desenvolvimento web e bancos de dados, "
                 "além de estar aprofundando meus estudos em C# e Rust. Posso encaminhar meu currículo e portfólio?")
    if "RH" in cargo:
        texto = (f"Olá, [Nome]. Encontrei a oportunidade de {nome_vaga} na {nome_empresa} e gostaria de confirmar "
                 "se o processo seletivo continua ativo e qual é o melhor canal para encaminhar meu currículo "
                 "e portfólio. Obrigado!")
    return texto


# =============================== RELATÓRIO ==================================

def formatar_data(valor: str | None) -> str:
    dt = data_utc(valor)
    return dt.astimezone(FUSO).strftime("%d/%m/%Y %H:%M") if dt else "Não confirmada"


def salvar_txt(
    vagas: list[dict],
    limite: datetime,
    pesquisas: list[tuple[str, str, str]],
    responsaveis: dict[str, list[dict]] | None = None,
    erros_coleta: list[str] | None = None,
) -> str:
    agora = datetime.now(FUSO)
    # Inclui segundos para não sobrescrever relatórios gerados no mesmo minuto.
    nome = f"oportunidades_diretas_{agora:%Y-%m-%d_%H-%M-%S}.txt"
    caminho = os.path.join(PASTA_SAIDA, nome)
    confirmadas = sum(bool(v.get("publicada")) for v in vagas)
    linhas = [
        "PROSPECÇÃO DIRETA — OPORTUNIDADES, EMPRESAS E RESPONSÁVEIS", "=" * 78,
        f"Gerado em: {agora:%d/%m/%Y %H:%M}",
        f"Janela solicitada: últimos {DIAS_MAXIMOS} dias (desde {limite.astimezone(FUSO):%d/%m/%Y})",
        f"Oportunidades encontradas: {len(vagas)} | Com data confirmada: {confirmadas}",
        "", "IMPORTANTE:",
        "- Resultado sem data confirmada não deve ser tratado como vaga recente; confira o anúncio.",
        "- O script NÃO raspa perfis/posts do LinkedIn nem automatiza mensagens na plataforma.",
        "- Para LinkedIn, gera pesquisas de pessoas e publicações para abrir manualmente.",
        "- Responsáveis encontrados fora do LinkedIn são candidatos; confirme cargo e vínculo.",
        "- Só use e-mails/telefones profissionais publicados para contato pertinente; não adivinha contatos.",
        "- Telefone geral da empresa não é apresentado como contato pessoal de recrutador.",
        "- O script prepara textos; você revisa e envia manualmente.", "",
    ]
    if erros_coleta:
        linhas += ["FALHAS PARCIAIS DURANTE A COLETA:"]
        linhas += [f"- {erro}" for erro in erros_coleta]
        linhas += ["As outras fontes foram processadas normalmente quando possível.", ""]
    if not vagas:
        linhas += ["Nenhuma oportunidade compatível foi coletada nas fontes acessíveis nesta execução.", ""]
    for i, v in enumerate(vagas, 1):
        linhas += [
            "-" * 78, f"[{i:03}] {v['titulo']}", f"Empresa: {v['empresa']}",
            f"Área: {' + '.join(v['areas'])}",
            f"Tipo: {v.get('tipo_oportunidade', 'Oportunidade a confirmar')}",
            f"Tags identificadas: {', '.join(v.get('tags', [])) or 'Nenhuma tag específica'}",
            f"Publicação: {formatar_data(v['publicada'])}",
            f"Situação: {'Ativa no quadro público' if v.get('ativo_confirmado') else 'Verificar anúncio'}",
            f"Local: {v['local']}", f"Fonte: {v['fonte']}", f"Link: {v['url'] or 'Não informado'}",
            "Pessoa/cargo citado: " + ("; ".join(v['contatos']) if v['contatos'] else "Não identificado"),
        ]
        if v.get("autor_publicacao"):
            linhas.append("Possível autor do post (confirmar no original): " + v["autor_publicacao"])
        if v["emails"]:
            linhas.append("E-mail(s) público(s) do anúncio/site (não necessariamente pessoal): " + ", ".join(dict.fromkeys(v["emails"])))
        else:
            linhas.append("E-mail(s): Não encontrado")
        if v["telefones"]:
            linhas.append("Telefone(s) público(s):")
            for fone in dict.fromkeys(v["telefones"]):
                exibicao = f"({fone[:2]}) {fone[2:7]}-{fone[7:]}" if len(fone) == 11 else f"({fone[:2]}) {fone[2:6]}-{fone[6:]}"
                linhas.append(f"  - {exibicao} — confirmar se é canal de recrutamento")
                # Não cria link de WhatsApp para telefone genérico/institucional.
        else:
            linhas.append("Telefone: Não encontrado em fontes públicas consultadas")
        if v.get("site"):
            linhas.append(f"Site institucional identificado: {v['site']}")
        for nota in dict.fromkeys(v["notas"]):
            linhas.append("Nota: " + nota)
        resumo = re.sub(r"\s+", " ", v["descricao"]).strip()
        if resumo:
            linhas.append("Trecho: " + resumo[:450] + ("..." if len(resumo) > 450 else ""))
        linhas.append("")

    linhas += ["=" * 78, "PROSPECÇÃO DE RESPONSÁVEIS — CONTATOS PROFISSIONAIS PÚBLICOS",
               "Nomes e cargos são pistas para confirmação; não são garantia de vínculo atual.",
               "O LinkedIn não é raspado: os atalhos abaixo abrem buscas nativas, priorizando cargos em português.", ""]
    responsaveis = responsaveis or {}
    primeira_vaga_por_empresa = {}
    for vaga in vagas:
        primeira_vaga_por_empresa.setdefault(vaga.get("empresa", ""), vaga)
    for empresa, pessoas in responsaveis.items():
        vaga_ref = primeira_vaga_por_empresa.get(empresa, {})
        area_txt = "Design" if "Design" in vaga_ref.get("areas", []) and "Tecnologia" not in vaga_ref.get("areas", []) else "Tecnologia"
        linhas += ["-" * 78, f"EMPRESA: {empresa}"]
        if pessoas:
            for pessoa in pessoas:
                linhas.append(f"Possível responsável: {pessoa.get('nome') or 'Nome não confirmado'} — {pessoa.get('cargo') or 'Cargo não confirmado'}")
                if pessoa.get("email"):
                    linhas.append(f"E-mail profissional publicado próximo ao cargo: {pessoa['email']}")
                    texto_email = mensagem_abordagem(empresa, pessoa.get("cargo", "Liderança"), vaga_ref)
                    linhas.append("Abrir rascunho de e-mail: " + criar_link_mailto(pessoa["email"], empresa, vaga_ref.get("titulo", "Oportunidade"), texto_email))
                if pessoa.get("telefone"):
                    linhas.append(f"Telefone publicado próximo ao cargo: {pessoa['telefone']} — confirmar se é canal profissional direto")
                linhas.append(f"Fonte: {pessoa.get('fonte', '')}")
                linhas.append(f"Confiabilidade: {pessoa.get('tipo_fonte', 'Confirmar na fonte original')}")
        else:
            linhas.append("Nenhum responsável individual foi identificado nas fontes públicas consultadas.")
        linhas.append("Busca LinkedIn — pessoas (abrir e conferir manualmente): " + linkedin_people_search(empresa, area_txt))
        linhas.append("Busca LinkedIn — publicações (abrir e conferir manualmente): " + linkedin_posts_search(empresa, area_txt))
        cargo_abordagem = "RH / Recrutamento"
        linhas.append("Rascunho para RH: " + mensagem_abordagem(empresa, cargo_abordagem, vaga_ref))
        linhas.append("Rascunho para liderança técnica/design: " + mensagem_abordagem(empresa, "Liderança", vaga_ref))
        linhas.append("")

    linhas += ["=" * 78, "PESQUISAS DIRETAS (GOOGLE DORKS)",
               "Os links abaixo abrem a consulta no Google com filtro after: da janela escolhida.",
               "Os resultados automáticos acima são obtidos por motores com índice público (DuckDuckGo/Bing).", ""]
    for nome_busca, url_google, mecanismo in pesquisas:
        linhas += [f"[{nome_busca}]", f"Google: {url_google}", f"Coleta automática: {mecanismo}", ""]
    linhas += ["PESQUISAS MANUAIS NO LINKEDIN — TERMOS EM PORTUGUÊS E CARGOS", 
               "As buscas de Pessoas priorizam nomes de cargos; as buscas de Publicações incluem pedidos e contratação.", ""]
    for nome_busca, url_busca in linkedin_buscas_manuais():
        linhas += [f"[{nome_busca}]", url_busca, ""]
    linhas += [
        "ATALHOS MANUAIS:", "LinkedIn — posts: https://www.linkedin.com/search/results/content/",
        "LinkedIn — vagas: https://www.linkedin.com/jobs/",
        "X — busca recente: https://x.com/search?q=" + quote('("estamos contratando" OR "we are hiring" OR "vaga aberta") (tecnologia OR design)') + "&f=live",
        "Wellfound — vagas: https://wellfound.com/jobs",
        "Wellfound — tecnologia: https://wellfound.com/browse/tech-jobs", "",
        "FONTES E LIMITAÇÕES:",
        "GitHub: issues abertas dos repositórios comunitários configurados no script.",
        "Remotive: API pública de vagas remotas; confirme elegibilidade geográfica.",
        "Greenhouse, Lever e Ashby: quadros públicos consultados apenas quando encontrados nos resultados.",
        "LinkedIn: pesquisas por pessoas e publicações são links para uso manual na própria plataforma; não há coleta automática.",
        "X: somente resultados públicos indexados por mecanismos externos; nem tudo é indexado.",
        "Wellfound: tentativa de leitura do índice público + resultados indexados; recursos podem exigir login.",
        "Sites próprios: resultados de páginas públicas de carreira/trabalhe conosco de empresas e consultorias.",
        "A busca não cobre toda a internet e não garante que toda vaga esteja ativa.",
        "", "TAXONOMIA DISPONÍVEL NO CÓDIGO — CATEGORIAS DE TECNOLOGIA:",
    ]
    for categoria, tags in TAGS_TECNOLOGIA.items():
        linhas.append(f"{categoria}: {', '.join(tags)}")
    linhas += ["", "TAXONOMIA DISPONÍVEL NO CÓDIGO — CATEGORIAS DE DESIGN:"]
    for categoria, tags in TAGS_DESIGN.items():
        linhas.append(f"{categoria}: {', '.join(tags)}")
    conteudo = "\n".join(linhas)

    # Tenta primeiro salvar ao lado do .py/.exe. Se a pasta não permitir escrita
    # (por exemplo, execução dentro de Program Files), usa Documentos como fallback.
    pastas_tentativa = [
        PASTA_SAIDA,
        os.path.join(os.path.expanduser("~"), "Documents", "Coletor_Vagas"),
        os.getcwd(),
    ]
    erros_escrita = []
    for pasta in dict.fromkeys(pastas_tentativa):
        try:
            os.makedirs(pasta, exist_ok=True)
            destino = os.path.join(pasta, nome)
            with open(destino, "w", encoding="utf-8", newline="\n") as arquivo:
                arquivo.write(conteudo)
                arquivo.flush()
                os.fsync(arquivo.fileno())
            return destino
        except OSError as erro:
            erros_escrita.append(f"{pasta}: {erro}")

    detalhes = " | ".join(erros_escrita)
    raise OSError(f"Não foi possível gravar o relatório TXT em nenhuma pasta. {detalhes}")


def deduplicar(vagas: list[dict], limite: datetime) -> list[dict]:
    unicas = {}
    for v in vagas:
        chave = v.get("url") or f"{v.get('empresa')}|{v.get('titulo')}".casefold()
        if not chave:
            continue
        anterior = unicas.get(chave)
        if not anterior:
            unicas[chave] = v
            continue
        # Mantém a versão com data conhecida e combina contatos/notas de fontes diferentes.
        if not anterior.get("publicada") and v.get("publicada"):
            principal, secundaria = v, anterior
            unicas[chave] = principal
        else:
            principal, secundaria = anterior, v
        for campo in ("emails", "telefones", "contatos", "notas", "tags"):
            principal[campo] = list(dict.fromkeys(principal.get(campo, []) + secundaria.get(campo, [])))
        if principal.get("empresa") == "Não identificada no anúncio" and secundaria.get("empresa") != "Não identificada no anúncio":
            principal["empresa"] = secundaria["empresa"]
    resultado = list(unicas.values())
    resultado.sort(key=lambda v: data_utc(v.get("publicada")) or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    return resultado[:MAX_VAGAS]


def main() -> None:
    limite = datetime.now(timezone.utc) - timedelta(days=DIAS_MAXIMOS)
    sessao = criar_sessao()
    erros_coleta: list[str] = []

    def executar_etapa(nome: str, funcao, padrao, *args):
        """Executa uma fonte isoladamente para que uma falha não impeça o TXT."""
        try:
            return funcao(*args)
        except KeyboardInterrupt:
            raise
        except Exception as erro:
            mensagem = f"{nome}: {type(erro).__name__}: {erro}"
            erros_coleta.append(mensagem)
            print(f"[AVISO] {mensagem}")
            traceback.print_exc()
            return padrao

    print("=" * 62)
    print("COLETOR DE OPORTUNIDADES E PROSPECÇÃO — TECNOLOGIA, IA E DESIGN")
    print(f"Janela: últimos {DIAS_MAXIMOS} dias | execução única | sem banco de dados")
    print(f"Pasta de saída preferencial: {PASTA_SAIDA}")
    print("=" * 62)

    vagas: list[dict] = []
    vagas.extend(executar_etapa("GitHub", buscar_github, [], sessao, limite))
    vagas.extend(executar_etapa("Remotive", buscar_remotive, [], sessao, limite))

    vagas_busca, pesquisas = executar_etapa(
        "Buscas públicas", executar_buscas_publicas, ([], []), sessao, limite
    )
    vagas.extend(vagas_busca)

    vagas_ats = executar_etapa(
        "Quadros Greenhouse/Lever/Ashby",
        consultar_quadros_encontrados,
        [],
        sessao,
        vagas_busca,
        limite,
    )
    vagas.extend(vagas_ats)

    vagas.extend(executar_etapa("Wellfound", buscar_wellfound_publico, [], sessao, limite))

    vagas = executar_etapa("Deduplicação", deduplicar, vagas, vagas, limite)

    responsaveis = {}
    if PROSPECTAR_RESPONSAVEIS and vagas:
        responsaveis = executar_etapa(
            "Prospecção de responsáveis", prospectar_responsaveis, {}, sessao, vagas
        )

    if ENRIQUECER_SITES:
        sites_vistos = set()
        for vaga in vagas:
            try:
                site = vaga.get("site") or ""
                host = urlparse(site).hostname if site else None
                if host and host not in sites_vistos and len(sites_vistos) < MAX_SITES_CONTATO:
                    print(f"[Contato institucional] {host}")
                    executar_etapa(f"Enriquecimento de {host}", enriquecer_site, None, sessao, vaga)
                    sites_vistos.add(host)
                    time.sleep(0.25)
            except Exception as erro:
                mensagem = f"Enriquecimento de site: {type(erro).__name__}: {erro}"
                erros_coleta.append(mensagem)
                print(f"[AVISO] {mensagem}")
                traceback.print_exc()

    # A geração do relatório acontece mesmo sem resultados ou com falhas parciais.
    caminho = salvar_txt(vagas, limite, pesquisas, responsaveis, erros_coleta)

    contagem = {}
    for vaga in vagas:
        origem = vaga["fonte"].split(" /")[0].split(" —")[0]
        contagem[origem] = contagem.get(origem, 0) + 1
    total_fones = sum(len(vaga.get("telefones", [])) for vaga in vagas)
    total_emails = sum(len(vaga.get("emails", [])) for vaga in vagas)
    total_pessoas = sum(len(pessoas) for pessoas in responsaveis.values())
    total_projetos = sum(str(v.get("tipo_oportunidade", "")).startswith("Projeto") for v in vagas)
    total_vagas = sum(v.get("tipo_oportunidade") == "Vaga / contratação" for v in vagas)

    print("\nExecução concluída.")
    print(
        f"Oportunidades: {len(vagas)} | Vagas: {total_vagas} | "
        f"Projetos/pedidos: {total_projetos} | Possíveis responsáveis: {total_pessoas} | "
        f"Telefones: {total_fones} | E-mails: {total_emails}"
    )
    if contagem:
        print("Por origem: " + " | ".join(f"{k}: {v}" for k, v in sorted(contagem.items())))
    if erros_coleta:
        print(f"Fontes/etapas com falha: {len(erros_coleta)} (detalhes registrados no TXT)")
    print(f"Arquivo TXT: {caminho}")
    print("\nImportante: resultados sem data confirmada precisam ser conferidos manualmente.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nExecução interrompida pelo usuário.")
        raise SystemExit(130)
    except Exception as erro:
        print(f"\nErro inesperado: {erro}")
        traceback.print_exc()
        try:
            input("\nOcorreu um erro. Pressione Enter para fechar...")
        except EOFError:
            pass
        raise SystemExit(1)
