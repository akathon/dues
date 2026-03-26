/* ─────────────────────────────────────────────
   NACOS Dues Portal — Frontend Scripts
   ───────────────────────────────────────────── */

// ── SEARCH FORM: show loader on submit ──
(function () {
  const form = document.getElementById("searchForm");
  const btn  = document.getElementById("searchBtn");
  if (form && btn) {
    form.addEventListener("submit", function (e) {
      const input = document.getElementById("matricInput");
      if (!input || !input.value.trim()) return;
      btn.classList.add("loading");
      btn.disabled = true;
    });
  }
})();

// ── PAY FORM: show loader on submit ──
(function () {
  const form = document.getElementById("payForm");
  const btn  = document.getElementById("payBtn");
  if (form && btn) {
    form.addEventListener("submit", function () {
      btn.classList.add("loading");
      btn.disabled = true;
    });
  }
})();

// ── CHIP CLICK: fill matric number ──
function fillMatric(value) {
  const input = document.getElementById("matricInput");
  if (input) {
    input.value = value;
    input.focus();
  }
}

// ── INPUT VALIDATION: uppercase matric number ──
(function () {
  const input = document.getElementById("matricInput");
  if (input) {
    input.addEventListener("input", function () {
      const pos = this.selectionStart;
      this.value = this.value.toUpperCase();
      this.setSelectionRange(pos, pos);
    });
  }
})();

// ── EMAIL VALIDATION ──
(function () {
  const emailInput = document.getElementById("emailInput");
  if (emailInput) {
    emailInput.addEventListener("blur", function () {
      const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
      if (this.value && !re.test(this.value)) {
        this.style.borderColor = "#dc2626";
      } else {
        this.style.borderColor = "";
      }
    });
  }
})();
