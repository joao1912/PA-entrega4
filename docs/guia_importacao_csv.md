# AV 04 — Passo 1: Ingestão de CSV de calibração

Este pacote deve ser **copiado para a pasta raiz** da versão `PA-entrega3` do projeto Schulz. Ele **não substitui** as classes nem os bancos da AV 03.

## Executar pelo VS Code (terminal PowerShell na raiz do projeto)

```powershell
py 07_gerador_certificado.py exemplos/exemplo_importacao_av04.csv
```

O banco usado por padrão é `banco/schulz_calibracao_testes.db`. **Não execute o script `banco/criar_banco.py`**, pois ele apaga e recria o banco principal.

Exemplo esperado na primeira execução (se os exemplos ainda não tiverem sido importados):

```text
Importadas: 2
Já existentes: 0
Rejeitadas: 0
```

Na segunda execução, a importação é idempotente: `Importadas: 0` e `Já existentes: 2`.

## Escopo deste passo

- Lê **CSV tabular** delimitado por `;` ou `,`.
- Normaliza cabeçalhos, espaços, valores nulos e caracteres de controle.
- Aceita números com vírgula decimal e datas no formato brasileiro.
- Valida os campos obrigatórios e regras existentes da classe `Medicao`.
- Reutiliza técnicos/equipamentos existentes sem atualizar seus dados cadastrais.
- Grava no SQLite usando transações e parâmetros SQL; linhas inválidas são rejeitadas.
- Evita inserir novamente o mesmo ensaio de demonstração.

**Não implementado neste passo:** leitura direta dos relatórios brutos CALYPSO, leitura de XLSX, geração de certificados, interface gráfica e executável Windows. Serão etapas seguintes da AV 04.

**Nota metrológica:** a planilha de exemplo contém **dados inteiramente fictícios**. O valor de incerteza é somente um campo de demonstração fornecido pelo arquivo; o script não calcula nem valida a incerteza metrológica. A regra `CONFORME`/`NAO_CONFORME` é herdada da AV 03 e considera a média dentro dos limites de tolerância. Não utilize o resultado como certificado real sem validação técnica.

**Sobre o arquivo CALYPSO previamente fornecido:** o relatório `Registro MMC` apresenta tipicamente uma coluna `Actual` por característica; o banco atual exige **duas** leituras (`medida_1` e `medida_2`). Não preenchemos uma segunda leitura fictícia. Será preciso alinhar o modelo de ingestão e o banco à quantidade real de medições antes de importar o relatório automaticamente.
