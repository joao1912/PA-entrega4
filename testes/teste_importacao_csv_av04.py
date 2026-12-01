"""Testes de importação da AV 04; usam somente SQLite temporário."""
import importlib
import shutil
import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path

modulo = importlib.import_module("07_gerador_certificado")
RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO_CSV = RAIZ / "exemplos" / "exemplo_importacao_av04.csv"
ARQUIVO_SQL = RAIZ / "banco" / "03_banco.sql"


class TesteIngestao(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.banco = Path(self.tmp.name) / "teste.db"
        sql = ARQUIVO_SQL.read_text(encoding="utf-8")
        # Monta só a estrutura; NÃO importa dados corporativos de teste.
        ddl = sql.split("-- DADOS INICIAIS DE TESTE", 1)[0]
        if "CREATE TABLE medicoes" not in ddl:
            raise AssertionError("Não foi possível identificar o DDL de teste")
        with closing(sqlite3.connect(self.banco)) as conexao, conexao:
            conexao.executescript(ddl)

    def test_importar_e_evitar_duplicacoes(self):
        primeira = modulo.importar_csv(ARQUIVO_CSV, self.banco)
        self.assertEqual((primeira["importadas"], primeira["rejeitadas"]), (2, 0))
        segunda = modulo.importar_csv(ARQUIVO_CSV, self.banco)
        self.assertEqual((segunda["importadas"], segunda["duplicadas"]), (0, 2))
        with closing(sqlite3.connect(self.banco)) as conexao, conexao:
            resultados = [x[0] for x in conexao.execute(
                "SELECT status_conformidade FROM medicoes ORDER BY id_medicao"
            )]
        self.assertEqual(resultados, ["CONFORME", "NAO_CONFORME"])

    def test_linha_invalida_nao_persiste(self):
        csv_teste = Path(self.tmp.name) / "invalido.csv"
        texto = ARQUIVO_CSV.read_text(encoding="utf-8")
        cabecalho, registro, *_ = texto.splitlines()
        registro = registro.replace("6,080", "ERRO")
        csv_teste.write_text(cabecalho + "\n" + registro + "\n", encoding="utf-8")
        resumo = modulo.importar_csv(csv_teste, self.banco)
        self.assertEqual((resumo["importadas"], resumo["rejeitadas"]), (0, 1))
        with closing(sqlite3.connect(self.banco)) as conexao, conexao:
            self.assertEqual(conexao.execute("SELECT COUNT(*) FROM medicoes").fetchone()[0], 0)
            self.assertEqual(conexao.execute("SELECT COUNT(*) FROM tecnicos").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
