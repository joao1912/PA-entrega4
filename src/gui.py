import tkinter as tk
import json
import os
import sqlite3
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile
from pathlib import Path
from tkinter import ttk, filedialog, messagebox, simpledialog

from openpyxl.utils.exceptions import InvalidFileException

from . import excel_reader, csv_etl, certificate


PASTA_PROJETO = Path(__file__).resolve().parent.parent


def obter_banco_interface():
    if not getattr(sys, "frozen", False) and os.environ.get("SCHULZ_BANCO_TESTE"):
        return Path(os.environ["SCHULZ_BANCO_TESTE"]).resolve()
    
    if getattr(sys, "frozen", False):
        from .models import BancoDados
        banco = BancoDados()
        try:
            return Path(banco.conexao.execute("PRAGMA database_list").fetchone()[2])
        finally:
            banco.fechar_conexao()
    else:
        return PASTA_PROJETO / "banco" / "schulz_calibracao_testes.db"


def criar_janela(banco_interface):
    janela = tk.Tk()
    janela.title("Schulz - Sistema de Calibração")
    if not getattr(sys, "frozen", False):
        janela.title("Schulz - Sistema de Calibração (desenvolvimento/teste)")
    janela.geometry("760x650")
    janela.minsize(650, 600)
    janela.configure(bg="#F0F4F8")

    estilo = ttk.Style(janela)
    estilo.theme_use("clam")
    estilo.configure("TFrame", background="#F0F4F8")
    estilo.configure("Card.TFrame", background="#FFFFFF")
    estilo.configure("Card.TLabel", background="#FFFFFF", foreground="#18324F", font=("Segoe UI", 11))
    estilo.configure("Secao.TLabel", background="#FFFFFF", foreground="#123C65", font=("Segoe UI", 13, "bold"))
    estilo.configure("TEntry", padding=9, font=("Segoe UI", 11))
    estilo.configure("Principal.TButton", background="#123C65", foreground="#FFFFFF",
                    font=("Segoe UI", 10, "bold"), padding=(18, 11), borderwidth=0)
    estilo.map("Principal.TButton", background=[("active", "#1D5C8F"), ("pressed", "#0C2D4B")],
              foreground=[("active", "#FFFFFF")])
    estilo.configure("Secundario.TButton", background="#E6EDF4", foreground="#123C65",
                    font=("Segoe UI", 10), padding=(16, 10), borderwidth=0)
    estilo.map("Secundario.TButton", background=[("active", "#D1DEEB")])

    cabecalho = tk.Frame(janela, bg="#123C65", height=115)
    cabecalho.pack(fill="x")
    cabecalho.pack_propagate(False)
    tk.Label(cabecalho, text="SCHULZ | METROLOGIA", font=("Segoe UI", 21, "bold"),
            bg="#123C65", fg="#FFFFFF").pack(pady=(23, 5))
    tk.Label(cabecalho, text="Sistema de Gerenciamento de Calibrações",
            font=("Segoe UI", 11), bg="#123C65", fg="#DCE7F2").pack()

    painel = ttk.Frame(janela, style="Card.TFrame", padding=25)
    painel.pack(fill="both", expand=True, padx=35, pady=(20, 10))

    status_var = tk.StringVar(value="Sistema pronto para utilização.")

    def importar_planilha():
        caminho = filedialog.askopenfilename(
            title="Selecionar planilha de calibração",
            initialdir=str(PASTA_PROJETO / "exemplos"),
            filetypes=[
                ("Planilhas CSV e Excel", ("*.csv", "*.xlsx", "*.xlsm")),
                ("Arquivos CSV", "*.csv"),
                ("Arquivos Excel", ("*.xlsx", "*.xlsm"))
            ]
        )

        if not caminho:
            return

        try:
            extensao = Path(caminho).suffix.lower()
            if extensao == ".csv":
                resumo = csv_etl.importar_csv(caminho, banco_interface)
            elif extensao in (".xlsx", ".xlsm"):
                dados, medicoes = excel_reader.ler_excel(caminho)
                if not messagebox.askokcancel(
                    "Conferir planilha Excel",
                    f"TAG: {dados['codigo_tag']}\n"
                    f"Técnico: {dados['nome_tecnico']}\n"
                    f"Medições encontradas: {len(medicoes)}\n\n"
                    "Informe apenas dados complementares confirmados. "
                    "Dados fictícios devem ficar restritos a um banco de testes.",
                    parent=janela
                ):
                    return
                
                campos = (
                    ("matricula", "Matrícula do técnico:"),
                    ("setor", "Setor do técnico:"),
                    ("cargo_perfil", "Perfil (Metrologista, Signatario Autorizado ou Administrador):"),
                    ("ordem_servico", "Ordem de serviço:"),
                    ("incerteza_mm", "Incerteza expandida comum a todos os parâmetros, em mm:"),
                )
                extras = {}
                for chave, rotulo in campos:
                    valor = simpledialog.askstring("Dados complementares", rotulo, parent=janela)
                    if valor is None:
                        return
                    if not valor.strip():
                        raise ValueError(f"Campo obrigatório: {rotulo}")
                    extras[chave] = valor.strip()
                
                if not messagebox.askyesno(
                    "Confirmar importação",
                    "Confirma os dados complementares e que a incerteza informada "
                    "se aplica a todos os parâmetros?\n\n"
                    f"Banco de destino: {banco_interface}", parent=janela
                ):
                    return
                
                with TemporaryDirectory(prefix="schulz_excel_") as pasta:
                    csv_temporario = Path(pasta) / "importacao.csv"
                    excel_reader.exportar_csv(caminho, csv_temporario, **extras)
                    resumo = csv_etl.importar_csv(csv_temporario, banco_interface)
            else:
                raise ValueError("Formato não suportado. Selecione CSV, XLSX ou XLSM.")

            mensagem = (
                f"Importadas: {resumo['importadas']}\n"
                f"Já existentes: {resumo['duplicadas']}\n"
                f"Rejeitadas: {resumo['rejeitadas']}"
            )

            if resumo["rejeitadas"]:
                detalhes = "\n".join(resumo["erros"][:5])
                messagebox.showwarning("Importação com rejeições", mensagem + "\n\n" + detalhes)
                status_var.set("Importação concluída com rejeições.")
            else:
                messagebox.showinfo("Importação concluída", mensagem)
                status_var.set("Importação realizada com sucesso.")

        except (ValueError, OSError, sqlite3.Error, BadZipFile, InvalidFileException, KeyError, TypeError) as erro:
            messagebox.showerror("Erro na importação", str(erro))

    def consultar_medicoes():
        tag = campo_tag.get().strip().upper()
        ordem = campo_os.get().strip()

        if not tag or not ordem:
            messagebox.showwarning("Campos obrigatórios", "Informe a TAG e a ordem de serviço.")
            return

        try:
            resultado = certificate.consultar_calibracao(banco_interface, tag, ordem)
            mensagem = (
                f"TAG: {resultado['codigo_tag']}\n"
                f"Ordem de serviço: {resultado['ordem_servico']}\n"
                f"Medições: {len(resultado['medicoes'])}\n"
                f"Resultado geral: {resultado['resultado_geral']}"
            )
            messagebox.showinfo("Resultado da calibração", mensagem)
            status_var.set("Consulta realizada com sucesso.")
        except (ValueError, OSError, sqlite3.Error) as erro:
            messagebox.showerror("Erro na consulta", str(erro))

    def gerar_certificado():
        tag = campo_tag.get().strip().upper()
        ordem = campo_os.get().strip()

        if not tag or not ordem:
            messagebox.showwarning("Campos obrigatórios", "Informe a TAG e a ordem de serviço.")
            return

        try:
            calibracao = certificate.consultar_calibracao(banco_interface, tag, ordem)

            destino = filedialog.asksaveasfilename(
                title="Salvar certificado de calibração",
                initialdir=str(PASTA_PROJETO / "certificados"),
                initialfile="Certificado_Demonstrativo.pdf",
                defaultextension=".pdf",
                filetypes=[("Arquivos PDF", "*.pdf")]
            )

            if not destino:
                return

            if Path(destino).exists():
                confirmar = messagebox.askyesno("Arquivo existente", 
                                               "Deseja substituir o PDF existente?")
                if not confirmar:
                    return

            arquivo_json = PASTA_PROJETO / "exemplos" / "dados_certificado_exemplo.json"
            dados = json.loads(arquivo_json.read_text(encoding="utf-8-sig"))

            certificate.gerar_pdf_demonstrativo(
                calibracao,
                destino,
                sobrescrever=True,
                dados_certificado=dados,
                pasta_projeto=PASTA_PROJETO
            )

            messagebox.showinfo("Certificado gerado",
                              f"PDF demonstrativo gerado com sucesso!\n\n{destino}")
            status_var.set("Certificado PDF gerado com sucesso.")

        except (ValueError, OSError, sqlite3.Error, RuntimeError, json.JSONDecodeError) as erro:
            messagebox.showerror("Erro ao gerar certificado", str(erro))

    ttk.Label(painel, text="Importação de dados", style="Secao.TLabel").pack(pady=(0, 10))
    botao_importar = ttk.Button(painel, text="Importar planilha CSV ou Excel",
                               command=importar_planilha, style="Principal.TButton")
    botao_importar.pack(fill="x", padx=60, pady=(0, 15))

    ttk.Label(painel, text="Consultar calibração", style="Secao.TLabel").pack(pady=(5, 12))
    ttk.Label(painel, text="Código TAG:", style="Card.TLabel").pack(anchor="w", padx=60, pady=(0, 4))
    campo_tag = ttk.Entry(painel, width=40)
    campo_tag.pack(fill="x", padx=60, pady=(0, 10))
    ttk.Label(painel, text="Ordem de serviço:", style="Card.TLabel").pack(anchor="w", padx=60, pady=(0, 4))
    campo_os = ttk.Entry(painel, width=40)
    campo_os.pack(fill="x", padx=60, pady=(0, 15))

    painel_botoes = ttk.Frame(painel, style="Card.TFrame")
    painel_botoes.pack(fill="x", padx=60)
    botao_consultar = ttk.Button(painel_botoes, text="Consultar calibração",
                                command=consultar_medicoes, style="Secundario.TButton")
    botao_consultar.pack(side="left", fill="x", expand=True, padx=(0, 5))
    botao_certificado = ttk.Button(painel_botoes, text="Gerar certificado PDF",
                                  command=gerar_certificado, style="Principal.TButton")
    botao_certificado.pack(side="left", fill="x", expand=True, padx=(5, 0))

    botao_sair = ttk.Button(painel, text="Sair", command=janela.destroy, 
                           style="Secundario.TButton")
    botao_sair.pack(pady=(20, 5))

    barra_status = tk.Label(janela, textvariable=status_var, font=("Segoe UI", 9),
                           bg="#F0F4F8", fg="#52647A", anchor="w", padx=35)
    barra_status.pack(fill="x", pady=(0, 10))

    return janela


def main():
    banco_interface = obter_banco_interface()
    janela = criar_janela(banco_interface)
    janela.mainloop()


if __name__ == "__main__":
    main()
