/** @odoo-module ignore **/
/* Telas web avulsas: pequenas melhorias de uso, sem framework (abre rápido em tablet velho). */
(function () {
    "use strict";

    // Copiar em 1 toque (ex.: código Pix da reserva): <button data-copiar="#id-do-texto">
    document.addEventListener("click", async (ev) => {
        const botao = ev.target.closest("[data-copiar]");
        if (!botao) {
            return;
        }
        const alvo = document.querySelector(botao.dataset.copiar);
        const texto = alvo ? alvo.textContent.trim() : "";
        try {
            await navigator.clipboard.writeText(texto);
        } catch {
            const area = document.createElement("textarea");
            area.value = texto;
            document.body.appendChild(area);
            area.select();
            document.execCommand("copy");
            area.remove();
        }
        const original = botao.textContent;
        botao.textContent = "Copiado ✔";
        alvo?.classList.add("bt-copiado");
        setTimeout(() => {
            botao.textContent = original;
            alvo?.classList.remove("bt-copiado");
        }, 2000);
    });

    // Checklist: barra de progresso no topo (quantas perguntas Sim/Não já foram respondidas)
    const form = document.querySelector(".ck form");
    if (form) {
        const grupos = [...new Set([...form.querySelectorAll(".simnao input[type=radio]")].map((i) => i.name))];
        if (grupos.length) {
            const caixa = document.createElement("div");
            caixa.className = "bt-progresso";
            caixa.innerHTML = '<div class="bt-progresso__barra"><i></i></div><div class="bt-progresso__texto"></div>';
            form.prepend(caixa);
            const atualizar = () => {
                const feitos = grupos.filter((n) => form.querySelector(`input[name="${CSS.escape(n)}"]:checked`)).length;
                caixa.querySelector("i").style.width = `${Math.round((feitos * 100) / grupos.length)}%`;
                caixa.querySelector(".bt-progresso__texto").textContent = `${feitos} de ${grupos.length} respondidas`;
            };
            form.addEventListener("change", atualizar);
            atualizar();
        }
        // Foto: pré-visualização antes de enviar
        form.querySelectorAll("input[type=file]").forEach((campo) => {
            campo.addEventListener("change", () => {
                campo.parentElement.querySelector(".bt-foto-previa")?.remove();
                const arquivo = campo.files?.[0];
                if (arquivo) {
                    const img = document.createElement("img");
                    img.className = "bt-foto-previa";
                    img.alt = "Foto escolhida";
                    img.src = URL.createObjectURL(arquivo);
                    campo.after(img);
                }
            });
        });
    }

    // PIN: busca por nome quando a equipe é grande (mais de 8 pessoas)
    const grade = document.querySelector("#bt-pessoas .bt-grade");
    if (grade && grade.children.length > 8) {
        const busca = document.createElement("input");
        busca.type = "search";
        busca.className = "bt-busca-nome";
        busca.placeholder = "Buscar pelo nome";
        busca.setAttribute("aria-label", "Buscar pelo nome");
        grade.before(busca);
        const sem = (t) => (t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
        busca.addEventListener("input", () => {
            const termo = sem(busca.value);
            for (const pessoa of grade.children) {
                pessoa.style.display = !termo || sem(pessoa.textContent).includes(termo) ? "" : "none";
            }
        });
        // O teclado físico digita no PIN; a busca só pega o foco quando a pessoa toca nela
        busca.addEventListener("keydown", (ev) => ev.stopPropagation());
    }
})();
