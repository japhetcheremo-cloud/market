/* ==============================================================================
   CHEREMO PROMISED SHOP — INTERACTIVE MARKETPLACE JS
============================================================================== */

document.addEventListener("DOMContentLoaded", function () {

    // --------------------------------------------------------------------------
    // 1. LIVE SEARCH SUGGESTIONS AUTOCOMPLETE
    // --------------------------------------------------------------------------
    const searchInput = document.getElementById("cps-main-search");
    const suggestionsBox = document.getElementById("cps-search-suggestions");

    if (searchInput && suggestionsBox) {
        let debounceTimer;

        searchInput.addEventListener("input", function () {
            const query = this.value.trim();
            clearTimeout(debounceTimer);

            if (query.length < 2) {
                suggestionsBox.style.display = "none";
                suggestionsBox.innerHTML = "";
                return;
            }

            debounceTimer = setTimeout(() => {
                fetch(`/api/search-suggestions/?q=${encodeURIComponent(query)}`)
                    .then(res => res.json())
                    .then(data => {
                        if (data.results && data.results.length > 0) {
                            let html = "";
                            data.results.forEach(item => {
                                html += `
                                    <a href="${item.url}" class="cps-suggestion-item">
                                        ${item.image_url ? `<img src="${item.image_url}" alt="${item.name}">` : ''}
                                        <div class="cps-suggestion-info">
                                            <h4>${item.name}</h4>
                                            <p>KSh ${item.price} <small style="color:#6b7280; font-weight:normal;">• ${item.category}</small></p>
                                        </div>
                                    </a>
                                `;
                            });
                            suggestionsBox.innerHTML = html;
                            suggestionsBox.style.display = "block";
                        } else {
                            suggestionsBox.innerHTML = `<div style="padding:12px; color:#6b7280; font-size:0.85rem;">No products found matching "${query}"</div>`;
                            suggestionsBox.style.display = "block";
                        }
                    })
                    .catch(err => {
                        console.error("Search error:", err);
                    });
            }, 250);
        });

        // Close on outside click
        document.addEventListener("click", function (e) {
            if (!searchInput.contains(e.target) && !suggestionsBox.contains(e.target)) {
                suggestionsBox.style.display = "none";
            }
        });
    }

    // --------------------------------------------------------------------------
    // 2. HERO BANNER SLIDER
    // --------------------------------------------------------------------------
    const heroSlides = document.querySelectorAll(".cps-hero-slide");
    if (heroSlides.length > 1) {
        let currentSlide = 0;
        setInterval(() => {
            heroSlides[currentSlide].classList.remove("active");
            currentSlide = (currentSlide + 1) % heroSlides.length;
            heroSlides[currentSlide].classList.add("active");
        }, 5000);
    }

    // --------------------------------------------------------------------------
    // 3. FLASH SALES LIVE COUNTDOWN TIMER
    // --------------------------------------------------------------------------
    const hoursEl = document.getElementById("flash-hours");
    const minsEl = document.getElementById("flash-mins");
    const secsEl = document.getElementById("flash-secs");

    if (hoursEl && minsEl && secsEl) {
        // Set end of today or rolling 8 hours
        const now = new Date();
        const endTime = new Date();
        endTime.setHours(23, 59, 59, 999);

        function updateCountdown() {
            const diff = endTime - new Date();
            if (diff <= 0) {
                hoursEl.textContent = "00";
                minsEl.textContent = "00";
                secsEl.textContent = "00";
                return;
            }

            const h = Math.floor(diff / (1000 * 60 * 60));
            const m = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
            const s = Math.floor((diff % (1000 * 60)) / 1000);

            hoursEl.textContent = String(h).padStart(2, "0");
            minsEl.textContent = String(m).padStart(2, "0");
            secsEl.textContent = String(s).padStart(2, "0");
        }

        updateCountdown();
        setInterval(updateCountdown, 1000);
    }

    // --------------------------------------------------------------------------
    // 4. PRODUCT DETAIL GALLERY THUMBNAIL SWITCHER
    // --------------------------------------------------------------------------
    const mainImg = document.getElementById("cps-main-img");
    const thumbItems = document.querySelectorAll(".cps-thumb-item");

    if (mainImg && thumbItems.length > 0) {
        thumbItems.forEach(thumb => {
            thumb.addEventListener("click", function () {
                const targetSrc = this.getAttribute("data-src");
                if (targetSrc) {
                    mainImg.src = targetSrc;
                    thumbItems.forEach(t => t.classList.remove("active"));
                    this.classList.add("active");
                }
            });
        });
    }

    // --------------------------------------------------------------------------
    // 5. DETAIL TABS (DESCRIPTION, SPECS, REVIEWS)
    // --------------------------------------------------------------------------
    const tabBtns = document.querySelectorAll(".cps-tab-btn");
    const tabPanes = document.querySelectorAll(".cps-tab-pane");

    if (tabBtns.length > 0) {
        tabBtns.forEach(btn => {
            btn.addEventListener("click", function () {
                const target = this.getAttribute("data-tab");
                tabBtns.forEach(b => b.classList.remove("active"));
                tabPanes.forEach(p => p.classList.remove("active"));

                this.classList.add("active");
                const activePane = document.getElementById(`tab-${target}`);
                if (activePane) {
                    activePane.classList.add("active");
                }
            });
        });
    }

    // --------------------------------------------------------------------------
    // 6. QUANTITY INCREMENT & DECREMENT BUTTONS
    // --------------------------------------------------------------------------
    const qtyMinus = document.getElementById("qty-minus");
    const qtyPlus = document.getElementById("qty-plus");
    const qtyInput = document.getElementById("qty-input");

    if (qtyMinus && qtyPlus && qtyInput) {
        qtyMinus.addEventListener("click", function () {
            let val = parseInt(qtyInput.value) || 1;
            if (val > 1) {
                qtyInput.value = val - 1;
            }
        });

        qtyPlus.addEventListener("click", function () {
            let val = parseInt(qtyInput.value) || 1;
            const max = parseInt(qtyInput.getAttribute("max")) || 999;
            if (val < max) {
                qtyInput.value = val + 1;
            }
        });
    }

    // --------------------------------------------------------------------------
    // 7. COLOR & SIZE VARIANT PILL PICKERS
    // --------------------------------------------------------------------------
    const colorPills = document.querySelectorAll(".cps-color-pill");
    const hiddenColorInput = document.getElementById("selected-color");

    if (colorPills.length > 0 && hiddenColorInput) {
        colorPills.forEach(pill => {
            pill.addEventListener("click", function () {
                colorPills.forEach(p => p.classList.remove("selected"));
                this.classList.add("selected");
                hiddenColorInput.value = this.getAttribute("data-value");
            });
        });
    }

    const sizePills = document.querySelectorAll(".cps-size-pill");
    const hiddenSizeInput = document.getElementById("selected-size");

    if (sizePills.length > 0 && hiddenSizeInput) {
        sizePills.forEach(pill => {
            pill.addEventListener("click", function () {
                sizePills.forEach(p => p.classList.remove("selected"));
                this.classList.add("selected");
                hiddenSizeInput.value = this.getAttribute("data-value");
            });
        });
    }

    // --------------------------------------------------------------------------
    // 8. WISHLIST AJAX TOGGLE
    // --------------------------------------------------------------------------
    const wishlistBtns = document.querySelectorAll(".cps-wishlist-ajax-btn");
    wishlistBtns.forEach(btn => {
        btn.addEventListener("click", function (e) {
            e.preventDefault();
            const productId = this.getAttribute("data-product-id");
            fetch(`/wishlist/toggle/${productId}/`, {
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                }
            })
            .then(res => res.json())
            .then(data => {
                if (data.success) {
                    if (data.added) {
                        this.classList.add("active");
                        this.textContent = "❤️";
                    } else {
                        this.classList.remove("active");
                        this.textContent = "🤍";
                    }
                    const badge = document.getElementById("wishlist-count-badge");
                    if (badge) {
                        badge.textContent = data.count;
                    }
                }
            })
            .catch(err => {
                console.error("Wishlist error:", err);
            });
        });
    });

});
