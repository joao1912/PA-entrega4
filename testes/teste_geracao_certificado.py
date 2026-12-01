"""Testes da etapa 2; utilizam SQLite em diretório temporário e dados fictícios."""
import importlib
import importlib.util
import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path

modulo = importlib.import_module("07_gerador_certificado")
RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO_CSV = RAIZ / "exemplos" / "exemplo_importacao_av04.csv"
ARQUIVO_SQL = RAIZ / "banco" / "03_banco.sql"


class TesteMinutaCertificado(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.banco = Path(self.tmp.name) / "base_ficticia.db"
        ddl = ARQUIVO_SQL.read_text(encoding="utf-8").split(
            "-- DADOS INICIAIS DE TESTE", 1
        )[0]
        with closing(sqlite3.connect(self.banco)) as conexao, conexao:
            conexao.executescript(ddl)
        resumo = modulo.importar_csv(ARQUIVO_CSV, self.banco)
        self.assertEqual((resumo["importadas"], resumo["rejeitadas"]), (2, 0))

    def test_consulta_join_e_resultado_geral(self):
        resultado = modulo.consultar_calibracao(
            self.banco, "TAG-AV04-001", "OS-AV04-001"
        )
        self.assertEqual(len(resultado["medicoes"]), 2)
        self.assertEqual(resultado["resultado_geral"], "REPROVADO")
        self.assertEqual(
            [m["resultado_exibido"] for m in resultado["medicoes"]],
            ["APROVADO", "REPROVADO"]
        )
        self.assertEqual(resultado["tecnicos"], ["Tecnico Exemplo"])
        self.assertEqual(resultado["data_medicao"], "2026-11-29")

    @unittest.skipUnless(importlib.util.find_spec("reportlab"), "Instale reportlab")
    def test_geracao_pdf_e_protecao_sobrescrita(self):
        resultado = modulo.consultar_calibracao(
            self.banco, "TAG-AV04-001", "OS-AV04-001"
        )
        pdf = Path(self.tmp.name) / "saida" / "minuta.pdf"
        gerado = modulo.gerar_pdf_demonstrativo(resultado, pdf)
        self.assertEqual(gerado, pdf)
        self.assertTrue(pdf.is_file())
        self.assertGreater(pdf.stat().st_size, 1500)
        self.assertTrue(pdf.read_bytes().startswith(b"%PDF-"))
        with self.assertRaises(FileExistsError):
            modulo.gerar_pdf_demonstrativo(resultado, pdf)
        modulo.gerar_pdf_demonstrativo(resultado, pdf, sobrescrever=True)

    def test_consulta_inexistente_e_divergencia_de_dados(self):
        with self.assertRaisesRegex(ValueError, "Nenhuma medição"):
            modulo.consultar_calibracao(self.banco, "TAG-AUSENTE", "OS-AV04-001")
        with closing(sqlite3.connect(self.banco)) as conexao, conexao:
            conexao.execute("UPDATE medicoes SET media_obtida=500 WHERE id_medicao=1")
        with self.assertRaisesRegex(ValueError, "inconsistente"):
            modulo.consultar_calibracao(self.banco, "TAG-AV04-001", "OS-AV04-001")

    def test_datas_multiplas_precisam_filtro(self):
        with closing(sqlite3.connect(self.banco)) as conexao, conexao:
            conexao.execute("""
                INSERT INTO medicoes (
                    id_equipamento, id_tecnico, ordem_servico, data_medicao,
                    temperatura_ambiente, parametro_avaliado, valor_nominal,
                    tolerancia_superior, tolerancia_inferior, medida_1,
                    medida_2, media_obtida, desvio_calculado,
                    incerteza_expandida_u, status_conformidade
                ) SELECT id_equipamento, id_tecnico, ordem_servico, '2026-12-01',
                         temperatura_ambiente, parametro_avaliado,
                         valor_nominal, tolerancia_superior, tolerancia_inferior,
                         medida_1, medida_2, media_obtida, desvio_calculado,
                         incerteza_expandida_u, status_conformidade
                  FROM medicoes WHERE id_medicao = 1
            """)
        with self.assertRaisesRegex(ValueError, "datas diferentes"):
            modulo.consultar_calibracao(self.banco, "TAG-AV04-001", "OS-AV04-001")
        resultado = modulo.consultar_calibracao(
            self.banco, "TAG-AV04-001", "OS-AV04-001", "29/11/2026"
        )
        self.assertEqual(len(resultado["medicoes"]), 2)


if __name__ == "__main__":
    unittest.main()
