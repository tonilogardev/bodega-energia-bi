/* Lógica del Dashboard Energético de Bodega conectado a API SQL */

const state = {
  days: 7,
  resolution: 'day',
  zona: 'all',
  typeFilter: 'all',
  search: '',
  meters: [],
};

let balanceChart = null;
let zonesChart = null;
let modalChart = null;

const fmtNum = (n, decimals = 0) =>
  Number(n || 0).toLocaleString('es-ES', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });

const fmtKwh = (n) => `${fmtNum(n, 1)} kWh`;
const fmtKw = (n) => `${fmtNum(n, 1)} kW`;
const fmtEur = (n) => `${fmtNum(n, 2)} €`;

async function fetchJson(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Error HTTP ${res.status}`);
  return res.json();
}

function formatLabel(ts, resolution) {
  if (resolution === 'hour') {
    // YYYY-MM-DDTHH:00:00 -> DD/MM HH:00
    const [d, t] = ts.split('T');
    const [, m, day] = d.split('-');
    return `${day}/${m} ${t.slice(0, 5)}`;
  }
  const [, m, day] = ts.split('-');
  return `${day}/${m}`;
}

async function loadOverview() {
  const data = await fetchJson(`/api/overview?days=${state.days}`);
  document.getElementById('kpiRedKwh').textContent = fmtKwh(data.entrada_red_kwh);
  document.getElementById('kpiPctRed').textContent = `${fmtNum(data.pct_red, 1)}%`;
  document.getElementById('kpiRedPeak').textContent = fmtKw(data.entrada_peak_kw);

  document.getElementById('kpiSolarKwh').textContent = fmtKwh(data.solar_total_kwh);
  document.getElementById('kpiPctAuto').textContent = `${fmtNum(data.pct_autoconsumo, 1)}%`;
  document.getElementById('kpiCo2').textContent = `${fmtNum(data.co2_evitado_kg, 0)} kg`;

  document.getElementById('kpiConsumoKwh').textContent = fmtKwh(data.consumo_bodega_kwh);
  document.getElementById('kpiCosteRed').textContent = fmtEur(data.coste_red_eur);

  document.getElementById('kpiAhorro').textContent = fmtEur(data.ahorro_solar_eur);
  document.getElementById('kpiExcedente').textContent = fmtKwh(data.excedente_kwh);
  document.getElementById('kpiAlertas').textContent = data.alertas_activas;

  // Subestaciones Solares 1 y 2
  document.getElementById('sol1Cap').textContent = `${data.solar_1.capacidad_kwp} kWp`;
  document.getElementById('sol1Kwh').textContent = fmtKwh(data.solar_1.kwh);
  document.getElementById('sol1Peak').textContent = fmtKw(data.solar_1.peak_kw);
  document.getElementById('sol1Yield').textContent = fmtNum(data.solar_1.rendimiento_especifico, 1);

  document.getElementById('sol2Cap').textContent = `${data.solar_2.capacidad_kwp} kWp`;
  document.getElementById('sol2Kwh').textContent = fmtKwh(data.solar_2.kwh);
  document.getElementById('sol2Peak').textContent = fmtKw(data.solar_2.peak_kw);
  document.getElementById('sol2Yield').textContent = fmtNum(data.solar_2.rendimiento_especifico, 1);
}

async function loadTimeseries() {
  const data = await fetchJson(
    `/api/timeseries?days=${state.days}&resolution=${state.resolution}`
  );
  const labels = data.labels.map((l) => formatLabel(l, data.resolution));

  const ctx = document.getElementById('balanceChart').getContext('2d');
  if (balanceChart) balanceChart.destroy();

  balanceChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [
        {
          label: 'Entrada Red (ENT-001)',
          data: data.red_kwh,
          backgroundColor: 'rgba(6, 182, 212, 0.72)',
          borderColor: '#06b6d4',
          borderWidth: 1,
          stack: 'fuentes',
          order: 2,
        },
        {
          label: 'Solar 1 (SOL-001)',
          data: data.solar1_kwh,
          backgroundColor: 'rgba(245, 158, 11, 0.85)',
          borderColor: '#f59e0b',
          borderWidth: 1,
          stack: 'fuentes',
          order: 2,
        },
        {
          label: 'Solar 2 (SOL-002)',
          data: data.solar2_kwh,
          backgroundColor: 'rgba(249, 115, 22, 0.85)',
          borderColor: '#f97316',
          borderWidth: 1,
          stack: 'fuentes',
          order: 2,
        },
        {
          label: 'Consumo Total Bodega (20 pts)',
          data: data.consumo_kwh,
          type: 'line',
          borderColor: '#f43f5e',
          backgroundColor: 'rgba(244, 63, 94, 0.15)',
          borderWidth: 2.5,
          pointRadius: data.resolution === 'hour' ? 1.5 : 3,
          tension: 0.25,
          order: 1,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: {
          labels: { color: '#cbd5e1', font: { size: 11 } },
        },
        tooltip: {
          backgroundColor: '#0f172a',
          borderColor: '#334155',
          borderWidth: 1,
          callbacks: {
            label: (c) => `${c.dataset.label}: ${fmtNum(c.parsed.y, 1)} kWh`,
          },
        },
      },
      scales: {
        x: {
          stacked: true,
          ticks: { color: '#94a3b8', maxRotation: 0, autoSkip: true, maxTicksLimit: 12 },
          grid: { color: 'rgba(148, 163, 184, 0.08)' },
        },
        y: {
          stacked: true,
          ticks: {
            color: '#94a3b8',
            callback: (v) => `${fmtNum(v)} kWh`,
          },
          grid: { color: 'rgba(148, 163, 184, 0.1)' },
        },
      },
    },
  });
}

async function loadZones() {
  const data = await fetchJson(`/api/zones?days=${state.days}`);
  const ctx = document.getElementById('zonesChart').getContext('2d');
  if (zonesChart) zonesChart.destroy();

  zonesChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: data.zones.map((z) => `${z.zona} (${z.num_puntos})`),
      datasets: [
        {
          label: 'Consumo (kWh)',
          data: data.zones.map((z) => z.total_kwh),
          backgroundColor: [
            '#e11d48', '#f43f5e', '#fb7185', '#f59e0b',
            '#06b6d4', '#3b82f6', '#8b5cf6', '#10b981',
            '#14b8a6', '#64748b', '#94a3b8',
          ],
          borderRadius: 6,
        },
      ],
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#0f172a',
          borderColor: '#334155',
          borderWidth: 1,
          callbacks: {
            label: (c) => {
              const z = data.zones[c.dataIndex];
              return `${fmtNum(z.total_kwh, 1)} kWh (${z.pct}%) · Pico ${z.max_kw} kW`;
            },
          },
        },
      },
      scales: {
        x: {
          ticks: { color: '#94a3b8', callback: (v) => `${fmtNum(v)}` },
          grid: { color: 'rgba(148, 163, 184, 0.08)' },
        },
        y: {
          ticks: { color: '#e2e8f0', font: { size: 11 } },
          grid: { display: false },
        },
      },
    },
  });
}

async function loadAlerts() {
  const data = await fetchJson('/api/alerts?limit=20');
  const container = document.getElementById('alertsList');
  if (!data.alerts.length) {
    container.innerHTML =
      '<div class="text-xs text-slate-500 py-8 text-center">No hay alertas registradas.</div>';
    return;
  }

  container.innerHTML = data.alerts
    .map((a) => {
      const sevClass =
        a.severidad === 'alta'
          ? 'bg-rose-500/15 text-rose-300 border-rose-500/30'
          : 'bg-amber-500/15 text-amber-300 border-amber-500/30';
      const statusBadge = a.resuelta
        ? '<span class="text-[10px] text-slate-500">Resuelta</span>'
        : '<span class="text-[10px] text-rose-400 font-semibold">Activa</span>';
      const ts = a.timestamp.replace('T', ' ').slice(0, 16);
      return `
        <div class="p-3 rounded-xl bg-slate-950/70 border border-slate-800/80 flex items-start justify-between gap-3">
          <div class="min-w-0">
            <div class="flex items-center gap-2 mb-1">
              <span class="px-1.5 py-0.5 text-[10px] font-semibold uppercase rounded border ${sevClass}">${a.severidad}</span>
              <span class="font-mono text-xs font-semibold text-white">${a.codigo}</span>
              <span class="text-[11px] text-slate-400 truncate">${a.zona}</span>
            </div>
            <p class="text-xs text-slate-300">${a.mensaje}</p>
            <p class="text-[10px] text-slate-500 mt-1">${ts}</p>
          </div>
          <div class="shrink-0 text-right">
            ${statusBadge}
          </div>
        </div>
      `;
    })
    .join('');
}

async function loadMeters() {
  const data = await fetchJson(
    `/api/meters?days=${state.days}&zona=${encodeURIComponent(state.zona)}`
  );
  state.meters = data.meters;

  // Poblar selector de zonas si solo tiene la opción por defecto
  const zoneSelect = document.getElementById('zoneFilter');
  if (zoneSelect.options.length <= 1) {
    data.zonas.forEach((z) => {
      const opt = document.createElement('option');
      opt.value = z;
      opt.textContent = z;
      zoneSelect.appendChild(opt);
    });
  }

  renderMetersTable();
}

function renderMetersTable() {
  const tbody = document.getElementById('metersTableBody');
  const q = state.search.trim().toLowerCase();

  const filtered = state.meters.filter((m) => {
    if (state.typeFilter !== 'all' && m.tipo !== state.typeFilter) return false;
    if (q) {
      const hay = `${m.codigo} ${m.nombre} ${m.zona}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  if (!filtered.length) {
    tbody.innerHTML =
      '<tr><td colspan="10" class="py-8 text-center text-slate-500">No hay puntos que coincidan con el filtro.</td></tr>';
    return;
  }

  tbody.innerHTML = filtered
    .map((m) => {
      const typeBadge =
        m.tipo === 'red_general'
          ? 'bg-cyan-500/15 text-cyan-300 border-cyan-500/30'
          : m.tipo === 'solar'
          ? 'bg-amber-500/15 text-amber-300 border-amber-500/30'
          : 'bg-rose-500/15 text-rose-300 border-rose-500/30';

      const statusBadge =
        m.ultimo_estado === 'alerta'
          ? '<span class="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-rose-500/20 text-rose-300 border border-rose-500/30">Alerta</span>'
          : m.ultimo_estado === 'pico'
          ? '<span class="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-500/20 text-amber-300 border border-amber-500/30">Pico</span>'
          : '<span class="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">OK</span>';

      return `
        <tr data-code="${m.codigo}" class="hover:bg-slate-800/50 cursor-pointer">
          <td class="py-3 px-3">
            <span class="font-mono font-semibold px-2 py-0.5 rounded border text-[11px] ${typeBadge}">${m.codigo}</span>
          </td>
          <td class="py-3 px-3 font-medium text-white">${m.nombre}</td>
          <td class="py-3 px-3 text-slate-400">${m.zona}</td>
          <td class="py-3 px-3 text-right font-semibold text-white">${fmtNum(m.total_kwh, 1)}</td>
          <td class="py-3 px-3 text-right text-slate-300">${fmtNum(m.avg_kw, 1)}</td>
          <td class="py-3 px-3 text-right text-slate-300">${fmtNum(m.peak_kw, 1)}</td>
          <td class="py-3 px-3 text-right text-cyan-300 font-medium">${fmtNum(m.ultima_lectura_kwh, 1)}</td>
          <td class="py-3 px-3 text-right text-slate-400">${fmtNum(m.avg_pf, 2)}</td>
          <td class="py-3 px-3 text-right text-slate-300">${m.pct_consumo !== null ? `${fmtNum(m.pct_consumo, 1)}%` : '—'}</td>
          <td class="py-3 px-3 text-center">${statusBadge}</td>
        </tr>
      `;
    })
    .join('');

  tbody.querySelectorAll('tr[data-code]').forEach((row) => {
    row.addEventListener('click', () => openMeterModal(row.dataset.code));
  });
}

async function openMeterModal(codigo) {
  const modal = document.getElementById('meterModal');
  modal.classList.remove('hidden');
  modal.classList.add('flex');

  const data = await fetchJson(`/api/meters/${encodeURIComponent(codigo)}?days=${state.days}`);
  const m = data.meter;

  document.getElementById('modalCode').textContent = m.codigo;
  document.getElementById('modalTitle').textContent = m.nombre;
  document.getElementById('modalDesc').textContent = m.descripcion || '';
  document.getElementById('modalZona').textContent = m.zona;
  document.getElementById('modalNominal').textContent = `${m.potencia_nominal_kw} kW`;
  document.getElementById('modalUmbral').textContent = `${m.umbral_alerta_kwh} kWh/h`;
  document.getElementById('modalCount').textContent = `${data.readings.length} horas`;

  const ctx = document.getElementById('modalChart').getContext('2d');
  if (modalChart) modalChart.destroy();

  const color =
    m.tipo === 'solar' ? '#f59e0b' : m.tipo === 'red_general' ? '#06b6d4' : '#f43f5e';

  modalChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: data.readings.map((r) => formatLabel(r.timestamp, 'hour')),
      datasets: [
        {
          label: `${m.codigo} (kWh)`,
          data: data.readings.map((r) => r.energia_kwh),
          borderColor: color,
          backgroundColor: `${color}25`,
          fill: true,
          borderWidth: 2,
          pointRadius: 0,
          tension: 0.2,
        },
        {
          label: `Umbral (${m.umbral_alerta_kwh} kWh)`,
          data: data.readings.map(() => m.umbral_alerta_kwh),
          borderColor: '#94a3b8',
          borderDash: [5, 5],
          borderWidth: 1.5,
          pointRadius: 0,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { labels: { color: '#cbd5e1', font: { size: 11 } } },
      },
      scales: {
        x: {
          ticks: { color: '#94a3b8', maxTicksLimit: 10, maxRotation: 0 },
          grid: { color: 'rgba(148, 163, 184, 0.08)' },
        },
        y: {
          ticks: { color: '#94a3b8' },
          grid: { color: 'rgba(148, 163, 184, 0.1)' },
        },
      },
    },
  });
}

function closeMeterModal() {
  const modal = document.getElementById('meterModal');
  modal.classList.add('hidden');
  modal.classList.remove('flex');
}

async function refreshAll() {
  document.getElementById('exportCsvBtn').href = `/api/export/csv?days=${state.days}`;
  await Promise.all([
    loadOverview(),
    loadTimeseries(),
    loadZones(),
    loadAlerts(),
    loadMeters(),
  ]);
}

function initEvents() {
  document.querySelectorAll('#rangeSelector .range-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#rangeSelector .range-btn').forEach((b) => {
        b.classList.remove('active', 'bg-rose-600', 'text-white', 'shadow');
        b.classList.add('text-slate-400');
      });
      btn.classList.add('active', 'bg-rose-600', 'text-white', 'shadow');
      btn.classList.remove('text-slate-400');

      state.days = Number(btn.dataset.days);
      // Ajustar resolución automática recomendada
      state.resolution = state.days <= 3 ? 'hour' : 'day';
      syncResolutionButtons();
      refreshAll();
    });
  });

  document.querySelectorAll('#resSelector .res-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.resolution = btn.dataset.res;
      syncResolutionButtons();
      loadTimeseries();
    });
  });

  document.getElementById('zoneFilter').addEventListener('change', (e) => {
    state.zona = e.target.value;
    loadMeters();
  });

  document.querySelectorAll('#typeFilter .type-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#typeFilter .type-btn').forEach((b) => {
        b.classList.remove('active', 'bg-slate-800', 'text-white');
        b.classList.add('text-slate-400');
      });
      btn.classList.add('active', 'bg-slate-800', 'text-white');
      btn.classList.remove('text-slate-400');
      state.typeFilter = btn.dataset.type;
      renderMetersTable();
    });
  });

  document.getElementById('searchInput').addEventListener('input', (e) => {
    state.search = e.target.value;
    renderMetersTable();
  });

  document.getElementById('refreshBtn').addEventListener('click', refreshAll);
  document.getElementById('closeModalBtn').addEventListener('click', closeMeterModal);
  document.getElementById('meterModal').addEventListener('click', (e) => {
    if (e.target.id === 'meterModal') closeMeterModal();
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeMeterModal();
  });
}

function syncResolutionButtons() {
  document.querySelectorAll('#resSelector .res-btn').forEach((b) => {
    if (b.dataset.res === state.resolution) {
      b.classList.add('active', 'bg-slate-800', 'text-white');
      b.classList.remove('text-slate-400');
    } else {
      b.classList.remove('active', 'bg-slate-800', 'text-white');
      b.classList.add('text-slate-400');
    }
  });
}

document.addEventListener('DOMContentLoaded', () => {
  if (window.lucide) window.lucide.createIcons();
  initEvents();
  refreshAll().catch((err) => console.error('Error cargando dashboard:', err));
});
