import math
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from .models import Medicao
from .csv_etl import limpar_texto, converter_data


def consultar_calibracao(caminho_banco, codigo_tag, ordem_servico, data_medicao=None):
    caminho_banco = Path(caminho_banco)
    codigo_tag, ordem_servico = limpar_texto(codigo_tag), limpar_texto(ordem_servico)
    
    if not codigo_tag or not ordem_servico:
        raise ValueError("Informe TAG e ordem de serviço")
    if not caminho_banco.is_file():
        raise FileNotFoundError(f"Banco SQLite não encontrado: {caminho_banco}")
    if data_medicao:
        data_medicao = converter_data(data_medicao)

    consulta = """
        SELECT m.*, t.nome AS nome_tecnico, t.matricula, t.setor AS setor_tecnico,
               e.codigo_tag, e.denominacao, e.fabricante, e.modelo,
               e.numero_serie, e.setor_localizacao
        FROM medicoes AS m
        JOIN tecnicos AS t ON t.id_tecnico = m.id_tecnico
        JOIN equipamentos AS e ON e.id_equipamento = m.id_equipamento
        WHERE e.codigo_tag = ? AND m.ordem_servico = ?
    """
    parametros = [codigo_tag, ordem_servico]
    if data_medicao:
        consulta += " AND m.data_medicao = ?"
        parametros.append(data_medicao)
    consulta += " ORDER BY m.data_medicao, m.id_medicao"

    uri_leitura = "file:" + caminho_banco.resolve().as_posix() + "?mode=ro"
    with closing(sqlite3.connect(uri_leitura, uri=True)) as conexao:
        conexao.row_factory = sqlite3.Row
        registros = [dict(linha) for linha in conexao.execute(consulta, parametros)]

    if not registros:
        raise ValueError("Nenhuma medição encontrada para a TAG, OS e data informadas")
    
    datas = {linha["data_medicao"] for linha in registros}
    if len(datas) > 1:
        raise ValueError("Há calibrações em datas diferentes para essa TAG/OS; informe a data")

    resultados = []
    for linha in registros:
        medicao = Medicao(
            nominal=linha["valor_nominal"],
            medida_1=linha["medida_1"],
            medida_2=linha["medida_2"],
            tolerancia_inferior=linha["tolerancia_inferior"],
            tolerancia_superior=linha["tolerancia_superior"],
        )
        media = medicao.calcular_media()
        desvio = medicao.calcular_desvio()
        status_interno = medicao.validar_conformidade()
        numeros = [media, desvio, linha["incerteza_expandida_u"]]
        
        if not all(math.isfinite(v) for v in numeros) or linha["incerteza_expandida_u"] < 0:
            raise ValueError(f"Valores numéricos inválidos na medição {linha['id_medicao']}")
        
        if (not math.isclose(media, linha["media_obtida"], abs_tol=1e-7, rel_tol=0)
                or not math.isclose(desvio, linha["desvio_calculado"], abs_tol=1e-7, rel_tol=0)
                or status_interno != linha["status_conformidade"]):
            raise ValueError(
                f"Medição {linha['id_medicao']} inconsistente entre banco e cálculos. "
                "Revise antes de gerar a minuta."
            )
        
        linha["media_recalculada"] = media
        linha["desvio_recalculado"] = desvio
        linha["resultado_exibido"] = "APROVADO" if status_interno == "CONFORME" else "REPROVADO"
        resultados.append(linha)

    situacao = "REPROVADO" if any(r["resultado_exibido"] == "REPROVADO" for r in resultados) else "APROVADO"
    
    return {
        "codigo_tag": codigo_tag,
        "ordem_servico": ordem_servico,
        "data_medicao": datas.pop(),
        "equipamento": resultados[0],
        "tecnicos": sorted({r["nome_tecnico"] for r in resultados}),
        "medicoes": resultados,
        "resultado_geral": situacao,
    }


def gerar_pdf_demonstrativo(calibracao, destino, sobrescrever=False, dados_certificado=None, pasta_projeto=None):
    dados = {} if dados_certificado is None else dados_certificado
    if not isinstance(dados, dict):
        raise ValueError("dados_certificado deve ser um objeto/dicionário JSON")

    destino = Path(destino)
    if destino.exists() and not sobrescrever:
        raise FileExistsError(f"O PDF já existe: {destino}. Use sobrescrever=True para substituí-lo")
    destino.parent.mkdir(parents=True, exist_ok=True)

    AZUL = colors.HexColor("#153764")
    CINZA = colors.HexColor("#c9c9c9")
    PRETO = colors.HexColor("#191919")
    CINZA_CLARO = colors.HexColor("#f7f7f7")
    VERMELHO = colors.HexColor("#92242c")
    PENDENTE = "PENDENTE DE PREENCHIMENTO"
    W, H = A4
    MARGEM = 15 * mm
    LARGURA = W - 2 * MARGEM

    def campo(chave, padrao=PENDENTE):
        valor = dados.get(chave)
        if valor is None:
            return padrao
        if not isinstance(valor, (str, int, float)):
            raise ValueError(f"Campo de certificado inválido: {chave}")
        return str(valor).strip() or padrao

    def fmt(valor, decimais=4):
        return f"{float(valor):.{decimais}f}".replace(".", ",")

    def data_br(valor):
        try:
            return datetime.strptime(valor, "%Y-%m-%d").strftime("%d/%m/%Y")
        except (TypeError, ValueError):
            return str(valor)

    normal = ParagraphStyle("cert_corpo", fontName="Helvetica", fontSize=8.4,
                           leading=11.1, textColor=PRETO, spaceAfter=0)
    negrito = ParagraphStyle("cert_negrito", parent=normal, fontName="Helvetica-Bold")
    secao = ParagraphStyle("cert_secao", parent=negrito, fontSize=9.2, leading=12.5,
                          spaceBefore=8.0, spaceAfter=5)
    tabela_txt = ParagraphStyle("cert_tabela", parent=normal, alignment=TA_CENTER,
                                fontSize=7.0, leading=8.1)
    tabela_hdr = ParagraphStyle("cert_tabela_hdr", parent=tabela_txt, 
                               fontName="Helvetica-Bold", fontSize=7.3, leading=8.6)
    pequeno = ParagraphStyle("cert_pequeno", parent=normal, fontSize=7.0, leading=9.0)
    centro = ParagraphStyle("cert_centro", parent=normal, alignment=TA_CENTER)
    aviso = ParagraphStyle("cert_aviso", parent=negrito, fontSize=8.0, leading=10,
                          alignment=TA_CENTER, textColor=VERMELHO)

    def p(valor, estilo=normal):
        return Paragraph(escape(str(valor if valor is not None else PENDENTE)), estilo)

    def linha(rotulo, valor):
        return Paragraph(f"<b>{escape(rotulo)}</b> {escape(str(valor))}", normal)

    equipamento = calibracao["equipamento"]
    medicoes = calibracao["medicoes"]
    tecnicos = calibracao["tecnicos"]
    data_calibracao = data_br(calibracao["data_medicao"])

    doc = SimpleDocTemplate(
        str(destino), pagesize=A4,
        leftMargin=MARGEM, rightMargin=MARGEM,
        topMargin=38 * mm, bottomMargin=23 * mm,
        title="Minuta demonstrativa - Modelo Schulz - Calibração",
        author="Projeto Aplicado I - Modelo acadêmico",
        pageCompression=1,
    )

    if pasta_projeto:
        logo = Path(pasta_projeto) / "assets" / "logo_schulz_modelo.jpg"
    else:
        logo = Path(__file__).resolve().parent.parent / "assets" / "logo_schulz_modelo.jpg"

    def cabecalho_rodape(canvas, documento):
        canvas.saveState()
        canvas.setStrokeColor(AZUL)
        canvas.setLineWidth(2.5)
        canvas.line(15 * mm, H - 11.0 * mm, W - 15 * mm, H - 11.0 * mm)

        if logo.is_file():
            canvas.drawImage(str(logo), 19 * mm, H - 26 * mm, width=52 * mm, 
                           height=9.2 * mm, preserveAspectRatio=True, mask="auto")
        else:
            canvas.setFont("Helvetica-BoldOblique", 19)
            canvas.setFillColor(AZUL)
            canvas.drawString(19 * mm, H - 23 * mm, "SCHULZ")

        canvas.setFont("Helvetica", 19)
        canvas.setFillColor(AZUL)
        canvas.drawCentredString(130 * mm, H - 22.5 * mm, "Certificado de Calibração")
        canvas.setFillColor(CINZA)
        canvas.rect(15 * mm, H - 33 * mm, 180 * mm, 3.8 * mm, stroke=0, fill=1)

        canvas.setStrokeColor(colors.black)
        canvas.setLineWidth(0.5)
        canvas.line(15 * mm, 18.5 * mm, 195 * mm, 18.5 * mm)
        canvas.setFont("Helvetica", 7.0)
        canvas.setFillColor(PRETO)
        canvas.drawRightString(195 * mm, 14.0 * mm, f"Folha {documento.page:02d}")
        canvas.restoreState()

    itens = []
    identificacao = Table([
        [p("Certificado de Calibração nº  " + campo("numero_certificado", "RASCUNHO"), negrito),
         p("Data:  " + data_calibracao, negrito)],
    ], colWidths=[LARGURA * 0.70, LARGURA * 0.30])
    identificacao.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    itens.append(identificacao)
    itens.append(p("CERTIFICADO DE CALIBRAÇÃO", aviso))
    itens.append(Spacer(1, 7))
    itens.append(linha("Solicitante:", campo("solicitante")))

    itens.append(p("1. Descrição do instrumento calibrado", secao))
    itens.append(linha("Denominação:", equipamento["denominacao"]))
    itens.append(linha("Código:", equipamento["codigo_tag"]))
    itens.append(linha("Fabricante:", equipamento["fabricante"] or "Não consta"))

    itens.append(p("2. Padrão utilizado", secao))
    itens.append(p(campo("padrao_utilizado")))
    itens.append(p("Certificado do padrão: " + campo("certificado_padrao")))

    itens.append(p("3. Procedimento de calibração", secao))
    itens.append(p("Nr. do procedimento / revisão: " + campo("procedimento_revisao")))
    itens.append(Spacer(1, 3))
    itens.append(p(campo(
        "descricao_procedimento",
        "Resultados obtidos a partir da média de duas leituras cadastradas no banco SQLite. "
        "Procedimento metrológico e revisão ainda não validados."
    )))
    
    temperaturas = sorted({float(m["temperatura_ambiente"]) for m in medicoes})
    if len(temperaturas) == 1:
        temp = fmt(temperaturas[0], 1)
        itens.append(p(f"Temperatura ambiente registrada: {temp} °C "
                       "(condição de referência não verificada)."))
    else:
        itens.append(p("Temperaturas registradas: " +
                       f"{fmt(min(temperaturas), 1)} a {fmt(max(temperaturas), 1)} °C "
                       "(condições de referência não verificadas)."))

    itens.append(p("4. Resultados (mm)", secao))
    cabecalhos = ["Parâmetro avaliado", "Valor nominal", "Tol. +", "Tol. -", "Valor obtido", "Erro"]
    matriz = [[p(texto, tabela_hdr) for texto in cabecalhos]]
    for medicao in medicoes:
        matriz.append([
            p(medicao["parametro_avaliado"], tabela_txt),
            p(fmt(medicao["valor_nominal"]), tabela_txt),
            p(fmt(medicao["tolerancia_superior"]), tabela_txt),
            p(fmt(medicao["tolerancia_inferior"]), tabela_txt),
            p(fmt(medicao["media_recalculada"]), tabela_txt),
            p(fmt(medicao["desvio_recalculado"]), tabela_txt),
        ])
    
    largura_colunas = [67 * mm, 25 * mm, 20 * mm, 20 * mm, 25 * mm, 23 * mm]
    tabela = Table(matriz, colWidths=largura_colunas, repeatRows=1, hAlign="CENTER")
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), CINZA),
        ("GRID", (0, 0), (-1, -1), 0.65, PRETO),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 2.2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2),
    ]))
    itens.append(tabela)
    itens.append(Spacer(1, 4))

    resultado = calibracao["resultado_geral"]
    cor_parecer = colors.HexColor("#C6F6D5" if resultado == "APROVADO" else "#FED7D7")

    parecer = Table([[f"PARECER PRELIMINAR: INSTRUMENTO {resultado}"]], colWidths=[LARGURA])
    parecer.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), cor_parecer),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.black),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))

    itens.append(parecer)
    itens.append(Spacer(1, 4))
    itens.append(p(
        "Critério aplicado no MVP: todos os parâmetros devem atender aos limites "
        "(nominal + tolerâncias). A incerteza NÃO participa da decisão de conformidade.",
        pequeno,
    ))

    itens.append(p("5. Incerteza de medição", secao))
    incertezas = sorted({round(float(m["incerteza_expandida_u"]), 12) for m in medicoes})
    if len(incertezas) == 1:
        descricao_u = "U informada no SQLite: " + fmt(incertezas[0], 4) + " mm"
    else:
        descricao_u = (
            "U informada no SQLite varia por parâmetro: "
            + fmt(min(incertezas), 4) + " a " + fmt(max(incertezas), 4) + " mm"
        )
    itens.append(p(descricao_u + "   |   Fator de abrangência k: " + campo("fator_k", "NÃO INFORMADO")))
    itens.append(p("Incerteza registrada, mas não calculada nem validada pelo MVP.", pequeno))

    itens.append(p("6. Observações", secao))
    itens.append(p(campo(
        "observacoes",
        "Documento acadêmico demonstrativo. Conferir identificação do padrão, "
        "procedimento, abrangência e validação do responsável antes de qualquer uso oficial."
    )))
    itens.append(Spacer(1, 4))
    itens.append(linha("Técnico executante:", ", ".join(tecnicos)))
    itens.append(Spacer(1, 6))
    
    ass = Table([
        ["", "______________________________________"],
        ["", "Campo reservado para assinatura autorizada"],
        ["", "(não preenchido na minuta acadêmica)"],
    ], colWidths=[LARGURA * 0.53, LARGURA * 0.47])
    ass.setStyle(TableStyle([
        ("FONTNAME", (1, 0), (1, 0), "Helvetica"),
        ("FONTSIZE", (1, 0), (1, 0), 8),
        ("FONTSIZE", (1, 1), (1, -1), 7),
        ("ALIGN", (1, 0), (1, -1), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))
    itens.append(ass)
    itens.append(Spacer(1, 3))
    itens.append(p("Notas:", pequeno))
    itens.append(p(
        "* A incerteza expandida é apresentada conforme o banco e não substitui "
        "um orçamento metrológico validado. O fator k não foi inferido.", pequeno
    ))
    itens.append(p(
        "* Os resultados referem-se exclusivamente aos registros selecionados "
        "pela TAG, ordem de serviço e data; não são extensivos a outros instrumentos.", pequeno
    ))
    itens.append(p(
        "* Uso restrito ao Projeto Aplicado I. Reprodução acadêmica do layout "
        "fornecido pela equipe, sem assinatura oficial.", pequeno
    ))

    doc.build(itens, onFirstPage=cabecalho_rodape, onLaterPages=cabecalho_rodape)
    return destino
