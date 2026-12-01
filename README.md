# Sistema de Calibração Schulz - MVP Final (AV04)

Projeto Aplicado I - UniSENAI / Schulz S.A.  
Equipe: Gabriel Medeiros, Eduarda Bento Rocha, Vitória Luiza Pacheco, Joao Pedro Silva Teixeira

Sistema completo em Python com interface gráfica, importação de planilhas, geração de certificados PDF e executável standalone para o laboratório de metrologia da Schulz S.A.

## Funcionalidades

- ✅ Interface gráfica amigável para técnicos
- ✅ Importação automatizada de planilhas CSV e Excel
- ✅ Validação metrológica com regras de conformidade
- ✅ Geração de certificados de calibração em PDF
- ✅ Banco de dados SQLite com histórico completo
- ✅ Executável Windows sem dependências externas

## Estrutura do Projeto

```
src/                    Código-fonte organizado em módulos
  ├── models.py         Classes Tecnico, Equipamento, Medicao e BancoDados
  ├── csv_etl.py        Importação e saneamento de dados CSV
  ├── excel_reader.py   Leitura de planilhas Excel da Schulz
  ├── certificate.py    Consulta e geração de certificados PDF
  └── gui.py            Interface gráfica principal

main.py                 Ponto de entrada da aplicação GUI
cli.py                  Interface de linha de comando
05_main.py             Demonstração básica (compatibilidade)

banco/                  Bancos de dados SQLite
certificados/           PDFs gerados
exemplos/               Planilhas de exemplo
testes/                 Suite de testes automatizados
assets/                 Recursos (logo, etc)
```

## Como Usar

### Interface Gráfica

```bash
python main.py
```

### Linha de Comando

Importar CSV:
```bash
python cli.py exemplos/exemplo_importacao_av04.csv
```

Gerar certificado:
```bash
python cli.py --certificado --tag TAG-001 --os OS-001
```

### Demonstração Básica

```bash
python 05_main.py
```

## Instalação de Dependências

```bash
pip install -r requirements.txt
```

Dependências:
- reportlab (geração de PDF)
- openpyxl (leitura de Excel)
- pyinstaller (criação do executável)

## Gerar Executável

```bash
pyinstaller Schulz_Calibracao.spec
```

O executável estará em `dist/Schulz_Calibracao/`

## Testes

```bash
python -m testes.teste_classe_medicao
python -m testes.teste_cadastrar_medicao
```

## Notas Importantes

- O executável usa banco persistente em `%LOCALAPPDATA%\Schulz\`
- Durante desenvolvimento, usa `banco/schulz_calibracao_testes.db`
- Certificados são gerados em `certificados/`
- Planilhas de exemplo estão em `exemplos/`
