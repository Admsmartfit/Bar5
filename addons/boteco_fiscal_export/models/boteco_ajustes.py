"""Ajustes do Bar: bloco fiscal."""

from odoo import api, models

SECOES = [   {   'aba': 'negocio',
        'codigo': 'negocio_fiscal',
        'titulo': 'Fiscal',
        'descricao': 'Exportação das vendas para o emissor de notas.',
        'requer': False,
        'atalhos': [{'rotulo': 'Layout da exportação fiscal', 'acao': 'boteco_fiscal_export.action_fiscal_layout'}],
        'palavras': 'nota nfe nfce imposto contador'}]

CAMPOS = [   {   'secao': 'negocio_fiscal',
        'chave': 'fiscal_alerta',
        'alvo': 'empresa',
        'campo': 'boteco_fiscal_dias_alerta',
        'avancado': False,
        'requer': False,
        'palavras': ''}]


class BotecoAjustes(models.AbstractModel):
    _inherit = "boteco.ajustes"

    @api.model
    def _secoes(self):
        return super()._secoes() + SECOES

    @api.model
    def _campos(self):
        return super()._campos() + CAMPOS
