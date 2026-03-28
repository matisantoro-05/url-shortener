const form = document.getElementById("shorten-form");
const urlInput = document.getElementById("url-input");
const customAliasInput = document.getElementById("custom-alias");
const tempEnabledEl = document.getElementById("temp-enabled");
const tempHoursEl = document.getElementById("temp-hours");
const submitBtn = document.getElementById("submit-btn");
const resultBox = document.getElementById("result");
const errorBox = document.getElementById("error");
const shortUrlEl = document.getElementById("short-url");
const originalUrlEl = document.getElementById("original-url");
const clickCountEl = document.getElementById("click-count");
const copyBtn = document.getElementById("copy-btn");
const refreshClicksBtn = document.getElementById("refresh-clicks-btn");
const expiresWrap = document.getElementById("expires-wrap");
const expiresAtEl = document.getElementById("expires-at");

/** @type {string | null} */
let lastAlias = null;

function hidePanels() {
  resultBox.classList.add("hidden");
  errorBox.classList.add("hidden");
}

function showError(message) {
  hidePanels();
  errorBox.textContent = message;
  errorBox.classList.remove("hidden");
}

function parseExpiryInstant(iso) {
  if (!iso) return new Date(NaN);
  const s = String(iso).trim();
  if (!s) return new Date(NaN);
  // Si ya trae zona (Z u offset), el motor la interpreta bien.
  if (/[zZ]$/.test(s) || /[+-]\d{2}:\d{2}$/.test(s)) return new Date(s);
  // SQLite / JSON a veces devuelve fecha UTC sin sufijo; sin esto el navegador la toma como hora local.
  const normalized = s.includes("T") ? s : s.replace(" ", "T");
  return new Date(`${normalized}Z`);
}

function formatExpires(iso) {
  if (!iso) return "";
  const d = parseExpiryInstant(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  return d.toLocaleString("es", { dateStyle: "short", timeStyle: "short" });
}

function showResult(data) {
  hidePanels();
  lastAlias = data.alias ?? null;

  shortUrlEl.textContent = data.short_url;
  originalUrlEl.textContent = data.original_url;
  clickCountEl.textContent = String(data.click_count ?? 0);

  if (data.expires_at) {
    expiresWrap.classList.remove("hidden");
    expiresAtEl.textContent = formatExpires(data.expires_at);
  } else {
    expiresWrap.classList.add("hidden");
    expiresAtEl.textContent = "";
  }

  resultBox.classList.remove("hidden");
}

async function copyShortUrl() {
  const text = shortUrlEl.textContent || "";
  if (!text) return;

  try {
    await navigator.clipboard.writeText(text);
    copyBtn.textContent = "Copiado";
    window.setTimeout(() => {
      copyBtn.textContent = "Copiar";
    }, 1200);
  } catch {
    copyBtn.textContent = "No se pudo copiar";
    window.setTimeout(() => {
      copyBtn.textContent = "Copiar";
    }, 1400);
  }
}

async function refreshClicks() {
  if (!lastAlias) return;

  refreshClicksBtn.disabled = true;
  const prev = refreshClicksBtn.textContent;
  refreshClicksBtn.textContent = "Consultando...";

  try {
    const res = await fetch(`/api/stats/${encodeURIComponent(lastAlias)}`, {
      method: "GET",
      headers: { Accept: "application/json" },
    });

    const payload = await res.json().catch(() => null);

    if (!res.ok) {
      const detail = payload?.detail;
      const msg = typeof detail === "string" ? detail : "No se pudieron obtener los clics.";
      showError(msg);
      return;
    }

    clickCountEl.textContent = String(payload.click_count ?? 0);

    if (payload.expires_at) {
      expiresWrap.classList.remove("hidden");
      expiresAtEl.textContent = formatExpires(payload.expires_at);
    }

    errorBox.classList.add("hidden");
    if (payload.expired) {
      errorBox.textContent = "Este enlace ya expiro (no redirige).";
      errorBox.classList.remove("hidden");
    }
  } catch {
    showError("No se pudo consultar el contador. Intenta de nuevo.");
  } finally {
    refreshClicksBtn.disabled = false;
    refreshClicksBtn.textContent = prev;
  }
}

tempEnabledEl.addEventListener("change", () => {
  tempHoursEl.disabled = !tempEnabledEl.checked;
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  hidePanels();

  const url = urlInput.value.trim();
  if (!url) {
    showError("Ingresa una URL.");
    return;
  }

  /** @type {{url: string, custom_alias?: string, expires_in_hours?: number}} */
  const body = { url };

  const customAlias = customAliasInput.value.trim();
  if (customAlias) body.custom_alias = customAlias;

  if (tempEnabledEl.checked) {
    const h = Number.parseInt(String(tempHoursEl.value), 10);
    if (!Number.isFinite(h) || h < 1 || h > 8760) {
      showError("Indica validez entre 1 y 8760 horas.");
      return;
    }
    body.expires_in_hours = h;
  }

  submitBtn.disabled = true;
  submitBtn.textContent = "Acortando...";

  try {
    const res = await fetch("/api/shorten", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    const payload = await res.json().catch(() => null);

    if (!res.ok) {
      const detail = payload?.detail;
      if (Array.isArray(detail)) {
        const msg = detail.map((d) => d.msg || d).join(" ");
        showError(msg || "No se pudo validar la URL.");
      } else if (typeof detail === "string") {
        showError(detail);
      } else {
        showError("Ocurrio un error al acortar la URL.");
      }
      return;
    }

    showResult(payload);
  } catch {
    showError("No se pudo conectar con el servidor. Intenta de nuevo.");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Acortar";
  }
});

copyBtn.addEventListener("click", copyShortUrl);
refreshClicksBtn.addEventListener("click", refreshClicks);
