/** @odoo-module */
/*
 * Central de Recursos: o Odoo recarrega a tela a cada mudança no cadastro da empresa (company_service,
 * "reload_context"). Sem isto, ligar uma chave na aba "Cozinha central" voltava para a 1ª aba.
 * A tela guarda a aba aberta e volta para ela depois de recarregar.
 */
import { onMounted, onWillUnmount } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { formView } from "@web/views/form/form_view";
import { FormController } from "@web/views/form/form_controller";

const CHAVE = "boteco_central_aba";

function guardar(nome) {
    try {
        sessionStorage.setItem(CHAVE, nome);
    } catch {
        // navegador sem armazenamento: segue sem lembrar
    }
}

function lembrada() {
    try {
        return sessionStorage.getItem(CHAVE);
    } catch {
        return null;
    }
}

const semAcento = (t) => (t || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

/** Esconde os recursos da aba aberta que não batem com a busca. Devolve quantos ficaram. */
function filtrarAbaAberta(termo) {
    let visiveis = 0;
    for (const cartao of document.querySelectorAll(".o_bt_central .tab-pane.active .o_bt_recurso")) {
        const bate = !termo || semAcento(cartao.innerText).includes(termo);
        cartao.classList.toggle("d-none", !bate);
        visiveis += bate ? 1 : 0;
    }
    return visiveis;
}

/** Busca rápida: o Odoo só desenha a aba aberta, então passa por cada aba e para na primeira com resultado. */
async function buscar(texto, aviso) {
    const termo = semAcento(texto.trim());
    const abas = [...document.querySelectorAll(".o_bt_central .o_notebook_headers .nav-link")];
    const atual = abas.find((a) => a.classList.contains("active"));
    const espera = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
    let destino = null;
    let total = 0;
    for (const aba of [atual, ...abas.filter((a) => a !== atual)]) {
        if (!aba) {
            continue;
        }
        if (!aba.classList.contains("active")) {
            aba.click();
            await espera();
        }
        const n = filtrarAbaAberta(termo);
        aba.dataset.btAchados = termo ? String(n) : "";
        total += n;
        if (n && !destino) {
            destino = aba;
        }
        if (!termo) {
            break;
        }
    }
    if (destino && !destino.classList.contains("active")) {
        destino.click();
        await espera();
        filtrarAbaAberta(termo);
    }
    aviso.textContent = !termo ? "" : total ? `${total} recurso(s) encontrado(s)` : "Nenhum recurso com esse nome.";
}

function montarBusca() {
    const caderno = document.querySelector(".o_bt_central .o_notebook");
    if (!caderno || document.querySelector(".o_bt_central_busca")) {
        return;
    }
    const caixa = document.createElement("div");
    caixa.className = "o_bt_central_busca";
    caixa.innerHTML = `<i class="fa fa-search" aria-hidden="true"></i>
        <input type="search" class="form-control" placeholder="Buscar recurso (ex.: reserva, fidelidade, cotação)…"
               aria-label="Buscar recurso"/>
        <small class="o_bt_central_busca__aviso" aria-live="polite"></small>`;
    caderno.parentElement.insertBefore(caixa, caderno);
    const campo = caixa.querySelector("input");
    const aviso = caixa.querySelector("small");
    let timer = null;
    campo.addEventListener("input", () => {
        clearTimeout(timer);
        timer = setTimeout(() => buscar(campo.value, aviso), 250);
    });
}

export class CentralRecursosController extends FormController {
    setup() {
        super.setup();
        const aoClicar = (ev) => {
            const aba = ev.target.closest?.(".o_bt_central .o_notebook_headers .nav-link");
            if (aba?.getAttribute("name")) {
                guardar(aba.getAttribute("name"));
            }
        };
        onMounted(() => {
            document.addEventListener("click", aoClicar, true);
            montarBusca();
            const nome = lembrada();
            if (nome) {
                const aba = document.querySelector(`.o_bt_central .o_notebook_headers .nav-link[name="${CSS.escape(nome)}"]`);
                if (aba && !aba.classList.contains("active")) {
                    aba.click();
                }
            }
        });
        onWillUnmount(() => document.removeEventListener("click", aoClicar, true));
    }
}

registry.category("views").add("boteco_central_recursos", { ...formView, Controller: CentralRecursosController });
