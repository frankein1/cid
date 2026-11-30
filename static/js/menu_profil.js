// =============================================================================
// © AGPL3 - CID - Developpeur : Frederic COTTA
// Assistance technique: l'IA
// Interdiction de réutilisation commerciale
// =============================================================================
// static/js/menu_profil.js
// Menu déroulant du bouton « Mon compte » (logo) : ouverture, fermeture au clic extérieur et à Échap.
(function () {
    'use strict';
    document.querySelectorAll('[data-menu-profil]').forEach(function (bloc) {
        var bouton = bloc.querySelector('#profil-button');
        var menu = bloc.querySelector('#profil-dropdown');
        if (!bouton || !menu) return;

        function fermer() {
            menu.hidden = true;
            bouton.setAttribute('aria-expanded', 'false');
        }
        function ouvrir() {
            menu.hidden = false;
            bouton.setAttribute('aria-expanded', 'true');
            var premier = menu.querySelector('a, button');
            if (premier) premier.focus();
        }

        bouton.addEventListener('click', function (e) {
            e.stopPropagation();
            if (menu.hidden) { ouvrir(); } else { fermer(); }
        });
        document.addEventListener('click', function (e) {
            if (!bloc.contains(e.target)) fermer();
        });
        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape' && !menu.hidden) {
                fermer();
                bouton.focus();
            }
        });
    });
})();
