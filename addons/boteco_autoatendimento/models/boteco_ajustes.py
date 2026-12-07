"""Ajustes do Bar: pedidos pelo QR Code e tablets (só com o autoatendimento ligado)."""

from odoo import api, models

SECOES = [   {   'aba': 'salao_pdv',
        'codigo': 'salao_qr',
        'titulo': 'QR Code e tablets nas mesas',
        'descricao': 'Como o cliente pede sozinho.',
        'requer': 'autoatendimento_qr',
        'atalhos': [   {'rotulo': 'Tablets das mesas', 'acao': 'boteco_autoatendimento.action_boteco_tablets'},
                       {'rotulo': 'Celulares aprovados', 'acao': 'boteco_autoatendimento.action_boteco_celulares'}],
        'palavras': 'qr tablet autoatendimento cliente pede quarentena aprovacao bebidas'}]

CAMPOS = [   {   'secao': 'salao_qr',
        'chave': 'qr_rede',
        'alvo': 'pdv',
        'campo': 'boteco_exigir_rede',
        'avancado': False,
        'requer': False,
        'palavras': '',
        'rotulo': 'QR só pela rede do bar',
        'ajuda': 'Quem não está no Wi-Fi do bar não consegue pedir (evita pedido de brincadeira).'},
    {   'secao': 'salao_qr',
        'chave': 'qr_limite',
        'alvo': 'pdv',
        'campo': 'boteco_limite_qr',
        'avancado': False,
        'requer': False,
        'palavras': '',
        'rotulo': 'Limite por pedido no QR (R$)',
        'ajuda': 'Acima disso o garçom confere antes de mandar para a cozinha.'},
    {   'secao': 'salao_qr',
        'chave': 'tablet_descanso',
        'alvo': 'pdv',
        'campo': 'boteco_descanso_segundos',
        'avancado': True,
        'requer': False,
        'palavras': '',
        'rotulo': 'Tela de descanso do tablet (segundos)',
        'ajuda': ''}]


class BotecoAjustes(models.AbstractModel):
    _inherit = "boteco.ajustes"

    @api.model
    def _secoes(self):
        return super()._secoes() + SECOES

    @api.model
    def _campos(self):
        return super()._campos() + CAMPOS

    @api.model
    def _equipamentos_extra(self):
        extra = super()._equipamentos_extra()
        Disp = self.env["boteco.dispositivo"].sudo()
        tablets = Disp.search([("tipo", "=", "tablet"), ("active", "=", True)])
        extra["dispositivos"] = {
            "ligado": self.env.company.boteco_recurso_ativo("autoatendimento_qr"),
            "tablets": [{"id": t.id, "nome": t.name, "estado": t.estado or "", "ip": t.ip or ""} for t in tablets[:50]],
            "celulares_pendentes": Disp.search_count([("tipo", "=", "celular"), ("estado", "=", "pendente")]),
            "acao_tablets": "boteco_autoatendimento.action_boteco_tablets",
            "acao_celulares": "boteco_autoatendimento.action_boteco_celulares",
        }
        return extra
