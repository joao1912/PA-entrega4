#!/usr/bin/env python3
"""Interface de linha de comando para importação CSV e geração de certificados"""

import argparse
import json
import re
import sys
from pathlib import Path

from src import csv_etl, certificate

PASTA_PROJETO = Path(__file__).resolve().parent
BANCO_TESTES = PASTA_PROJETO / "banco" / "schulz_calibracao_testes.db"


def nome_saida_padrao(calibracao):
    def seguro(parte):
        return re.sub(r"[^a-zA-Z0-9_-]+", "_", str(parte)).strip("_")[:60]
    return (PASTA_PROJETO / "certificados" /
            f"minuta_{seguro(calibracao['codigo_tag'])}_"
            f"{seguro(calibracao['ordem_servico'])}_"
            f"{seguro(calibracao['data_medicao'])}.pdf")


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
            
            calibracao = certificate.consultar_calibracao(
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
            
            certificate.gerar_pdf_demonstrativo(
                calibracao, destino, args.sobrescrever, dados_pdf, PASTA_PROJETO
            )
            print(f"PDF demonstrativo gerado: {destino}")
            print(f"Medições: {len(calibracao['medicoes'])}")
            print(f"Resultado preliminar: {calibracao['resultado_geral']}")
            print("ATENÇÃO: minuta acadêmica, não é certificado oficial.")
        else:
            if not args.arquivo:
                parser.error("Informe um CSV ou utilize --certificado --tag ... --os ...")
            if args.saida or args.sobrescrever or args.tag or args.ordem_servico or args.data or args.dados_certificado:
                parser.error("--tag, --os, --data, --saida, --dados-certificado e --sobrescrever exigem --certificado")
            
            resumo = csv_etl.importar_csv(args.arquivo, args.banco)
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
