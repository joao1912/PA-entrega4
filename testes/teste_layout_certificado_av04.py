"""Teste independente do layout do certificado sem modificar o SQLite."""
import importlib
import json
import tempfile
import unittest
from pathlib import Path

modulo = importlib.import_module("07_gerador_certificado")
RAIZ = Path(__file__).resolve().parent.parent


class TesteModeloCertificado(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.destino = Path(self.tmp.name) / "certificado.pdf"
        self.dados = json.loads(
            (RAIZ / "exemplos" / "dados_certificado_exemplo.json").read_text(encoding="utf-8")
        )
        medicao = {
            "parametro_avaliado": "DIAMETRO_TESTE",
            "valor_nominal": 6.075,
            "tolerancia_superior": 0.010,
            "tolerancia_inferior": -0.010,
            "media_recalculada": 6.079,
            "desvio_recalculado": 0.004,
            "incerteza_expandida_u": 0.002,
            "temperatura_ambiente": 20.0,
        }
        self.calibracao = {
            "equipamento": {
                "denominacao": "Instrumento de Teste",
                "codigo_tag": "TAG-FICTICIA-1",
                "fabricante": "Fabricante Ficticio",
            },
            "ordem_servico": "OS-FICTICIA-1",
            "codigo_tag": "TAG-FICTICIA-1",
            "data_medicao": "2026-11-29",
            "tecnicos": ["Tecnico de Teste"],
            "medicoes": [medicao],
            "resultado_geral": "APROVADO",
        }

    def test_gera_pdf_e_impede_sobrescrever(self):
        resultado = modulo.gerar_pdf_demonstrativo(
            self.calibracao, self.destino, dados_certificado=self.dados
        )
        self.assertEqual(resultado, self.destino)
        self.assertTrue(self.destino.read_bytes().startswith(b"%PDF-"))
        self.assertGreater(self.destino.stat().st_size, 3000)
        with self.assertRaises(FileExistsError):
            modulo.gerar_pdf_demonstrativo(self.calibracao, self.destino)

    def test_layout_suporta_quatorze_medicoes(self):
        self.calibracao["medicoes"] = [
            {**self.calibracao["medicoes"][0], "parametro_avaliado": f"PARAMETRO_{i + 1}"}
            for i in range(14)
        ]
        modulo.gerar_pdf_demonstrativo(
            self.calibracao, self.destino, dados_certificado=self.dados
        )
        self.assertTrue(self.destino.exists())
        self.assertGreater(self.destino.stat().st_size, 3000)

    def test_rejeita_metadados_de_tipo_invalido(self):
        with self.assertRaisesRegex(ValueError, "dados_certificado"):
            modulo.gerar_pdf_demonstrativo(
                self.calibracao, self.destino, dados_certificado=[]
            )


if __name__ == "__main__":
    unittest.main()
