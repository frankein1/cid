// =============================================================================
// © AGPL3 - CID - Developpeur : Frederic COTTA
// Assistance technique: l'IA
// Interdiction de réutilisation commerciale
// =============================================================================
// static/js/insee_naissance.js
// Recherche du code INSEE de la commune de naissance depuis le navigateur (API publique geo.api.gouv.fr).
// Aucune donnée personnelle n'est envoyée : seul le nom de la commune est interrogé.

(function () {
    'use strict';

    const API = 'https://geo.api.gouv.fr/communes';

    // Normalise un nom de commune : minuscules, sans accents, tirets remplacés par des espaces,
    // « St » / « Ste » développés en « Saint » / « Sainte ».
    function normaliserNom(texte) {
        return (texte || '')
            .normalize('NFD').replace(/[̀-ͯ]/g, '')
            .toLowerCase()
            .replace(/[-'’]/g, ' ')
            .replace(/\bste\b/g, 'sainte')
            .replace(/\bst\b/g, 'saint')
            .replace(/\s+/g, ' ')
            .trim();
    }

    // Variantes de recherche envoyées à l'API (l'API ne tolère pas toutes les graphies).
    function variantes(texte) {
        const base = normaliserNom(texte);
        const avecTirets = base.replace(/ /g, '-');
        return Array.from(new Set([texte.trim(), base, avecTirets])).filter(Boolean);
    }

    async function chercher(texte) {
        for (const nom of variantes(texte)) {
            const url = `${API}?nom=${encodeURIComponent(nom)}&fields=nom,code&boost=population&limit=5`;
            try {
                const r = await fetch(url);
                if (!r.ok) continue;
                const communes = await r.json();
                if (communes.length) return communes;
            } catch (e) {
                // Réseau indisponible : on laisse la saisie manuelle
                return null;
            }
        }
        return [];
    }

    window.initInseeNaissance = function (idLieu, idCode) {
        const lieu = document.getElementById(idLieu);
        const code = document.getElementById(idCode);
        if (!lieu || !code) return;

        const aide = document.createElement('div');
        aide.className = 'text-xs text-gray-500 mt-1';
        aide.setAttribute('aria-live', 'polite');
        lieu.parentNode.appendChild(aide);

        let derniereRecherche = '';

        async function rechercher() {
            const texte = lieu.value.trim();
            if (texte.length < 3 || texte === derniereRecherche) return;
            derniereRecherche = texte;
            aide.textContent = 'Recherche du code INSEE…';
            const communes = await chercher(texte);
            if (communes === null) {
                aide.textContent = 'Recherche indisponible : saisissez le code INSEE à la main.';
                return;
            }
            if (!communes.length) {
                aide.textContent = 'Aucune commune trouvée : vérifiez l\'orthographe ou saisissez le code INSEE.';
                return;
            }
            const exacte = communes.find(c => normaliserNom(c.nom) === normaliserNom(texte));
            if (exacte) {
                code.value = exacte.code;
                aide.textContent = `Code INSEE : ${exacte.code} (${exacte.nom})`;
                return;
            }
            // Pas de correspondance exacte : on propose les communes trouvées
            aide.innerHTML = '';
            const titre = document.createElement('span');
            titre.textContent = 'Vouliez-vous dire : ';
            aide.appendChild(titre);
            communes.forEach(c => {
                const b = document.createElement('button');
                b.type = 'button';
                b.className = 'underline text-blue-700 mr-2';
                b.textContent = c.nom;
                b.addEventListener('click', () => {
                    lieu.value = c.nom;
                    code.value = c.code;
                    aide.textContent = `Code INSEE : ${c.code} (${c.nom})`;
                });
                aide.appendChild(b);
            });
        }

        lieu.addEventListener('blur', rechercher);
        lieu.addEventListener('change', rechercher);
    };
})();
