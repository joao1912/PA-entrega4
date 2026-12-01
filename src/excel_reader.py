from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from openpyxl import load_workbook
import math


def reparar_excel(caminho):
    saida = BytesIO()
    with ZipFile(caminho, 'r') as origem, ZipFile(saida, 'w') as destino:
        for item in origem.infolist():
            dados = origem.read(item.filename)
            if item.filename.endswith(('.xml', '.rels')):
                dados = dados.replace(
                    b'http://purl.oclc.org/ooxml/spreadsheetml/main',
                    b'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
                ).replace(
                    b'http://purl.oclc.org/ooxml/officeDocument/relationships',
                    b'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
                )
            destino.writestr(item, dados)
    saida.seek(0)
    return saida


def ler_excel(caminho):
    with reparar_excel(caminho) as arquivo:
        livro = load_workbook(arquivo, data_only=True, read_only=True)
        try:
            if 'Registro' not in livro.sheetnames:
                raise ValueError('A aba Registro não foi encontrada.')
            
            aba = livro['Registro']
            dados = {
                'codigo_tag': aba['C18'].value,
                'denominacao': aba['C20'].value,
                'fabricante': aba['C24'].value,
                'nome_tecnico': aba['C9'].value,
                'data_medicao': aba['C5'].value,
                'temperatura_ambiente': aba['H5'].value,
            }
            
            medicoes = []
            cabecalho = False
            for linha in aba.iter_rows(min_col=2, max_col=7, values_only=True):
                parametro, nominal, superior, inferior, m1, m2 = linha
                if not cabecalho:
                    cabecalho = str(parametro).strip().casefold() == 'parâmetro avaliado'
                    continue
                if parametro is None or not str(parametro).strip():
                    break
                if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
                           for v in (nominal, superior, inferior, m1, m2)):
                    raise ValueError(f'Valores inválidos ou ausentes: {parametro}')
                medicoes.append({
                    'parametro_avaliado': parametro,
                    'valor_nominal': nominal,
                    'tolerancia_superior': superior,
                    'tolerancia_inferior': inferior,
                    'medida_1': m1,
                    'medida_2': m2,
                })
            
            if not medicoes:
                raise ValueError('Nenhuma medição encontrada.')
            return dados, medicoes
        finally:
            livro.close()


def exportar_csv(caminho, destino, *, matricula, setor, cargo_perfil,
                 ordem_servico, incerteza_mm):
    import csv
    from datetime import date, datetime

    dados, medicoes = ler_excel(caminho)
    extras = dict(matricula=matricula, setor=setor, cargo_perfil=cargo_perfil,
                  ordem_servico=ordem_servico)
    
    for campo, valor in extras.items():
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f'{campo}: preenchimento obrigatório')
    
    if cargo_perfil not in ('Metrologista', 'Signatario Autorizado', 'Administrador'):
        raise ValueError('Perfil inválido')
    
    u = float(str(incerteza_mm).replace(',', '.'))
    if not math.isfinite(u) or u < 0:
        raise ValueError('Incerteza inválida')
    
    temperatura = float(str(dados['temperatura_ambiente']).replace('°C', '').replace('°', '').strip().replace(',', '.'))
    if not math.isfinite(temperatura):
        raise ValueError('Temperatura inválida')
    
    data = dados['data_medicao']
    if isinstance(data, datetime):
        data = data.date()
    if not isinstance(data, date):
        raise ValueError('Data inválida na planilha')
    dados['data_medicao'] = data.isoformat()
    dados['temperatura_ambiente'] = temperatura
    
    for campo in ('codigo_tag', 'denominacao', 'nome_tecnico'):
        if dados[campo] is None or not str(dados[campo]).strip():
            raise ValueError(f'{campo}: ausente na planilha')
    
    campos = ['matricula', 'nome_tecnico', 'setor', 'cargo_perfil',
              'codigo_tag', 'denominacao', 'fabricante', 'ordem_servico',
              'data_medicao', 'temperatura_ambiente', 'parametro_avaliado',
              'valor_nominal', 'tolerancia_inferior', 'tolerancia_superior',
              'medida_1', 'medida_2', 'incerteza_expandida_u']
    
    linhas = []
    for medicao in medicoes:
        linha = {**dados, **extras, **medicao, 'incerteza_expandida_u': u}
        linha['tolerancia_inferior'] = -abs(linha['tolerancia_inferior'])
        linha['tolerancia_superior'] = abs(linha['tolerancia_superior'])
        linhas.append(linha)
    
    with Path(destino).open('x', encoding='utf-8-sig', newline='') as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=campos, delimiter=';')
        escritor.writeheader()
        escritor.writerows(linhas)
    
    return len(linhas)
