{
    "name": "Boteco – Base",
    "summary": "Perfis simplificados, login por PIN, auditoria, impressoras e saúde do sistema",
    "description": """
Fundação do Sistema Boteco Raiz (Etapa 0 do PRD).

* Perfis do boteco (garçom, caixa, chapeiro, gerente, cozinheiro, comercial, dono)
  como grupos do Odoo, com tela de liga/desliga de permissões e menus visíveis.
* Login por PIN (4 a 6 dígitos, guardado com hash, bloqueio após 5 tentativas).
* Autorização na hora com PIN do gerente para ações sensíveis.
* Registro de auditoria imutável (nem o banco deixa alterar ou apagar).
* Impressoras de rede ESC/POS (80 mm) com botão "Imprimir teste".
* Página de saúde: banco, impressoras, disco e último backup.
* Termos em linguagem de boteco nos menus de operação.
""",
    "version": "18.0.1.0.0",
    "category": "Boteco",
    "author": "Boteco Raiz",
    "license": "LGPL-3",
    "depends": [
        "base",
        "web",
        "bus",
        "mail",
        "point_of_sale",
        "pos_restaurant",
        "pos_self_order",
        "stock",
        "purchase",
        "mrp",
        "sale_management",
        "account",
    ],
    "data": [
        "security/boteco_security.xml",
        "security/ir.model.access.csv",
        "data/boteco_setor_data.xml",
        "data/boteco_perfil_data.xml",
        "data/boteco_termo_data.xml",
        "data/ir_cron_data.xml",
        "data/esconder_enterprise_data.xml",
        "data/boteco_odoobot_data.xml",
        "views/boteco_perfil_views.xml",
        "views/res_users_views.xml",
        "views/boteco_auditoria_views.xml",
        "views/boteco_impressora_views.xml",
        "views/boteco_setor_views.xml",
        "views/boteco_termo_views.xml",
        "views/res_company_views.xml",
        "views/boteco_atualizacao_views.xml",
        "views/boteco_ajuda_views.xml",
        "views/stock_warehouse_views.xml",
        "views/pin_templates.xml",
        "views/saude_templates.xml",
        "views/ajuda_templates.xml",
        "views/menus.xml",
        "views/boteco_wifi_views.xml",
        "data/boteco_ajuda_artigos.xml",
        "data/boteco_implantacao_data.xml",
        "data/precisao_data.xml",
        "data/menus_ajustes_data.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "boteco_base/static/src/css/boteco_ui.scss",
            "boteco_base/static/src/css/boteco_backend.scss",
            "boteco_base/static/src/js/botao_ajuda.js",
            "boteco_base/static/src/js/botao_ajuda.xml",
            "boteco_base/static/src/css/boteco_aparencia.scss",
            "boteco_base/static/src/js/aparencia.js",
            "boteco_base/static/src/js/aparencia.xml",
            "boteco_base/static/src/ajuda/ajuda.js",
            "boteco_base/static/src/ajuda/ajuda.xml",
            "boteco_base/static/src/ajuda/ajuda.scss",
            "boteco_base/static/src/ajustes/ajustes.js",
            "boteco_base/static/src/ajustes/ajustes.xml",
            "boteco_base/static/src/ajustes/ajustes.scss",
            "boteco_base/static/src/ajustes/abas_operacionais.js",
            "boteco_base/static/src/ajustes/abas_operacionais.xml",
            "boteco_base/static/src/vitrine/vitrine.js",
            "boteco_base/static/src/vitrine/vitrine.xml",
            "boteco_base/static/src/vitrine/vitrine.scss",
            "boteco_base/static/src/implantacao/primeiros_passos.js",
            "boteco_base/static/src/implantacao/primeiros_passos.xml",
            "boteco_base/static/src/implantacao/primeiros_passos.scss",
            "boteco_base/static/src/implantacao/systray_primeiros_passos.js",
            "boteco_base/static/src/implantacao/systray_primeiros_passos.xml",
            "boteco_base/static/src/implantacao/systray_primeiros_passos.scss",
            "boteco_base/static/src/js/central_recursos.js",
        ],
        # Telas web avulsas (/boteco/pin, saude, portaria, checklist, ponto, contagem, /reservar): Design System único
        "boteco_base.assets_ui": [
            "boteco_base/static/src/css/boteco_tokens.css",
            "boteco_base/static/src/css/boteco_telas.css",
            "boteco_base/static/src/pin/pin.css",
            "boteco_base/static/src/pin/pin.js",
            "boteco_base/static/src/js/boteco_telas.js",
        ],
        # Nome antigo, mantido para quem ainda chama
        "boteco_base.assets_pin": [
            ("include", "boteco_base.assets_ui"),
        ],
    },
    "post_init_hook": "post_init_hook",
    "installable": True,
    "application": True,
}
