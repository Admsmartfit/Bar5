from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import BotecoCase


@tagged("post_install", "-at_install", "boteco")
class TestAjustesHub(BotecoCase):
    """Etapa 2: estrutura dos Ajustes do Bar (6 áreas, recursos, permissão e link direto para a aba)."""

    def test_seis_areas_e_estado_dos_recursos(self):
        dados = self.env["boteco.ajustes"].ler()
        self.assertEqual([a["codigo"] for a in dados["abas"]],
                         ["negocio", "salao_pdv", "operacao", "equipe", "equipamentos", "recursos"])
        self.assertIn("autoatendimento_qr", dados["recursos"])
        self.assertTrue(dados["pode_editar"])

    def test_garcom_so_consulta(self):
        dados = self.env["boteco.ajustes"].with_user(self.garcom).ler()
        self.assertFalse(dados["pode_editar"])
        with self.assertRaises(UserError):
            self.env["boteco.ajustes"].with_user(self.garcom).salvar({"qualquer": 1})

    def test_link_direto_para_a_aba(self):
        acao = self.env["boteco.implantacao"].acao_ajustes("equipamentos")
        self.assertEqual(acao["tag"], "boteco_base.ajustes")
        self.assertEqual(acao["context"]["aba"], "equipamentos")
