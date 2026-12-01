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

## Download do Executável (Windows)

O executável pronto está no repositório em
[`executavel/Schulz_Calibracao_executavel.zip`](https://github.com/joao1912/PA-entrega4/raw/main/executavel/Schulz_Calibracao_executavel.zip) (27 MB).

1. Baixe e extraia o ZIP.
2. Abra a pasta `Schulz_Calibracao` e execute `Schulz_Calibracao.exe`.
3. Mantenha a pasta `_internal` ao lado do `.exe`.

Os resultados dos testes (certificados APROVADO e REPROVADO, log do build e print da janela) estão em `evidencias/`.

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

O executável estará em `dist/Schulz_Calibracao/Schulz_Calibracao.exe`.
Ele precisa da pasta `_internal/` ao lado; distribua a pasta `Schulz_Calibracao` inteira.
Feche o programa antes de gerar o build de novo, senão o Windows bloqueia a limpeza de `dist/`.

### Testar o executável

| Teste | Entrada | Esperado |
|-------|---------|----------|
| APROVADO | TAG `500.008`, OS `OS-2026-8841` | 3 medições, APROVADO |
| Importar CSV | `exemplos/exemplo_importacao_av04.csv` | 2 importadas |
| REPROVADO | TAG `TAG-AV04-001`, OS `OS-AV04-001` | REPROVADO |
| Importar Excel | `exemplos/Planilha do Software com a Calibração do Dispositivo (3).xlsx` + matrícula `TEST-XLSX-01`, setor `Metrologia`, perfil `Metrologista`, OS `OS-XLSX-001`, incerteza `0,002` | 14 importadas |

Passo a passo completo: seção 6.4 de `08_mvp_final_manual.md`. Evidências em `evidencias/`.

## Testes

```bash
python -m testes.teste_classe_medicao
python -m testes.teste_cadastrar_medicao
```

Os testes devem ser executados como módulo (`python -m testes.<nome>`), na raiz do projeto.

## Notas Importantes

- O executável usa banco persistente em `%LOCALAPPDATA%\Schulz\`
- Durante desenvolvimento, usa `banco/schulz_calibracao_testes.db`
- Certificados são gerados em `certificados/`
- Planilhas de exemplo estão em `exemplos/`
