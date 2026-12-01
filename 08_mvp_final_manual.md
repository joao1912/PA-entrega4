# Sistema de Calibração Schulz - Documentação Final MVP

**Projeto Aplicado I - UniSENAI / Schulz S.A.**  
**Entrega AV04 - MVP Final e Executável**

**Equipe**: Gabriel Medeiros, Eduarda Bento Rocha, Vitória Luiza Pacheco, João Pedro Silva Teixeira  
**Data**: 30/11/2026

---

## 1. VISÃO GERAL DO SISTEMA

### 1.1 Objetivo

O Sistema de Calibração Schulz foi desenvolvido para automatizar o processo de registro, validação e certificação de calibrações realizadas no laboratório de metrologia da Schulz S.A., eliminando processos manuais e reduzindo erros operacionais.

### 1.2 Funcionalidades Principais

- ✅ **Importação Automatizada**: Leitura de planilhas CSV e Excel com validação
- ✅ **Validação Metrológica**: Cálculo automático de conformidade
- ✅ **Geração de Certificados**: PDFs profissionais no padrão Schulz
- ✅ **Banco de Dados**: Histórico completo de calibrações
- ✅ **Interface Amigável**: Sistema gráfico para técnicos

### 1.3 Tecnologias Utilizadas

- **Linguagem**: Python 3.12
- **Interface**: Tkinter
- **Banco de Dados**: SQLite3
- **Geração PDF**: ReportLab
- **Leitura Excel**: openpyxl
- **Empacotamento**: PyInstaller

---

## 2. ARQUITETURA DO SISTEMA

### 2.1 Diagrama de Arquitetura

```
┌─────────────────────────────────────────────────────────────────┐
│                        INTERFACE DO USUÁRIO                      │
│                     (Tkinter GUI - 09_interface.py)              │
└───────────────────────────┬─────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
┌──────────────┐    ┌──────────────┐   ┌──────────────┐
│  Importação  │    │  Consulta    │   │  Geração     │
│  CSV/Excel   │    │  Calibração  │   │  Certificado │
│              │    │              │   │   (PDF)      │
└──────┬───────┘    └──────┬───────┘   └──────┬───────┘
       │                   │                   │
       │         ┌─────────┴─────────┐        │
       │         │                   │        │
       ▼         ▼                   ▼        ▼
┌─────────────────────────────────────────────────┐
│          CAMADA DE NEGÓCIO (src/)               │
│  ┌────────────┐  ┌────────────┐  ┌──────────┐ │
│  │ csv_etl.py │  │certificate │  │excel_    │ │
│  │            │  │    .py     │  │reader.py │ │
│  └────────────┘  └────────────┘  └──────────┘ │
└───────────────────────┬─────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────┐
│          CAMADA DE DADOS (src/models.py)        │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐     │
│  │ Tecnico  │  │Equipa-   │  │ Medicao  │     │
│  │          │  │mento     │  │          │     │
│  └──────────┘  └──────────┘  └──────────┘     │
│  ┌──────────────────────────────────────┐     │
│  │      BancoDados (SQLite CRUD)        │     │
│  └──────────────────────────────────────┘     │
└───────────────────────┬─────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────┐
│         BANCO DE DADOS SQLite                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐     │
│  │ tecnicos │  │equipamen-│  │ medicoes │     │
│  │          │  │  tos     │  │          │     │
│  └──────────┘  └──────────┘  └──────────┘     │
└─────────────────────────────────────────────────┘
```

### 2.2 Estrutura de Módulos

#### **Módulos Principais (src/)**

| Módulo | Responsabilidade | Classes/Funções Principais |
|--------|------------------|---------------------------|
| `models.py` | Entidades de negócio e persistência | Tecnico, Equipamento, Medicao, BancoDados |
| `csv_etl.py` | Importação e validação de CSV | importar_csv(), preparar_medicao() |
| `excel_reader.py` | Leitura de planilhas Excel | ler_excel(), exportar_csv() |
| `certificate.py` | Consulta e geração de PDF | consultar_calibracao(), gerar_pdf_demonstrativo() |
| `gui.py` | Interface alternativa | criar_janela(), callbacks |

#### **Arquivos de Interface (Raiz)**

| Arquivo | Descrição |
|---------|-----------|
| `04_classes.py` | Wrapper para src.models |
| `07_gerador_certificado.py` | CLI para importação e certificados |
| `09_interface.py` | Interface gráfica principal |
| `10_leitor_excel.py` | Wrapper para src.excel_reader |

### 2.3 Fluxo de Dados

```
1. IMPORTAÇÃO
   Planilha (CSV/Excel) → Validação → ETL → SQLite

2. CONSULTA
   SQLite → JOIN (técnico + equipamento + medições) → Resultado

3. CERTIFICAÇÃO
   Consulta → Validação → Formatação → PDF
```

---

## 3. MANUAL DO USUÁRIO

### 3.1 Instalação

#### **Opção 1: Executável (Recomendado para Produção)**

1. Extrair o arquivo `Schulz_Calibracao.zip`
2. Executar `Schulz_Calibracao.exe` (Windows) ou `./Schulz_Calibracao` (Linux)
3. O sistema criará o banco automaticamente em `%LOCALAPPDATA%\Schulz\`

#### **Opção 2: Código-fonte (Desenvolvimento)**

```bash
# Clonar repositório
git clone [URL_DO_REPOSITORIO]
cd PA-entrega3

# Instalar dependências
pip install -r requirements.txt

# Executar
python 09_interface.py
```

### 3.2 Interface Principal

A janela principal é dividida em três áreas: importação, consulta e barra de status.

![Janela principal do Schulz_Calibracao.exe no Windows](docs/screenshots/janela_principal.png)

*Figura: janela principal do executável em execução no Windows.*

#### **Componentes da Tela**

1. **Seção de Importação**
   - Botão "Importar planilha CSV ou Excel"
   - Suporta formatos: .csv, .xlsx, .xlsm

2. **Seção de Consulta**
   - Campo "Código TAG"
   - Campo "Ordem de serviço"
   - Botões: "Consultar calibração" e "Gerar certificado PDF"

3. **Barra de Status**
   - Exibe mensagens do sistema

### 3.3 Como Importar Dados

#### **Passo 1: Preparar Planilha**

**Formato CSV** (separado por `;` ou `,`):
```csv
matricula;nome_tecnico;setor;cargo_perfil;codigo_tag;denominacao;
fabricante;ordem_servico;data_medicao;temperatura_ambiente;
parametro_avaliado;valor_nominal;tolerancia_inferior;
tolerancia_superior;medida_1;medida_2;incerteza_expandida_u
```

**Formato Excel** (aba "Registro"):
- Células específicas para dados gerais (técnico, equipamento, data)
- Tabela de medições com parâmetros e valores

#### **Passo 2: Importar**

1. Clicar em "Importar planilha CSV ou Excel"
2. Selecionar arquivo
3. Para Excel: informar dados complementares quando solicitado
4. Aguardar resultado da importação

#### **Passo 3: Verificar Resultado**

```
Importadas: 5
Já existentes: 2
Rejeitadas: 0
```

- **Importadas**: Medições inseridas com sucesso
- **Já existentes**: Medições duplicadas (ignoradas)
- **Rejeitadas**: Linhas com erros de validação

### 3.4 Como Consultar Calibração

1. Inserir **Código TAG** do equipamento (ex: `TAG-001`)
2. Inserir **Ordem de serviço** (ex: `OS-2026-001`)
3. Clicar em **"Consultar calibração"**
4. Sistema exibe:
   - Número de medições encontradas
   - Resultado geral: **APROVADO** ou **REPROVADO**

### 3.5 Como Gerar Certificado

1. Preencher TAG e Ordem de serviço
2. Clicar em **"Gerar certificado PDF"**
3. Escolher local para salvar o arquivo
4. Aguardar geração

**O certificado incluirá**:
- Dados do equipamento e técnico
- Tabela de resultados (valor nominal, tolerâncias, medições, erros)
- Parecer preliminar (APROVADO/REPROVADO)
- Incerteza de medição
- Observações

### 3.6 Critério de Conformidade

```python
# Para cada medição
media = (medida_1 + medida_2) / 2
limite_inferior = nominal + tolerancia_inferior
limite_superior = nominal + tolerancia_superior

if limite_inferior <= media <= limite_superior:
    resultado = "CONFORME"
else:
    resultado = "NAO_CONFORME"

# Para o certificado
if todas_medicoes_conformes:
    parecer = "APROVADO"
else:
    parecer = "REPROVADO"
```

**Observação**: A incerteza expandida é registrada mas NÃO participa da decisão de conformidade no MVP.

---

## 4. MANUAL TÉCNICO

### 4.1 Estrutura do Banco de Dados

#### **Tabela: tecnicos**
```sql
CREATE TABLE tecnicos (
    id_tecnico INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    matricula TEXT NOT NULL UNIQUE,
    setor TEXT NOT NULL,
    cargo_perfil TEXT NOT NULL CHECK(cargo_perfil IN 
        ('Metrologista', 'Signatario Autorizado', 'Administrador'))
);
```

#### **Tabela: equipamentos**
```sql
CREATE TABLE equipamentos (
    id_equipamento INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo_tag TEXT NOT NULL UNIQUE,
    denominacao TEXT NOT NULL,
    fabricante TEXT NOT NULL,
    modelo TEXT,
    numero_serie TEXT,
    setor_localizacao TEXT
);
```

#### **Tabela: medicoes**
```sql
CREATE TABLE medicoes (
    id_medicao INTEGER PRIMARY KEY AUTOINCREMENT,
    id_equipamento INTEGER NOT NULL,
    id_tecnico INTEGER NOT NULL,
    ordem_servico TEXT NOT NULL,
    data_medicao TEXT NOT NULL,
    temperatura_ambiente REAL NOT NULL,
    parametro_avaliado TEXT NOT NULL,
    valor_nominal REAL NOT NULL,
    tolerancia_superior REAL NOT NULL,
    tolerancia_inferior REAL NOT NULL,
    medida_1 REAL NOT NULL,
    medida_2 REAL NOT NULL,
    media_obtida REAL NOT NULL,
    desvio_calculado REAL NOT NULL,
    incerteza_expandida_u REAL NOT NULL,
    status_conformidade TEXT NOT NULL CHECK(status_conformidade IN 
        ('CONFORME', 'NAO_CONFORME')),
    FOREIGN KEY (id_equipamento) REFERENCES equipamentos(id_equipamento),
    FOREIGN KEY (id_tecnico) REFERENCES tecnicos(id_tecnico)
);
```

### 4.2 Classes de Negócio

#### **Classe Tecnico**
```python
class Tecnico:
    def __init__(self, nome, matricula, setor, cargo_perfil, id_tecnico=None)
    # Validações:
    # - Campos obrigatórios não vazios
    # - Matrícula em maiúsculas
```

#### **Classe Equipamento**
```python
class Equipamento:
    def __init__(self, codigo_tag, nome, fabricante, modelo=None, 
                 numero_serie=None, setor_localizacao=None, id_equipamento=None)
    # Validações:
    # - Campos obrigatórios: codigo_tag, nome, fabricante
    # - Código TAG em maiúsculas
```

#### **Classe Medicao**
```python
class Medicao:
    def __init__(self, nominal, medida_1, medida_2, 
                 tolerancia_inferior, tolerancia_superior, ...)
    
    def calcular_media(self) -> float
    def calcular_desvio(self) -> float
    def calcular_desvio_padrao(self) -> float
    def validar_conformidade(self) -> str  # "CONFORME" ou "NAO_CONFORME"
    
    # Validações:
    # - Valores numéricos finitos
    # - tolerancia_inferior <= tolerancia_superior
```

#### **Classe BancoDados**
```python
class BancoDados:
    # CRUD completo para técnicos, equipamentos e medições
    # Métodos: listar, cadastrar, atualizar, excluir
    # Tratamento de erros de integridade
```

### 4.3 Módulos de ETL

#### **csv_etl.py - Importação CSV**

**Funções principais**:
- `limpar_texto()`: Remove caracteres inválidos
- `normalizar_cabecalho()`: Padroniza nomes de colunas
- `converter_numero()`: Aceita formatos BR e US
- `converter_data()`: Múltiplos formatos aceitos
- `preparar_medicao()`: Valida linha completa
- `carregar_csv()`: Detecta encoding e delimitador
- `importar_csv()`: ETL completo com transações

**Validações aplicadas**:
- Campos obrigatórios presentes
- Tipos de dados corretos
- Valores numéricos finitos
- Cargo válido (Metrologista, Signatario Autorizado, Administrador)
- Incerteza não negativa
- Detecção de duplicatas

#### **excel_reader.py - Leitura Excel**

**Funções principais**:
- `reparar_excel()`: Corrige namespaces XML corrompidos
- `ler_excel()`: Extrai dados da aba "Registro"
- `exportar_csv()`: Converte Excel para CSV padronizado

**Células mapeadas**:
- C18: codigo_tag
- C20: denominacao
- C24: fabricante
- C9: nome_tecnico
- C5: data_medicao
- H5: temperatura_ambiente
- Tabela: parâmetros e medições

### 4.4 Geração de Certificados

#### **certificate.py - Consulta e PDF**

**Função consultar_calibracao()**:
```python
def consultar_calibracao(caminho_banco, codigo_tag, ordem_servico, data_medicao=None):
    # 1. Consulta com JOIN de 3 tabelas
    # 2. Validação de consistência dos dados
    # 3. Recálculo de média, desvio e conformidade
    # 4. Retorna dicionário estruturado
```

**Função gerar_pdf_demonstrativo()**:
```python
def gerar_pdf_demonstrativo(calibracao, destino, sobrescrever=False, 
                            dados_certificado=None, pasta_projeto=None):
    # 1. Configuração de estilos ReportLab
    # 2. Montagem de estrutura (cabeçalho, seções, tabelas)
    # 3. Geração de PDF A4
    # 4. Inclui logo e formatação Schulz
```

**Layout do certificado**:
- Cabeçalho com logo Schulz
- Número do certificado e data
- Seção 1: Descrição do instrumento
- Seção 2: Padrão utilizado
- Seção 3: Procedimento de calibração
- Seção 4: Resultados em tabela (6 colunas)
- Seção 5: Incerteza de medição
- Seção 6: Observações
- Assinatura (campo reservado)
- Notas de rodapé

### 4.5 Interface Gráfica

#### **09_interface.py - GUI Principal**

**Componentes Tkinter**:
- Frame principal com estilo "Card"
- Botões estilizados (Principal e Secundário)
- Campos de entrada (Entry)
- Diálogos (filedialog, messagebox, simpledialog)
- Barra de status

**Funções callback**:
- `importar_planilha()`: Gerencia importação CSV/Excel
- `consultar_medicoes()`: Exibe resultado de consulta
- `gerar_certificado()`: Gera PDF com diálogo de salvamento

**Estilo visual**:
- Cores: Azul Schulz (#123C65), Branco, Cinza claro
- Fonte: Segoe UI
- Layout responsivo

---

## 5. GUIA DE GERAÇÃO DO EXECUTÁVEL

### 5.0 Importante: o executável deve ser gerado no Windows

O entregável é `Schulz_Calibracao.exe` para Windows. O PyInstaller **não faz
compilação cruzada**: para obter um `.exe` é necessário rodar o build **em uma
máquina Windows**. Um build feito em Linux gera um binário Linux (ELF), que não
roda no Windows.

No Windows, o `tkinter` já acompanha o instalador oficial do Python
(python.org), então a interface gráfica funciona sem instalação extra. Em Linux,
é necessário o pacote do sistema `python3-tk` para rodar/empacotar a interface.

### 5.1 Pré-requisitos (no Windows)

```bash
python -m pip install -r requirements.txt
```

Isso instala: `reportlab==5.0.1`, `pyinstaller==6.22.3` e `openpyxl`.

### 5.2 Comando de Build

```bash
pyinstaller --clean -y Schulz_Calibracao.spec
```

### 5.3 Arquivo .spec

```python
datas = [
    ('assets', 'assets'),
    ('exemplos/dados_certificado_exemplo.json', 'exemplos'),
    ('banco/schulz_calibracao.db', 'banco')
]

hiddenimports = [
    'src', 'src.models', 'src.csv_etl', 'src.certificate',
    'src.excel_reader', 'src.gui',
    'openpyxl', 'openpyxl.cell', 'openpyxl.cell._writer'
]

# Entrada: main.py  |  console=False (GUI)  |  name='Schulz_Calibracao'
```

### 5.4 Resultado (no Windows)

```
dist/Schulz_Calibracao/
├── Schulz_Calibracao.exe      (executável Windows)
└── _internal/                 (dependências e recursos empacotados)
```

### 5.5 Evidência de Build

Capturar, após o build no Windows:
1. O log final do PyInstaller com "Build complete!".
2. A janela da aplicação aberta.
3. Um certificado PDF gerado pelo executável (um APROVADO e um REPROVADO).

Guardar esses arquivos na pasta de evidências que vai no ZIP de entrega.

### 5.6 Distribuição e primeiro uso

- Distribuir a pasta completa `dist/Schulz_Calibracao/` (ou compactada em `.zip`).
- No primeiro uso, o banco persistente é criado em
  `%LOCALAPPDATA%\Schulz\schulz_calibracao.db` a partir do banco empacotado.

---

## 6. PLANO DE TESTES

### 6.1 Natureza dos testes

Os arquivos em `testes/` são **scripts de verificação executáveis** (não usam
framework de `assert`). Cada script cria objetos, executa uma operação no banco
de testes e imprime o resultado para conferência visual. São executados com:

```bash
python -m testes.<nome_do_teste>
```

Rodam sobre `banco/schulz_calibracao_testes.db`, sem afetar o banco principal.

### 6.2 Execução e resultado observado

Todos os 17 scripts foram executados e terminaram **sem erro** (código de saída 0)
após a correção de dois scripts de equipamento que ainda usavam o parâmetro
antigo `denominacao` no construtor (o construtor atual usa `nome`).

| Script | Verifica | Resultado observado |
|--------|----------|---------------------|
| teste_classe_tecnico | Criação e validação de Tecnico | OK |
| teste_classe_equipamento | Criação e validação de Equipamento | OK |
| teste_classe_medicao | Média, desvio e conformidade | CONFORME e NAO_CONFORME corretos |
| teste_conexao_banco | Conexão e listagens | OK |
| teste_consulta_join | JOIN de 3 tabelas | OK |
| teste_cadastrar_tecnico | INSERT + UNIQUE | OK (rejeita matrícula repetida) |
| teste_cadastrar_equipamento | INSERT + UNIQUE | OK (rejeita TAG repetida) |
| teste_cadastrar_medicao | INSERT + cálculos | OK |
| teste_atualizar_tecnico | UPDATE | OK |
| teste_atualizar_equipamento | UPDATE | OK (corrigido) |
| teste_atualizar_medicao | UPDATE + recálculo | OK |
| teste_excluir_tecnico | DELETE + vínculo | OK |
| teste_excluir_equipamento | DELETE + vínculo | OK (corrigido) |
| teste_excluir_medicao | DELETE | OK |
| teste_importacao_csv_av04 | ETL de CSV | OK |
| teste_geracao_certificado | Consulta + PDF | OK |
| teste_layout_certificado_av04 | Elementos do PDF | OK |

### 6.3 Casos funcionais verificados nesta revisão

Executados manualmente via `07_gerador_certificado.py` sobre o banco de testes:

| # | Caso | Entrada | Resultado |
|---|------|---------|-----------|
| CF01 | Importação CSV | `exemplos/exemplo_importacao_av04.csv` | Importa/trata duplicatas sem rejeições |
| CF02 | Certificado APROVADO | TAG `500.008`, OS `OS-2026-8841` (3 medições conformes) | PDF com parecer **APROVADO** |
| CF03 | Certificado REPROVADO | TAG `TAG-AV04-001`, OS `OS-AV04-001` (contém medição não conforme) | PDF com parecer **REPROVADO** |
| CF04 | Conformidade na classe | nominal 6,075; medidas 6,078/6,080; tol ±0,010 | CONFORME |
| CF05 | Não conformidade na classe | nominal 6,075; medidas 6,090/6,092; tol ±0,010 | NAO_CONFORME |

### 6.4 Roteiro de teste do executável (Windows)

O executável fica em `dist/Schulz_Calibracao/Schulz_Calibracao.exe` (na entrega:
`02_executavel_e_resultados/Schulz_Calibracao/`). Ele depende da pasta `_internal/`
ao lado dele; para mover o programa, leve a pasta `Schulz_Calibracao` inteira.
Os dados importados ficam em `%LOCALAPPDATA%\Schulz\schulz_calibracao.db`.

| # | Teste | Passos na janela | Resultado esperado |
|---|-------|------------------|--------------------|
| T1 | Certificado APROVADO | TAG `500.008`, OS `OS-2026-8841` → Consultar calibração → Gerar certificado PDF | 3 medições, resultado **APROVADO**, PDF gerado |
| T2 | Importar CSV | Importar planilha → `exemplos/exemplo_importacao_av04.csv` | Importadas 2, Rejeitadas 0. Repetir: Já existentes 2 |
| T3 | Certificado REPROVADO | TAG `TAG-AV04-001`, OS `OS-AV04-001` → Consultar → Gerar PDF | 2 medições, resultado **REPROVADO**, PDF gerado |
| T4 | Importar Excel | Importar planilha → `exemplos/Planilha do Software com a Calibração do Dispositivo (3).xlsx` → OK (TAG 703.1208, 14 medições) → informar matrícula `TEST-XLSX-01`, setor `Metrologia`, perfil `Metrologista`, OS `OS-XLSX-001`, incerteza `0,002` → Sim | Importadas 14, Rejeitadas 0 |
| T5 | Certificado do Excel | TAG `703.1208`, OS `OS-XLSX-001` → Consultar → Gerar PDF | 14 medições, resultado **REPROVADO** |

Verificado no Windows nesta revisão: geração do `.exe` (log com "Build complete!"),
abertura da janela sem erro de dependência, os 17 scripts de `testes/`, e os
fluxos T1 a T5 executados pelo mesmo código da interface (módulos `src/`),
com os PDFs salvos em `resultados_testes/`.

---

## 7. CONCLUSÕES

### 7.1 Objetivos Alcançados

✅ **Importação Automatizada**: leitura de CSV e Excel com saneamento e validação  
✅ **Validação Metrológica**: conformidade calculada automaticamente conforme as regras  
✅ **Geração de Certificados**: PDF no layout Schulz com parecer APROVADO/REPROVADO  
✅ **Banco de Dados**: histórico com integridade referencial (SQLite)  
✅ **Interface Gráfica**: implementada em Tkinter (`09_interface.py`)  
✅ **Executável Standalone**: `Schulz_Calibracao.exe` gerado no Windows via
   `Schulz_Calibracao.spec` (ver seção 5)  

### 7.2 Melhorias Implementadas

1. **Organização Modular**: Código estruturado em módulos src/
2. **Validação Robusta**: ETL com tratamento completo de erros
3. **Reparação de Excel**: Correção automática de arquivos corrompidos
4. **Detecção de Duplicatas**: Evita reimportação acidental
5. **Layout Profissional**: Certificado com identidade visual Schulz

### 7.3 Requisitos Atendidos

| Requisito | Status | Evidência |
|-----------|--------|-----------|
| Módulo de Ingestão (ETL) | ✅ | 07_gerador_certificado.py + src/csv_etl.py |
| Gerador de Certificados | ✅ | src/certificate.py (APROVADO/REPROVADO verificados) |
| Interface Operacional | ✅ | 09_interface.py |
| Executável (.exe Windows) | ✅ | dist/Schulz_Calibracao/Schulz_Calibracao.exe; log em resultados_testes/ |
| Documentação | ✅ | Este documento |
| Testes | ✅ | 17 scripts rodam sem erro; ver seção 6 |

### 7.4 Limitações Conhecidas

1. **Incerteza**: Registrada mas não calculada automaticamente
2. **Fator k**: Deve ser informado manualmente
3. **Assinatura Digital**: Não implementada (campo reservado no PDF)
4. **Validação de Padrões**: Certificado do padrão não verificado automaticamente
5. **Auditoria**: Log de alterações não implementado

### 7.5 Recomendações Futuras

1. **Implementar cálculo automático de incerteza** (GUM)
2. **Adicionar assinatura digital** nos certificados
3. **Integrar com sistema de gestão de padrões**
4. **Implementar controle de acesso** com autenticação
5. **Adicionar relatórios gerenciais** (dashboards)
6. **Implementar API REST** para integração com outros sistemas
7. **Adicionar exportação** para formatos adicionais (Excel, JSON)

### 7.6 Lições Aprendidas

1. **Validação de dados é crítica**: ETL robusto evita dados inconsistentes
2. **Modularização facilita manutenção**: código organizado é mais fácil de testar e evoluir
3. **Testar de verdade importa**: empacotar e rodar o executável revela dependências (ex.: tkinter) que não aparecem só lendo o código
4. **Interface simples é melhor**: foco na experiência do usuário técnico
5. **Documentação é parte do produto**: manual claro facilita adoção

### 7.7 Contribuições para a Schulz S.A.

- ✅ **Redução de tempo**: Importação automática vs. digitação manual
- ✅ **Redução de erros**: Validações impedem dados inconsistentes
- ✅ **Rastreabilidade**: Histórico completo no banco de dados
- ✅ **Profissionalismo**: Certificados padronizados e profissionais
- ✅ **Escalabilidade**: Sistema preparado para volume crescente

---

## 8. APÊNDICES

### A. Glossário

- **TAG**: Código único de identificação do equipamento
- **OS**: Ordem de Serviço
- **ETL**: Extract, Transform, Load (Extração, Transformação, Carga)
- **CRUD**: Create, Read, Update, Delete
- **MVP**: Minimum Viable Product (Produto Mínimo Viável)
- **GUM**: Guide to the Expression of Uncertainty in Measurement

### B. Referências

1. INMETRO - Vocabulário Internacional de Metrologia (VIM)
2. ISO/IEC 17025 - Requisitos gerais para competência de laboratórios
3. Python Documentation - https://docs.python.org/3/
4. ReportLab User Guide - https://www.reportlab.com/docs/reportlab-userguide.pdf
5. SQLite Documentation - https://www.sqlite.org/docs.html

### C. Contatos

**Equipe de Desenvolvimento**:
- Gabriel Medeiros
- Eduarda Bento Rocha
- Vitória Luiza Pacheco
- João Pedro Silva Teixeira

**Instituição**: UniSENAI  
**Empresa Parceira**: Schulz S.A.  
**Projeto**: Projeto Aplicado I  
**Data de Conclusão**: 30/11/2026

---

**Fim da Documentação**
