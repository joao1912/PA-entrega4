# ============================================================
# PROJETO APLICADO I - UNISENAI / SCHULZ S.A.
# AV 04 - Leitor de planilhas Excel da Schulz
# Arquivo: 10_leitor_excel.py
# ============================================================
# Módulo de compatibilidade - importa funções organizadas de src/
# ============================================================

from src.excel_reader import reparar_excel, ler_excel, exportar_csv

__all__ = ['reparar_excel', 'ler_excel', 'exportar_csv']


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    
    parser = argparse.ArgumentParser(description='Leitor Excel Schulz')
    parser.add_argument('arquivo', type=Path)
    parser.add_argument('--saida', type=Path, help='Exportar CSV para revisão')
    args = parser.parse_args()
    
    dados, medicoes = ler_excel(args.arquivo)
    for campo, valor in dados.items():
        print(f'{campo}: {valor}')
    print(f'Medicoes encontradas: {len(medicoes)}')
    
    if args.saida:
        print('Informe os dados confirmados pelo responsável. Não invente valores.')
        matricula = input('Matrícula: ').strip()
        setor = input('Setor: ').strip()
        cargo = input('Perfil (Metrologista, Signatario Autorizado, Administrador): ').strip()
        os = input('Ordem de serviço: ').strip()
        u = input('Incerteza expandida comum a todos os parâmetros, em mm (confirmada): ').strip()
        print('Exportadas:', exportar_csv(args.arquivo, args.saida,
              matricula=matricula, setor=setor, cargo_perfil=cargo,
              ordem_servico=os, incerteza_mm=u))
