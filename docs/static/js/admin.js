/* Studio CMS Admin — Gestion complète et intuitive du portfolio sans modifier le code source */

let state = null;
let messages = [];
let uploadCallback = null;

document.addEventListener("DOMContentLoaded", async () => {
  initTabs();
  initTopActions();
  await loadInitialData();
});

function setStatus(text, cls = "") {
  const el = document.getElementById("saveStatus");
  if (!el) return;
  el.textContent = text;
  el.className = `toast-status ${cls}`.trim();
}

function markDirty() {
  setStatus("Modifications non enregistrées", "dirty");
}

function uid(prefix = "id") {
  return `${prefix}-${Math.random().toString(36).slice(2, 8)}`;
}

function initTabs() {
  const tabs = Array.from(document.querySelectorAll(".admin-tab"));
  const panels = Array.from(document.querySelectorAll(".admin-panel"));

  function activate(name) {
    tabs.forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
    panels.forEach((p) => p.classList.toggle("active", p.id === `tab-${name}`));
  }

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => activate(tab.dataset.tab));
  });

  if (window.location.hash) {
    const target = window.location.hash.replace("#", "");
    if (document.getElementById(`tab-${target}`)) activate(target);
  }
}

function initTopActions() {
  document.getElementById("saveAllBtn")?.addEventListener("click", savePortfolio);

  document.getElementById("buildStaticBtn")?.addEventListener("click", async () => {
    setStatus("Génération GitHub Pages (docs/)...", "dirty");
    try {
      const res = await fetch("/api/admin/build-static", { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Erreur d'export statique");
      setStatus(`Dossier docs/ généré (${data.projects_exported} projets)`, "saved");
    } catch (err) {
      setStatus("Erreur export statique", "err");
      alert(err.message);
    }
  });

  document.getElementById("logoutBtn")?.addEventListener("click", async () => {
    await fetch("/api/admin/logout", { method: "POST" });
    window.location.href = "/admin/login";
  });

  document.getElementById("resetDemoBtn")?.addEventListener("click", async () => {
    if (!confirm("Restaurer toutes les données de démonstration ? (Une sauvegarde automatique est conservée dans data/backups/)")) {
      return;
    }
    const res = await fetch("/api/admin/reset-demo", { method: "POST" });
    const data = await res.json();
    if (res.ok) {
      state = data.portfolio;
      renderAll();
      setStatus("Données de démo restaurées", "saved");
    }
  });

  document.getElementById("importJsonInput")?.addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    const res = await fetch("/api/admin/import", { method: "POST", body: fd });
    const data = await res.json();
    if (res.ok) {
      state = data.portfolio;
      renderAll();
      setStatus("Sauvegarde JSON importée", "saved");
    } else {
      alert(data.detail || "Erreur d'importation JSON");
    }
    e.target.value = "";
  });

  const uploader = document.getElementById("globalFileUploader");
  uploader?.addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    if (!file || !uploadCallback) return;
    const { kind, onDone } = uploadCallback;
    const fd = new FormData();
    fd.append("file", file);
    fd.append("kind", kind);
    setStatus("Téléversement en cours...", "dirty");
    try {
      const res = await fetch("/api/admin/upload", { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Échec de l'envoi");
      onDone(data.url);
      markDirty();
    } catch (err) {
      alert(err.message);
      setStatus("Erreur d'envoi", "err");
    } finally {
      e.target.value = "";
      uploadCallback = null;
    }
  });
}

function triggerUpload(kind, accept, onDone) {
  const uploader = document.getElementById("globalFileUploader");
  uploader.accept = accept;
  uploadCallback = { kind, onDone };
  uploader.click();
}

async function loadInitialData() {
  try {
    const [pRes, mRes] = await Promise.all([
      fetch("/api/admin/portfolio"),
      fetch("/api/admin/messages"),
    ]);
    if (pRes.status === 401) {
      window.location.href = "/admin/login";
      return;
    }
    state = await pRes.json();
    messages = mRes.ok ? await mRes.json() : [];
    renderAll();
  } catch (err) {
    setStatus("Erreur de chargement", "err");
  }
}

async function savePortfolio() {
  setStatus("Enregistrement...", "dirty");
  try {
    const res = await fetch("/api/admin/portfolio", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(state),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Erreur de validation");
    state = data.portfolio;
    renderAll();
    setStatus("Modifications enregistrées", "saved");
  } catch (err) {
    setStatus("Erreur lors de la sauvegarde", "err");
    alert(err.message);
  }
}

/* ---------- HELPERS UI RÉUTILISABLES ---------- */

function h(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  Object.entries(attrs).forEach(([k, v]) => {
    if (k === "className") node.className = v;
    else if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2).toLowerCase(), v);
    else if (k === "checked") node.checked = Boolean(v);
    else if (v !== undefined && v !== null) node.setAttribute(k, v);
  });
  (Array.isArray(children) ? children : [children]).forEach((ch) => {
    if (ch === null || ch === undefined) return;
    node.appendChild(typeof ch === "string" ? document.createTextNode(ch) : ch);
  });
  return node;
}

function inputField(label, value, onChange, { type = "text", rows = 3, placeholder = "" } = {}) {
  const wrap = h("div");
  wrap.appendChild(h("label", { className: "field-label" }, label));
  const ctrl =
    type === "textarea"
      ? h("textarea", { className: "field-textarea", rows: String(rows), placeholder })
      : h("input", { className: "field-input", type, placeholder });
  ctrl.value = value ?? "";
  ctrl.addEventListener("input", (e) => {
    onChange(e.target.value);
    markDirty();
  });
  wrap.appendChild(ctrl);
  return wrap;
}

function selectField(label, value, options, onChange) {
  const wrap = h("div");
  wrap.appendChild(h("label", { className: "field-label" }, label));
  const sel = h("select", { className: "field-select" });
  options.forEach((opt) => {
    const val = typeof opt === "string" ? opt : opt.value;
    const text = typeof opt === "string" ? opt : opt.label;
    const o = h("option", { value: val }, text);
    if (val === value) o.selected = true;
    sel.appendChild(o);
  });
  sel.addEventListener("change", (e) => {
    onChange(e.target.value);
    markDirty();
  });
  wrap.appendChild(sel);
  return wrap;
}

function uploadableField(label, value, onChange, kind = "image", accept = "image/*") {
  const wrap = h("div");
  wrap.appendChild(h("label", { className: "field-label" }, label));
  const row = h("div", { className: "upload-inline" });
  const inp = h("input", { className: "field-input", type: "text", placeholder: "URL ou fichier téléversé..." });
  inp.value = value ?? "";
  inp.addEventListener("input", (e) => {
    onChange(e.target.value);
    markDirty();
  });
  const btn = h("button", {
    type: "button",
    className: "btn-mini",
    onclick: () =>
      triggerUpload(kind, accept, (url) => {
        inp.value = url;
        onChange(url);
      }),
  }, "Importer fichier");
  row.append(inp, btn);
  wrap.appendChild(row);
  return wrap;
}

function moveArrayItem(arr, index, delta, rerender) {
  const target = index + delta;
  if (target < 0 || target >= arr.length) return;
  const [item] = arr.splice(index, 1);
  arr.splice(target, 0, item);
  arr.forEach((it, i) => {
    if (typeof it.order === "number") it.order = i + 1;
  });
  markDirty();
  rerender();
}

function renderAll() {
  renderProfileTab();
  renderProjectsTab();
  renderMapsTab();
  renderPublicationsTab();
  renderVideosTab();
  renderSkillsTab();
  renderExperiencesTab();
  renderMessagesTab();
}

/* ---------- 1. PROFIL & CHIFFRES ---------- */
function renderProfileTab() {
  const panel = document.getElementById("tab-profile");
  panel.innerHTML = "";
  const p = state.profile;

  const profileCard = h("section", { className: "cms-card" }, [
    h("div", { className: "cms-card-header" }, h("h2", { style: "margin:0;font-size:18px;" }, "Identité, Hero & Contact")),
    h("div", { className: "cms-row-2" }, [
      inputField("Nom et prénom", p.full_name, (v) => (p.full_name = v)),
      inputField("Intitulé professionnel", p.title, (v) => (p.title = v)),
    ]),
    h("div", { className: "cms-row-3" }, [
      inputField("Domaine d'expertise", p.expertise, (v) => (p.expertise = v)),
      inputField("Localisation (facultative)", p.location, (v) => (p.location = v)),
      inputField("Badge de disponibilité", p.availability_badge, (v) => (p.availability_badge = v)),
    ]),
    h("div", { className: "cms-row-2" }, [
      uploadableField("Photo / Avatar sidebar", p.avatar_url, (v) => (p.avatar_url = v), "image", "image/*"),
      uploadableField("Portrait Hero principal", p.hero_image_url, (v) => (p.hero_image_url = v), "image", "image/*"),
    ]),
    inputField("Texte d'introduction (Hero)", p.hero_intro, (v) => (p.hero_intro = v), { type: "textarea", rows: 3 }),
    h("div", { className: "cms-row-2" }, [
      inputField("Titre À propos", p.about_headline, (v) => (p.about_headline = v), { type: "textarea", rows: 2 }),
      inputField("Texte À propos", p.about_body, (v) => (p.about_body = v), { type: "textarea", rows: 2 }),
    ]),
    h("div", { className: "cms-row-3" }, [
      uploadableField("CV téléchargeable (PDF)", p.cv_url, (v) => (p.cv_url = v), "pdf", ".pdf"),
      inputField("Libellé bouton CV", p.cv_label, (v) => (p.cv_label = v)),
      inputField("E-mail de contact", p.email, (v) => (p.email = v)),
    ]),
    inputField("Message section Contact", p.contact_intro, (v) => (p.contact_intro = v), { type: "textarea", rows: 2 }),
    inputField("Bandeau d'avertissement démo (laisser vide pour masquer une fois vos vrais contenus ajoutés)", p.demo_notice, (v) => (p.demo_notice = v)),
  ]);

  // Liens sociaux
  const socialsList = h("div", { style: "display:flex;flex-direction:column;gap:10px;" });
  p.socials.forEach((soc, i) => {
    socialsList.appendChild(
      h("div", { className: "sub-block-item" }, [
        h("div", { className: "cms-row-3" }, [
          inputField("Libellé", soc.label, (v) => (soc.label = v)),
          inputField("URL", soc.url, (v) => (soc.url = v)),
          selectField("Icône", soc.icon, ["linkedin", "mail", "book", "globe", "film"], (v) => (soc.icon = v)),
        ]),
        h("div", { style: "display:flex;justify-content:flex-end;" }, [
          h("button", {
            type: "button",
            className: "btn-mini danger",
            onclick: () => {
              p.socials.splice(i, 1);
              markDirty();
              renderProfileTab();
            },
          }, "Supprimer ce lien"),
        ]),
      ])
    );
  });

  profileCard.appendChild(
    h("div", { style: "margin-top:8px;" }, [
      h("div", { style: "display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;" }, [
        h("strong", {}, "Réseaux & liens professionnels"),
        h("button", {
          type: "button",
          className: "btn-mini",
          onclick: () => {
            p.socials.push({ label: "LinkedIn", url: "https://", icon: "linkedin" });
            markDirty();
            renderProfileTab();
          },
        }, "+ Ajouter un lien"),
      ]),
      socialsList,
    ])
  );

  // Chiffres clés
  const statsCard = h("section", { className: "cms-card" }, [
    h("div", { className: "cms-card-header" }, [
      h("h2", { style: "margin:0;font-size:18px;" }, "Quelques chiffres clés (modifiables manuellement)"),
      h("button", {
        type: "button",
        className: "btn-mini",
        onclick: () => {
          state.key_figures.push({ id: uid("kf"), value: "0", label: "Nouvel indicateur", detail: "", is_demo: false });
          markDirty();
          renderProfileTab();
        },
      }, "+ Ajouter un indicateur"),
    ]),
  ]);

  state.key_figures.forEach((kf, i) => {
    const chk = h("input", { type: "checkbox", checked: kf.is_demo });
    chk.addEventListener("change", (e) => {
      kf.is_demo = e.target.checked;
      markDirty();
    });
    statsCard.appendChild(
      h("div", { className: "sub-block-item" }, [
        h("div", { className: "cms-row-3" }, [
          inputField("Valeur", kf.value, (v) => (kf.value = v)),
          inputField("Libellé", kf.label, (v) => (kf.label = v)),
          inputField("Précision", kf.detail, (v) => (kf.detail = v)),
        ]),
        h("div", { style: "display:flex;justify-content:space-between;align-items:center;" }, [
          h("label", { style: "font-size:12.5px;display:flex;align-items:center;gap:6px;" }, [chk, "Badge Exemple"]),
          h("button", {
            type: "button",
            className: "btn-mini danger",
            onclick: () => {
              state.key_figures.splice(i, 1);
              markDirty();
              renderProfileTab();
            },
          }, "Supprimer"),
        ]),
      ])
    );
  });

  panel.append(profileCard, statsCard);
}

/* ---------- 2. PROJETS ---------- */
function renderProjectsTab() {
  const panel = document.getElementById("tab-projects");
  panel.innerHTML = "";

  // Gestion des catégories globales
  const catsCard = h("section", { className: "cms-card" }, [
    h("div", { className: "cms-card-header" }, [
      h("h2", { style: "margin:0;font-size:17px;" }, "Catégories de filtres des projets"),
    ]),
    inputField(
      "Catégories (séparées par des virgules)",
      state.project_categories.join(", "),
      (v) => {
        state.project_categories = v.split(",").map((s) => s.trim()).filter(Boolean);
      }
    ),
  ]);

  const headerBar = h("div", { style: "display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;" }, [
    h("h2", { style: "margin:0;font-size:20px;" }, `Bibliothèque de projets (${state.projects.length})`),
    h("button", {
      type: "button",
      className: "btn-pill btn-pill-primary",
      onclick: () => {
        state.projects.unshift({
          id: uid("prj"),
          slug: uid("nouveau-projet"),
          title: "Nouveau projet",
          subtitle: "",
          project_nature: "Diagnostic territorial",
          category: state.project_categories[0] || "Urbanisme",
          categories: [state.project_categories[0] || "Urbanisme"],
          period: "2026",
          territory: "",
          scale: "",
          cover_image: "/static/demo/cover-littoral.png",
          summary: "",
          keywords: [],
          featured: false,
          order: 1,
          is_demo: false,
          interactive_map_url: "",
          blocks: [
            { id: uid("blk"), type: "context", title: "Présentation et contexte", enabled: true, content: "", items: [] },
            { id: uid("blk"), type: "problem", title: "Problématique", enabled: true, content: "", items: [] },
            { id: uid("blk"), type: "objectives", title: "Objectifs", enabled: true, content: "", items: [] },
            { id: uid("blk"), type: "methodology", title: "Méthodologie", enabled: true, content: "", items: [] },
            { id: uid("blk"), type: "results", title: "Résultats et conclusions", enabled: true, content: "", items: [] },
          ],
          maps: [],
          photos: [],
          documents: [],
          external_links: [],
          linked_video_urls: [],
        });
        state.projects.forEach((p, idx) => (p.order = idx + 1));
        markDirty();
        renderProjectsTab();
      },
    }, "+ Ajouter un projet"),
  ]);

  panel.append(catsCard, headerBar);

  state.projects.forEach((proj, idx) => {
    const featuredChk = h("input", { type: "checkbox", checked: proj.featured });
    featuredChk.addEventListener("change", (e) => {
      proj.featured = e.target.checked;
      markDirty();
    });

    const demoChk = h("input", { type: "checkbox", checked: proj.is_demo });
    demoChk.addEventListener("change", (e) => {
      proj.is_demo = e.target.checked;
      markDirty();
    });

    const card = h("article", { className: "cms-card" }, [
      h("div", { className: "cms-card-header" }, [
        h("div", { style: "display:flex;align-items:center;gap:10px;flex-wrap:wrap;" }, [
          h("span", { className: "tag-chip cyan" }, `#${idx + 1}`),
          h("strong", {}, proj.title || "Projet sans titre"),
          h("label", { style: "font-size:12px;display:flex;align-items:center;gap:5px;cursor:pointer;" }, [featuredChk, "Mettre en avant"]),
          h("label", { style: "font-size:12px;display:flex;align-items:center;gap:5px;cursor:pointer;" }, [demoChk, "Exemple"]),
        ]),
        h("div", { style: "display:flex;gap:6px;flex-wrap:wrap;" }, [
          h("button", { type: "button", className: "btn-mini", onclick: () => moveArrayItem(state.projects, idx, -1, renderProjectsTab) }, "↑ Monter"),
          h("button", { type: "button", className: "btn-mini", onclick: () => moveArrayItem(state.projects, idx, 1, renderProjectsTab) }, "↓ Descendre"),
          h("button", {
            type: "button",
            className: "btn-mini danger",
            onclick: () => {
              if (!confirm(`Supprimer le projet « ${proj.title} » ?`)) return;
              state.projects.splice(idx, 1);
              markDirty();
              renderProjectsTab();
            },
          }, "Supprimer"),
        ]),
      ]),
      h("div", { className: "cms-row-2" }, [
        inputField("Titre du projet", proj.title, (v) => (proj.title = v)),
        inputField("Slug URL (/projets/...)", proj.slug, (v) => (proj.slug = v)),
      ]),
      h("div", { className: "cms-row-3" }, [
        inputField("Nature du projet", proj.project_nature, (v) => (proj.project_nature = v)),
        selectField("Catégorie principale", proj.category, state.project_categories, (v) => {
          proj.category = v;
          if (!proj.categories.includes(v)) proj.categories.push(v);
        }),
        inputField("Période / Date", proj.period, (v) => (proj.period = v)),
      ]),
      h("div", { className: "cms-row-3" }, [
        inputField("Territoire d'étude", proj.territory, (v) => (proj.territory = v)),
        inputField("Échelle", proj.scale, (v) => (proj.scale = v)),
        inputField("Mots-clés (virgules)", (proj.keywords || []).join(", "), (v) => {
          proj.keywords = v.split(",").map((s) => s.trim()).filter(Boolean);
        }),
      ]),
      inputField("Sous-titre", proj.subtitle, (v) => (proj.subtitle = v)),
      inputField("Résumé court (carte)", proj.summary, (v) => (proj.summary = v), { type: "textarea", rows: 2 }),
      h("div", { className: "cms-row-2" }, [
        uploadableField("Image de couverture", proj.cover_image, (v) => (proj.cover_image = v), "image", "image/*"),
        uploadableField("Carte interactive intégrée (URL ou .html QGIS2Web)", proj.interactive_map_url, (v) => (proj.interactive_map_url = v), "map_html", ".html,.htm"),
      ]),
    ]);

    // Catégories multiples (cases à cocher)
    const multiCatWrap = h("div", { style: "display:flex;gap:8px;flex-wrap:wrap;align-items:center;" }, [
      h("span", { className: "field-label", style: "margin:0;" }, "Filtres actifs :"),
    ]);
    state.project_categories.forEach((cat) => {
      const box = h("input", { type: "checkbox", checked: (proj.categories || []).includes(cat) });
      box.addEventListener("change", (e) => {
        proj.categories = proj.categories || [];
        if (e.target.checked && !proj.categories.includes(cat)) proj.categories.push(cat);
        if (!e.target.checked) proj.categories = proj.categories.filter((c) => c !== cat);
        markDirty();
      });
      multiCatWrap.appendChild(
        h("label", { className: "tag-chip", style: "display:inline-flex;align-items:center;gap:5px;cursor:pointer;" }, [box, cat])
      );
    });
    card.appendChild(multiCatWrap);

    // Blocs personnalisables du projet
    const details = h("details", { style: "margin-top:6px;" }, [
      h("summary", { style: "cursor:pointer;font-weight:700;color:var(--accent-cyan);font-size:13.5px;" }, `Structurer la page détaillée (${(proj.blocks || []).length} blocs, cartes, photos, PDF, vidéos, liens)`),
    ]);

    const blocksWrap = h("div", { style: "display:flex;flex-direction:column;gap:10px;margin-top:12px;" });
    (proj.blocks || []).forEach((blk, bIdx) => {
      const enChk = h("input", { type: "checkbox", checked: blk.enabled });
      enChk.addEventListener("change", (e) => {
        blk.enabled = e.target.checked;
        markDirty();
      });
      blocksWrap.appendChild(
        h("div", { className: "sub-block-item" }, [
          h("div", { style: "display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;" }, [
            h("label", { style: "display:flex;align-items:center;gap:6px;font-weight:700;font-size:13px;" }, [enChk, `Bloc : ${blk.title}`]),
            h("div", { style: "display:flex;gap:6px;" }, [
              h("button", { type: "button", className: "btn-mini", onclick: () => moveArrayItem(proj.blocks, bIdx, -1, renderProjectsTab) }, "↑"),
              h("button", { type: "button", className: "btn-mini", onclick: () => moveArrayItem(proj.blocks, bIdx, 1, renderProjectsTab) }, "↓"),
              h("button", {
                type: "button",
                className: "btn-mini danger",
                onclick: () => {
                  proj.blocks.splice(bIdx, 1);
                  markDirty();
                  renderProjectsTab();
                },
              }, "✕"),
            ]),
          ]),
          h("div", { className: "cms-row-2" }, [
            selectField("Type", blk.type, ["context", "problem", "objectives", "methodology", "territory", "results", "custom"], (v) => (blk.type = v)),
            inputField("Titre du bloc", blk.title, (v) => (blk.title = v)),
          ]),
          inputField("Contenu texte", blk.content, (v) => (blk.content = v), { type: "textarea", rows: 2 }),
          inputField("Liste à puces (1 ligne par élément)", (blk.items || []).join("\n"), (v) => {
            blk.items = v.split("\n").map((s) => s.trim()).filter(Boolean);
          }, { type: "textarea", rows: 2 }),
        ])
      );
    });

    blocksWrap.appendChild(
      h("button", {
        type: "button",
        className: "btn-mini",
        style: "width:fit-content;",
        onclick: () => {
          proj.blocks.push({ id: uid("blk"), type: "custom", title: "Nouvelle section", enabled: true, content: "", items: [] });
          markDirty();
          renderProjectsTab();
        },
      }, "+ Ajouter un bloc texte / liste")
    );

    // Médias liés (cartes, photos, PDF, vidéos, liens)
    const mediaSection = h("div", { style: "display:flex;flex-direction:column;gap:12px;margin-top:14px;" });

    // Cartes & Photos
    [
      { key: "maps", label: "Cartes et illustrations associées" },
      { key: "photos", label: "Photographies" },
    ].forEach(({ key, label }) => {
      const list = proj[key] || [];
      const box = h("div", { className: "sub-block-item" }, [
        h("div", { style: "display:flex;justify-content:space-between;align-items:center;" }, [
          h("strong", { style: "font-size:13px;" }, label),
          h("button", {
            type: "button",
            className: "btn-mini",
            onclick: () => {
              proj[key] = proj[key] || [];
              proj[key].push({ url: "", caption: "" });
              markDirty();
              renderProjectsTab();
            },
          }, "+ Ajouter"),
        ]),
      ]);
      list.forEach((m, mi) => {
        box.appendChild(
          h("div", { className: "cms-row-2", style: "align-items:end;" }, [
            uploadableField("Image", m.url, (v) => (m.url = v), "image", "image/*"),
            h("div", { style: "display:flex;gap:8px;align-items:end;" }, [
              h("div", { style: "flex:1;" }, inputField("Légende", m.caption, (v) => (m.caption = v))),
              h("button", {
                type: "button",
                className: "btn-mini danger",
                onclick: () => {
                  proj[key].splice(mi, 1);
                  markDirty();
                  renderProjectsTab();
                },
              }, "✕"),
            ]),
          ])
        );
      });
      mediaSection.appendChild(box);
    });

    // Documents PDF
    const docsBox = h("div", { className: "sub-block-item" }, [
      h("div", { style: "display:flex;justify-content:space-between;align-items:center;" }, [
        h("strong", { style: "font-size:13px;" }, "Documents téléchargeables (PDF)"),
        h("button", {
          type: "button",
          className: "btn-mini",
          onclick: () => {
            proj.documents = proj.documents || [];
            proj.documents.push({ title: "Document PDF", url: "", file_type: "PDF", size_label: "" });
            markDirty();
            renderProjectsTab();
          },
        }, "+ Ajouter un PDF"),
      ]),
    ]);
    (proj.documents || []).forEach((doc, di) => {
      docsBox.appendChild(
        h("div", { className: "cms-row-2", style: "align-items:end;" }, [
          inputField("Titre du document", doc.title, (v) => (doc.title = v)),
          h("div", { style: "display:flex;gap:8px;align-items:end;" }, [
            h("div", { style: "flex:1;" }, uploadableField("Fichier PDF", doc.url, (v) => (doc.url = v), "pdf", ".pdf")),
            h("button", {
              type: "button",
              className: "btn-mini danger",
              onclick: () => {
                proj.documents.splice(di, 1);
                markDirty();
                renderProjectsTab();
              },
            }, "✕"),
          ]),
        ])
      );
    });
    mediaSection.appendChild(docsBox);

    // Vidéos par URL & Liens externes
    mediaSection.appendChild(
      inputField("URLs vidéos liées (1 URL YouTube/Vimeo par ligne)", (proj.linked_video_urls || []).join("\n"), (v) => {
        proj.linked_video_urls = v.split("\n").map((s) => s.trim()).filter(Boolean);
      }, { type: "textarea", rows: 2 })
    );

    const linksBox = h("div", { className: "sub-block-item" }, [
      h("div", { style: "display:flex;justify-content:space-between;align-items:center;" }, [
        h("strong", { style: "font-size:13px;" }, "Liens externes"),
        h("button", {
          type: "button",
          className: "btn-mini",
          onclick: () => {
            proj.external_links = proj.external_links || [];
            proj.external_links.push({ label: "Référence externe", url: "https://" });
            markDirty();
            renderProjectsTab();
          },
        }, "+ Ajouter un lien"),
      ]),
    ]);
    (proj.external_links || []).forEach((lnk, li) => {
      linksBox.appendChild(
        h("div", { className: "cms-row-2", style: "align-items:end;" }, [
          inputField("Libellé", lnk.label, (v) => (lnk.label = v)),
          h("div", { style: "display:flex;gap:8px;align-items:end;" }, [
            h("div", { style: "flex:1;" }, inputField("URL", lnk.url, (v) => (lnk.url = v))),
            h("button", {
              type: "button",
              className: "btn-mini danger",
              onclick: () => {
                proj.external_links.splice(li, 1);
                markDirty();
                renderProjectsTab();
              },
            }, "✕"),
          ]),
        ])
      );
    });
    mediaSection.appendChild(linksBox);

    details.append(blocksWrap, mediaSection);
    card.appendChild(details);
    panel.appendChild(card);
  });
}

/* ---------- 3. CARTOGRAPHIE & SIG ---------- */
function renderMapsTab() {
  const panel = document.getElementById("tab-maps");
  panel.innerHTML = "";
  panel.appendChild(
    h("div", { style: "display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;" }, [
      h("h2", { style: "margin:0;font-size:20px;" }, `Cartes & productions SIG (${state.gis_maps.length})`),
      h("button", {
        type: "button",
        className: "btn-pill btn-pill-primary",
        onclick: () => {
          state.gis_maps.unshift({
            id: uid("map"),
            title: "Nouvelle carte",
            description: "",
            map_kind: "static",
            format_label: "PNG HD",
            analysis_type: "Cartographie thématique",
            territory: "",
            methodology: "",
            data_sources: "",
            preview_image: "/static/demo/carte-submersion-hd.png",
            asset_url: "",
            external_url: "",
            year: "2026",
            order: 1,
            is_demo: false,
          });
          markDirty();
          renderMapsTab();
        },
      }, "+ Ajouter une carte"),
    ])
  );

  state.gis_maps.forEach((mp, i) => {
    const demoChk = h("input", { type: "checkbox", checked: mp.is_demo });
    demoChk.addEventListener("change", (e) => {
      mp.is_demo = e.target.checked;
      markDirty();
    });
    panel.appendChild(
      h("article", { className: "cms-card" }, [
        h("div", { className: "cms-card-header" }, [
          h("div", { style: "display:flex;align-items:center;gap:10px;" }, [
            h("strong", {}, mp.title),
            h("label", { style: "font-size:12px;display:flex;align-items:center;gap:5px;" }, [demoChk, "Exemple"]),
          ]),
          h("div", { style: "display:flex;gap:6px;" }, [
            h("button", { type: "button", className: "btn-mini", onclick: () => moveArrayItem(state.gis_maps, i, -1, renderMapsTab) }, "↑"),
            h("button", { type: "button", className: "btn-mini", onclick: () => moveArrayItem(state.gis_maps, i, 1, renderMapsTab) }, "↓"),
            h("button", {
              type: "button",
              className: "btn-mini danger",
              onclick: () => {
                state.gis_maps.splice(i, 1);
                markDirty();
                renderMapsTab();
              },
            }, "Supprimer"),
          ]),
        ]),
        h("div", { className: "cms-row-3" }, [
          inputField("Titre de la carte", mp.title, (v) => (mp.title = v)),
          selectField("Type", mp.map_kind, [{ value: "static", label: "Statique (PNG/JPG/PDF)" }, { value: "interactive", label: "Interactive (HTML/QGIS/Leaflet/URL)" }], (v) => (mp.map_kind = v)),
          inputField("Format affiché (PNG HD, Leaflet, QGIS2Web...)", mp.format_label, (v) => (mp.format_label = v)),
        ]),
        h("div", { className: "cms-row-3" }, [
          selectField("Catégorie d'analyse", mp.analysis_type, ["Cartographie thématique", "Analyse spatiale", "Comparaison de scénarios", "Cartographie des risques", "Dynamiques territoriales"], (v) => (mp.analysis_type = v)),
          inputField("Territoire concerné", mp.territory, (v) => (mp.territory = v)),
          inputField("Année", mp.year, (v) => (mp.year = v)),
        ]),
        inputField("Description", mp.description, (v) => (mp.description = v), { type: "textarea", rows: 2 }),
        h("div", { className: "cms-row-2" }, [
          inputField("Méthodologie", mp.methodology, (v) => (mp.methodology = v)),
          inputField("Sources de données", mp.data_sources, (v) => (mp.data_sources = v)),
        ]),
        h("div", { className: "cms-row-3" }, [
          uploadableField("Aperçu vignette (PNG/JPG)", mp.preview_image, (v) => (mp.preview_image = v), "image", "image/*"),
          uploadableField("Fichier carte (PNG/PDF/HTML)", mp.asset_url, (v) => (mp.asset_url = v), "map_html", ".png,.jpg,.jpeg,.webp,.pdf,.html,.htm"),
          inputField("Lien externe (Mapbox, uMap, ArcGIS Online...)", mp.external_url, (v) => (mp.external_url = v)),
        ]),
      ])
    );
  });
}

/* ---------- 4. RECHERCHE & PUBLICATIONS ---------- */
function renderPublicationsTab() {
  const panel = document.getElementById("tab-publications");
  panel.innerHTML = "";
  const natures = [
    "Mémoire universitaire",
    "Thèse de doctorat",
    "Rapport d'étude",
    "Article scientifique",
    "Note de synthèse",
    "Étude territoriale",
    "Communication / Présentation",
  ];

  panel.appendChild(
    h("div", { style: "display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;" }, [
      h("h2", { style: "margin:0;font-size:20px;" }, `Publications & travaux (${state.publications.length})`),
      h("button", {
        type: "button",
        className: "btn-pill btn-pill-primary",
        onclick: () => {
          state.publications.unshift({
            id: uid("pub"),
            title: "Nouvelle publication",
            nature: "Mémoire universitaire",
            author: state.profile.full_name,
            year: "2026",
            research_domain: "",
            abstract: "",
            keywords: [],
            pdf_url: "",
            external_url: "",
            order: 1,
            is_demo: false,
          });
          markDirty();
          renderPublicationsTab();
        },
      }, "+ Ajouter une publication"),
    ])
  );

  state.publications.forEach((pub, i) => {
    panel.appendChild(
      h("article", { className: "cms-card" }, [
        h("div", { className: "cms-card-header" }, [
          h("strong", {}, pub.title),
          h("div", { style: "display:flex;gap:6px;" }, [
            h("button", { type: "button", className: "btn-mini", onclick: () => moveArrayItem(state.publications, i, -1, renderPublicationsTab) }, "↑"),
            h("button", { type: "button", className: "btn-mini", onclick: () => moveArrayItem(state.publications, i, 1, renderPublicationsTab) }, "↓"),
            h("button", {
              type: "button",
              className: "btn-mini danger",
              onclick: () => {
                state.publications.splice(i, 1);
                markDirty();
                renderPublicationsTab();
              },
            }, "Supprimer"),
          ]),
        ]),
        h("div", { className: "cms-row-3" }, [
          inputField("Titre", pub.title, (v) => (pub.title = v)),
          selectField("Nature exacte", pub.nature, natures, (v) => (pub.nature = v)),
          inputField("Année", pub.year, (v) => (pub.year = v)),
        ]),
        h("div", { className: "cms-row-3" }, [
          inputField("Auteur(s)", pub.author, (v) => (pub.author = v)),
          inputField("Domaine de recherche", pub.research_domain, (v) => (pub.research_domain = v)),
          inputField("Mots-clés (virgules)", (pub.keywords || []).join(", "), (v) => {
            pub.keywords = v.split(",").map((s) => s.trim()).filter(Boolean);
          }),
        ]),
        inputField("Résumé", pub.abstract, (v) => (pub.abstract = v), { type: "textarea", rows: 3 }),
        h("div", { className: "cms-row-2" }, [
          uploadableField("Document PDF (pour lecture intégrée)", pub.pdf_url, (v) => (pub.pdf_url = v), "pdf", ".pdf"),
          inputField("Lien vers publication externe (HAL, DOI...)", pub.external_url, (v) => (pub.external_url = v)),
        ]),
      ])
    );
  });
}

/* ---------- 5. AUDIOVISUEL PAR URL ---------- */
function renderVideosTab() {
  const panel = document.getElementById("tab-videos");
  panel.innerHTML = "";
  panel.appendChild(
    h("div", { style: "display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;" }, [
      h("h2", { style: "margin:0;font-size:20px;" }, `Vidéos par URL (${state.videos.length})`),
      h("button", {
        type: "button",
        className: "btn-pill btn-pill-primary",
        onclick: () => {
          state.videos.unshift({
            id: uid("vid"),
            title: "Nouvelle vidéo",
            description: "",
            video_url: "",
            thumbnail_url: "",
            date: "2026",
            category: "Présentations de projets",
            order: 1,
            is_demo: false,
          });
          markDirty();
          renderVideosTab();
        },
      }, "+ Ajouter une vidéo"),
    ])
  );

  state.videos.forEach((vid, i) => {
    const checkMsg = h("div", { style: "font-size:12.5px;color:var(--text-secondary);" });
    const testBtn = h("button", {
      type: "button",
      className: "btn-mini",
      onclick: async () => {
        const res = await fetch(`/api/video/preview?url=${encodeURIComponent(vid.video_url || "")}`);
        const info = await res.json();
        if (info.valid) {
          checkMsg.style.color = "#8be0b6";
          checkMsg.textContent = `URL valide (${info.provider}) — Intégration prête.`;
        } else {
          checkMsg.style.color = "#ffb8c0";
          checkMsg.textContent = info.error_message;
        }
      },
    }, "Vérifier l'URL vidéo");

    panel.appendChild(
      h("article", { className: "cms-card" }, [
        h("div", { className: "cms-card-header" }, [
          h("strong", {}, vid.title),
          h("div", { style: "display:flex;gap:6px;" }, [
            testBtn,
            h("button", { type: "button", className: "btn-mini", onclick: () => moveArrayItem(state.videos, i, -1, renderVideosTab) }, "↑"),
            h("button", { type: "button", className: "btn-mini", onclick: () => moveArrayItem(state.videos, i, 1, renderVideosTab) }, "↓"),
            h("button", {
              type: "button",
              className: "btn-mini danger",
              onclick: () => {
                state.videos.splice(i, 1);
                markDirty();
                renderVideosTab();
              },
            }, "Supprimer"),
          ]),
        ]),
        checkMsg,
        h("div", { className: "cms-row-3" }, [
          inputField("Titre", vid.title, (v) => (vid.title = v)),
          selectField("Catégorie", vid.category, ["Présentations de projets", "Vidéos documentaires", "Reportages de terrain", "Présentations universitaires", "Vidéos de communication", "Productions personnelles"], (v) => (vid.category = v)),
          inputField("Date / Année", vid.date, (v) => (vid.date = v)),
        ]),
        h("div", { className: "cms-row-2" }, [
          inputField("URL vidéo (YouTube, Vimeo, Dailymotion, /embed/)", vid.video_url, (v) => (vid.video_url = v)),
          uploadableField("Miniature personnalisée (facultative)", vid.thumbnail_url, (v) => (vid.thumbnail_url = v), "image", "image/*"),
        ]),
        inputField("Description", vid.description, (v) => (vid.description = v), { type: "textarea", rows: 2 }),
      ])
    );
  });
}

/* ---------- 6. COMPÉTENCES ---------- */
function renderSkillsTab() {
  const panel = document.getElementById("tab-skills");
  panel.innerHTML = "";
  panel.appendChild(
    h("div", { style: "display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;" }, [
      h("h2", { style: "margin:0;font-size:20px;" }, "Catégories de compétences"),
      h("button", {
        type: "button",
        className: "btn-pill btn-pill-primary",
        onclick: () => {
          state.skill_categories.push({
            id: uid("cat"),
            name: "Nouvelle catégorie",
            icon: "compass",
            accent: "cyan",
            description: "",
            skills: [{ id: uid("sk"), name: "Nouvelle compétence", description: "" }],
          });
          markDirty();
          renderSkillsTab();
        },
      }, "+ Ajouter une catégorie"),
    ])
  );

  state.skill_categories.forEach((cat, ci) => {
    const card = h("article", { className: "cms-card" }, [
      h("div", { className: "cms-card-header" }, [
        h("strong", {}, cat.name),
        h("div", { style: "display:flex;gap:6px;" }, [
          h("button", {
            type: "button",
            className: "btn-mini",
            onclick: () => {
              cat.skills.push({ id: uid("sk"), name: "Compétence", description: "" });
              markDirty();
              renderSkillsTab();
            },
          }, "+ Ajouter compétence"),
          h("button", {
            type: "button",
            className: "btn-mini danger",
            onclick: () => {
              state.skill_categories.splice(ci, 1);
              markDirty();
              renderSkillsTab();
            },
          }, "Supprimer catégorie"),
        ]),
      ]),
      h("div", { className: "cms-row-2" }, [
        inputField("Nom de la catégorie", cat.name, (v) => (cat.name = v)),
        inputField("Description", cat.description, (v) => (cat.description = v)),
      ]),
    ]);

    cat.skills.forEach((sk, si) => {
      card.appendChild(
        h("div", { className: "cms-row-2 sub-block-item", style: "align-items:end;" }, [
          inputField("Compétence", sk.name, (v) => (sk.name = v)),
          h("div", { style: "display:flex;gap:8px;align-items:end;" }, [
            h("div", { style: "flex:1;" }, inputField("Précision affichée au clic", sk.description, (v) => (sk.description = v))),
            h("button", {
              type: "button",
              className: "btn-mini danger",
              onclick: () => {
                cat.skills.splice(si, 1);
                markDirty();
                renderSkillsTab();
              },
            }, "✕"),
          ]),
        ])
      );
    });

    panel.appendChild(card);
  });
}

/* ---------- 7. EXPÉRIENCES & FORMATION ---------- */
function renderExperiencesTab() {
  const panel = document.getElementById("tab-experiences");
  panel.innerHTML = "";
  const kinds = ["Formation universitaire", "Expérience professionnelle", "Stage", "Mobilité internationale", "Projet de recherche"];

  panel.appendChild(
    h("div", { style: "display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;" }, [
      h("h2", { style: "margin:0;font-size:20px;" }, `Expériences & formation (${state.experiences.length})`),
      h("button", {
        type: "button",
        className: "btn-pill btn-pill-primary",
        onclick: () => {
          state.experiences.unshift({
            id: uid("exp"),
            kind: "Formation universitaire",
            title: "Nouvel intitulé",
            organization: "",
            dates: "2026",
            location: "",
            description: "",
            missions: [],
            skills: [],
            order: 1,
            is_demo: false,
          });
          markDirty();
          renderExperiencesTab();
        },
      }, "+ Ajouter une entrée"),
    ])
  );

  state.experiences.forEach((exp, i) => {
    panel.appendChild(
      h("article", { className: "cms-card" }, [
        h("div", { className: "cms-card-header" }, [
          h("strong", {}, `${exp.kind} — ${exp.title}`),
          h("div", { style: "display:flex;gap:6px;" }, [
            h("button", { type: "button", className: "btn-mini", onclick: () => moveArrayItem(state.experiences, i, -1, renderExperiencesTab) }, "↑"),
            h("button", { type: "button", className: "btn-mini", onclick: () => moveArrayItem(state.experiences, i, 1, renderExperiencesTab) }, "↓"),
            h("button", {
              type: "button",
              className: "btn-mini danger",
              onclick: () => {
                state.experiences.splice(i, 1);
                markDirty();
                renderExperiencesTab();
              },
            }, "Supprimer"),
          ]),
        ]),
        h("div", { className: "cms-row-3" }, [
          selectField("Type de parcours", exp.kind, kinds, (v) => (exp.kind = v)),
          inputField("Intitulé", exp.title, (v) => (exp.title = v)),
          inputField("Structure / Établissement", exp.organization, (v) => (exp.organization = v)),
        ]),
        h("div", { className: "cms-row-2" }, [
          inputField("Dates", exp.dates, (v) => (exp.dates = v)),
          inputField("Localisation", exp.location, (v) => (exp.location = v)),
        ]),
        inputField("Description", exp.description, (v) => (exp.description = v), { type: "textarea", rows: 2 }),
        h("div", { className: "cms-row-2" }, [
          inputField("Missions (1 ligne par mission)", (exp.missions || []).join("\n"), (v) => {
            exp.missions = v.split("\n").map((s) => s.trim()).filter(Boolean);
          }, { type: "textarea", rows: 3 }),
          inputField("Compétences mobilisées (virgules)", (exp.skills || []).join(", "), (v) => {
            exp.skills = v.split(",").map((s) => s.trim()).filter(Boolean);
          }),
        ]),
      ])
    );
  });
}

/* ---------- 8. MESSAGES REÇUS ---------- */
function renderMessagesTab() {
  const panel = document.getElementById("tab-messages");
  panel.innerHTML = "";
  panel.appendChild(h("h2", { style: "margin:0;font-size:20px;" }, `Messages de contact (${messages.length})`));

  if (!messages.length) {
    panel.appendChild(h("div", { className: "empty-state" }, "Aucun message reçu pour le moment."));
    return;
  }

  messages.forEach((m) => {
    panel.appendChild(
      h("article", { className: "cms-card" }, [
        h("div", { className: "cms-card-header" }, [
          h("div", {}, [
            h("span", { className: `tag-chip ${m.read ? "" : "cyan"}`, style: "margin-right:8px;" }, m.read ? "Lu" : "Nouveau"),
            h("strong", {}, `${m.name} (${m.email})`),
            m.organization ? h("span", { style: "color:var(--text-secondary);font-size:13px;" }, ` · ${m.organization}`) : null,
          ]),
          h("div", { style: "display:flex;gap:8px;align-items:center;" }, [
            h("span", { style: "font-size:12px;color:var(--text-secondary);" }, m.created_at),
            h("button", {
              type: "button",
              className: "btn-mini",
              onclick: async () => {
                const res = await fetch(`/api/admin/messages/${m.id}`, {
                  method: "PATCH",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({ read: !m.read }),
                });
                if (res.ok) {
                  messages = await res.json();
                  renderMessagesTab();
                }
              },
            }, m.read ? "Marquer non lu" : "Marquer lu"),
            h("button", {
              type: "button",
              className: "btn-mini danger",
              onclick: async () => {
                const res = await fetch(`/api/admin/messages/${m.id}`, { method: "DELETE" });
                if (res.ok) {
                  messages = await res.json();
                  renderMessagesTab();
                }
              },
            }, "Supprimer"),
          ]),
        ]),
        h("div", { style: "font-weight:700;" }, m.subject),
        h("p", { style: "margin:0;color:var(--text-muted);white-space:pre-line;" }, m.message),
      ])
    );
  });
}
