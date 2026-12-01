import csv
import math
import re
import sqlite3
import unicodedata
from contextlib import closing
from datetime import datetime
from pathlib import Path

from .models import Medicao

CAMPOS_OBRIGATORIOS = {
    "matricula", "nome_tecnico", "setor", "cargo_perfil",
    "codigo_tag", "denominacao", "ordem_servico", "data_medicao",
    "temperatura_ambiente", "parametro_avaliado", "valor_nominal",
    "tolerancia_inferior", "tolerancia_superior", "medida_1",
    "medida_2", "incerteza_expandida_u",
}

APELIDOS = {
    "tecnico": "nome_tecnico", "nome": "nome_tecnico",
    "codigo": "codigo_tag", "tag": "codigo_tag",
    "descricao": "denominacao", "fabricante_equipamento": "fabricante",
    "data_calibracao": "data_medicao", "os": "ordem_servico",
    "nominal": "valor_nominal", "parametro": "parametro_avaliado",
    "tolerancia_inf": "tolerancia_inferior",
    "tolerancia_sup": "tolerancia_superior", "m1": "medida_1",
    "m2": "medida_2", "incerteza": "incerteza_expandida_u",
}


def limpar_texto(valor):
    texto = "" if valor is None else str(valor)
    texto = re.sub(r"[\x00-\x1f\x7f]", " ", texto)
    texto = " ".join(texto.split()).strip()
    return "" if texto.lower() in {"nan", "null", "none", "n/a", "n/d", "-"} else texto


def normalizar_cabecalho(nome):
    texto = unicodedata.normalize("NFKD", limpar_texto(nome))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^a-z0-9]+", "_", texto.lower()).strip("_")
    return APELIDOS.get(texto, texto)


def converter_numero(valor, campo):
    texto = limpar_texto(valor).replace(" ", "")
    if not texto:
        raise ValueError(f"{campo}: número obrigatório ausente")
    
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    
    try:
        numero = float(texto)
    except ValueError as erro:
        raise ValueError(f"{campo}: valor numérico inválido ({valor!r})") from erro
    
    if not math.isfinite(numero):
        raise ValueError(f"{campo}: valor não finito")
    return numero


def converter_data(valor):
    texto = limpar_texto(valor)
    for formato in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(texto, formato).date().isoformat()
        except ValueError:
            continue
    raise ValueError("data_medicao: use AAAA-MM-DD ou DD/MM/AAAA")


def campo_obrigatorio(linha, nome):
    valor = limpar_texto(linha.get(nome))
    if not valor:
        raise ValueError(f"{nome}: campo obrigatório vazio")
    return valor


def preparar_medicao(linha):
    dados = {campo: campo_obrigatorio(linha, campo) for campo in CAMPOS_OBRIGATORIOS}
    
    cargo = unicodedata.normalize("NFKD", dados["cargo_perfil"])
    cargo = "".join(c for c in cargo if not unicodedata.combining(c)).lower()
    cargos = {
        "metrologista": "Metrologista",
        "signatario autorizado": "Signatario Autorizado",
        "administrador": "Administrador",
    }
    if cargo not in cargos:
        raise ValueError("cargo_perfil: use Metrologista, Signatario Autorizado ou Administrador")
    dados["cargo_perfil"] = cargos[cargo]
    dados["data_medicao"] = converter_data(dados["data_medicao"])
    
    numeros = {nome: converter_numero(dados[nome], nome) for nome in (
        "temperatura_ambiente", "valor_nominal", "tolerancia_inferior",
        "tolerancia_superior", "medida_1", "medida_2", "incerteza_expandida_u"
    )}
    
    if numeros["incerteza_expandida_u"] < 0:
        raise ValueError("incerteza_expandida_u não pode ser negativa")
    
    medicao = Medicao(
        nominal=numeros["valor_nominal"], 
        medida_1=numeros["medida_1"],
        medida_2=numeros["medida_2"],
        tolerancia_inferior=numeros["tolerancia_inferior"],
        tolerancia_superior=numeros["tolerancia_superior"],
    )
    return dados, numeros, medicao


def carregar_csv(caminho):
    bruto = Path(caminho).read_bytes()
    try:
        texto = bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = bruto.decode("cp1252")
    
    primeira = next((linha for linha in texto.splitlines() if linha.strip()), "")
    delimitador = ";" if primeira.count(";") >= primeira.count(",") else ","
    leitor = csv.DictReader(texto.splitlines(), delimiter=delimitador)
    
    if not leitor.fieldnames:
        raise ValueError("O CSV não possui cabeçalho")
    
    cabecalhos = [normalizar_cabecalho(n) for n in leitor.fieldnames]
    if len(cabecalhos) != len(set(cabecalhos)):
        raise ValueError("Há colunas com nomes duplicados após a padronização")
    
    faltantes = sorted(CAMPOS_OBRIGATORIOS - set(cabecalhos))
    if faltantes:
        raise ValueError("Colunas obrigatórias ausentes: " + ", ".join(faltantes))
    
    for numero_linha, valores in enumerate(leitor, start=2):
        if None in valores:
            yield numero_linha, None, "número de colunas maior que o cabeçalho"
            continue
        
        linha = dict(zip(cabecalhos, valores.values()))
        if not any(limpar_texto(v) for v in linha.values()):
            continue
        
        yield numero_linha, linha, None


def importar_csv(caminho_csv, caminho_banco):
    caminho_csv = Path(caminho_csv)
    caminho_banco = Path(caminho_banco)
    
    if not caminho_csv.is_file():
        raise FileNotFoundError(f"CSV não encontrado: {caminho_csv}")
    if not caminho_banco.is_file():
        raise FileNotFoundError(f"Banco SQLite não encontrado: {caminho_banco}")

    resumo = {"importadas": 0, "duplicadas": 0, "rejeitadas": 0, "erros": []}
    linhas = list(carregar_csv(caminho_csv))
    
    with closing(sqlite3.connect(caminho_banco)) as conexao, conexao:
        conexao.row_factory = sqlite3.Row
        conexao.execute("PRAGMA foreign_keys = ON")
        
        for numero_linha, linha, erro_csv in linhas:
            if erro_csv:
                resumo["rejeitadas"] += 1
                resumo["erros"].append(f"Linha {numero_linha}: {erro_csv}")
                continue
            
            try:
                dados, numeros, medicao = preparar_medicao(linha)
                conexao.execute("SAVEPOINT importacao_linha")
                
                conexao.execute("""
                    INSERT OR IGNORE INTO tecnicos (nome, matricula, setor, cargo_perfil)
                    VALUES (?, ?, ?, ?)
                """, (dados["nome_tecnico"], dados["matricula"],
                      dados["setor"], dados["cargo_perfil"]))
                
                id_tecnico = conexao.execute(
                    "SELECT id_tecnico FROM tecnicos WHERE matricula = ?",
                    (dados["matricula"],)
                ).fetchone()["id_tecnico"]
                
                conexao.execute("""
                    INSERT OR IGNORE INTO equipamentos
                    (codigo_tag, denominacao, fabricante, modelo, numero_serie, setor_localizacao)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (dados["codigo_tag"], dados["denominacao"],
                      limpar_texto(linha.get("fabricante")) or "Não consta",
                      limpar_texto(linha.get("modelo")) or None,
                      limpar_texto(linha.get("numero_serie")) or None,
                      limpar_texto(linha.get("setor_localizacao")) or None))
                
                id_equipamento = conexao.execute(
                    "SELECT id_equipamento FROM equipamentos WHERE codigo_tag = ?",
                    (dados["codigo_tag"],)
                ).fetchone()["id_equipamento"]

                anterior = conexao.execute("""
                    SELECT * FROM medicoes
                    WHERE id_equipamento=? AND ordem_servico=?
                      AND data_medicao=? AND parametro_avaliado=?
                """, (id_equipamento, dados["ordem_servico"],
                      dados["data_medicao"], dados["parametro_avaliado"])).fetchone()
                
                if anterior:
                    campos_comparar = {
                        "valor_nominal": medicao.nominal,
                        "tolerancia_inferior": medicao.tolerancia_inferior,
                        "tolerancia_superior": medicao.tolerancia_superior,
                        "medida_1": medicao.medida_1,
                        "medida_2": medicao.medida_2,
                        "incerteza_expandida_u": numeros["incerteza_expandida_u"],
                        "temperatura_ambiente": numeros["temperatura_ambiente"],
                    }
                    igual = (anterior["id_tecnico"] == id_tecnico and all(
                        math.isclose(anterior[c], v, rel_tol=0, abs_tol=1e-9)
                        for c, v in campos_comparar.items()
                    ))
                    if not igual:
                        raise ValueError("medição já existe com dados diferentes; revisão manual necessária")
                    resumo["duplicadas"] += 1
                else:
                    conexao.execute("""
                        INSERT INTO medicoes (
                            id_equipamento, id_tecnico, ordem_servico, data_medicao,
                            temperatura_ambiente, parametro_avaliado, valor_nominal,
                            tolerancia_superior, tolerancia_inferior, medida_1,
                            medida_2, media_obtida, desvio_calculado,
                            incerteza_expandida_u, status_conformidade
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        id_equipamento, id_tecnico, dados["ordem_servico"],
                        dados["data_medicao"], numeros["temperatura_ambiente"],
                        dados["parametro_avaliado"], medicao.nominal,
                        medicao.tolerancia_superior, medicao.tolerancia_inferior,
                        medicao.medida_1, medicao.medida_2, medicao.calcular_media(),
                        medicao.calcular_desvio(), numeros["incerteza_expandida_u"],
                        medicao.validar_conformidade()
                    ))
                    resumo["importadas"] += 1
                
                conexao.execute("RELEASE SAVEPOINT importacao_linha")
            except (ValueError, sqlite3.Error) as erro:
                if conexao.in_transaction:
                    try:
                        conexao.execute("ROLLBACK TO SAVEPOINT importacao_linha")
                        conexao.execute("RELEASE SAVEPOINT importacao_linha")
                    except sqlite3.OperationalError:
                        pass
                resumo["rejeitadas"] += 1
                resumo["erros"].append(f"Linha {numero_linha}: {erro}")
    
    return resumo
