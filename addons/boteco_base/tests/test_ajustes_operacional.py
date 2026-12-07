from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import BotecoCase


@tagged("post_install", "-at_install", "boteco")
class TestAjustesOperacional(BotecoCase):
    """Etapa 4: abas Equipe e Equipamentos e limpeza dos menus."""

    def setUp(self):
        super().setUp()
        self.Aj = self.env["boteco.ajustes"]

    def test_equipe_lista_cria_e_troca_pin(self):
        dados = self.Aj.nova_pessoa("Rita Teste Ajustes", "garcom", "8642")
        rita = next(p for p in dados["pessoas"] if p["nome"] == "Rita Teste Ajustes")
        self.assertTrue(rita["tem_pin"])
        self.assertEqual(rita["perfil_codigo"], "garcom")
        self.Aj.trocar_pin(rita["id"], "97531")
        self.assertTrue(self.env["res.users"].browse(rita["id"])._boteco_pin_confere("97531"))
        self.assertTrue(self.Aj.desbloquear(rita["id"])["pessoas"])

    def test_garcom_nao_cadastra_pessoas(self):
        with self.assertRaises(UserError):
            self.Aj.with_user(self.garcom).nova_pessoa("X", "garcom", "1111")

    def test_equipamentos_traz_setores_e_saude(self):
        dados = self.Aj.equipamentos()
        self.assertTrue(dados["setores"])
        self.assertIn("saude", dados)

    def test_menus_de_configuracao_migrados_somem_para_o_dono(self):
        Menu = self.env["ir.ui.menu"].with_user(self.env.ref("base.user_admin"))
        self.env.registry.clear_cache()
        visiveis = set(Menu._visible_menu_ids(False))
        for xmlid in ("boteco_base.menu_boteco_pessoas", "boteco_base.menu_boteco_impressoras",
                      "boteco_base.menu_boteco_central_recursos"):
            self.assertNotIn(self.env.ref(xmlid).id, visiveis, xmlid)
        self.assertIn(self.env.ref("boteco_base.menu_boteco_ajustes").id, visiveis)
        self.assertIn(self.env.ref("boteco_base.menu_boteco_auditoria").id, visiveis)
