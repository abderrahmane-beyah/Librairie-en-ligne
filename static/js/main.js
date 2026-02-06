// --- FENETRES MODALES ---

function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    }
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.remove('active');
        document.body.style.overflow = '';
    }
}

// Fermer si on clique a cote

document.addEventListener('click', function (e) {
    if (e.target.classList.contains('modal')) {
        e.target.classList.remove('active');
        document.body.style.overflow = '';
    }
});

// Fermer avec la touche Echap

document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
        const activeModal = document.querySelector('.modal.active');
        if (activeModal) {
            activeModal.classList.remove('active');
            document.body.style.overflow = '';
        }
    }
});

function updateQty(btn, change) {
    const input = btn.parentElement.querySelector('.qty-input');
    let value = parseInt(input.value) || 1;
    value = Math.max(1, value + change);
    input.value = value;
}

// --- ALERTES QUI DISPARAISSENT ---

document.addEventListener('DOMContentLoaded', function () {
    const flashMessages = document.querySelectorAll('.flash-message');
    flashMessages.forEach(function (message) {
        setTimeout(function () {
            message.style.animation = 'slideOut 0.3s ease forwards';
            setTimeout(function () {
                message.remove();
            }, 300);
        }, 5000);
    });
});

// Animation pour faire sortir le message

const style = document.createElement('style');
style.textContent = `
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);

// --- VALIDATION DES FORMULAIRES ---

document.addEventListener('DOMContentLoaded', function () {
    // On evite d'envoyer deux fois le formulaire

    const forms = document.querySelectorAll('form');
    forms.forEach(function (form) {
        form.addEventListener('submit', function () {
            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.style.opacity = '0.7';
                setTimeout(function () {
                    submitBtn.disabled = false;
                    submitBtn.style.opacity = '1';
                }, 3000);
            }
        });
    });
});

// --- CONFIRMATION DE SUPPRESSION ---

function confirmDelete(message) {
    return confirm(message || 'Etes-vous sur de vouloir supprimer cet element?');
}

// --- RECHERCHE ---

document.addEventListener('DOMContentLoaded', function () {
    const searchInput = document.querySelector('.search-form input[name="search"]');
    if (searchInput) {
        // On efface si on double clique

        searchInput.addEventListener('dblclick', function () {
            this.value = '';
            this.form.submit();
        });
    }
});

// --- MENU MOBILE ---

document.addEventListener('DOMContentLoaded', function () {
    const navUser = document.querySelector('.nav-user');
    if (navUser) {
        navUser.addEventListener('click', function (e) {
            if (window.innerWidth <= 768) {
                e.preventDefault();
                const dropdown = this.parentElement;
                dropdown.classList.toggle('active');
            }
        });
    }
});

// Gestion des quantités

document.addEventListener('DOMContentLoaded', function () {
    const qtyInputs = document.querySelectorAll('.qty-input, input[name="quantite"]');
    qtyInputs.forEach(function (input) {
        input.addEventListener('change', function () {
            let value = parseInt(this.value) || 1;
            const max = parseInt(this.getAttribute('max')) || 99;
            value = Math.max(1, Math.min(max, value));
            this.value = value;
        });
    });
});

// --- LE DEFILEMENT DOUX ---

document.addEventListener('DOMContentLoaded', function () {
    const anchorLinks = document.querySelectorAll('a[href^="#"]');
    anchorLinks.forEach(function (link) {
        link.addEventListener('click', function (e) {
            const targetId = this.getAttribute('href').substring(1);
            const targetElement = document.getElementById(targetId);
            if (targetElement) {
                e.preventDefault();
                targetElement.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
});

// --- CLIQUER SUR UNE LIGNE (ADMIN) ---

document.addEventListener('DOMContentLoaded', function () {
    const adminRows = document.querySelectorAll('.admin-table tbody tr');
    adminRows.forEach(function (row) {
        const viewLink = row.querySelector('a.btn');
        if (viewLink) {
            row.style.cursor = 'pointer';
            row.addEventListener('click', function (e) {
                if (!e.target.closest('button') && !e.target.closest('a')) {
                    viewLink.click();
                }
            });
        }
    });
});

// --- FORMAT DU PRIX ---

function formatPrice(price) {
    return new Intl.NumberFormat('fr-FR', {
        style: 'currency',
        currency: 'EUR'
    }).format(price);
}

// --- ETAT DE CHARGEMENT ---

function setLoading(button, loading) {
    if (loading) {
        button.dataset.originalText = button.innerHTML;
        button.innerHTML = '<span class="spinner"></span> Chargement...';
        button.disabled = true;
    } else {
        button.innerHTML = button.dataset.originalText;
        button.disabled = false;
    }
}

// Style pour le petit cercle qui tourne

const spinnerStyle = document.createElement('style');
spinnerStyle.textContent = `
    .spinner {
        display: inline-block;
        width: 14px;
        height: 14px;
        border: 2px solid currentColor;
        border-right-color: transparent;
        border-radius: 50%;
        animation: spin 0.75s linear infinite;
    }
    @keyframes spin {
        to { transform: rotate(360deg); }
    }
`;
document.head.appendChild(spinnerStyle);
