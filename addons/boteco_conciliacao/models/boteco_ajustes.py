"""Ajustes do Bar: maquininhas e taxas (conciliação de cartões)."""

from odoo import api, models

SECOES = [   {   'aba': 'operacao',
        'codigo': 'op_conciliacao',
        'titulo': 'Maquininhas e taxas',
        'descricao': 'Taxas do contrato e prazo de cada bandeira.',
        'requer': 'conciliacao_cartoes',
        'atalhos': [{'rotulo': 'Maquininhas e taxas', 'acao': 'boteco_conciliacao.action_boteco_adquirentes'}],
        'palavras': 'cartao pix taxa maquininha recebivel'}]

CAMPOS = []


class BotecoAjustes(models.AbstractModel):
    _inherit = "boteco.ajustes"

    @api.model
    def _secoes(self):
        return super()._secoes() + SECOES

    @api.model
    def _campos(self):
        return super()._campos() + CAMPOS
