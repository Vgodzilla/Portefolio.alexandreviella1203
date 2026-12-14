/* Interactions publiques : navigation, scrollspy, filtres, carrousel, modales (carte/PDF/vidéo/photo), formulaire contact */

document.addEventListener("DOMContentLoaded", () => {
  initSidebarCollapse();
  initMobileDrawer();
  initScrollSpy();
  initScrollReveal();
  initShowcaseCarousel();
  initProjectFilters();
  initMapFilters();
  initSkillFilters();
  initExperienceFilters();
  initShelfControls();
  initInteractiveSkills();
  initUniversalModal();
  initContactForm();
});

function initSidebarCollapse() {
  const btn = document.getElementById("sidebarCollapseBtn");
  if (!btn) return;

  const storageKey = "portfolio_sidebar_collapsed";
  const applyState = (collapsed) => {
    document.body.classList.toggle("sidebar-collapsed", collapsed);
    btn.setAttribute("aria-expanded", String(!collapsed));
    btn.title = collapsed ? "Agrandir la barre latérale" : "Réduire la barre latérale";
  };

  try {
    if (localStorage.getItem(storageKey) === "true") {
      applyState(true);
    }
  } catch (_) {}

  btn.addEventListener("click", () => {
    const next = !document.body.classList.contains("sidebar-collapsed");
    applyState(next);
    try {
      localStorage.setItem(storageKey, String(next));
    } catch (_) {}
  });
}

function initMobileDrawer() {
  const btn = document.getElementById("mobileMenuBtn");
  const drawer = document.getElementById("mobileDrawer");
  if (!btn || !drawer) return;

  btn.addEventListener("click", () => {
    const isOpen = drawer.classList.toggle("open");
    btn.setAttribute("aria-expanded", String(isOpen));
  });

  drawer.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", () => {
      drawer.classList.remove("open");
      btn.setAttribute("aria-expanded", "false");
    });
  });
}

function initScrollSpy() {
  const navLinks = Array.from(document.querySelectorAll("#sidebarNav .nav-link[data-section]"));
  if (!navLinks.length) return;

  const sections = navLinks
    .map((lnk) => document.getElementById(lnk.dataset.section))
    .filter(Boolean);

  if (!sections.length || !("IntersectionObserver" in window)) return;

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          const id = entry.target.id;
          navLinks.forEach((l) => l.classList.toggle("active", l.dataset.section === id));
        }
      });
    },
    { rootMargin: "-25% 0px -60% 0px", threshold: 0.05 }
  );

  sections.forEach((sec) => observer.observe(sec));
}

function initScrollReveal() {
  const blocks = document.querySelectorAll(".reveal-ready");
  if (!blocks.length) return;
  if (!("IntersectionObserver" in window)) {
    blocks.forEach((b) => b.classList.add("revealed"));
    return;
  }
  const obs = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("revealed");
          obs.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.06 }
  );
  blocks.forEach((b) => obs.observe(b));
}

function initShowcaseCarousel() {
  const slides = Array.from(document.querySelectorAll(".showcase-slide"));
  const dots = Array.from(document.querySelectorAll("[data-slide-dot]"));
  const prevBtn = document.getElementById("showcasePrev");
  const nextBtn = document.getElementById("showcaseNext");
  if (slides.length <= 1) return;

  let current = 0;
  function showSlide(index) {
    current = (index + slides.length) % slides.length;
    slides.forEach((s, i) => s.classList.toggle("active", i === current));
    dots.forEach((d, i) => d.classList.toggle("active", i === current));
  }

  prevBtn?.addEventListener("click", () => showSlide(current - 1));
  nextBtn?.addEventListener("click", () => showSlide(current + 1));
  dots.forEach((dot) => {
    dot.addEventListener("click", () => showSlide(Number(dot.dataset.slideDot)));
  });
}

function initProjectFilters() {
  const searchInput = document.getElementById("projectSearchInput");
  const filterBtns = Array.from(document.querySelectorAll("[data-project-filter]"));
  const cards = Array.from(document.querySelectorAll(".project-card"));
  const emptyState = document.getElementById("projectsEmptyState");
  if (!cards.length) return;

  let activeCategory = "all";

  function applyFilters() {
    const query = (searchInput?.value || "").trim().toLowerCase();
    let visibleCount = 0;

    cards.forEach((card) => {
      const cats = (card.dataset.categories || "").split("|");
      const haystack = card.dataset.search || "";
      const matchCat = activeCategory === "all" || cats.includes(activeCategory);
      const matchSearch = !query || haystack.includes(query);
      const show = matchCat && matchSearch;
      card.style.display = show ? "" : "none";
      if (show) visibleCount += 1;
    });

    if (emptyState) {
      emptyState.style.display = visibleCount === 0 ? "block" : "none";
    }
  }

  filterBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      activeCategory = btn.dataset.projectFilter || "all";
      filterBtns.forEach((b) => b.classList.toggle("active", b === btn));
      applyFilters();
    });
  });

  searchInput?.addEventListener("input", applyFilters);
}

function initMapFilters() {
  const select = document.getElementById("mapFilterSelect");
  const cards = Array.from(document.querySelectorAll(".map-card"));
  if (!select || !cards.length) return;

  select.addEventListener("change", () => {
    const val = select.value || "all";
    cards.forEach((c) => {
      const kind = c.dataset.mapKind;
      const analysis = c.dataset.analysisType;
      const match = val === "all" || val === kind || val === analysis;
      c.style.display = match ? "" : "none";
    });
  });
}

function initSkillFilters() {
  const select = document.getElementById("skillFilterSelect");
  const shelf = document.getElementById("skillsShelf");
  const cards = Array.from(document.querySelectorAll(".skill-shelf-card"));
  const toolkitRow = document.getElementById("toolkitRow");
  if (!select) return;

  select.addEventListener("change", () => {
    const val = select.value || "all";
    if (val === "toolkit") {
      if (shelf) shelf.style.display = "none";
      if (toolkitRow) toolkitRow.style.display = "";
      return;
    }
    if (shelf) shelf.style.display = "";
    cards.forEach((c) => {
      const show = val === "all" || c.dataset.skillCatId === val;
      c.style.display = show ? "" : "none";
    });
    if (toolkitRow) toolkitRow.style.display = val === "all" ? "" : "none";
  });
}

function initExperienceFilters() {
  const select = document.getElementById("expFilterSelect");
  const cards = Array.from(document.querySelectorAll(".exp-shelf-card"));
  if (!select || !cards.length) return;

  select.addEventListener("change", () => {
    const kind = select.value || "all";
    cards.forEach((c) => {
      const show = kind === "all" || c.dataset.expKind === kind;
      c.style.display = show ? "" : "none";
    });
  });
}

function initShelfControls() {
  document.querySelectorAll("[data-shelf-prev], [data-shelf-next]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.dataset.shelfPrev || btn.dataset.shelfNext;
      const shelf = document.getElementById(targetId);
      if (!shelf) return;
      const delta = btn.dataset.shelfPrev ? -360 : 360;
      shelf.scrollBy({ left: delta, behavior: "smooth" });
    });
  });
}

function initInteractiveSkills() {
  document.querySelectorAll("[data-skill-category]").forEach((catCard) => {
    const pills = Array.from(catCard.querySelectorAll(".skill-pill"));
    const output = catCard.querySelector("[data-skill-output]");
    if (!pills.length || !output) return;

    pills.forEach((pill) => {
      pill.addEventListener("click", () => {
        pills.forEach((p) => p.classList.remove("active"));
        pill.classList.add("active");
        output.textContent = pill.dataset.skillDesc || pill.textContent;
      });
    });
  });
}

function initUniversalModal() {
  const modal = document.getElementById("mediaModal");
  const titleEl = document.getElementById("mediaModalTitle");
  const badgeEl = document.getElementById("mediaModalBadge");
  const bodyEl = document.getElementById("mediaModalBody");
  const extEl = document.getElementById("mediaModalExternal");
  const closeBtn = document.getElementById("mediaModalClose");
  if (!modal || !bodyEl) return;

  function closeModal() {
    modal.classList.remove("open");
    bodyEl.innerHTML = "";
    document.body.style.overflow = "";
  }

  function appendMetaPanel(lines) {
    const validLines = lines.filter(([, v]) => Boolean(v));
    if (!validLines.length) return;
    const panel = document.createElement("div");
    panel.className = "modal-meta-panel";
    validLines.forEach(([label, val]) => {
      const row = document.createElement("div");
      if (label) {
        const b = document.createElement("strong");
        b.textContent = `${label} : `;
        row.appendChild(b);
      }
      row.appendChild(document.createTextNode(val));
      panel.appendChild(row);
    });
    bodyEl.appendChild(panel);
  }

  function openModal(trigger) {
    const {
      modalType: type,
      modalTitle: title,
      modalBadge: badge,
      modalSrc: src,
      modalExternal: external,
      modalDesc: desc,
      modalTerritory: territory,
      modalMethod: method,
      modalSources: sources,
    } = trigger.dataset;

    titleEl.textContent = title || "Aperçu";
    badgeEl.textContent = badge || "MÉDIA";

    if (type !== "experience" && type !== "skills" && (external || src)) {
      extEl.href = external || src;
      extEl.style.display = "inline-flex";
    } else {
      extEl.style.display = "none";
    }

    bodyEl.innerHTML = "";
    if (type === "skills") {
      const catDesc = trigger.dataset.skillDesc || "";
      let names = [];
      let details = [];
      try { names = JSON.parse(trigger.dataset.skillItems || "[]"); } catch (_) {}
      try { details = JSON.parse(trigger.dataset.skillDetails || "[]"); } catch (_) {}

      if (catDesc) {
        const p = document.createElement("p");
        p.style.cssText = "margin:0 0 6px;font-size:14.5px;color:var(--text-muted);line-height:1.55;";
        p.textContent = catDesc;
        bodyEl.appendChild(p);
      }

      const panel = document.createElement("div");
      panel.className = "modal-meta-panel";
      panel.style.gap = "12px";
      names.forEach((name, idx) => {
        const item = document.createElement("div");
        item.style.cssText = "padding-bottom:10px;border-bottom:1px solid rgba(255,255,255,0.06);";
        const titleNode = document.createElement("div");
        titleNode.style.cssText = "font-weight:700;font-size:14.5px;color:var(--accent-cyan);margin-bottom:3px;";
        titleNode.textContent = name;
        item.appendChild(titleNode);
        if (details[idx]) {
          const dNode = document.createElement("div");
          dNode.style.cssText = "font-size:13.5px;color:var(--text-secondary);line-height:1.5;";
          dNode.textContent = details[idx];
          item.appendChild(dNode);
        }
        panel.appendChild(item);
      });
      bodyEl.appendChild(panel);
    } else if (type === "experience") {
      const org = trigger.dataset.expOrg || "";
      const dates = trigger.dataset.expDates || "";
      const loc = trigger.dataset.expLocation || "";
      const expDesc = trigger.dataset.expDesc || "";
      let missions = [];
      let skills = [];
      try { missions = JSON.parse(trigger.dataset.expMissions || "[]"); } catch (_) {}
      try { skills = JSON.parse(trigger.dataset.expSkills || "[]"); } catch (_) {}

      appendMetaPanel([
        ["Structure / Établissement", org],
        ["Période", dates],
        ["Localisation", loc],
      ]);

      if (expDesc) {
        const p = document.createElement("p");
        p.style.cssText = "margin:4px 0;font-size:14.5px;color:var(--text-muted);line-height:1.65;";
        p.textContent = expDesc;
        bodyEl.appendChild(p);
      }

      if (missions.length) {
        const h4 = document.createElement("strong");
        h4.style.cssText = "font-size:13px;text-transform:uppercase;letter-spacing:1px;color:var(--accent-cyan);margin-top:6px;";
        h4.textContent = "Missions & réalisations";
        bodyEl.appendChild(h4);

        const ul = document.createElement("ul");
        ul.className = "timeline-missions";
        missions.forEach((m) => {
          const li = document.createElement("li");
          li.textContent = m;
          ul.appendChild(li);
        });
        bodyEl.appendChild(ul);
      }

      if (skills.length) {
        const tagRow = document.createElement("div");
        tagRow.className = "tag-row";
        skills.forEach((s) => {
          const chip = document.createElement("span");
          chip.className = "tag-chip cyan";
          chip.textContent = s;
          tagRow.appendChild(chip);
        });
        bodyEl.appendChild(tagRow);
      }
    } else if (!src) {
      const msg = document.createElement("div");
      msg.className = "video-error-box";
      msg.textContent = "Ressource indisponible ou URL manquante.";
      bodyEl.appendChild(msg);
    } else if (type === "image") {
      const img = document.createElement("img");
      img.src = src;
      img.alt = title || "Visuel";
      img.className = "modal-image-full";
      bodyEl.appendChild(img);
      appendMetaPanel([
        ["", desc],
        ["Territoire", territory],
        ["Méthodologie", method],
        ["Sources", sources],
      ]);
    } else if (type === "pdf") {
      const iframe = document.createElement("iframe");
      iframe.src = src;
      iframe.title = title || "Document PDF";
      iframe.className = "modal-iframe";
      bodyEl.appendChild(iframe);

      const hint = document.createElement("div");
      hint.style.cssText = "font-size:12px;color:var(--text-secondary);";
      hint.textContent = "Si votre navigateur bloque l'aperçu PDF intégré, utilisez le bouton « Ouvrir l'onglet » ci-dessus.";
      bodyEl.appendChild(hint);
      appendMetaPanel([
        ["", desc],
        ["Territoire", territory],
        ["Méthodologie", method],
        ["Sources", sources],
      ]);
    } else if (type === "video") {
      const wrap = document.createElement("div");
      wrap.className = "modal-video-wrap";
      const iframe = document.createElement("iframe");
      iframe.src = src;
      iframe.title = title || "Lecteur vidéo";
      iframe.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture";
      iframe.allowFullscreen = true;
      wrap.appendChild(iframe);
      bodyEl.appendChild(wrap);
      appendMetaPanel([["Description", desc]]);
    } else {
      const iframe = document.createElement("iframe");
      iframe.src = src;
      iframe.title = title || "Carte interactive";
      iframe.className = "modal-iframe";
      bodyEl.appendChild(iframe);
      appendMetaPanel([
        ["", desc],
        ["Territoire", territory],
        ["Méthodologie", method],
        ["Sources", sources],
      ]);
    }

    modal.classList.add("open");
    document.body.style.overflow = "hidden";
  }

  document.addEventListener("click", (evt) => {
    const trigger = evt.target.closest("[data-modal-type]");
    if (!trigger) return;
    evt.preventDefault();
    openModal(trigger);
  });

  document.addEventListener("keydown", (evt) => {
    if (evt.key === "Enter" || evt.key === " ") {
      const trigger = evt.target.closest("[data-modal-type][role='button']");
      if (trigger) {
        evt.preventDefault();
        openModal(trigger);
      }
    }
    if (evt.key === "Escape" && modal.classList.contains("open")) closeModal();
  });

  closeBtn?.addEventListener("click", closeModal);
  modal.addEventListener("click", (evt) => {
    if (evt.target === modal) closeModal();
  });
}

function initContactForm() {
  const form = document.getElementById("contactForm");
  const feedback = document.getElementById("contactFeedback");
  const submitBtn = document.getElementById("contactSubmitBtn");
  if (!form || !feedback) return;

  form.addEventListener("submit", async (evt) => {
    evt.preventDefault();
    feedback.className = "form-feedback";
    feedback.textContent = "";

    const payload = {
      name: form.name.value.trim(),
      email: form.email.value.trim(),
      organization: form.organization.value.trim(),
      subject: form.subject.value.trim(),
      message: form.message.value.trim(),
    };

    if (payload.name.length < 2 || !payload.email.includes("@") || payload.subject.length < 2 || payload.message.length < 10) {
      feedback.className = "form-feedback err";
      feedback.textContent = "Merci de renseigner votre nom, un e-mail valide, un objet et un message d'au moins 10 caractères.";
      return;
    }

    if (document.body.dataset.staticMode === "true") {
      const targetEmail = document.body.dataset.contactEmail || "alexandreviella0@gmail.com";
      const bodyLines = [
        `Nom : ${payload.name}`,
        payload.organization ? `Structure : ${payload.organization}` : "",
        `Email : ${payload.email}`,
        "",
        payload.message,
      ].filter(Boolean).join("\n");
      const mailto = `mailto:${encodeURIComponent(targetEmail)}?subject=${encodeURIComponent(payload.subject)}&body=${encodeURIComponent(bodyLines)}`;
      feedback.className = "form-feedback ok";
      feedback.textContent = `Ouverture de votre messagerie vers ${targetEmail}...`;
      window.location.href = mailto;
      return;
    }

    submitBtn.disabled = true;
    submitBtn.textContent = "Envoi en cours...";

    try {
      const res = await fetch("/api/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Erreur lors de l'envoi.");
      }
      feedback.className = "form-feedback ok";
      feedback.textContent = data.message || "Message envoyé avec succès.";
      form.reset();
    } catch (err) {
      feedback.className = "form-feedback err";
      feedback.textContent = err.message || "Impossible d'enregistrer votre message.";
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "Envoyer le message";
    }
  });
}
