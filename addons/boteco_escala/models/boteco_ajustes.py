"""Ajustes do Bar: escala e ponto (aba Equipe)."""

from odoo import api, models

SECOES = [   {   'aba': 'equipe',
        'codigo': 'equipe_escala',
        'titulo': 'Escala e ponto',
        'descricao': 'Limites da semana e onde o ponto pode ser batido.',
        'requer': 'escala_turnos',
        'atalhos': [   {'rotulo': 'Turnos', 'acao': 'boteco_escala.action_boteco_turnos'},
                       {'rotulo': 'Regras da escala', 'acao': 'boteco_escala.action_boteco_escala_regras'}],
        'palavras': 'horas turno folga ponto'}]

CAMPOS = [   {   'secao': 'equipe_escala',
        'chave': 'limite_horas',
        'alvo': 'empresa',
        'campo': 'boteco_limite_horas_semana',
        'avancado': False,
        'requer': False,
        'palavras': ''},
    {   'secao': 'equipe_escala',
        'chave': 'custo_pessoal',
        'alvo': 'empresa',
        'campo': 'boteco_meta_custo_pessoal_pct',
        'avancado': False,
        'requer': False,
        'palavras': ''},
    {   'secao': 'equipe_escala',
        'chave': 'ponto_rede',
        'alvo': 'empresa',
        'campo': 'boteco_ponto_so_na_rede',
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
