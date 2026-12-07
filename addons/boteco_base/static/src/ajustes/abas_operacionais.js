/** @odoo-module **/
// Ajustes do Bar, Etapa 4: abas "Equipe e acessos (PIN)" e "Equipamentos e rede" (cartões + ações rápidas).

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

class AbaEquipe extends Component {
    static template = "boteco_base.AjustesAbaEquipe";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = useState({ dados: null, nova: null, pin: {}, busca: "" });
        onWillStart(() => this.carregar());
    }

    async carregar() {
        this.state.dados = await this.orm.call("boteco.ajustes", "equipe", []);
    }

    get pessoas() {
        const termo = this.state.busca.trim().toLowerCase();
        return (this.state.dados?.pessoas || []).filter((p) => !termo || `${p.nome} ${p.perfil}`.toLowerCase().includes(termo));
    }

    iniciais(nome) {
        return nome.split(/\s+/).slice(0, 2).map((p) => p[0]).join("").toUpperCase();
    }

    async executar(metodo, args, ok) {
        try {
            this.state.dados = await this.orm.call("boteco.ajustes", metodo, args);
            if (ok) {
                this.notification.add(ok, { type: "success" });
            }
            return true;
        } catch (erro) {
            this.notification.add(erro?.data?.message || String(erro), { type: "danger" });
            return false;
        }
    }

    abrirNova() {
        this.state.nova = { nome: "", perfil: "garcom", pin: "" };
    }

    async salvarNova() {
        const n = this.state.nova;
        if (await this.executar("nova_pessoa", [n.nome, n.perfil, n.pin], `${n.nome} cadastrado(a).`)) {
            this.state.nova = null;
        }
    }

    async trocarPin(p) {
        const pin = this.state.pin[p.id];
        if (await this.executar("trocar_pin", [p.id, pin], `PIN de ${p.nome} trocado.`)) {
            delete this.state.pin[p.id];
        }
    }

    desbloquear(p) {
        this.executar("desbloquear", [p.id], `${p.nome} desbloqueado(a).`);
    }

    abrir(acao) {
        this.action.doAction(acao);
    }
}

class AbaEquipamentos extends Component {
    static template = "boteco_base.AjustesAbaEquipamentos";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = useState({ dados: null, ip: {}, testes: {}, ocupado: null });
        onWillStart(() => this.carregar());
    }

    async carregar() {
        this.state.dados = await this.orm.call("boteco.ajustes", "equipamentos", []);
    }

    async salvarIp(setor) {
        this.state.ocupado = setor.id;
        try {
            this.state.dados = await this.orm.call("boteco.ajustes", "salvar_impressora", [setor.id, this.state.ip[setor.id]]);
            delete this.state.ip[setor.id];
            const imp = this.state.dados.setores.find((s) => s.id === setor.id)?.impressora;
            if (imp) {
                await this.testar(imp);
            }
        } catch (erro) {
            this.notification.add(erro?.data?.message || String(erro), { type: "danger" });
        } finally {
            this.state.ocupado = null;
        }
    }

    async testar(imp) {
        this.state.testes[imp.id] = { mensagem: "Imprimindo…" };
        try {
            const r = await this.orm.call("boteco.ajustes", "testar_impressora", [imp.id]);
            this.state.testes[imp.id] = r.teste;
            this.state.dados = r.equipamentos;
        } catch (erro) {
            this.state.testes[imp.id] = { ok: false, mensagem: erro?.data?.message || String(erro) };
        }
    }

    abrir(acao) {
        this.action.doAction(acao);
    }
}

registry.category("boteco_ajustes_abas").add("equipe", AbaEquipe);
registry.category("boteco_ajustes_abas").add("equipamentos", AbaEquipamentos);
