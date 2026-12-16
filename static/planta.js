/* Lógica del Plano SCADA Interactivo conectado a /api/meters */

const plantState = {
  days: 7,
  selectedCode: 'ENT-001',
  metersByCode: {},
};

const fmtNum = (n, d = 1) =>
  Number(n || 0).toLocaleString('es-ES', {
    minimumFractionDigits: d,
    maximumFractionDigits: d,
  });

function statusColor(estado) {
  if (estado === 'alerta') return '#f43f5e';
  if (estado === 'pico') return '#fbbf24';
  return '#10b981';
}

async function loadPlantData() {
  const res = await fetch(`/api/meters?days=${plantState.days}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = await res.json();

  plantState.metersByCode = {};
  data.meters.forEach((m) => {
    plantState.metersByCode[m.codigo] = m;
    updateSvgNode(m);
  });

  selectNode(plantState.selectedCode);
}

function updateSvgNode(m) {
  const valEl = document.getElementById(`svg-val-${m.codigo}`);
  if (valEl) {
    valEl.textContent = `${fmtNum(m.ultima_lectura_kwh, 1)} kWh`;
  }

  const subEl = document.getElementById(`svg-sub-${m.codigo}`);
  if (subEl) {
    if (m.codigo === 'ENT-001') {
      subEl.textContent = `Cos φ: ${fmtNum(m.avg_pf, 2)} | ${fmtNum(m.avg_volt, 0)} V`;
    } else if (m.codigo.startsWith('SOL-')) {
      subEl.textContent = `Total: ${fmtNum(m.total_kwh, 0)} kWh | Pico: ${fmtNum(m.peak_kw, 1)} kW`;
    } else if (m.codigo === 'BOD-06') {
      subEl.textContent = `Pico: ${fmtNum(m.peak_kw, 1)} kW`;
    } else {
      subEl.textContent = `Media: ${fmtNum(m.avg_kw, 1)} kW`;
    }
  }

  const dotEl = document.getElementById(`svg-dot-${m.codigo}`);
  if (dotEl) {
    dotEl.setAttribute('fill', statusColor(m.ultimo_estado));
  }
}

function selectNode(codigo) {
  const m = plantState.metersByCode[codigo];
  if (!m) return;
  plantState.selectedCode = codigo;

  document.querySelectorAll('.meter-node').forEach((g) => {
    g.classList.toggle('selected', g.dataset.code === codigo);
  });

  document.getElementById('inspCode').textContent = m.codigo;
  document.getElementById('inspName').textContent = m.nombre;
  document.getElementById('inspDesc').textContent = m.descripcion || m.zona;
  document.getElementById('inspLast').textContent = `${fmtNum(m.ultima_lectura_kwh, 2)} kWh`;
  document.getElementById('inspTotal').textContent = `${fmtNum(m.total_kwh, 1)} kWh`;
  document.getElementById('inspAvgKw').textContent = `${fmtNum(m.avg_kw, 2)} kW`;
  document.getElementById('inspPeakKw').textContent = `${fmtNum(m.peak_kw, 2)} kW`;
  document.getElementById('inspPf').textContent = fmtNum(m.avg_pf, 2);
  document.getElementById('inspVolt').textContent = `${fmtNum(m.avg_volt, 1)} V`;

  // Mapeo explícito de columnas SQL
  document.getElementById('sqlColCode').textContent = m.codigo;
  document.getElementById('sqlColKwh').textContent = `${fmtNum(m.ultima_lectura_kwh, 2)}`;
  document.getElementById('sqlColKw').textContent = `${fmtNum(m.avg_kw, 2)}`;
  document.getElementById('sqlColPf').textContent = `${fmtNum(m.avg_pf, 2)}`;
  document.getElementById('sqlColVolt').textContent = `${fmtNum(m.avg_volt, 1)}`;
  document.getElementById('sqlColEstado').textContent = m.ultimo_estado;
}

document.addEventListener('DOMContentLoaded', () => {
  if (window.lucide) window.lucide.createIcons();

  document.querySelectorAll('.meter-node').forEach((g) => {
    g.addEventListener('click', () => selectNode(g.dataset.code));
  });

  document.querySelectorAll('#rangeSelector .range-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#rangeSelector .range-btn').forEach((b) => {
        b.classList.remove('active', 'bg-rose-600', 'text-white', 'shadow');
        b.classList.add('text-slate-400');
      });
      btn.classList.add('active', 'bg-rose-600', 'text-white', 'shadow');
      btn.classList.remove('text-slate-400');
      plantState.days = Number(btn.dataset.days);
      loadPlantData();
    });
  });

  document.getElementById('refreshBtn').addEventListener('click', loadPlantData);

  loadPlantData().catch((err) => console.error('Error cargando plano:', err));
});
