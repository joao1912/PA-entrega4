"""Projeto Schulz — AV 04, passos 1 e 2: importação CSV e minuta PDF.

Importação de CSV (ETL):
    python 07_gerador_certificado.py exemplos/exemplo_importacao_av04.csv

Geração de certificado:
    python 07_gerador_certificado.py --certificado --tag TAG-AV04-001 --os OS-AV04-001

No desenvolvimento, o banco padrão é o de testes.
No executável, utiliza o banco persistente do usuário.
"""

import argparse
import json
import re
import sys
from pathlib import Path

from src import csv_etl, certificate
from src.models import BancoDados

PASTA_PROJETO = Path(__file__).resolve().parent

if getattr(sys, "frozen", False):
    banco = BancoDados()
    try:
        BANCO_TESTES = Path(banco.conexao.execute("PRAGMA database_list").fetchone()[2])
    finally:
        banco.fechar_conexao()
else:
    BANCO_TESTES = PASTA_PROJETO / "banco" / "schulz_calibracao_testes.db"


def nome_saida_padrao(calibracao):
    def seguro(parte):
        return re.sub(r"[^a-zA-Z0-9_-]+", "_", str(parte)).strip("_")[:60]
    return (PASTA_PROJETO / "certificados" /
            f"minuta_{seguro(calibracao['codigo_tag'])}_"
            f"{seguro(calibracao['ordem_servico'])}_"
            f"{seguro(calibracao['data_medicao'])}.pdf")


def importar_csv(caminho_csv, caminho_banco=BANCO_TESTES):
    """Wrapper de compatibilidade para csv_etl.importar_csv"""
    return csv_etl.importar_csv(caminho_csv, caminho_banco)


def consultar_calibracao(caminho_banco, codigo_tag, ordem_servico, data_medicao=None):
    """Wrapper de compatibilidade para certificate.consultar_calibracao"""
    return certificate.consultar_calibracao(caminho_banco, codigo_tag, ordem_servico, data_medicao)


def gerar_pdf_demonstrativo(calibracao, destino, sobrescrever=False, dados_certificado=None):
    """Wrapper de compatibilidade para certificate.gerar_pdf_demonstrativo"""
    return certificate.gerar_pdf_demonstrativo(
        calibracao, destino, sobrescrever, dados_certificado, PASTA_PROJETO
    )


def main():
    parser = argparse.ArgumentParser(
        description="AV 04 — Importar CSV ou gerar minuta demonstrativa em PDF"
    )
    parser.add_argument("arquivo", nargs="?", help="CSV tabular para importar (modo ETL)")
    parser.add_argument("--banco", default=str(BANCO_TESTES),
                        help="Caminho do SQLite (padrão: banco do ambiente atual)")
    parser.add_argument("--certificado", action="store_true",
                        help="Gera minuta demonstrativa (PDF) sem modificar o SQLite")
    parser.add_argument("--tag", help="Código TAG do equipamento")
    parser.add_argument("--os", dest="ordem_servico", help="Ordem de serviço")
    parser.add_argument("--data", help="Data da medição (AAAA-MM-DD ou DD/MM/AAAA)")
    parser.add_argument("--saida", help="Caminho do PDF; padrão: pasta certificados/")
    parser.add_argument("--dados-certificado",
                        help="Arquivo JSON opcional com dados do cabeçalho e seções da minuta")
    parser.add_argument("--sobrescrever", action="store_true",
                        help="Permite substituir PDF existente")
    args = parser.parse_args()

    try:
        if args.certificado:
            if args.arquivo:
                parser.error("Não informe um CSV junto com --certificado")
            if not args.tag or not args.ordem_servico:
                parser.error("Para --certificado, informe --tag e --os")
            
            calibracao = consultar_calibracao(
                args.banco, args.tag, args.ordem_servico, args.data
            )
            destino = Path(args.saida) if args.saida else nome_saida_padrao(calibracao)
            dados_pdf = None
            
            if args.dados_certificado:
                try:
                    dados_pdf = json.loads(
                        Path(args.dados_certificado).read_text(encoding="utf-8-sig")
                    )
                except json.JSONDecodeError as erro:
                    raise ValueError(f"JSON inválido: {erro}") from erro
            
            gerar_pdf_demonstrativo(calibracao, destino, args.sobrescrever, dados_pdf)
            print(f"PDF demonstrativo gerado: {destino}")
            print(f"Medições: {len(calibracao['medicoes'])}")
            print(f"Resultado preliminar: {calibracao['resultado_geral']}")
            print("ATENÇÃO: minuta acadêmica, não é certificado oficial.")
        else:
            if not args.arquivo:
                parser.error("Informe um CSV ou utilize --certificado --tag ... --os ...")
            if args.saida or args.sobrescrever or args.tag or args.ordem_servico or args.data or args.dados_certificado:
                parser.error("--tag, --os, --data, --saida, --dados-certificado e --sobrescrever exigem --certificado")
            
            resumo = importar_csv(args.arquivo, args.banco)
            print(f"Importadas: {resumo['importadas']}")
            print(f"Já existentes: {resumo['duplicadas']}")
            print(f"Rejeitadas: {resumo['rejeitadas']}")
            for erro in resumo["erros"]:
                print(" -", erro)
            if resumo["rejeitadas"]:
                parser.exit(1)
    except (ValueError, OSError, RuntimeError) as erro:
        parser.exit(1, f"ERRO: {erro}\n")


if __name__ == "__main__":
    main()
