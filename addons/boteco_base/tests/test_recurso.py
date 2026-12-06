from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install", "boteco")
class TestVitrineRecursos(TransactionCase):
    """Vitrine de Recursos: catálogo dos recursos.json, dependências e auditoria."""

    def setUp(self):
        super().setUp()
        self.R = self.env["boteco.recurso"]
        self.company = self.env.company

    def test_catalogo_tem_todos_os_recursos_com_texto(self):
        dados = self.R.vitrine()
        chaves = {r["chave"] for r in dados["recursos"]}
        flags = {n[len("boteco_flag_"):] for n, f in self.company._fields.items()
                 if n.startswith("boteco_flag_") and f.type == "boolean"}
        self.assertEqual(chaves, flags, "todo boteco_flag_* precisa estar num recursos.json")
        self.assertTrue(all(r["para_que_serve"] for r in dados["recursos"]))
        self.assertIn("Salão e pedidos", dados["categorias"])

    def test_ligar_liga_dependencia_e_desligar_desliga_dependentes(self):
        if "boteco_flag_reserva_sinal" not in self.company._fields:
            self.skipTest("reservas não instalado")
        self.company.write({"boteco_flag_reservas_mesas": False, "boteco_flag_reserva_sinal": False})
        r = self.R.alternar("reserva_sinal", True)
        self.assertTrue(self.company.boteco_flag_reservas_mesas)
        self.assertIn("junto", r["aviso"])
        self.R.alternar("reservas_mesas", False)
        self.assertFalse(self.company.boteco_flag_reserva_sinal)
        self.assertTrue(self.env["boteco.auditoria"].search([("acao", "=", "recurso")]))

    def test_em_breve_nao_liga_e_so_dono(self):
        with self.assertRaises(UserError):
            self.R.alternar("pdv_balanca_ean13", True)
        garcom = self.env["res.users"].create({"name": "G Vitrine", "login": "g_vitrine",
                                               "groups_id": [(6, 0, [self.env.ref("base.group_user").id])]})
        with self.assertRaises(UserError):
            self.R.with_user(garcom).alternar("mensagens", True)
