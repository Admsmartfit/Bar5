/** @odoo-module **/
// Vitrine de Recursos: cada recurso do Boteco num cartão (para que serve, quem usa, do que depende) com a chave
// de ligar/desligar. O catálogo vem dos recursos.json dos módulos (independente do Odoo).

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const semAcento = (t) => (t || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

export class VitrineRecursos extends Component {
    static template = "boteco_base.VitrineRecursos";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = useState({ dados: null, categoria: "Todos", busca: "", ocupado: null, aviso: "" });
        onWillStart(() => this.carregar());
    }

    async carregar() {
        this.state.dados = await this.orm.call("boteco.recurso", "vitrine", []);
    }

    get categorias() {
        const d = this.state.dados;
        if (!d) {
            return [];
        }
        return ["Todos", ...d.categorias].map((nome) => ({
            nome,
            qtd: nome === "Todos" ? d.recursos.length : d.recursos.filter((r) => r.categoria === nome).length,
        }));
    }

    get novos() {
        return (this.state.dados?.recursos || []).filter((r) => r.novo);
    }

    get lista() {
        const d = this.state.dados;
        if (!d) {
            return [];
        }
        const termo = semAcento(this.state.busca.trim());
        return d.recursos.filter(
            (r) =>
                (this.state.categoria === "Todos" || r.categoria === this.state.categoria) &&
                (!termo || semAcento(`${r.nome} ${r.para_que_serve} ${r.categoria} ${r.quem_usa}`).includes(termo))
        );
    }

    sigla(r) {
        return r.nome.split(/\s+/).filter((p) => p.length > 2).slice(0, 2).map((p) => p[0]).join("").toUpperCase();
    }

    async alternar(r) {
        if (!this.state.dados.pode_mudar || r.em_breve || this.state.ocupado) {
            return;
        }
        this.state.ocupado = r.chave;
        try {
            const res = await this.orm.call("boteco.recurso", "alternar", [r.chave, !r.ligado]);
            this.state.dados = res.vitrine;
            this.state.aviso = res.aviso;
            this.props.onMudou?.(); // embutida nos Ajustes do Bar: esconde/mostra o que depende do recurso
            clearTimeout(this._timerAviso);
            this._timerAviso = setTimeout(() => (this.state.aviso = ""), 6000);
        } catch (erro) {
            this.notification.add(erro?.data?.message || String(erro), { type: "danger" });
        } finally {
            this.state.ocupado = null;
        }
    }

    ajustes() {
        this.action.doAction("boteco_base.action_boteco_central_recursos");
    }

    comoUsar(r) {
        if (r.ajuda) {
            this.env.services.boteco_ajuda?.abrirArtigo(r.ajuda);
        } else {
            this.env.services.boteco_ajuda?.abrir?.(r.nome);
        }
    }
}

registry.category("actions").add("boteco_base.vitrine", VitrineRecursos);
