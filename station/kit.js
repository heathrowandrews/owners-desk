/* Shared Owner's Desk window kit helper (window.DeskKit). */
(function () {
  function applyLook(look) {
    document.documentElement.setAttribute("data-look", look || "xp");
  }

  // Inherit look from parent desktop or URL query (?look=xp)
  const params = new URLSearchParams(window.location.search);
  applyLook(params.get("look") || (window.parent && window.parent !== window && window.parent.document.documentElement.getAttribute("data-look")) || "xp");

  window.addEventListener("message", (ev) => {
    if (ev.origin !== location.origin || ev.source !== window.parent) return;
    if (!ev.data || typeof ev.data !== "object") return;
    if (ev.data.desk === "look" && ev.data.look) {
      applyLook(ev.data.look);
    }
  });

  function esc(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  let activeDrop = null;
  let activeBtn = null;

  function closeMenus() {
    if (activeDrop) activeDrop.classList.remove("open");
    if (activeBtn) activeBtn.setAttribute("aria-expanded", "false");
    activeDrop = null;
    activeBtn = null;
  }

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".menubar") && !e.target.closest(".menu-drop")) {
      closeMenus();
    }
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeMenus();
  });

  function buildMenus(container, menus) {
    container.innerHTML = "";
    menus.forEach((menu) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "m-btn";
      btn.textContent = menu.label;
      btn.setAttribute("aria-expanded", "false");

      const drop = document.createElement("div");
      drop.className = "menu-drop";
      menu.items.forEach((item) => {
        if (item === "---") {
          const sep = document.createElement("div");
          sep.className = "sep";
          drop.appendChild(sep);
          return;
        }
        const opt = document.createElement("button");
        opt.type = "button";
        opt.innerHTML = `<span>${esc(item.label)}</span>${item.kbd ? `<span class="muted">${esc(item.kbd)}</span>` : ""}`;
        opt.addEventListener("click", () => {
          closeMenus();
          if (typeof item.run === "function") item.run();
        });
        drop.appendChild(opt);
      });
      document.body.appendChild(drop);

      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const wasOpen = activeDrop === drop;
        closeMenus();
        if (!wasOpen) {
          const rect = btn.getBoundingClientRect();
          drop.style.left = `${Math.max(4, Math.min(rect.left, window.innerWidth - 180))}px`;
          drop.style.top = `${rect.bottom + 1}px`;
          drop.classList.add("open");
          btn.setAttribute("aria-expanded", "true");
          activeDrop = drop;
          activeBtn = btn;
        }
      });

      container.appendChild(btn);
    });
  }

  function showModal(title, bodyHtml, actions) {
    let bg = document.getElementById("desk-kit-modal");
    if (!bg) {
      bg = document.createElement("div");
      bg.id = "desk-kit-modal";
      bg.className = "modal-backdrop";
      document.body.appendChild(bg);
    }
    bg.innerHTML = `
      <div class="modal-box" role="dialog" aria-modal="true">
        <h3>${esc(title)}</h3>
        <div class="modal-content">${bodyHtml}</div>
        <div class="btn-row" id="desk-kit-modal-actions"></div>
      </div>`;
    const row = bg.querySelector("#desk-kit-modal-actions");
    (actions || [{ label: "Close", primary: true }]).forEach((act) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "btn" + (act.primary ? " primary" : "");
      b.textContent = act.label;
      b.addEventListener("click", () => {
        const keepOpen = typeof act.run === "function" ? act.run(bg) === false : false;
        if (!keepOpen) bg.classList.remove("open");
      });
      row.appendChild(b);
    });
    bg.classList.add("open");
    return bg;
  }

  function notifyParent(msg) {
    if (window.parent && window.parent !== window) {
      window.parent.postMessage(msg, location.origin);
    }
  }

  window.DeskKit = {
    esc,
    applyLook,
    buildMenus,
    showModal,
    notifyParent,
    openPiece(slug) {
      notifyParent({ desk: "open-piece", slug });
    },
    refreshDesktop() {
      notifyParent({ desk: "refresh" });
    },
    setLook(look) {
      applyLook(look);
      notifyParent({ desk: "set-look", look });
    },
    async api(path, opts) {
      const res = await fetch(path, Object.assign({
        headers: { "Content-Type": "application/json" },
      }, opts || {}));
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
      return data;
    },
  };
})();
