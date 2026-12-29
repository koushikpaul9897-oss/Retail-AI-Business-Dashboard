(function () {
  function esc(val) {
    return String(val ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  async function renderUploadPage() {
    const container = document.getElementById("page-upload");
    const ds = window.AppState.dataset;

    let html = `
      <div class="section-header">
        <div>
          <h2>Upload Dataset</h2>
          <p>Upload a sales CSV file. All validation, column detection, and analysis run locally in Python.</p>
        </div>
        ${ds && ds.loaded ? `<button class="btn btn-danger btn-sm" id="deleteDatasetBtn" type="button">Delete Dataset</button>` : ""}
      </div>

      <div class="card">
        <div class="dropzone" id="csvDropzone">
          <svg viewBox="0 0 24 24"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
          <h3>${ds && ds.loaded ? "Replace current CSV dataset" : "Drop your CSV file here"}</h3>
          <p>or click to browse from your computer (.csv, max 25 MB)</p>
          <button class="btn btn-primary btn-sm" type="button" id="browseCsvBtn">Browse Files</button>
          <input type="file" id="csvFileInput" accept=".csv,text/csv" hidden>
          <div class="progress-bar-wrap" id="uploadProgressWrap" hidden>
            <div class="progress-bar-fill" id="uploadProgressFill"></div>
          </div>
          <p id="uploadStatusText" style="margin:10px 0 0;font-size:12.5px;"></p>
        </div>
      </div>
    `;

    if (ds && ds.loaded) {
      const v = ds.validation || {};
      html += `
        <div class="kpi-grid kpi-grid-4">
          <div class="kpi-card">
            <div class="kpi-label">Total Rows (Raw)</div>
            <div class="kpi-value">${(v.total_rows ?? 0).toLocaleString()}</div>
            <div class="kpi-sub">${(v.cleaned_rows ?? 0).toLocaleString()} cleaned rows</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Total Columns</div>
            <div class="kpi-value">${v.total_columns ?? 0}</div>
            <div class="kpi-sub">${(ds.available_fields || []).length} mapped fields</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Missing Cells</div>
            <div class="kpi-value">${(v.total_missing_cells ?? 0).toLocaleString()}</div>
            <div class="kpi-sub">${v.invalid_dates ?? 0} invalid date(s)</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Duplicate Rows</div>
            <div class="kpi-value">${(v.duplicate_rows ?? 0).toLocaleString()}</div>
            <div class="kpi-sub">${v.empty_rows ?? 0} empty row(s) removed</div>
          </div>
        </div>
      `;

      if (v.warnings && v.warnings.length) {
        html += `
          <div class="card">
            <div class="card-title-row">
              <h3 class="card-title">Validation Notes</h3>
            </div>
            <ul class="warning-list">
              ${v.warnings.map((w) => `<li>${esc(w)}</li>`).join("")}
            </ul>
          </div>
        `;
      }

      // Column Mapping Editor
      const schemaOpts = window.AppState.schemaOptions || [];
      const currentMap = ds.mapped_columns || {};
      const confMap = ds.mapping_confidence || {};
      const rawCols = ds.columns || [];

      html += `
        <div class="card">
          <div class="card-title-row">
            <div>
              <h3 class="card-title">Intelligent Column Mapping</h3>
              <p class="card-subtitle">Auto-detected via column names, data types, and sample values. Adjust manually if needed.</p>
            </div>
            <button class="btn btn-primary btn-sm" id="applyMappingBtn" type="button">Apply Mapping</button>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>System Field</th>
                  <th>Mapped CSV Column</th>
                  <th class="num-cell">Confidence</th>
                </tr>
              </thead>
              <tbody>
                ${schemaOpts.map((opt) => {
                  const sel = currentMap[opt.field] || "";
                  const conf = sel ? Math.round((confMap[opt.field] || 0) * 100) : 0;
                  return `
                    <tr>
                      <td><strong>${esc(opt.label)}</strong> <span style="color:var(--text-muted);font-size:11px;">(${esc(opt.kind)})</span></td>
                      <td>
                        <select class="select-input mapping-select" data-field="${esc(opt.field)}" style="min-width:200px;padding:5px 8px;font-size:12.5px;">
                          <option value="">— Not mapped —</option>
                          ${rawCols.map((c) => `<option value="${esc(c)}" ${c === sel ? "selected" : ""}>${esc(c)}</option>`).join("")}
                        </select>
                      </td>
                      <td class="num-cell">${sel ? `${conf}%` : "—"}</td>
                    </tr>
                  `;
                }).join("")}
              </tbody>
            </table>
          </div>
        </div>
      `;

      // Column types & missing values
      html += `
        <div class="card">
          <div class="card-title-row">
            <h3 class="card-title">Column Profile</h3>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Column Name</th>
                  <th>Detected Type</th>
                  <th class="num-cell">Missing Values</th>
                </tr>
              </thead>
              <tbody>
                ${(v.column_names || []).map((c) => `
                  <tr>
                    <td>${esc(c)}</td>
                    <td style="font-family:var(--font-mono);font-size:12px;">${esc((v.data_types || {})[c] || "—")}</td>
                    <td class="num-cell">${((v.missing_values || {})[c] ?? 0).toLocaleString()}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      `;

      // Preview table placeholder
      html += `
        <div class="card">
          <div class="card-title-row">
            <div>
              <h3 class="card-title">Dataset Preview (First 20 Records)</h3>
              <p class="card-subtitle">${esc(ds.filename)}</p>
            </div>
          </div>
          <div class="table-wrap" id="previewTableWrap">
            <p style="padding:16px;color:var(--text-muted);margin:0;">Loading preview...</p>
          </div>
        </div>
      `;
    }

    container.innerHTML = html;

    // Bind events
    const dropzone = document.getElementById("csvDropzone");
    const fileInput = document.getElementById("csvFileInput");
    const browseBtn = document.getElementById("browseCsvBtn");

    browseBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      fileInput.click();
    });
    dropzone.addEventListener("click", () => fileInput.click());
    fileInput.addEventListener("change", () => {
      if (fileInput.files && fileInput.files[0]) uploadFile(fileInput.files[0]);
    });

    ["dragenter", "dragover"].forEach((ev) => {
      dropzone.addEventListener(ev, (e) => {
        e.preventDefault();
        dropzone.classList.add("dragover");
      });
    });
    ["dragleave", "drop"].forEach((ev) => {
      dropzone.addEventListener(ev, (e) => {
        e.preventDefault();
        dropzone.classList.remove("dragover");
      });
    });
    dropzone.addEventListener("drop", (e) => {
      const files = e.dataTransfer.files;
      if (files && files[0]) uploadFile(files[0]);
    });

    const delBtn = document.getElementById("deleteDatasetBtn");
    if (delBtn) {
      delBtn.addEventListener("click", async () => {
        if (!confirm("Delete the active dataset and clear all analytics and chat history?")) return;
        const res = await fetch("/api/dataset", { method: "DELETE" });
        if (res.ok) {
          window.showToast("Dataset deleted.");
          await window.refreshAppState();
          renderUploadPage();
        }
      });
    }

    const applyBtn = document.getElementById("applyMappingBtn");
    if (applyBtn) {
      applyBtn.addEventListener("click", async () => {
        const mapping = {};
        document.querySelectorAll(".mapping-select").forEach((sel) => {
          mapping[sel.dataset.field] = sel.value || null;
        });
        applyBtn.disabled = true;
        applyBtn.textContent = "Applying...";
        const res = await fetch("/api/dataset/mapping", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ mapping }),
        });
        const data = await res.json();
        if (res.ok) {
          window.showToast("Column mapping updated.");
          await window.refreshAppState();
          renderUploadPage();
        } else {
          window.showToast(data.error || "Mapping failed.");
          applyBtn.disabled = false;
          applyBtn.textContent = "Apply Mapping";
        }
      });
    }

    if (ds && ds.loaded) {
      loadPreviewTable();
    }
  }

  async function loadPreviewTable() {
    const wrap = document.getElementById("previewTableWrap");
    if (!wrap) return;
    try {
      const res = await fetch("/api/dataset/preview?limit=20");
      if (!res.ok) return;
      const data = await res.json();
      const cols = data.columns || [];
      const rows = data.rows || [];
      wrap.innerHTML = `
        <table class="data-table">
          <thead><tr>${cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead>
          <tbody>
            ${rows.map((r) => `<tr>${cols.map((c) => `<td>${r[c] === null || r[c] === undefined ? '<span style="color:var(--text-muted)">null</span>' : esc(r[c])}</td>`).join("")}</tr>`).join("")}
          </tbody>
        </table>
      `;
    } catch (err) {
      wrap.innerHTML = `<p style="padding:14px;color:var(--text-muted);">Could not load preview.</p>`;
    }
  }

  function uploadFile(file) {
    if (!file.name.toLowerCase().endsWith(".csv")) {
      window.showToast("Please select a valid .csv file.");
      return;
    }
    const wrap = document.getElementById("uploadProgressWrap");
    const fill = document.getElementById("uploadProgressFill");
    const status = document.getElementById("uploadStatusText");
    wrap.hidden = false;
    fill.style.width = "10%";
    status.textContent = `Uploading ${file.name}...`;

    const formData = new FormData();
    formData.append("file", file);

    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/api/upload");
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) {
        const pct = Math.min(85, Math.round((e.loaded / e.total) * 85));
        fill.style.width = `${pct}%`;
      }
    };
    xhr.onload = async () => {
      let data = {};
      try {
        data = JSON.parse(xhr.responseText);
      } catch (_e) {}
      if (xhr.status >= 200 && xhr.status < 300) {
        fill.style.width = "100%";
        status.textContent = "Processing complete.";
        window.showToast("Dataset uploaded and analysed.");
        await window.refreshAppState();
        renderUploadPage();
      } else {
        fill.style.width = "0%";
        wrap.hidden = true;
        status.textContent = data.error || "Upload failed.";
        window.showToast(data.error || "Upload failed.");
      }
    };
    xhr.onerror = () => {
      wrap.hidden = true;
      status.textContent = "Network error during upload.";
      window.showToast("Network error during upload.");
    };
    xhr.send(formData);
  }

  window.UploadPage = { render: renderUploadPage };
})();
